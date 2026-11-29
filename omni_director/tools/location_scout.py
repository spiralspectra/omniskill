"""Location Scout, Hourly Solar Ephemeris, Acoustic Floor & Permit Risk Engine (PM-FEAT-041).

Models physical production location feasibility: pure-Python solar declination & hour-angle
ephemeris across 06:00–20:00, shadow length ratio and CCT estimation, 3-phase 208V rig & LED
volume power load sizing, acoustic noise-floor compliance (with dialogue/ASMR sensitivity),
municipal permit lead-time risk tiers, basecamp truck stalls, and weather cover-set plans.
"""

from __future__ import annotations

import csv
import io
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    AcousticFloorStatusEnum,
    LightingRigSpec,
    LocationEnvironmentClassEnum,
    MasterLocationScoutManifest,
    MasterProductionBible,
    PermitRiskTierEnum,
    SceneLocationFeasibilitySpec,
    ScenePromptSpec,
    SolarShootWindowSpec,
    SolarWindowSuitabilityEnum,
    VirtualProductionStageSpec,
)

_FALLBACK_DOMAIN_LOCATION_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "location_name": "Mojave Dry Lakebed & Precision Proving Ground",
        "environment_class": "exterior_natural",
        "latitude": 35.0392,
        "longitude": -117.7848,
        "shoot_date_iso": "2026-06-15",
        "acoustic_ceiling_dba": 58.0,
        "ambient_base_dba": 46.0,
        "permit_tier": "lane_closure_15day",
        "permit_lead_days": 15,
        "basecamp_truck_stalls": 14,
        "base_power_kw": 24.0,
        "cover_set_contingency": "Mojave Hangar Bay 4 (enclosed 40x60m concrete stage with 400A tie-in)",
    },
    "culinary_asmr": {
        "location_name": "Acoustically Isolated Culinary Test Stage B",
        "environment_class": "soundstage_controlled",
        "latitude": 34.0928,
        "longitude": -118.3287,
        "shoot_date_iso": "2026-05-12",
        "acoustic_ceiling_dba": 28.0,
        "ambient_base_dba": 21.5,
        "permit_tier": "exempt_private_stage",
        "permit_lead_days": 0,
        "basecamp_truck_stalls": 4,
        "base_power_kw": 16.0,
        "cover_set_contingency": "Stage B Isolation Booth (NC-15 HVAC bypass active, 100% weatherproof)",
    },
    "luxury_fashion": {
        "location_name": "Soho & Neo-Brutalist Limestone Atrium",
        "environment_class": "exterior_urban",
        "latitude": 51.5136,
        "longitude": -0.1365,
        "shoot_date_iso": "2026-09-20",
        "acoustic_ceiling_dba": 48.0,
        "ambient_base_dba": 42.5,
        "permit_tier": "standard_municipal_5day",
        "permit_lead_days": 5,
        "basecamp_truck_stalls": 8,
        "base_power_kw": 22.0,
        "cover_set_contingency": "Westminster Flagship Limestone Atrium (covered rain-safe glass colonnade)",
    },
    "kinetic_action": {
        "location_name": "Downtown Industrial Viaduct & LED Volume Stage",
        "environment_class": "led_volume_hybrid",
        "latitude": 34.0407,
        "longitude": -118.2351,
        "shoot_date_iso": "2026-07-10",
        "acoustic_ceiling_dba": 54.0,
        "ambient_base_dba": 45.0,
        "permit_tier": "special_pyro_aerial_21day",
        "permit_lead_days": 21,
        "basecamp_truck_stalls": 16,
        "base_power_kw": 32.0,
        "cover_set_contingency": "StageCraft Volume Alpha (24m curved LED wall + overhead rain truss)",
    },
    "tech_hardware": {
        "location_name": "Precision Cleanroom Macro Soundstage",
        "environment_class": "soundstage_controlled",
        "latitude": 37.3346,
        "longitude": -122.0090,
        "shoot_date_iso": "2026-04-22",
        "acoustic_ceiling_dba": 34.0,
        "ambient_base_dba": 26.5,
        "permit_tier": "exempt_private_stage",
        "permit_lead_days": 0,
        "basecamp_truck_stalls": 5,
        "base_power_kw": 18.0,
        "cover_set_contingency": "Cupertino Macro Bay 2 (climate-locked, zero-wind cleanroom stage)",
    },
    "architectural_sanctuary": {
        "location_name": "Sunlit Nordic Ash Loft (Practical Residence)",
        "environment_class": "interior_practical",
        "latitude": 59.3293,
        "longitude": 18.0686,
        "shoot_date_iso": "2026-05-18",
        "acoustic_ceiling_dba": 36.0,
        "ambient_base_dba": 29.0,
        "permit_tier": "standard_municipal_5day",
        "permit_lead_days": 5,
        "basecamp_truck_stalls": 6,
        "base_power_kw": 18.0,
        "cover_set_contingency": "Daylight-matched 18K HMI / SkyPanel window rig on Soundstage C",
    },
}

_FIXTURE_KW_TABLE: Tuple[Tuple[str, float], ...] = (
    ("18k", 18.0),
    ("m90", 9.0),
    ("m40", 4.0),
    ("m18", 1.8),
    ("s360", 1.5),
    ("s120", 0.45),
    ("s60", 0.45),
    ("orbiter", 0.40),
    ("vortex", 0.65),
    ("litemat", 0.25),
    ("titan", 0.08),
    ("astera", 0.08),
    ("dedolight", 0.15),
)


def _resolve_domain_location_profile(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    raw_arch = str(getattr(bible, "domain_archetype", "") or "architectural_sanctuary").strip().lower()
    if hasattr(getattr(bible, "domain_archetype", None), "value"):
        raw_arch = str(bible.domain_archetype.value).strip().lower()
    raw_arch = raw_arch.replace("-", "_")

    base = dict(
        _FALLBACK_DOMAIN_LOCATION_PROFILES.get(
            raw_arch,
            _FALLBACK_DOMAIN_LOCATION_PROFILES["architectural_sanctuary"],
        )
    )

    if domain_profile:
        base.update(domain_profile)
        return base

    try:
        from omni_director.presets import get_domain_location_scout_profile  # type: ignore

        resolved = get_domain_location_scout_profile(raw_arch)
        if isinstance(resolved, dict) and resolved:
            base.update(resolved)
    except (ImportError, AttributeError):
        pass

    return base


def _parse_day_of_year(date_iso: str) -> int:
    try:
        dt = datetime.strptime(str(date_iso).strip()[:10], "%Y-%m-%d")
        return dt.timetuple().tm_yday
    except ValueError:
        return 172


def _estimate_solar_cct_and_suitability(
    elev_deg: float,
) -> Tuple[int, SolarWindowSuitabilityEnum]:
    if elev_deg < -8.0:
        return 9200, SolarWindowSuitabilityEnum.CONTROLLED_STAGE_ANYTIME
    if elev_deg < 0.0:
        # Civil/nautical twilight blue hour (7500K-9500K)
        frac = min(1.0, abs(elev_deg) / 8.0)
        cct = int(round(7500 + frac * 1800))
        return cct, SolarWindowSuitabilityEnum.OPTIMAL_BLUE_HOUR
    if elev_deg <= 18.0:
        # Golden hour (3200K-3800K)
        frac = elev_deg / 18.0
        cct = int(round(3200 + frac * 600))
        return cct, SolarWindowSuitabilityEnum.OPTIMAL_GOLDEN_HOUR
    if elev_deg <= 50.0:
        # Mid-morning / late-afternoon diffused daylight
        frac = (elev_deg - 18.0) / 32.0
        cct = int(round(4400 + frac * 1200))
        return cct, SolarWindowSuitabilityEnum.DAYLIGHT_DIFFUSED
    return 5600, SolarWindowSuitabilityEnum.HARSH_OVERHEAD_FLAG


def compute_hourly_solar_arc(
    latitude: float,
    longitude: float,
    date_iso: str,
) -> List[SolarShootWindowSpec]:
    """Computes pure-Python 15-point hourly solar ephemeris (06:00 through 20:00) for a location."""
    lat_clamped = max(-89.9, min(89.9, float(latitude)))
    lat_rad = math.radians(lat_clamped)
    day_of_year = _parse_day_of_year(date_iso)

    # Spencer/Cooper solar declination
    decl_rad = math.radians(23.44) * math.sin(math.radians((360.0 / 365.0) * (day_of_year - 81)))

    # Equation of time (minutes) + local meridian offset so civil hour maps cleanly to solar noon
    b_rad = math.radians((360.0 / 365.0) * (day_of_year - 81))
    eot_min = 9.87 * math.sin(2.0 * b_rad) - 7.53 * math.cos(b_rad) - 1.5 * math.sin(b_rad)
    tz_meridian = round(float(longitude) / 15.0) * 15.0
    solar_time_offset_hr = ((float(longitude) - tz_meridian) * 4.0 + eot_min) / 60.0

    windows: List[SolarShootWindowSpec] = []
    for hour in range(6, 21):
        hour_f = float(hour)
        solar_hr = hour_f + solar_time_offset_hr
        hour_angle_deg = (solar_hr - 12.0) * 15.0
        hour_angle_rad = math.radians(hour_angle_deg)

        sin_elev = (
            math.sin(lat_rad) * math.sin(decl_rad)
            + math.cos(lat_rad) * math.cos(decl_rad) * math.cos(hour_angle_rad)
        )
        sin_elev = max(-1.0, min(1.0, sin_elev))
        elev_deg = math.degrees(math.asin(sin_elev))

        denom = max(1e-6, math.cos(lat_rad) * math.cos(math.radians(elev_deg)))
        cos_az = (math.sin(decl_rad) - math.sin(lat_rad) * sin_elev) / denom
        cos_az = max(-1.0, min(1.0, cos_az))
        az_deg = math.degrees(math.acos(cos_az))
        if hour_angle_deg > 0.0:
            az_deg = 360.0 - az_deg

        if elev_deg > 0.0:
            shadow_ratio = round(1.0 / max(0.1, math.tan(math.radians(max(5.0, elev_deg)))), 2)
        else:
            shadow_ratio = 10.0

        cct_kelvin, suitability = _estimate_solar_cct_and_suitability(elev_deg)

        windows.append(
            SolarShootWindowSpec(
                hour_local=hour_f,
                solar_elevation_deg=round(elev_deg, 2),
                solar_azimuth_deg=round(az_deg % 360.0, 2),
                shadow_length_ratio=shadow_ratio,
                estimated_cct_kelvin=cct_kelvin,
                suitability=suitability,
            )
        )
    return windows


def _estimate_fixture_kw(fixture_type: str, lux_intensity: float) -> float:
    ftype = str(fixture_type or "").lower()
    for token, kw in _FIXTURE_KW_TABLE:
        if token in ftype:
            return kw
    return round(max(0.25, min(6.0, float(lux_intensity or 1000.0) / 1500.0)), 2)


def estimate_rig_power_load_kw(
    lighting_rig: Optional[LightingRigSpec] = None,
    vp_stage: Optional[VirtualProductionStageSpec] = None,
    base_kw: float = 18.0,
) -> Tuple[float, float, float]:
    """Estimates total rig electrical load in kW, 3-phase 208V amperage, and generator kVA."""
    total_kw = max(0.0, float(base_kw))

    if lighting_rig is not None and getattr(lighting_rig, "fixtures", None):
        for fix in lighting_rig.fixtures:
            total_kw += _estimate_fixture_kw(
                getattr(fix, "fixture_type", ""),
                float(getattr(fix, "lux_intensity", 1000.0) or 1000.0),
            )

    if vp_stage is not None:
        led_wall = getattr(vp_stage, "led_wall", None)
        if led_wall is not None:
            diam = float(getattr(led_wall, "diameter_meters", 24.0) or 24.0)
            height = float(getattr(led_wall, "height_meters", 6.5) or 6.5)
            # ~230-degree curved horseshoe arc at ~0.28 kW/m^2 average commercial luminance
            wall_area_m2 = (diam * 0.64 * math.pi) * height
            vp_kw = wall_area_m2 * 0.28
            if getattr(led_wall, "has_ceiling_led", False):
                vp_kw += 8.0
            if getattr(led_wall, "has_floor_led", False):
                vp_kw += 4.5
            total_kw += vp_kw
        else:
            total_kw += 28.0

        for dmx_fix in getattr(vp_stage, "dmx_lighting_rig", None) or []:
            pct = float(getattr(dmx_fix, "intensity_percent", 80.0) or 80.0) / 100.0
            base_fix_kw = _estimate_fixture_kw(getattr(dmx_fix, "fixture_type", ""), 2000.0)
            total_kw += base_fix_kw * max(0.2, pct)

    power_kw = round(total_kw, 2)
    amps_3ph_208v = round((power_kw * 1000.0) / (math.sqrt(3) * 208.0 * 0.9), 2)
    generator_kva = round(max(power_kw * 1.25, (power_kw / 0.8) * 1.15), 2)
    return power_kw, amps_3ph_208v, generator_kva


def evaluate_acoustic_noise_floor(
    ambient_dba: float,
    ceiling_dba: float,
    has_dialogue: bool = False,
    is_asmr: bool = False,
) -> AcousticFloorStatusEnum:
    """Evaluates on-location ambient noise floor against target acoustic ceiling (dBA)."""
    if ambient_dba <= ceiling_dba:
        return AcousticFloorStatusEnum.QUIET_CERTIFIED
    margin = 4.0 if (has_dialogue or is_asmr) else 8.0
    if ambient_dba <= ceiling_dba + margin:
        return AcousticFloorStatusEnum.BLANKET_MITIGATION_NEEDED
    return AcousticFloorStatusEnum.ADR_FALLBACK_REQUIRED


def format_location_scout_token(
    manifest: MasterLocationScoutManifest,
    scene_index: int,
) -> str:
    """Formats the machine telemetry token for PM-FEAT-041 Location Scout."""
    env_val = (
        manifest.environment_class.value
        if hasattr(manifest.environment_class, "value")
        else str(manifest.environment_class)
    )
    permit_val = (
        manifest.permit_tier.value
        if hasattr(manifest.permit_tier, "value")
        else str(manifest.permit_tier)
    )
    sc_spec = next(
        (s for s in manifest.scene_feasibilities if s.scene_index == scene_index),
        None,
    )
    if sc_spec is None and manifest.scene_feasibilities:
        sc_spec = manifest.scene_feasibilities[0]

    window = sc_spec.recommended_call_window if sc_spec else manifest.optimal_golden_window
    noise = sc_spec.ambient_noise_dba if sc_spec else manifest.max_ambient_noise_dba
    kw = sc_spec.estimated_power_kw if sc_spec else manifest.peak_power_kw
    return (
        f"[LOCATION-SCOUT: env={env_val} | SC{scene_index:02d} | window={window} | "
        f"noise={noise:.1f}dBA | load={kw:.1f}kW | permit={permit_val}]"
    )


def _select_optimal_golden_window(
    solar_arc: List[SolarShootWindowSpec],
    env_class: LocationEnvironmentClassEnum,
) -> str:
    golden = [w for w in solar_arc if w.suitability == SolarWindowSuitabilityEnum.OPTIMAL_GOLDEN_HOUR]
    if golden:
        # Prefer evening golden cluster (hour >= 15) if present, else morning golden
        evening = [w for w in golden if w.hour_local >= 15.0]
        pick = evening if evening else golden
        start_hr = int(pick[0].hour_local)
        end_hr = int(pick[-1].hour_local) + 1
        return f"{start_hr:02d}:00 - {end_hr:02d}:00"

    diffused = [w for w in solar_arc if w.suitability == SolarWindowSuitabilityEnum.DAYLIGHT_DIFFUSED]
    if diffused:
        start_hr = int(diffused[0].hour_local)
        end_hr = min(20, start_hr + 2)
        return f"{start_hr:02d}:00 - {end_hr:02d}:00"

    if env_class == LocationEnvironmentClassEnum.SOUNDSTAGE_CONTROLLED:
        return "08:00 - 18:00 (Controlled Stage)"
    return "07:00 - 09:00"


def _infer_scene_int_ext(
    scene: ScenePromptSpec,
    env_class: LocationEnvironmentClassEnum,
) -> str:
    bd = getattr(scene, "breakdown_sheet", None)
    if bd is not None and getattr(bd, "int_ext", None):
        return str(bd.int_ext).strip().upper()
    text = f"{getattr(scene, 'scene_title', '')} {getattr(scene, 'omni_prose_prompt', '')}".lower()
    if env_class == LocationEnvironmentClassEnum.SOUNDSTAGE_CONTROLLED:
        return "INT."
    if env_class == LocationEnvironmentClassEnum.LED_VOLUME_HYBRID:
        return "INT./EXT. (LED VOLUME)"
    if any(k in text for k in ("street", "soho", "viaduct", "lakebed", "highway", "rooftop", "outdoor", "exterior")):
        return "EXT."
    if env_class in (LocationEnvironmentClassEnum.EXTERIOR_NATURAL, LocationEnvironmentClassEnum.EXTERIOR_URBAN):
        return "EXT."
    return "INT."


def _scene_has_dialogue(scene: ScenePromptSpec, bible: MasterProductionBible) -> bool:
    sc_sonic = getattr(scene, "diegetic_sonic", None)
    if sc_sonic and getattr(sc_sonic, "dialogue_lines", None):
        return True
    master_sonic = getattr(bible, "sonic_blueprint", None)
    if master_sonic and getattr(master_sonic, "dialogue_lines", None):
        return True
    return False


def _bible_is_asmr(bible: MasterProductionBible) -> bool:
    arch = str(getattr(bible, "domain_archetype", "") or "").lower()
    title = str(getattr(bible, "project_title", "") or "").lower()
    logline = str(getattr(bible, "logline", "") or "").lower()
    return "asmr" in arch or "asmr" in title or "asmr" in logline


def compile_location_scout_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterLocationScoutManifest:
    """Compiles a MasterLocationScoutManifest from Bible environment, scenes, lighting, and VP rigs."""
    profile = _resolve_domain_location_profile(bible, domain_profile)

    env_raw = str(profile.get("environment_class", "interior_practical")).strip().lower()
    try:
        env_class = LocationEnvironmentClassEnum(env_raw)
    except ValueError:
        env_class = LocationEnvironmentClassEnum.INTERIOR_PRACTICAL

    permit_raw = str(profile.get("permit_tier", "standard_municipal_5day")).strip().lower()
    try:
        permit_tier = PermitRiskTierEnum(permit_raw)
    except ValueError:
        permit_tier = PermitRiskTierEnum.STANDARD_MUNICIPAL_5DAY

    env_spec = getattr(bible, "environment", None)
    env_loc_name = str(getattr(env_spec, "location_name", "") or "").strip() if env_spec else ""
    location_name = str(
        env_loc_name
        or profile.get("location_name")
        or "Primary Production Location"
    )

    latitude = float(profile.get("latitude", 34.0522))
    longitude = float(profile.get("longitude", -118.2437))
    shoot_date_iso = str(profile.get("shoot_date_iso", "2026-06-15"))
    ceiling_dba = float(profile.get("acoustic_ceiling_dba", 40.0))
    ambient_base_dba = float(profile.get("ambient_base_dba", max(18.0, ceiling_dba - 6.0)))
    permit_lead_days = int(profile.get("permit_lead_days", 5))
    basecamp_stalls = int(profile.get("basecamp_truck_stalls", 6))
    base_kw = float(profile.get("base_power_kw", 18.0))
    cover_set = str(
        profile.get(
            "cover_set_contingency",
            "Adjacent enclosed soundstage with pre-rigged 5600K softbox canopy",
        )
    )

    solar_arc = compute_hourly_solar_arc(latitude, longitude, shoot_date_iso)
    optimal_golden_window = _select_optimal_golden_window(solar_arc, env_class)

    morning_diffused = [
        w for w in solar_arc
        if w.suitability in (SolarWindowSuitabilityEnum.OPTIMAL_GOLDEN_HOUR, SolarWindowSuitabilityEnum.DAYLIGHT_DIFFUSED)
        and w.hour_local <= 11.0
    ]
    evening_golden = [
        w for w in solar_arc
        if w.suitability == SolarWindowSuitabilityEnum.OPTIMAL_GOLDEN_HOUR and w.hour_local >= 15.0
    ]
    blue_hours = [
        w for w in solar_arc
        if w.suitability == SolarWindowSuitabilityEnum.OPTIMAL_BLUE_HOUR
    ]

    is_asmr = _bible_is_asmr(bible)
    scenes = list(getattr(bible, "scenes", None) or [])
    master_rig = getattr(bible, "master_lighting_rig", None)
    master_vp = getattr(bible, "virtual_production", None)

    scene_feasibilities: List[SceneLocationFeasibilitySpec] = []
    unmitigated_adr = False

    for idx, sc in enumerate(scenes, 1):
        sc_idx = int(getattr(sc, "scene_index", idx) or idx)
        sc_title = str(getattr(sc, "scene_title", f"Scene {sc_idx:02d}") or f"Scene {sc_idx:02d}")
        int_ext = _infer_scene_int_ext(sc, env_class)
        has_dialogue = _scene_has_dialogue(sc, bible)

        sc_rig = getattr(sc, "lighting_rig", None) or master_rig
        sc_vp = getattr(sc, "virtual_production", None) or master_vp
        kw, amps_3ph, _ = estimate_rig_power_load_kw(sc_rig, sc_vp, base_kw=base_kw)

        # Call window and solar CCT selection per environment & scene cues
        prompt_lower = f"{sc_title} {getattr(sc, 'omni_prose_prompt', '')}".lower()
        if env_class in (
            LocationEnvironmentClassEnum.SOUNDSTAGE_CONTROLLED,
            LocationEnvironmentClassEnum.LED_VOLUME_HYBRID,
        ):
            call_win = f"08:00 - 18:00 (Stage Lock)"
            target_cct = 5600
            if sc_rig and getattr(sc_rig, "fixtures", None):
                target_cct = int(getattr(sc_rig.fixtures[0], "cct_kelvin", 5600) or 5600)
        elif ("midnight" in prompt_lower or "night" in prompt_lower or "neon" in prompt_lower) and blue_hours:
            bh = blue_hours[-1]
            hr = int(bh.hour_local)
            call_win = f"{hr:02d}:00 - {hr + 1:02d}:00 (Blue/Night)"
            target_cct = bh.estimated_cct_kelvin
        elif ("morning" in prompt_lower or "dawn" in prompt_lower) and morning_diffused:
            mh = morning_diffused[0]
            hr = int(mh.hour_local)
            call_win = f"{hr:02d}:00 - {hr + 2:02d}:00"
            target_cct = mh.estimated_cct_kelvin
        elif evening_golden:
            gh = evening_golden[0]
            hr = int(gh.hour_local)
            end_hr = int(evening_golden[-1].hour_local) + 1
            call_win = f"{hr:02d}:00 - {end_hr:02d}:00"
            target_cct = gh.estimated_cct_kelvin
        else:
            call_win = optimal_golden_window
            target_cct = 5200

        # Deterministic per-scene ambient dBA variation (stays safely within ceiling unless explicit high base)
        scene_offset = ((sc_idx - 1) % 3) * 0.8
        if ambient_base_dba <= ceiling_dba:
            ambient_dba = round(min(ceiling_dba - 0.5, ambient_base_dba + scene_offset), 1)
        else:
            ambient_dba = round(ambient_base_dba + scene_offset, 1)

        acoustic_status = evaluate_acoustic_noise_floor(
            ambient_dba,
            ceiling_dba,
            has_dialogue=has_dialogue,
            is_asmr=is_asmr,
        )
        sc_sonic = getattr(sc, "diegetic_sonic", None)
        master_sonic = getattr(bible, "sonic_blueprint", None)
        room_acoustics_text = " ".join(
            part
            for part in (
                str(getattr(sc_sonic, "room_acoustics", "") or "") if sc_sonic else "",
                str(getattr(master_sonic, "room_acoustics", "") or "") if master_sonic else "",
            )
            if part
        )
        sc_cover_set = str(
            getattr(getattr(sc, "location_feasibility", None), "cover_set_contingency", "") or ""
        )
        cover_set_text = f"{cover_set} {sc_cover_set}".strip()
        sc_vd = getattr(sc, "voice_ducking_spec", None)
        master_vd = getattr(bible, "master_voice_ducking", None)
        if sc_vd is None and master_vd is not None:
            sc_vd = next(
                (
                    sp
                    for sp in (getattr(master_vd, "scene_profiles", None) or [])
                    if getattr(sp, "scene_index", None) == sc_idx
                ),
                None,
            )
        vd_has_adr = bool(
            sc_vd is not None
            and any(
                "adr" in str(sp).lower()
                for sp in (getattr(sc_vd, "active_speakers", None) or [])
            )
        )
        if not vd_has_adr and master_vd is not None:
            vd_has_adr = any(
                "adr" in str(getattr(c, "character_id", "") or "").lower()
                or "adr" in str(getattr(c, "character_name", "") or "").lower()
                for c in (getattr(master_vd, "casting_roster", None) or [])
            )

        adr_mitigation_re = re.compile(
            r"\b(?:adr|voice[-_ ]?over|vo|mos|looping|dubbing|wild\s+track)\b",
            re.IGNORECASE,
        )
        has_adr_mitigation = bool(
            profile.get("adr_mitigated", False)
            or "adr" in prompt_lower
            or "voiceover" in prompt_lower
            or adr_mitigation_re.search(prompt_lower)
            or adr_mitigation_re.search(cover_set_text)
            or adr_mitigation_re.search(room_acoustics_text)
            or vd_has_adr
        )
        if acoustic_status == AcousticFloorStatusEnum.ADR_FALLBACK_REQUIRED and not has_adr_mitigation:
            unmitigated_adr = True

        scene_feasibilities.append(
            SceneLocationFeasibilitySpec(
                scene_index=sc_idx,
                scene_title=sc_title,
                int_ext_tag=int_ext,
                recommended_call_window=call_win,
                target_solar_kelvin=target_cct,
                ambient_noise_dba=ambient_dba,
                acoustic_status=acoustic_status,
                estimated_power_kw=kw,
                recommended_breaker_amps_3ph=amps_3ph,
                cover_set_contingency=cover_set,
            )
        )

    if scene_feasibilities:
        peak_kw = max(s.estimated_power_kw for s in scene_feasibilities)
        max_noise = max(s.ambient_noise_dba for s in scene_feasibilities)
        first_idx = scene_feasibilities[0].scene_index
    else:
        peak_kw, _, _ = estimate_rig_power_load_kw(master_rig, master_vp, base_kw=base_kw)
        max_noise = round(ambient_base_dba, 1)
        first_idx = 1

    recommended_gen_kva = round(max(peak_kw * 1.25, (peak_kw / 0.8) * 1.15), 2)
    bounds_ok = (-90.0 <= latitude <= 90.0) and (-180.0 <= longitude <= 180.0) and (peak_kw > 0.0) and (ceiling_dba > 0.0)
    all_feasible = bounds_ok and (not unmitigated_adr)

    manifest = MasterLocationScoutManifest(
        location_name=location_name,
        environment_class=env_class,
        latitude=round(latitude, 4),
        longitude=round(longitude, 4),
        shoot_date_iso=shoot_date_iso,
        hourly_solar_arc=solar_arc,
        optimal_golden_window=optimal_golden_window,
        peak_power_kw=round(peak_kw, 2),
        recommended_generator_kva=recommended_gen_kva,
        max_ambient_noise_dba=round(max_noise, 1),
        acoustic_ceiling_dba=round(ceiling_dba, 1),
        permit_tier=permit_tier,
        permit_lead_days=permit_lead_days,
        basecamp_truck_stalls=basecamp_stalls,
        weather_cover_set_ready=bool(cover_set),
        scene_feasibilities=scene_feasibilities,
        location_scout_token="",
        all_locations_feasible=all_feasible,
    )
    manifest.location_scout_token = format_location_scout_token(manifest, first_idx)
    return manifest


def synthesize_default_location_scout_manifest(
    bible: MasterProductionBible,
) -> MasterLocationScoutManifest:
    """Synthesizes default MasterLocationScoutManifest for a MasterProductionBible."""
    return compile_location_scout_manifest(bible)


def export_location_scout_json(manifest: MasterLocationScoutManifest) -> str:
    """Serializes MasterLocationScoutManifest to formatted JSON."""
    return manifest.model_dump_json(indent=2)


def export_solar_windows_csv(manifest: MasterLocationScoutManifest) -> str:
    """Exports the 15-point hourly solar ephemeris & CCT windows as CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "hour_local",
        "solar_elevation_deg",
        "solar_azimuth_deg",
        "shadow_length_ratio",
        "estimated_cct_kelvin",
        "suitability",
    ])
    for w in manifest.hourly_solar_arc:
        suit_val = w.suitability.value if hasattr(w.suitability, "value") else str(w.suitability)
        writer.writerow([
            f"{int(w.hour_local):02d}:00",
            f"{w.solar_elevation_deg:.2f}",
            f"{w.solar_azimuth_deg:.2f}",
            f"{w.shadow_length_ratio:.2f}",
            w.estimated_cct_kelvin,
            suit_val,
        ])
    return buf.getvalue()


def export_tech_scout_report_md(
    manifest: MasterLocationScoutManifest,
    bible: Optional[MasterProductionBible] = None,
) -> str:
    """Exports a human-readable Markdown Location Tech Scout & Feasibility Report."""
    title = str(getattr(bible, "project_title", manifest.location_name) or manifest.location_name)
    env_val = (
        manifest.environment_class.value
        if hasattr(manifest.environment_class, "value")
        else str(manifest.environment_class)
    )
    permit_val = (
        manifest.permit_tier.value
        if hasattr(manifest.permit_tier, "value")
        else str(manifest.permit_tier)
    )

    lines: List[str] = [
        f"# Location Tech Scout & Unit Feasibility Report — {title}",
        "",
        f"- **Primary Location**: `{manifest.location_name}` (`{env_val}`)",
        f"- **Coordinates & Shoot Date**: `{manifest.latitude:.4f}, {manifest.longitude:.4f}` on `{manifest.shoot_date_iso}`",
        f"- **Optimal Golden Window**: `{manifest.optimal_golden_window}`",
        f"- **Peak Electrical Load**: `{manifest.peak_power_kw:.2f} kW` -> Recommended Tow Generator: `{manifest.recommended_generator_kva:.2f} kVA`",
        f"- **Acoustic Noise Floor**: Max `{manifest.max_ambient_noise_dba:.1f} dBA` (Ceiling `<= {manifest.acoustic_ceiling_dba:.1f} dBA`)",
        f"- **Permit Risk & Basecamp**: `{permit_val}` (`{manifest.permit_lead_days}` lead days) | `{manifest.basecamp_truck_stalls}` truck stalls | Cover Set Ready: `{manifest.weather_cover_set_ready}`",
        f"- **Feasibility Gate**: `{'PASS' if manifest.all_locations_feasible else 'MITIGATION_REQUIRED'}`",
        "",
        "## Per-Scene Feasibility Matrix",
        "",
        "| Scene | Title | Tag | Call Window | Solar CCT | Ambient dBA | Acoustic Status | Power (kW) | 3-Ph 208V (A) | Cover Set |",
        "|---:|---|---|---|---|---:|---|---:|---:|---|",
    ]
    for sc in manifest.scene_feasibilities:
        ac_val = sc.acoustic_status.value if hasattr(sc.acoustic_status, "value") else str(sc.acoustic_status)
        lines.append(
            f"| SC{sc.scene_index:02d} | {sc.scene_title} | `{sc.int_ext_tag}` | `{sc.recommended_call_window}` | "
            f"{sc.target_solar_kelvin}K | {sc.ambient_noise_dba:.1f} | `{ac_val}` | "
            f"{sc.estimated_power_kw:.2f} | {sc.recommended_breaker_amps_3ph:.1f}A | {sc.cover_set_contingency} |"
        )
    lines.extend([
        "",
        "## Hourly Solar Ephemeris (06:00–20:00)",
        "",
        "| Local Hour | Elevation | Azimuth | Shadow Ratio | Est. CCT | Suitability |",
        "|---|---:|---:|---:|---:|---|",
    ])
    for w in manifest.hourly_solar_arc:
        suit_val = w.suitability.value if hasattr(w.suitability, "value") else str(w.suitability)
        lines.append(
            f"| {int(w.hour_local):02d}:00 | {w.solar_elevation_deg:.2f}° | {w.solar_azimuth_deg:.2f}° | "
            f"{w.shadow_length_ratio:.2f}x | {w.estimated_cct_kelvin}K | `{suit_val}` |"
        )
    lines.append("")
    return "\n".join(lines)


def export_location_scout_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterLocationScoutManifest] = None,
) -> Dict[str, Path]:
    """Writes location_scout_manifest.json, solar_shoot_windows.csv, and tech_scout_report.md."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = manifest or getattr(bible, "master_location_scout", None) or compile_location_scout_manifest(bible)

    json_path = out_path / "location_scout_manifest.json"
    csv_path = out_path / "solar_shoot_windows.csv"
    md_path = out_path / "tech_scout_report.md"

    json_path.write_text(export_location_scout_json(resolved), encoding="utf-8")
    csv_path.write_text(export_solar_windows_csv(resolved), encoding="utf-8")
    md_path.write_text(export_tech_scout_report_md(resolved, bible), encoding="utf-8")

    return {
        "location_scout_manifest_json": json_path,
        "solar_shoot_windows_csv": csv_path,
        "tech_scout_report_md": md_path,
    }


__all__ = [
    "compute_hourly_solar_arc",
    "estimate_rig_power_load_kw",
    "evaluate_acoustic_noise_floor",
    "format_location_scout_token",
    "compile_location_scout_manifest",
    "synthesize_default_location_scout_manifest",
    "export_location_scout_json",
    "export_solar_windows_csv",
    "export_tech_scout_report_md",
    "export_location_scout_bundle",
]
