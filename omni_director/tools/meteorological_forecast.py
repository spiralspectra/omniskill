"""PM-FEAT-068: Meteorological Tracking & Atmospheric Magic-Hour Forecasting Engine.

Deterministic solar ephemeris positioning, Rayleigh-Mie atmospheric scattering CCT estimation,
Magnus-Tetens dew-point / optical condensation risk modeling, microclimate wind/precipitation tracking,
Mode A vs Mode B continuous chain elevation lock, and fail-closed weather cover evacuation gates.
"""

from __future__ import annotations

import csv
import hashlib
import io
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    AtmosphericConditionEnum,
    MagicHourPhaseEnum,
    MagicHourWindowSpec,
    MasterMeteorologicalManifest,
    MasterProductionBible,
    MicroclimateReadingSpec,
    SceneMeteorologicalSpec,
    StorytellingMode,
    WeatherCoverActionEnum,
)

MAX_MODE_B_CCT_DRIFT_KELVIN_PER_SEC = 25.0
MAX_SAFE_WIND_GUST_MPS = 15.0
MAX_SAFE_PRECIP_PROB_PCT = 40.0
CONDENSATION_TEMP_MARGIN_C = 2.0


def _safe_finite_float(value: Any, default: float = 0.0) -> Tuple[float, bool]:
    """Fail-closed finite float parser returning (sanitized_value, is_valid)."""
    try:
        if isinstance(value, bool):
            return default, False
        f = float(value)
        if math.isfinite(f):
            return f, True
    except (ValueError, TypeError):
        pass
    return default, False


def _csv_safe(value: Any) -> str:
    """Neutralizes CSV formula injection including leading whitespace, tabs, and CR."""
    if value is None:
        return ""
    raw = str(value)
    stripped = raw.lstrip(" \t\r\n")
    if stripped.startswith(("=", "+", "-", "@")) or raw.startswith(("\t", "\r")):
        return f"'{raw}"
    return raw


def _resolve_domain_str(bible: MasterProductionBible) -> str:
    domain = getattr(bible, "domain_archetype", None) or "tech_hardware"
    return domain.value if hasattr(domain, "value") else str(domain)


def _is_mode_b(bible: MasterProductionBible) -> bool:
    mode = getattr(bible, "storytelling_mode", None)
    if mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
        return True
    mode_str = mode.value if hasattr(mode, "value") else str(mode or "A")
    return "B" in mode_str.upper() or "CONTINUOUS" in mode_str.upper()


# 6-Domain Calibration Profiles (PM-FEAT-068)
_DEFAULT_DOMAIN_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "is_exterior": True,
        "condition": AtmosphericConditionEnum.SCATTERED_GOLDEN_CLOUDS,
        "phase": MagicHourPhaseEnum.CIVIL_DUSK_BLUE_HOUR,
        "solar_elevation_deg": 4.5,
        "solar_azimuth_deg": 285.0,
        "cloud_cover_octas": 2.5,
        "aod": 0.18,
        "effective_cct_kelvin": 6500.0,
        "wind_speed_mps": 4.5,
        "wind_gust_mps": 7.0,
        "precip_prob": 12.0,
        "ambient_temp_c": 19.0,
        "rh_pct": 58.0,
        "baro_hpa": 1014.5,
        "wet_down_tankers": 2,
        "rain_towers_lpm": 0.0,
        "magic_hour_min": 33.0,
    },
    "culinary_asmr": {
        "is_exterior": False,
        "condition": AtmosphericConditionEnum.LED_VOLUME_VIRTUAL_SUN,
        "phase": MagicHourPhaseEnum.STUDIO_CONTROLLED,
        "solar_elevation_deg": 14.0,
        "solar_azimuth_deg": 240.0,
        "cloud_cover_octas": 0.0,
        "aod": 0.05,
        "effective_cct_kelvin": 3200.0,
        "wind_speed_mps": 0.0,
        "wind_gust_mps": 0.0,
        "precip_prob": 0.0,
        "ambient_temp_c": 21.0,
        "rh_pct": 45.0,
        "baro_hpa": 1013.25,
        "wet_down_tankers": 0,
        "rain_towers_lpm": 0.0,
        "magic_hour_min": 45.0,
    },
    "luxury_fashion": {
        "is_exterior": True,
        "condition": AtmosphericConditionEnum.SCATTERED_GOLDEN_CLOUDS,
        "phase": MagicHourPhaseEnum.SUNSET_GOLDEN_HOUR,
        "solar_elevation_deg": 5.2,
        "solar_azimuth_deg": 262.0,
        "cloud_cover_octas": 2.0,
        "aod": 0.22,
        "effective_cct_kelvin": 2950.0,
        "wind_speed_mps": 3.0,
        "wind_gust_mps": 5.2,
        "precip_prob": 8.0,
        "ambient_temp_c": 24.0,
        "rh_pct": 52.0,
        "baro_hpa": 1016.0,
        "wet_down_tankers": 0,
        "rain_towers_lpm": 0.0,
        "magic_hour_min": 32.0,
    },
    "kinetic_action": {
        "is_exterior": True,
        "condition": AtmosphericConditionEnum.OVERCAST_DIFFUSED,
        "phase": MagicHourPhaseEnum.SUNSET_GOLDEN_HOUR,
        "solar_elevation_deg": 5.8,
        "solar_azimuth_deg": 250.0,
        "cloud_cover_octas": 5.5,
        "aod": 0.30,
        "effective_cct_kelvin": 5400.0,
        "wind_speed_mps": 7.5,
        "wind_gust_mps": 11.5,
        "precip_prob": 25.0,
        "ambient_temp_c": 17.0,
        "rh_pct": 72.0,
        "baro_hpa": 1008.2,
        "wet_down_tankers": 1,
        "rain_towers_lpm": 1200.0,
        "magic_hour_min": 28.0,
    },
    "tech_hardware": {
        "is_exterior": False,
        "condition": AtmosphericConditionEnum.LED_VOLUME_VIRTUAL_SUN,
        "phase": MagicHourPhaseEnum.STUDIO_CONTROLLED,
        "solar_elevation_deg": 65.0,
        "solar_azimuth_deg": 180.0,
        "cloud_cover_octas": 0.0,
        "aod": 0.02,
        "effective_cct_kelvin": 5600.0,
        "wind_speed_mps": 0.0,
        "wind_gust_mps": 0.0,
        "precip_prob": 0.0,
        "ambient_temp_c": 20.0,
        "rh_pct": 40.0,
        "baro_hpa": 1013.25,
        "wet_down_tankers": 0,
        "rain_towers_lpm": 0.0,
        "magic_hour_min": 60.0,
    },
    "architectural_sanctuary": {
        "is_exterior": True,
        "condition": AtmosphericConditionEnum.MARITIME_HAZE,
        "phase": MagicHourPhaseEnum.SUNRISE_GOLDEN_HOUR,
        "solar_elevation_deg": 5.5,
        "solar_azimuth_deg": 78.0,
        "cloud_cover_octas": 1.5,
        "aod": 0.20,
        "effective_cct_kelvin": 3400.0,
        "wind_speed_mps": 2.5,
        "wind_gust_mps": 4.0,
        "precip_prob": 5.0,
        "ambient_temp_c": 16.5,
        "rh_pct": 68.0,
        "baro_hpa": 1018.4,
        "wet_down_tankers": 0,
        "rain_towers_lpm": 0.0,
        "magic_hour_min": 34.0,
    },
}


def compute_solar_elevation_deg(
    lat_deg: float, decl_deg: float, hour_angle_deg: float
) -> float:
    """Computes solar elevation angle (altitude in degrees above horizon).

    Fail-closed to 0.0 on None, bool, non-finite inputs, or latitude/declination outside [-90.0, 90.0].
    """
    lat, ok_lat = _safe_finite_float(lat_deg, 0.0)
    decl, ok_decl = _safe_finite_float(decl_deg, 0.0)
    h_angle, ok_h = _safe_finite_float(hour_angle_deg, 0.0)

    if not (ok_lat and ok_decl and ok_h):
        return 0.0
    if abs(lat) > 90.0 or abs(decl) > 90.0:
        return 0.0

    sin_d = math.sin(math.radians(decl))
    sin_p = math.sin(math.radians(lat))
    cos_d = math.cos(math.radians(decl))
    cos_p = math.cos(math.radians(lat))
    cos_h = math.cos(math.radians(h_angle))

    arg = max(-1.0, min(1.0, sin_d * sin_p + cos_d * cos_p * cos_h))
    elevation = math.degrees(math.asin(arg))
    if not math.isfinite(elevation):
        return 0.0
    return round(elevation, 3)


def compute_lux_attenuation(
    base_lux: float, cloud_cover_octas: float, aod: float = 0.15
) -> float:
    """Computes attenuated illuminance taking into account cloud cover and aerosol optical depth.

    Fail-closed to 0.0 on None, bool, non-finite, base_lux < 0, cloud_cover_octas outside [0.0, 8.0], or aod < 0.
    """
    lux, ok_lux = _safe_finite_float(base_lux, 0.0)
    octas, ok_oct = _safe_finite_float(cloud_cover_octas, 0.0)
    aod_val, ok_aod = _safe_finite_float(aod, 0.15)

    if not (ok_lux and ok_oct and ok_aod):
        return 0.0
    if lux < 0.0 or octas < 0.0 or octas > 8.0 or aod_val < 0.0:
        return 0.0

    eff_lux = lux * (1.0 - 0.75 * ((octas / 8.0) ** 3)) * math.exp(-0.35 * aod_val)
    if not math.isfinite(eff_lux) or eff_lux < 0.0:
        return 0.0
    return round(max(0.0, eff_lux), 2)


def compute_dew_point_c(temp_c: float, relative_humidity_pct: float) -> float:
    """Computes dew point temperature in Celsius via the Magnus-Tetens approximation.

    Fail-closed to 0.0 on None, bool, non-finite, or relative_humidity_pct not in (0.0, 100.0].
    """
    t, ok_t = _safe_finite_float(temp_c, 0.0)
    rh, ok_rh = _safe_finite_float(relative_humidity_pct, 0.0)

    if not (ok_t and ok_rh):
        return 0.0
    if rh <= 0.0 or rh > 100.0:
        return 0.0
    if t < -80.0 or t > 70.0:
        return 0.0

    a = 17.27
    b = 237.7
    denominator = b + t
    if denominator == 0.0:
        return 0.0

    try:
        alpha = ((a * t) / denominator) + math.log(rh / 100.0)
        if a == alpha:
            return 0.0
        dew = (b * alpha) / (a - alpha)
        if not math.isfinite(dew):
            return 0.0
        return round(dew, 2)
    except (ValueError, ZeroDivisionError, OverflowError):
        return 0.0


def compute_rayleigh_cct_kelvin(
    solar_elevation_deg: float,
    aod: float = 0.15,
    cloud_cover_octas: float = 0.0,
) -> float:
    """Computes effective correlated color temperature (CCT) in Kelvin based on solar angle and atmospheric scattering.

    Fail-closed to 5600.0 on invalid or non-finite inputs.
    Output clamped strictly between 2200.0K and 11000.0K.
    """
    el, ok_el = _safe_finite_float(solar_elevation_deg, 5600.0)
    aod_val, ok_aod = _safe_finite_float(aod, 0.15)
    octas, ok_oct = _safe_finite_float(cloud_cover_octas, 0.0)

    if not (ok_el and ok_aod and ok_oct):
        return 5600.0
    if abs(el) > 90.0 or aod_val < 0.0 or octas < 0.0 or octas > 8.0:
        return 5600.0

    if el <= -6.0:
        base_cct = 8200.0 + min(1800.0, abs(el + 6.0) * 120.0)
    elif el <= 0.0:
        ratio = (0.0 - el) / 6.0
        base_cct = 6500.0 + ratio * (8200.0 - 6500.0)
    elif el <= 6.0:
        ratio = el / 6.0
        base_cct = 2200.0 + ratio * (3500.0 - 2200.0)
    elif el <= 20.0:
        ratio = (el - 6.0) / 14.0
        base_cct = 3500.0 + ratio * (5200.0 - 3500.0)
    else:
        ratio = (el - 20.0) / 70.0
        base_cct = 5200.0 + ratio * (5800.0 - 5200.0)

    cloud_shift = (octas / 8.0) * 1100.0
    aod_shift = -1.0 * min(900.0, aod_val * 500.0)

    final_cct = base_cct + cloud_shift + aod_shift
    if not math.isfinite(final_cct):
        return 5600.0
    clamped = max(2200.0, min(11000.0, final_cct))
    return round(clamped, 1)


def _build_default_scene_meteorological_spec(
    scene_index: int,
    prof: Dict[str, Any],
    mode_b: bool,
    lightning_strike_hazard: bool = False,
    drone_wind_limit_mps: Optional[float] = None,
    cover_set_ready: bool = True,
) -> SceneMeteorologicalSpec:
    """Builds a single SceneMeteorologicalSpec with physical validations and safety gates."""
    is_ext = bool(prof.get("is_exterior", True))
    enum_violations: List[str] = []

    raw_cond = prof.get("condition", AtmosphericConditionEnum.SCATTERED_GOLDEN_CLOUDS)
    if not isinstance(raw_cond, AtmosphericConditionEnum):
        try:
            cond = AtmosphericConditionEnum(str(raw_cond))
        except ValueError:
            enum_violations.append(
                f"Invalid atmospheric condition override '{raw_cond}' - failing closed to evacuation"
            )
            cond = AtmosphericConditionEnum.LED_VOLUME_VIRTUAL_SUN
    else:
        cond = raw_cond

    raw_phase = prof.get("phase", MagicHourPhaseEnum.SUNSET_GOLDEN_HOUR)
    if not isinstance(raw_phase, MagicHourPhaseEnum):
        try:
            phase = MagicHourPhaseEnum(str(raw_phase))
        except ValueError:
            enum_violations.append(
                f"Invalid magic hour phase override '{raw_phase}' - failing closed to evacuation"
            )
            phase = MagicHourPhaseEnum.STUDIO_CONTROLLED
    else:
        phase = raw_phase

    raw_weather_act = prof.get("weather_action")
    weather_act_override: Optional[WeatherCoverActionEnum] = None
    if raw_weather_act is not None:
        if not isinstance(raw_weather_act, WeatherCoverActionEnum):
            try:
                weather_act_override = WeatherCoverActionEnum(str(raw_weather_act))
            except ValueError:
                enum_violations.append(
                    f"Invalid weather cover action override '{raw_weather_act}' - failing closed to evacuation"
                )
                weather_act_override = WeatherCoverActionEnum.EVACUATE_TO_COVER_SET
        else:
            weather_act_override = raw_weather_act

    def _parse_prof_float(key: str, default_val: float, lo: Optional[float] = None, hi: Optional[float] = None) -> float:
        raw_v = prof.get(key, default_val)
        v, ok_v = _safe_finite_float(raw_v, default_val)
        if not ok_v:
            enum_violations.append(f"Invalid numeric override '{key}={raw_v}' - failing closed to evacuation.")
            return default_val
        if (lo is not None and v < lo) or (hi is not None and v > hi):
            enum_violations.append(f"Out-of-bounds override '{key}={v}' - failing closed to evacuation.")
            return max(lo if lo is not None else v, min(hi if hi is not None else v, default_val))
        return v

    def _parse_prof_int(key: str, default_val: int, lo: int = 0) -> int:
        raw_v = prof.get(key, default_val)
        v, ok_v = _safe_finite_float(raw_v, float(default_val))
        if not ok_v or abs(v - round(v)) > 1e-6 or int(round(v)) < lo:
            enum_violations.append(f"Invalid integer override '{key}={raw_v}' - failing closed to evacuation.")
            return default_val
        return int(round(v))

    solar_el = _parse_prof_float("solar_elevation_deg", 5.0, -90.0, 90.0)
    solar_az = _parse_prof_float("solar_azimuth_deg", 250.0, 0.0, 360.0)
    octas = _parse_prof_float("cloud_cover_octas", 2.0, 0.0, 8.0)
    aod = _parse_prof_float("aod", 0.15, 0.0, 5.0)
    cct = _parse_prof_float("effective_cct_kelvin", 3200.0, 1800.0, 15000.0)
    wind_speed = _parse_prof_float("wind_speed_mps", 0.0, 0.0, None)
    wind_gust = _parse_prof_float("wind_gust_mps", 0.0, 0.0, None)
    precip = _parse_prof_float("precip_prob", 0.0, 0.0, 100.0)
    ambient_t = _parse_prof_float("ambient_temp_c", 20.0, -40.0, 60.0)
    rh = _parse_prof_float("rh_pct", 50.0, 0.0, 100.0)
    baro = _parse_prof_float("baro_hpa", 1013.25, 850.0, 1100.0)
    pressure_trend = _parse_prof_float("pressure_trend_hpa_per_h", 0.0, None, None)
    tankers = _parse_prof_int("wet_down_tankers", 0, lo=0)
    rain_towers = _parse_prof_float("rain_towers_lpm", 0.0, 0.0, None)
    dur_min = _parse_prof_float("magic_hour_min", 30.0, 0.0, None)

    dew_point = compute_dew_point_c(ambient_t, rh)
    condensation = is_ext and ((ambient_t - dew_point) <= CONDENSATION_TEMP_MARGIN_C)

    if is_ext:
        base_lux = 120000.0 if solar_el > 20.0 else (8000.0 + max(0.0, solar_el) * 3500.0)
    else:
        base_lux = 12000.0
    attenuated_lux = compute_lux_attenuation(base_lux, octas, aod)
    lux_factor = round(min(1.0, max(0.0, attenuated_lux / base_lux if base_lux > 0 else 1.0)), 3)

    solar_sim = "PRACTICAL_SOLAR_EPHEMERIS" if is_ext else "LED_VOLUME_VIRTUAL_SUN"
    cct_drift = 0.0 if not is_ext else (8.0 if mode_b else 12.0)

    scene_violations: List[str] = list(enum_violations)
    cover_standby = False

    if not is_ext:
        weather_act = WeatherCoverActionEnum.STUDIO_LOCKED
        cct_drift = 0.0
    else:
        evacuate = False
        if precip > MAX_SAFE_PRECIP_PROB_PCT:
            evacuate = True
            scene_violations.append(
                f"Precipitation probability ({precip:.1f}%) exceeds safety ceiling ({MAX_SAFE_PRECIP_PROB_PCT:.1f}%)."
            )
        if wind_gust > MAX_SAFE_WIND_GUST_MPS:
            evacuate = True
            scene_violations.append(
                f"Wind gust velocity ({wind_gust:.1f} m/s) exceeds safety limit ({MAX_SAFE_WIND_GUST_MPS:.1f} m/s)."
            )
        if wind_speed > MAX_SAFE_WIND_GUST_MPS:
            evacuate = True
            scene_violations.append(
                f"Sustained wind velocity ({wind_speed:.1f} m/s) exceeds safety limit ({MAX_SAFE_WIND_GUST_MPS:.1f} m/s)."
            )
        if lightning_strike_hazard:
            evacuate = True
            scene_violations.append("Active lightning strike hazard within 10-mile radius.")
        if cond == AtmosphericConditionEnum.STORM_CELL_RESTRICTED:
            evacuate = True
            scene_violations.append("Atmospheric condition STORM_CELL_RESTRICTED requires cover evacuation.")

        if evacuate:
            weather_act = WeatherCoverActionEnum.EVACUATE_TO_COVER_SET
            cover_standby = True
        elif precip > 20.0 or wind_gust > 10.0:
            weather_act = WeatherCoverActionEnum.PREPARE_COVER_STAGE
            cover_standby = True
        else:
            weather_act = WeatherCoverActionEnum.EXTERIOR_CLEARED
            cover_standby = False

        if condensation:
            scene_violations.append(
                f"Condensation risk active (ambient {ambient_t:.1f}°C within 2.0°C of dew point {dew_point:.1f}°C); optical lens heater required."
            )

        if mode_b:
            if cct_drift > MAX_MODE_B_CCT_DRIFT_KELVIN_PER_SEC:
                scene_violations.append(
                    f"Mode B CCT drift rate ({cct_drift:.1f} K/s) exceeds continuous ceiling ({MAX_MODE_B_CCT_DRIFT_KELVIN_PER_SEC:.1f} K/s)."
                )
            if phase in (
                MagicHourPhaseEnum.SUNSET_GOLDEN_HOUR,
                MagicHourPhaseEnum.SUNRISE_GOLDEN_HOUR,
                MagicHourPhaseEnum.CIVIL_DUSK_BLUE_HOUR,
                MagicHourPhaseEnum.CIVIL_DAWN_BLUE_HOUR,
            ):
                if not (-4.0 <= solar_el <= 6.0):
                    scene_violations.append(
                        f"Mode B magic-hour continuous lock violation: solar elevation {solar_el:.1f}° outside [-4.0°, 6.0°] range."
                    )

        if drone_wind_limit_mps is not None and wind_gust > drone_wind_limit_mps:
            scene_violations.append(
                f"Wind gust ({wind_gust:.1f} m/s) exceeds drone flight operating limit ({drone_wind_limit_mps:.1f} m/s)."
            )

    # Invalid profile overrides always fail closed to evacuation
    if enum_violations:
        weather_act = WeatherCoverActionEnum.EVACUATE_TO_COVER_SET
        cover_standby = True

    # Allow explicit weather_action override ONLY to escalate severity (never downgrade a hold/evacuation)
    if weather_act_override is not None:
        _severity = {
            WeatherCoverActionEnum.STUDIO_LOCKED: 0,
            WeatherCoverActionEnum.EXTERIOR_CLEARED: 0,
            WeatherCoverActionEnum.MONITOR_LIGHTNING_RADAR: 1,
            WeatherCoverActionEnum.PREPARE_COVER_STAGE: 2,
            WeatherCoverActionEnum.EVACUATE_TO_COVER_SET: 3,
        }
        if _severity.get(weather_act_override, 0) > _severity.get(weather_act, 0):
            weather_act = weather_act_override
            if weather_act in (
                WeatherCoverActionEnum.EVACUATE_TO_COVER_SET,
                WeatherCoverActionEnum.PREPARE_COVER_STAGE,
            ):
                cover_standby = True

    if cover_standby and not cover_set_ready:
        scene_violations.append(
            "CRITICAL: Weather evacuation/cover standby active but location scout reports weather_cover_set_ready=False."
        )

    micro = MicroclimateReadingSpec(
        barometric_pressure_hpa=baro,
        pressure_trend_hpa_per_h=pressure_trend,
        ambient_temp_c=ambient_t,
        relative_humidity_pct=rh,
        dew_point_c=dew_point,
        condensation_risk=condensation,
        wind_speed_mps=wind_speed,
        wind_gust_mps=wind_gust,
        cloud_cover_octas=octas,
        precipitation_prob_pct=precip,
        wet_down_tankers_count=tankers,
        rain_towers_lpm=rain_towers,
    )

    smpte_start = f"01:{((scene_index - 1) * 15) % 60:02d}:00:00"
    m_window = MagicHourWindowSpec(
        phase=phase,
        solar_elevation_deg=solar_el,
        solar_azimuth_deg=solar_az,
        window_start_smpte=smpte_start,
        window_duration_minutes=dur_min,
        effective_cct_kelvin=cct,
        cct_drift_kelvin_per_sec=cct_drift,
        aerosol_optical_depth=aod,
        lux_attenuation_factor=lux_factor,
        estimated_lux=attenuated_lux,
    )

    prompt_token = (
        f"[METEOROLOGICAL_FORECAST: {cond.value} el={solar_el:.1f}deg "
        f"octas={octas:.1f} cct={int(cct)}K action={weather_act.value}]"
    )

    return SceneMeteorologicalSpec(
        scene_index=scene_index,
        is_exterior=is_ext,
        solar_simulation_type=solar_sim,
        condition=cond,
        microclimate=micro,
        magic_hour=m_window,
        weather_action=weather_act,
        cover_set_standby=cover_standby,
        prompt_token=prompt_token,
        violations=scene_violations,
    )


def _recompute_scene_meteorological_spec(
    spec: SceneMeteorologicalSpec,
    mode_b: bool,
    lightning_strike_hazard: bool = False,
    drone_wind_limit_mps: Optional[float] = None,
    cover_set_ready: bool = True,
) -> SceneMeteorologicalSpec:
    """Deterministically recomputes physics, weather_action, and violations on an existing spec."""
    mc = spec.microclimate
    mh = spec.magic_hour
    is_ext = bool(spec.is_exterior)

    dew_point = compute_dew_point_c(mc.ambient_temp_c, mc.relative_humidity_pct)
    condensation = is_ext and ((mc.ambient_temp_c - dew_point) <= CONDENSATION_TEMP_MARGIN_C)
    mc.dew_point_c = dew_point
    mc.condensation_risk = condensation

    if is_ext:
        base_lux = (
            120000.0
            if mh.solar_elevation_deg > 20.0
            else (8000.0 + max(0.0, mh.solar_elevation_deg) * 3500.0)
        )
    else:
        base_lux = 12000.0
    attenuated_lux = compute_lux_attenuation(base_lux, mc.cloud_cover_octas, mh.aerosol_optical_depth)
    lux_factor = round(min(1.0, max(0.0, attenuated_lux / base_lux if base_lux > 0 else 1.0)), 3)
    mh.estimated_lux = attenuated_lux
    mh.lux_attenuation_factor = lux_factor

    scene_violations: List[str] = []
    if not is_ext:
        weather_act = WeatherCoverActionEnum.STUDIO_LOCKED
        cover_standby = False
        mh.cct_drift_kelvin_per_sec = 0.0
        spec.solar_simulation_type = "LED_VOLUME_VIRTUAL_SUN"
    else:
        spec.solar_simulation_type = "PRACTICAL_SOLAR_EPHEMERIS"
        evacuate = False
        if mc.precipitation_prob_pct > MAX_SAFE_PRECIP_PROB_PCT:
            evacuate = True
            scene_violations.append(
                f"Precipitation probability ({mc.precipitation_prob_pct:.1f}%) exceeds safety ceiling ({MAX_SAFE_PRECIP_PROB_PCT:.1f}%)."
            )
        if mc.wind_gust_mps > MAX_SAFE_WIND_GUST_MPS:
            evacuate = True
            scene_violations.append(
                f"Wind gust velocity ({mc.wind_gust_mps:.1f} m/s) exceeds safety limit ({MAX_SAFE_WIND_GUST_MPS:.1f} m/s)."
            )
        if mc.wind_speed_mps > MAX_SAFE_WIND_GUST_MPS:
            evacuate = True
            scene_violations.append(
                f"Sustained wind velocity ({mc.wind_speed_mps:.1f} m/s) exceeds safety limit ({MAX_SAFE_WIND_GUST_MPS:.1f} m/s)."
            )
        if lightning_strike_hazard:
            evacuate = True
            scene_violations.append("Active lightning strike hazard within 10-mile radius.")
        if spec.condition == AtmosphericConditionEnum.STORM_CELL_RESTRICTED:
            evacuate = True
            scene_violations.append("Atmospheric condition STORM_CELL_RESTRICTED requires cover evacuation.")

        if evacuate:
            weather_act = WeatherCoverActionEnum.EVACUATE_TO_COVER_SET
            cover_standby = True
        elif mc.precipitation_prob_pct > 20.0 or mc.wind_gust_mps > 10.0:
            weather_act = WeatherCoverActionEnum.PREPARE_COVER_STAGE
            cover_standby = True
        else:
            weather_act = WeatherCoverActionEnum.EXTERIOR_CLEARED
            cover_standby = False

        if condensation:
            scene_violations.append(
                f"Condensation risk active (ambient {mc.ambient_temp_c:.1f}°C within 2.0°C of dew point {dew_point:.1f}°C); optical lens heater required."
            )

        if mode_b:
            if mh.cct_drift_kelvin_per_sec > MAX_MODE_B_CCT_DRIFT_KELVIN_PER_SEC:
                scene_violations.append(
                    f"Mode B CCT drift rate ({mh.cct_drift_kelvin_per_sec:.1f} K/s) exceeds continuous ceiling ({MAX_MODE_B_CCT_DRIFT_KELVIN_PER_SEC:.1f} K/s)."
                )
            if mh.phase in (
                MagicHourPhaseEnum.SUNSET_GOLDEN_HOUR,
                MagicHourPhaseEnum.SUNRISE_GOLDEN_HOUR,
                MagicHourPhaseEnum.CIVIL_DUSK_BLUE_HOUR,
                MagicHourPhaseEnum.CIVIL_DAWN_BLUE_HOUR,
            ):
                if not (-4.0 <= mh.solar_elevation_deg <= 6.0):
                    scene_violations.append(
                        f"Mode B magic-hour continuous lock violation: solar elevation {mh.solar_elevation_deg:.1f}° outside [-4.0°, 6.0°] range."
                    )

        if drone_wind_limit_mps is not None and mc.wind_gust_mps > drone_wind_limit_mps:
            scene_violations.append(
                f"Wind gust ({mc.wind_gust_mps:.1f} m/s) exceeds drone flight operating limit ({drone_wind_limit_mps:.1f} m/s)."
            )

        if cover_standby and not cover_set_ready:
            scene_violations.append(
                "CRITICAL: Weather evacuation/cover standby active but location scout reports weather_cover_set_ready=False."
            )

    spec.weather_action = weather_act
    spec.cover_set_standby = cover_standby
    spec.violations = scene_violations
    spec.prompt_token = (
        f"[METEOROLOGICAL_FORECAST: {spec.condition.value} "
        f"el={mh.solar_elevation_deg:.1f}deg "
        f"octas={mc.cloud_cover_octas:.1f} "
        f"cct={int(mh.effective_cct_kelvin)}K "
        f"action={weather_act.value}]"
    )
    return spec


def compile_meteorological_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterMeteorologicalManifest:
    """Builds the deterministic MasterMeteorologicalManifest for a MasterProductionBible."""
    domain = _resolve_domain_str(bible)
    mode_b = _is_mode_b(bible)
    mode_label = "B" if mode_b else "A"

    prof = dict(_DEFAULT_DOMAIN_PROFILES.get(domain, _DEFAULT_DOMAIN_PROFILES["tech_hardware"]))
    if isinstance(domain_profile, dict):
        prof.update(domain_profile)

    lightning_hazard = bool(
        getattr(bible, "lightning_strike_risk", False) or prof.get("lightning_strike_risk", False)
    )

    # Reconcile drone limits if drone spec attached
    drone_spec = getattr(bible, "master_drone_spec", None) or getattr(bible, "drone_spec", None)
    drone_limit = 12.0 if drone_spec is not None else None

    # Reconcile cover set readiness from location scout
    scout = getattr(bible, "master_location_scout", None) or getattr(bible, "location_scout", None)
    cover_set_ready = getattr(scout, "weather_cover_set_ready", True) if scout is not None else True

    scene_specs: List[SceneMeteorologicalSpec] = []
    raw_scenes = getattr(bible, "scenes", [])

    if raw_scenes:
        for idx, scene in enumerate(raw_scenes, start=1):
            raw_s_idx = getattr(scene, "scene_index", None)
            s_idx = int(raw_s_idx) if raw_s_idx is not None else idx
            if s_idx < 1:
                s_idx = idx

            spec = getattr(scene, "meteorological_spec", None)
            if spec is None or domain_profile is not None:
                spec = _build_default_scene_meteorological_spec(
                    scene_index=s_idx,
                    prof=prof,
                    mode_b=mode_b,
                    lightning_strike_hazard=lightning_hazard,
                    drone_wind_limit_mps=drone_limit,
                    cover_set_ready=cover_set_ready,
                )
            else:
                spec = _recompute_scene_meteorological_spec(
                    spec=spec,
                    mode_b=mode_b,
                    lightning_strike_hazard=lightning_hazard,
                    drone_wind_limit_mps=drone_limit,
                    cover_set_ready=cover_set_ready,
                )

            scene.meteorological_spec = spec
            scene_specs.append(spec)
    else:
        # Synthesize fallback station for Scene 1
        spec = _build_default_scene_meteorological_spec(
            scene_index=1,
            prof=prof,
            mode_b=mode_b,
            lightning_strike_hazard=lightning_hazard,
            drone_wind_limit_mps=drone_limit,
            cover_set_ready=cover_set_ready,
        )
        scene_specs.append(spec)

    all_violations: List[str] = []
    for s in scene_specs:
        for v in s.violations:
            all_violations.append(f"Scene {s.scene_index}: {v}")

    has_evacuation = any(
        s.weather_action == WeatherCoverActionEnum.EVACUATE_TO_COVER_SET
        for s in scene_specs
    )
    has_critical = any("CRITICAL" in v for v in all_violations)

    if has_evacuation or has_critical:
        overall_go_no_go = "HOLD"
        cleared = False
        master_action = WeatherCoverActionEnum.EVACUATE_TO_COVER_SET
    elif any(s.weather_action == WeatherCoverActionEnum.PREPARE_COVER_STAGE for s in scene_specs):
        overall_go_no_go = "GO"
        cleared = True
        master_action = WeatherCoverActionEnum.PREPARE_COVER_STAGE
    elif all(not s.is_exterior for s in scene_specs):
        overall_go_no_go = "GO"
        cleared = True
        master_action = WeatherCoverActionEnum.STUDIO_LOCKED
    else:
        overall_go_no_go = "GO"
        cleared = True
        master_action = WeatherCoverActionEnum.EXTERIOR_CLEARED

    if scene_specs:
        mean_el = round(sum(s.magic_hour.solar_elevation_deg for s in scene_specs) / len(scene_specs), 2)
        mean_oct = sum(s.microclimate.cloud_cover_octas for s in scene_specs) / len(scene_specs)
        cloud_pct = round((mean_oct / 8.0) * 100.0, 1)
        mean_dur = round(sum(s.magic_hour.window_duration_minutes for s in scene_specs) / len(scene_specs), 1)
        mean_cct = round(sum(s.magic_hour.effective_cct_kelvin for s in scene_specs) / len(scene_specs), 1)
        max_gust = round(max(s.microclimate.wind_gust_mps for s in scene_specs), 2)
        max_delay_risk = round(
            max(
                (
                    85.0
                    if s.weather_action == WeatherCoverActionEnum.EVACUATE_TO_COVER_SET
                    else (
                        35.0
                        if s.weather_action == WeatherCoverActionEnum.PREPARE_COVER_STAGE
                        else (0.0 if not s.is_exterior else s.microclimate.precipitation_prob_pct * 1.2)
                    )
                )
                for s in scene_specs
            ),
            1,
        )
        any_lightning = lightning_hazard or any(
            s.weather_action == WeatherCoverActionEnum.EVACUATE_TO_COVER_SET
            and any("lightning" in v.lower() for v in s.violations)
            for s in scene_specs
        )
    else:
        mean_el = 0.0
        cloud_pct = 0.0
        mean_dur = 0.0
        mean_cct = 5600.0
        max_gust = 0.0
        max_delay_risk = 0.0
        any_lightning = False

    primary_cond = scene_specs[0].condition if scene_specs else AtmosphericConditionEnum.LED_VOLUME_VIRTUAL_SUN
    solar_sim_type = "PRACTICAL_SOLAR_EPHEMERIS" if any(s.is_exterior for s in scene_specs) else "LED_VOLUME_VIRTUAL_SUN"

    sig_src = (
        f"{bible.project_title}|{domain}|{mode_label}|{len(scene_specs)}|"
        f"{primary_cond.value}|{mean_el:.2f}|{max_gust:.2f}|{overall_go_no_go}|{cleared}"
    )
    token = f"MF-{hashlib.sha256(sig_src.encode('utf-8')).hexdigest()[:12].upper()}"

    manifest = MasterMeteorologicalManifest(
        meteorological_token=token,
        domain_archetype=domain,
        storytelling_mode=mode_label,
        primary_condition=primary_cond,
        solar_simulation_type=solar_sim_type,
        solar_elevation_deg=mean_el,
        cloud_cover_pct=cloud_pct,
        magic_hour_duration_min=mean_dur,
        effective_cct_kelvin=mean_cct,
        max_wind_gust_mps=max_gust,
        weather_delay_risk_pct=max_delay_risk,
        lightning_strike_risk=any_lightning,
        weather_go_no_go=overall_go_no_go,
        meteorological_cleared=cleared,
        weather_action=master_action,
        scene_specs=scene_specs,
        violations=all_violations,
        notes=(
            f"Mode {mode_label} {domain} meteorological tracking across {len(scene_specs)} scene(s); "
            f"primary condition '{primary_cond.value}', mean solar elevation {mean_el:.1f}°, "
            f"max wind gust {max_gust:.1f} m/s, overall status {overall_go_no_go}."
        ),
    )

    bible.master_meteorological_forecast = manifest
    return manifest


# Alias for synthesizer convention
synthesize_meteorological_manifest = compile_meteorological_manifest


def compile_meteorological_forecast_json(
    bible: MasterProductionBible,
    manifest: Optional[MasterMeteorologicalManifest] = None,
) -> str:
    """Serializes the MasterMeteorologicalManifest to formatted JSON."""
    if manifest is None:
        manifest = getattr(bible, "master_meteorological_forecast", None) or compile_meteorological_manifest(bible)
    return manifest.model_dump_json(indent=2)


def compile_solar_ephemeris_tracking_csv(
    bible: MasterProductionBible,
    manifest: Optional[MasterMeteorologicalManifest] = None,
) -> str:
    """Compiles CSV tracking solar ephemeris, CCT drift, and illuminance per scene."""
    if manifest is None:
        manifest = getattr(bible, "master_meteorological_forecast", None) or compile_meteorological_manifest(bible)

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([
        "Scene Index",
        "Exterior",
        "Solar Simulation Type",
        "Magic Hour Phase",
        "Solar Elevation (deg)",
        "Solar Azimuth (deg)",
        "Effective CCT (K)",
        "CCT Drift (K/s)",
        "Lux Attenuation Factor",
        "Estimated Lux",
        "Weather Action",
    ])
    for s in manifest.scene_specs:
        mh = s.magic_hour
        writer.writerow([
            _csv_safe(s.scene_index),
            _csv_safe(s.is_exterior),
            _csv_safe(s.solar_simulation_type),
            _csv_safe(mh.phase.value),
            _csv_safe(round(mh.solar_elevation_deg, 2)),
            _csv_safe(round(mh.solar_azimuth_deg, 2)),
            _csv_safe(round(mh.effective_cct_kelvin, 1)),
            _csv_safe(round(mh.cct_drift_kelvin_per_sec, 2)),
            _csv_safe(round(mh.lux_attenuation_factor, 3)),
            _csv_safe(round(mh.estimated_lux, 2)),
            _csv_safe(s.weather_action.value),
        ])
    return out.getvalue()


def compile_atmospheric_effects_log_csv(
    bible: MasterProductionBible,
    manifest: Optional[MasterMeteorologicalManifest] = None,
) -> str:
    """Compiles CSV logging microclimate, dew point, condensation, and SFX wet-downs per scene."""
    if manifest is None:
        manifest = getattr(bible, "master_meteorological_forecast", None) or compile_meteorological_manifest(bible)

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([
        "Scene Index",
        "Atmospheric Condition",
        "Ambient Temp (C)",
        "Relative Humidity (%)",
        "Dew Point (C)",
        "Condensation Risk",
        "Barometric Pressure (hPa)",
        "Wind Speed (m/s)",
        "Wind Gust (m/s)",
        "Cloud Cover (octas)",
        "Precipitation Prob (%)",
        "Wet Down Tankers",
        "Rain Towers (LPM)",
        "Weather Cover Action",
    ])
    for s in manifest.scene_specs:
        mc = s.microclimate
        writer.writerow([
            _csv_safe(s.scene_index),
            _csv_safe(s.condition.value),
            _csv_safe(round(mc.ambient_temp_c, 2)),
            _csv_safe(round(mc.relative_humidity_pct, 1)),
            _csv_safe(round(mc.dew_point_c, 2)),
            _csv_safe(mc.condensation_risk),
            _csv_safe(round(mc.barometric_pressure_hpa, 2)),
            _csv_safe(round(mc.wind_speed_mps, 2)),
            _csv_safe(round(mc.wind_gust_mps, 2)),
            _csv_safe(round(mc.cloud_cover_octas, 2)),
            _csv_safe(round(mc.precipitation_prob_pct, 1)),
            _csv_safe(mc.wet_down_tankers_count),
            _csv_safe(round(mc.rain_towers_lpm, 1)),
            _csv_safe(s.weather_action.value),
        ])
    return out.getvalue()


def compile_magic_hour_schedule_md(
    bible: MasterProductionBible,
    manifest: Optional[MasterMeteorologicalManifest] = None,
) -> str:
    """Compiles a Markdown production brief for magic-hour windows, solar ephemeris, and safety."""
    if manifest is None:
        manifest = getattr(bible, "master_meteorological_forecast", None) or compile_meteorological_manifest(bible)

    lines = [
        f"# Meteorological Tracking & Atmospheric Magic-Hour Brief — {bible.project_title}",
        "",
        f"- **Manifest Token**: `{manifest.meteorological_token}`",
        f"- **Domain Archetype**: `{manifest.domain_archetype}` (Mode `{manifest.storytelling_mode}`)",
        f"- **Primary Condition**: `{manifest.primary_condition.value}`",
        f"- **Solar Simulation**: `{manifest.solar_simulation_type}`",
        f"- **Weather Go/No-Go**: `{manifest.weather_go_no_go}` (Cleared: `{manifest.meteorological_cleared}`)",
        f"- **Master Weather Action**: `{manifest.weather_action.value}`",
        f"- **Weather Delay Risk**: `{manifest.weather_delay_risk_pct:.1f}%`",
        f"- **Max Wind Gust**: `{manifest.max_wind_gust_mps:.1f} m/s`",
        f"- **Mean Solar Elevation**: `{manifest.solar_elevation_deg:.1f}°`",
        f"- **Magic-Hour Duration**: `{manifest.magic_hour_duration_min:.1f} min`",
        "",
        "## Scene Microclimate & Magic-Hour Windows",
    ]
    for s in manifest.scene_specs:
        mh = s.magic_hour
        mc = s.microclimate
        lines.extend([
            f"### Scene {s.scene_index} ({'Exterior' if s.is_exterior else 'Interior/Studio'} — `{s.condition.value}`)",
            f"- **Magic-Hour Window**: Phase `{mh.phase.value}` | SMPTE `{mh.window_start_smpte}` ({mh.window_duration_minutes:.0f} min)",
            f"- **Solar Ephemeris**: Elevation `{mh.solar_elevation_deg:.1f}°` | Azimuth `{mh.solar_azimuth_deg:.1f}°`",
            f"- **Color Temperature**: `{mh.effective_cct_kelvin:.0f} K` (Drift `{mh.cct_drift_kelvin_per_sec:.1f} K/s`)",
            f"- **Illuminance**: `{mh.estimated_lux:.0f} lux` (Attenuation factor `{mh.lux_attenuation_factor:.2f}`)",
            f"- **Microclimate**: Temp `{mc.ambient_temp_c:.1f}°C` | RH `{mc.relative_humidity_pct:.0f}%` | Dew Point `{mc.dew_point_c:.1f}°C` (Condensation: `{mc.condensation_risk}`)",
            f"- **Wind & Pressure**: Wind `{mc.wind_speed_mps:.1f} m/s` (Gust `{mc.wind_gust_mps:.1f} m/s`) | Baro `{mc.barometric_pressure_hpa:.1f} hPa`",
            f"- **Precipitation & SFX**: Prob `{mc.precipitation_prob_pct:.0f}%` | Wet-down tankers `{mc.wet_down_tankers_count}` | Rain towers `{mc.rain_towers_lpm:.0f} LPM`",
            f"- **Weather Action**: `{s.weather_action.value}` (Cover set standby: `{s.cover_set_standby}`)",
            f"- **Prompt Token**: `{s.prompt_token}`",
            "",
        ])
    if manifest.violations:
        lines.extend(["## QA & Safety Violations (Fail-Closed)"])
        for v in manifest.violations:
            lines.append(f"- {v}")
        lines.append("")
    return "\n".join(lines)


def export_meteorological_forecast_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    fps: int = 24,
    manifest: Optional[MasterMeteorologicalManifest] = None,
) -> Dict[str, Path]:
    """Exports all meteorological forecast artifacts to output_dir."""
    if manifest is None:
        manifest = getattr(bible, "master_meteorological_forecast", None) or compile_meteorological_manifest(bible)

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    json_path = out_path / "meteorological_forecast_manifest.json"
    json_path.write_text(compile_meteorological_forecast_json(bible, manifest), encoding="utf-8")

    solar_csv_path = out_path / "solar_ephemeris_tracking.csv"
    solar_csv_path.write_text(
        compile_solar_ephemeris_tracking_csv(bible, manifest), encoding="utf-8"
    )

    atmos_csv_path = out_path / "atmospheric_effects_log.csv"
    atmos_csv_path.write_text(
        compile_atmospheric_effects_log_csv(bible, manifest), encoding="utf-8"
    )

    schedule_md_path = out_path / "magic_hour_schedule.md"
    schedule_md_path.write_text(
        compile_magic_hour_schedule_md(bible, manifest), encoding="utf-8"
    )

    return {
        "meteorological_forecast_manifest_json": json_path,
        "solar_ephemeris_tracking_csv": solar_csv_path,
        "atmospheric_effects_log_csv": atmos_csv_path,
        "magic_hour_schedule_md": schedule_md_path,
        "manifest_json": json_path,
        "solar_tracking_csv": solar_csv_path,
        "atmospheric_log_csv": atmos_csv_path,
        "magic_hour_md": schedule_md_path,
    }


__all__ = [
    "MAX_MODE_B_CCT_DRIFT_KELVIN_PER_SEC",
    "MAX_SAFE_WIND_GUST_MPS",
    "MAX_SAFE_PRECIP_PROB_PCT",
    "CONDENSATION_TEMP_MARGIN_C",
    "_DEFAULT_DOMAIN_PROFILES",
    "compute_solar_elevation_deg",
    "compute_lux_attenuation",
    "compute_dew_point_c",
    "compute_rayleigh_cct_kelvin",
    "compile_meteorological_manifest",
    "synthesize_meteorological_manifest",
    "compile_meteorological_forecast_json",
    "compile_solar_ephemeris_tracking_csv",
    "compile_atmospheric_effects_log_csv",
    "compile_magic_hour_schedule_md",
    "export_meteorological_forecast_bundle",
]
