"""Modular v2.21.0 Dark-Room Cinema HUD Components (PM-FEAT-041 & PM-FEAT-042).

Provides Python 3.11+ builders for:
1. PM-FEAT-041: Location Scout, Solar Ephemeris, Acoustic Floor & Permit Risk (#locationScoutModal, [@] hotkey)
2. PM-FEAT-042: ASWF OpenUSD (.usda) 3D Pre-Vis Stage Graph & Spatial Collision Gate (#usdStageModal, [~] hotkey)
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from html import escape as html_escape
from typing import Any, Dict, List, Optional, Tuple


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


def _format_hour_label(hour_local: float) -> str:
    hh = int(math.floor(float(hour_local))) % 24
    mm = int(round((float(hour_local) - math.floor(float(hour_local))) * 60)) % 60
    return f"{hh:02d}:{mm:02d}"


def _build_fallback_solar_arc(
    env_class: str,
    lat: float = 34.05,
) -> List[Dict[str, Any]]:
    """Builds a deterministic 15-point (06:00-20:00) solar elevation and CCT ephemeris curve."""
    arc: List[Dict[str, Any]] = []
    lat_factor = max(0.65, min(1.05, 1.0 - abs(lat - 34.0) * 0.008))
    for h in range(6, 21):
        norm = (h - 6.0) / 14.0
        elev = round(max(-3.0, math.sin(norm * math.pi) * 64.0 * lat_factor - 1.5), 1)
        azimuth = round(68.0 + norm * 224.0, 1)
        if elev <= 1.0:
            shadow_ratio = 8.0
        else:
            shadow_ratio = round(min(8.0, 1.0 / max(0.15, math.tan(math.radians(elev)))), 2)

        if h in (6, 18, 19):
            cct = 3400 if h in (6, 18) else 4100
        elif h == 20:
            cct = 7600
        elif h in (7, 17):
            cct = 4600
        else:
            cct = int(round(5200 + max(0.0, elev) * 11.0))

        if env_class in ("soundstage_controlled", "led_volume_hybrid"):
            suitability = "controlled_stage_anytime"
        elif h in (6, 18, 19):
            suitability = "optimal_golden_hour"
        elif h == 20:
            suitability = "optimal_blue_hour"
        elif elev >= 52.0:
            suitability = "harsh_overhead_flag"
        else:
            suitability = "daylight_diffused"

        arc.append(
            {
                "hour_local": float(h),
                "hour_label": _format_hour_label(float(h)),
                "solar_elevation_deg": elev,
                "solar_azimuth_deg": azimuth,
                "shadow_length_ratio": shadow_ratio,
                "estimated_cct_kelvin": cct,
                "suitability": suitability,
            }
        )
    return arc


def _normalize_solar_arc(raw_arc: Any, env_class: str, lat: float) -> List[Dict[str, Any]]:
    if not isinstance(raw_arc, list) or not raw_arc:
        return _build_fallback_solar_arc(env_class, lat)
    normalized: List[Dict[str, Any]] = []
    for idx, pt in enumerate(raw_arc):
        if not isinstance(pt, dict):
            continue
        hr = float(pt.get("hour_local") if pt.get("hour_local") is not None else (6.0 + idx))
        normalized.append(
            {
                "hour_local": hr,
                "hour_label": str(pt.get("hour_label") or _format_hour_label(hr)),
                "solar_elevation_deg": round(float(pt.get("solar_elevation_deg") or 0.0), 1),
                "solar_azimuth_deg": round(float(pt.get("solar_azimuth_deg") or (68.0 + idx * 16.0)), 1),
                "shadow_length_ratio": round(float(pt.get("shadow_length_ratio") or 1.0), 2),
                "estimated_cct_kelvin": int(pt.get("estimated_cct_kelvin") or 5600),
                "suitability": str(pt.get("suitability") or "daylight_diffused"),
            }
        )
    return normalized or _build_fallback_solar_arc(env_class, lat)


def synthesize_v221_location_scout_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_scout: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-041 Location Scout & Solar Planner state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_arch = str(_to_plain(_get_field(bible, "domain_archetype", "architectural_sanctuary")) or "architectural_sanctuary").lower()

    raw_existing = (
        existing_scout
        or _get_field(bible, "master_location_scout", None)
        or _get_field(bible, "location_scout_manifest", None)
        or _get_field(bible, "location_scout", None)
    )
    plain_existing = _to_plain(raw_existing) if isinstance(_to_plain(raw_existing), dict) else {}

    if not plain_existing or not plain_existing.get("hourly_solar_arc"):
        try:
            from omni_director.tools.location_scout import compile_location_scout_manifest  # type: ignore

            compiled = compile_location_scout_manifest(bible)
            compiled_plain = _to_plain(compiled)
            if isinstance(compiled_plain, dict) and compiled_plain:
                plain_existing = compiled_plain
        except Exception:
            pass

    domain_defaults: Dict[str, Dict[str, Any]] = {
        "automotive_robotics": {
            "location_name": "Mojave Proving Grounds & Urban Overpass",
            "environment_class": "exterior_urban",
            "lat": 35.02,
            "lon": -117.88,
            "permit_tier": "lane_closure_15day",
            "permit_lead_days": 15,
            "acoustic_ceiling_dba": 62.0,
            "base_power_kw": 28.0,
            "stalls": 8,
            "int_ext": "EXT.",
        },
        "culinary_asmr": {
            "location_name": "Daylight Timber Kitchen Soundstage",
            "environment_class": "soundstage_controlled",
            "lat": 34.09,
            "lon": -118.33,
            "permit_tier": "exempt_private_stage",
            "permit_lead_days": 1,
            "acoustic_ceiling_dba": 34.0,
            "base_power_kw": 16.5,
            "stalls": 4,
            "int_ext": "INT.",
        },
        "luxury_fashion": {
            "location_name": "Brutalist Travertine Courtyard & Atrium",
            "environment_class": "interior_practical",
            "lat": 48.86,
            "lon": 2.35,
            "permit_tier": "standard_municipal_5day",
            "permit_lead_days": 5,
            "acoustic_ceiling_dba": 42.0,
            "base_power_kw": 22.0,
            "stalls": 5,
            "int_ext": "INT./EXT.",
        },
        "kinetic_action": {
            "location_name": "Industrial Foundry & Wet Cobble Alley",
            "environment_class": "exterior_urban",
            "lat": 51.51,
            "lon": -0.12,
            "permit_tier": "lane_closure_15day",
            "permit_lead_days": 15,
            "acoustic_ceiling_dba": 58.0,
            "base_power_kw": 32.0,
            "stalls": 7,
            "int_ext": "EXT.",
        },
        "tech_hardware": {
            "location_name": "Anodized Cleanroom & Curved LED Volume",
            "environment_class": "led_volume_hybrid",
            "lat": 37.39,
            "lon": -122.08,
            "permit_tier": "exempt_private_stage",
            "permit_lead_days": 2,
            "acoustic_ceiling_dba": 36.0,
            "base_power_kw": 36.0,
            "stalls": 6,
            "int_ext": "INT.",
        },
        "architectural_sanctuary": {
            "location_name": "Nordic Pavilion & Sunlit Concrete Gallery",
            "environment_class": "interior_practical",
            "lat": 59.33,
            "lon": 18.07,
            "permit_tier": "standard_municipal_5day",
            "permit_lead_days": 5,
            "acoustic_ceiling_dba": 38.0,
            "base_power_kw": 19.5,
            "stalls": 4,
            "int_ext": "INT.",
        },
    }
    d_prof = domain_defaults.get(domain_arch, domain_defaults["architectural_sanctuary"])

    env_class = str(plain_existing.get("environment_class") or d_prof["environment_class"])
    lat = round(float(plain_existing.get("latitude") if plain_existing.get("latitude") is not None else d_prof["lat"]), 4)
    lon = round(float(plain_existing.get("longitude") if plain_existing.get("longitude") is not None else d_prof["lon"]), 4)
    shoot_date_iso = str(plain_existing.get("shoot_date_iso") or "2026-06-21")
    location_name = str(plain_existing.get("location_name") or _get_field(bible, "setting", None) or d_prof["location_name"])
    permit_tier = str(plain_existing.get("permit_tier") or d_prof["permit_tier"])
    permit_lead_days = int(plain_existing.get("permit_lead_days") if plain_existing.get("permit_lead_days") is not None else d_prof["permit_lead_days"])
    acoustic_ceiling = round(float(plain_existing.get("acoustic_ceiling_dba") if plain_existing.get("acoustic_ceiling_dba") is not None else d_prof["acoustic_ceiling_dba"]), 1)

    solar_arc = _normalize_solar_arc(plain_existing.get("hourly_solar_arc"), env_class, lat)

    scenes_raw = scenes_payload if scenes_payload is not None else _get_field(bible, "scenes", [])
    scenes = _to_plain(scenes_raw) or []
    if not isinstance(scenes, list) or not scenes:
        scenes = [
            {"scene_index": 1, "scene_title": "Opening Establishing Plate", "timestamp_range": "00:00-00:08"},
            {"scene_index": 2, "scene_title": "Hero Precision Coverage", "timestamp_range": "00:08-00:16"},
        ]

    raw_feas = plain_existing.get("scene_feasibilities") if isinstance(plain_existing.get("scene_feasibilities"), list) else []
    scene_feasibilities: List[Dict[str, Any]] = []
    if raw_feas:
        for idx, item in enumerate(raw_feas):
            if not isinstance(item, dict):
                continue
            s_idx = int(item.get("scene_index") or (idx + 1))
            kw = round(float(item.get("estimated_power_kw") or d_prof["base_power_kw"]), 1)
            amps = round(float(item.get("recommended_breaker_amps_3ph") or (kw * 1000.0 / (math.sqrt(3.0) * 208.0 * 0.9))), 1)
            dba = round(float(item.get("ambient_noise_dba") or (acoustic_ceiling - 3.5)), 1)
            ac_status = str(item.get("acoustic_status") or ("quiet_certified" if dba <= acoustic_ceiling else "blanket_mitigation_needed"))
            scene_feasibilities.append(
                {
                    "scene_index": s_idx,
                    "scene_title": str(item.get("scene_title") or f"Scene {s_idx}"),
                    "int_ext_tag": str(item.get("int_ext_tag") or d_prof["int_ext"]),
                    "recommended_call_window": str(item.get("recommended_call_window") or "07:00 - 09:30"),
                    "target_solar_kelvin": int(item.get("target_solar_kelvin") or 4200),
                    "ambient_noise_dba": dba,
                    "acoustic_status": ac_status,
                    "estimated_power_kw": kw,
                    "recommended_breaker_amps_3ph": amps,
                    "cover_set_contingency": str(item.get("cover_set_contingency") or "Stage B Acoustic Cover Set Ready"),
                }
            )

    if not scene_feasibilities:
        golden_windows = ["06:15 - 07:45", "17:30 - 18:45", "08:00 - 10:30", "18:45 - 19:30"]
        for idx, sc in enumerate(scenes):
            sc_d = sc if isinstance(sc, dict) else {}
            s_idx = int(sc_d.get("scene_index") or (idx + 1))
            s_title = str(sc_d.get("scene_title") or f"Scene {s_idx}")
            h_byte = int(_sha256_hex(f"{project_title}:loc:{s_idx}")[:2], 16)
            kw = round(d_prof["base_power_kw"] + (idx % 3) * 3.2 + (h_byte % 5) * 0.4, 1)
            amps = round(kw * 1000.0 / (math.sqrt(3.0) * 208.0 * 0.9), 1)
            dba = round(max(26.0, acoustic_ceiling - 4.2 + (h_byte % 7) * 0.75), 1)
            if dba <= acoustic_ceiling:
                ac_status = "quiet_certified"
            elif dba <= acoustic_ceiling + 5.0:
                ac_status = "blanket_mitigation_needed"
            else:
                ac_status = "adr_fallback_required"
            kelvin = 3400 if idx % 2 == 0 else 5600
            call_win = "Anytime (Controlled Stage)" if env_class in ("soundstage_controlled", "led_volume_hybrid") else golden_windows[idx % len(golden_windows)]
            scene_feasibilities.append(
                {
                    "scene_index": s_idx,
                    "scene_title": s_title,
                    "int_ext_tag": d_prof["int_ext"],
                    "recommended_call_window": call_win,
                    "target_solar_kelvin": kelvin,
                    "ambient_noise_dba": dba,
                    "acoustic_status": ac_status,
                    "estimated_power_kw": kw,
                    "recommended_breaker_amps_3ph": amps,
                    "cover_set_contingency": "Adjacent Soundstage Cover Set Reserved" if env_class.startswith("exterior") else "Climate & Acoustic Lock Verified",
                }
            )

    peak_power_kw = round(
        float(
            plain_existing.get("peak_power_kw")
            if plain_existing.get("peak_power_kw") is not None
            else max(float(s["estimated_power_kw"]) for s in scene_feasibilities)
        ),
        1,
    )
    gen_kva = round(
        float(
            plain_existing.get("recommended_generator_kva")
            if plain_existing.get("recommended_generator_kva") is not None
            else max(25.0, math.ceil((peak_power_kw * 1.35) / 5.0) * 5.0)
        ),
        1,
    )
    max_dba = round(
        float(
            plain_existing.get("max_ambient_noise_dba")
            if plain_existing.get("max_ambient_noise_dba") is not None
            else max(float(s["ambient_noise_dba"]) for s in scene_feasibilities)
        ),
        1,
    )
    optimal_golden_window = str(plain_existing.get("optimal_golden_window") or ("Anytime (Controlled Stage)" if env_class in ("soundstage_controlled", "led_volume_hybrid") else "18:00 - 19:15 (Golden Hour)"))
    cover_ready = bool(plain_existing.get("weather_cover_set_ready") if plain_existing.get("weather_cover_set_ready") is not None else True)
    all_feasible = bool(plain_existing.get("all_locations_feasible") if plain_existing.get("all_locations_feasible") is not None else True)
    stalls = int(plain_existing.get("basecamp_truck_stalls") if plain_existing.get("basecamp_truck_stalls") is not None else d_prof["stalls"])
    token = str(plain_existing.get("location_scout_token") or f"[LOCATION-SCOUT: {env_class} | peak={peak_power_kw:.1f}kW | gen={gen_kva:.0f}kVA | max_dBA={max_dba:.1f}]")

    return {
        "schema": "omni.location_scout_manifest.v1",
        "project_title": project_title,
        "location_name": location_name,
        "environment_class": env_class,
        "latitude": lat,
        "longitude": lon,
        "shoot_date_iso": shoot_date_iso,
        "hourly_solar_arc": solar_arc,
        "optimal_golden_window": optimal_golden_window,
        "peak_power_kw": peak_power_kw,
        "recommended_generator_kva": gen_kva,
        "max_ambient_noise_dba": max_dba,
        "acoustic_ceiling_dba": acoustic_ceiling,
        "permit_tier": permit_tier,
        "permit_lead_days": permit_lead_days,
        "basecamp_truck_stalls": stalls,
        "weather_cover_set_ready": cover_ready,
        "scene_feasibilities": scene_feasibilities,
        "location_scout_token": token,
        "all_locations_feasible": all_feasible,
    }


def _fallback_usda_ascii(state: Dict[str, Any]) -> str:
    title = str(state.get("project_title") or "Omni Director Stage").replace('"', "'")
    up_axis = str(state.get("up_axis") or "Y")
    fps = int(round(float(state.get("fps") or 24.0)))
    lines: List[str] = [
        "#usda 1.0",
        "(",
        '    defaultPrim = "World"',
        f'    doc = "Omni Movie Director OpenUSD Pre-Vis Stage — {title}"',
        "    endTimeCode = 240",
        f"    framesPerSecond = {fps}",
        f"    metersPerUnit = {float(state.get('meters_per_unit') or 1.0)}",
        "    startTimeCode = 0",
        f"    timeCodesPerSecond = {fps}",
        f'    upAxis = "{up_axis}"',
        ")",
        "",
        'def Xform "World"',
        "{",
        '    def Xform "Environment"',
        "    {",
    ]
    if state.get("led_volume_included"):
        lines.extend(
            [
                '        def Mesh "LED_Volume_Wall"',
                "        {",
                "            int[] faceVertexCounts = [4]",
                "            int[] faceVertexIndices = [0, 1, 2, 3]",
                "            point3f[] points = [(-12, -3.25, 0), (12, -3.25, 0), (12, 3.25, 0), (-12, 3.25, 0)]",
                "            double3 xformOp:translate = (0, 3.25, 6)",
                '            uniform token[] xformOpOrder = ["xformOp:translate"]',
                "        }",
            ]
        )
    lines.extend(["    }", "", '    def Xform "Scenes"', "    {"])
    for sc in state.get("scene_stages") or []:
        s_idx = int(sc.get("scene_index", 1))
        sc_tag = f"SC{s_idx:02d}"
        cam_path = str(sc.get("camera_prim_path") or f"/World/Scenes/{sc_tag}/Camera_Main")
        cam_prim = next((p for p in (state.get("prims") or []) if p.get("prim_path") == cam_path), None)
        tx, ty, tz = cam_prim.get("translate_xyz", [0.0, 1.55, -3.5]) if cam_prim else [0.0, 1.55, -3.5]
        lines.extend(
            [
                f'        def Xform "{sc_tag}"',
                "        {",
                '            def Camera "Camera_Main"',
                "            {",
                f"                float focalLength = {float(sc.get('focal_length_mm', 35.0))}",
                f"                float horizontalAperture = {float(sc.get('horizontal_aperture_mm', 36.0))}",
                f"                float fStop = {float(sc.get('f_stop', 2.8))}",
                f"                float focusDistance = {float(sc.get('focus_distance_m', 3.5))}",
                f"                double3 xformOp:translate = ({tx}, {ty}, {tz})",
                '                uniform token[] xformOpOrder = ["xformOp:translate"]',
                "            }",
                "        }",
            ]
        )
    lines.extend(["    }", "}", ""])
    return "\n".join(lines)


def _extract_scene_moco_paths(bible: Any, state: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    """Extracts 3D MoCo trajectory waypoints per scene for interactive isometric projection."""
    up_axis = str(state.get("up_axis") or "Y").upper()
    scenes = _to_plain(_get_field(bible, "scenes", []) or []) or []
    master_moco = _to_plain(_get_field(bible, "master_moco_rig", None) or {}) or {}
    prims = state.get("prims") or []
    paths: Dict[str, List[Dict[str, Any]]] = {}

    for idx, sc_stage in enumerate(state.get("scene_stages") or []):
        s_idx = int(sc_stage.get("scene_index", idx + 1))
        sc_dict = scenes[idx] if idx < len(scenes) and isinstance(scenes[idx], dict) else {}
        moco = (
            sc_dict.get("moco_rig")
            or ((sc_dict.get("craft_camera") or {}).get("moco_rig") if isinstance(sc_dict.get("craft_camera"), dict) else None)
            or master_moco
        )
        wps = moco.get("waypoints") if isinstance(moco, dict) and isinstance(moco.get("waypoints"), list) else []
        pts: List[Dict[str, Any]] = []
        for w_i, wp in enumerate(wps):
            if not isinstance(wp, dict):
                continue
            wx = float(wp.get("x_meters") or 0.0)
            wy_depth = float(wp.get("y_meters") or -3.5)
            wz_elev = float(wp.get("z_meters") or 1.55)
            frame = int(round(float(wp.get("timecode_sec") or (w_i * 2.0)) * 24.0))
            pts.append({"frame": frame, "xyz": [round(wx, 3), round(wz_elev if up_axis == "Y" else wy_depth, 3), round(wy_depth if up_axis == "Y" else wz_elev, 3)]})

        if len(pts) < 2:
            cam_path = str(sc_stage.get("camera_prim_path") or f"/World/Scenes/SC{s_idx:02d}/Camera_Main")
            cam_prim = next((p for p in prims if p.get("prim_path") == cam_path), None)
            base_xyz = list(cam_prim.get("translate_xyz") or [0.0, 1.55, -3.5]) if cam_prim else [0.0, 1.55, -3.5]
            bx, by, bz = float(base_xyz[0]), float(base_xyz[1]), float(base_xyz[2])
            if up_axis == "Y":
                pts = [
                    {"frame": 0, "xyz": [round(bx - 1.15, 3), round(by, 3), round(bz - 0.35, 3)]},
                    {"frame": 72, "xyz": [round(bx, 3), round(by + 0.15, 3), round(bz + 0.35, 3)]},
                    {"frame": 144, "xyz": [round(bx + 1.15, 3), round(by + 0.05, 3), round(bz - 0.2, 3)]},
                ]
            else:
                pts = [
                    {"frame": 0, "xyz": [round(bx - 1.15, 3), round(by - 0.35, 3), round(bz, 3)]},
                    {"frame": 72, "xyz": [round(bx, 3), round(by + 0.35, 3), round(bz + 0.15, 3)]},
                    {"frame": 144, "xyz": [round(bx + 1.15, 3), round(by - 0.2, 3), round(bz + 0.05, 3)]},
                ]
        paths[str(s_idx)] = pts
    return paths


def synthesize_v221_usd_stage_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_usd_stage: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-042 OpenUSD 3D Stage & Spatial Collision state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")

    raw_existing = (
        existing_usd_stage
        or _get_field(bible, "master_usd_stage", None)
        or _get_field(bible, "usd_stage_manifest", None)
        or _get_field(bible, "usd_stage", None)
    )
    plain_existing = _to_plain(raw_existing) if isinstance(_to_plain(raw_existing), dict) else {}

    if not plain_existing or not plain_existing.get("scene_stages"):
        try:
            from omni_director.tools.usd_stage_export import compile_usd_stage_manifest  # type: ignore

            compiled = compile_usd_stage_manifest(bible)
            compiled_plain = _to_plain(compiled)
            if isinstance(compiled_plain, dict) and compiled_plain:
                plain_existing = compiled_plain
        except Exception:
            pass

    if plain_existing and plain_existing.get("scene_stages"):
        up_axis = str(plain_existing.get("up_axis") or "Y").upper()
        prims = list(plain_existing.get("prims") or [])
        checks = list(plain_existing.get("collision_checks") or [])
        scene_stages = list(plain_existing.get("scene_stages") or [])
        stage_sha = str(plain_existing.get("stage_sha256") or _sha256_hex(f"usd:{project_title}:{len(prims)}"))
        return {
            "schema": "omni.usd_stage_manifest.v1",
            "project_title": project_title,
            "usd_version": str(plain_existing.get("usd_version") or "1.0"),
            "up_axis": "Z" if up_axis == "Z" else "Y",
            "meters_per_unit": float(plain_existing.get("meters_per_unit") or 1.0),
            "fps": float(plain_existing.get("fps") or 24.0),
            "total_prims_count": int(plain_existing.get("total_prims_count") or len(prims)),
            "led_volume_included": bool(plain_existing.get("led_volume_included", False)),
            "min_stage_clearance_m": round(float(plain_existing.get("min_stage_clearance_m") or 1.8), 3),
            "collision_violations_count": int(plain_existing.get("collision_violations_count") or 0),
            "spatial_gate_passed": bool(plain_existing.get("spatial_gate_passed", True)),
            "scene_stages": scene_stages,
            "prims": prims,
            "collision_checks": checks,
            "stage_sha256": stage_sha,
        }

    scenes_raw = scenes_payload if scenes_payload is not None else _get_field(bible, "scenes", [])
    scenes = _to_plain(scenes_raw) or []
    if not isinstance(scenes, list) or not scenes:
        scenes = [
            {"scene_index": 1, "scene_title": "Opening Establishing Plate"},
            {"scene_index": 2, "scene_title": "Hero Precision Coverage"},
        ]

    vp_stage = _to_plain(_get_field(bible, "virtual_production", None) or {}) or {}
    led_included = bool(vp_stage)

    prims: List[Dict[str, Any]] = []
    if led_included:
        prims.append(
            {
                "prim_path": "/World/Environment/LED_Volume_Wall",
                "prim_type": "Mesh",
                "translate_xyz": [0.0, 3.25, 6.0],
                "rotate_xyz_deg": [0.0, 0.0, 0.0],
                "scale_xyz": [1.0, 1.0, 1.0],
                "bounding_radius_m": 12.0,
            }
        )

    scene_stages: List[Dict[str, Any]] = []
    checks: List[Dict[str, Any]] = []
    min_clearance = 99.0

    for idx, sc in enumerate(scenes):
        sc_d = sc if isinstance(sc, dict) else {}
        s_idx = int(sc_d.get("scene_index") or (idx + 1))
        s_title = str(sc_d.get("scene_title") or f"Scene {s_idx}")
        sc_prefix = f"/World/Scenes/SC{s_idx:02d}"
        cam_path = f"{sc_prefix}/Camera_Main"
        subj_path = f"{sc_prefix}/Subjects/Hero_Subject"
        key_path = f"{sc_prefix}/Lights/Key_Softbox"
        fill_path = f"{sc_prefix}/Lights/Fill_Panel"

        cam_z = round(-3.6 - (idx % 2) * 0.5, 2)
        cam_x = round((idx % 3 - 1) * 0.85, 2)
        prims.append({"prim_path": cam_path, "prim_type": "Camera", "translate_xyz": [cam_x, 1.55, cam_z], "rotate_xyz_deg": [0.0, 0.0, 0.0], "scale_xyz": [1.0, 1.0, 1.0], "bounding_radius_m": 0.4})
        prims.append({"prim_path": subj_path, "prim_type": "Capsule", "translate_xyz": [0.0, 0.85, 0.0], "rotate_xyz_deg": [0.0, 0.0, 0.0], "scale_xyz": [1.0, 1.0, 1.0], "bounding_radius_m": 0.45})
        prims.append({"prim_path": key_path, "prim_type": "RectLight", "translate_xyz": [2.2, 2.8, -2.4], "rotate_xyz_deg": [-25.0, 35.0, 0.0], "scale_xyz": [1.0, 1.0, 1.0], "bounding_radius_m": 0.6})
        prims.append({"prim_path": fill_path, "prim_type": "RectLight", "translate_xyz": [-2.3, 2.4, -2.2], "rotate_xyz_deg": [-20.0, -40.0, 0.0], "scale_xyz": [1.0, 1.0, 1.0], "bounding_radius_m": 0.6})

        dist_cam_subj = round(math.sqrt(cam_x ** 2 + (1.55 - 0.85) ** 2 + cam_z ** 2), 2)
        min_clearance = min(min_clearance, dist_cam_subj)
        checks.append(
            {
                "check_id": f"CHK-SC{s_idx:02d}-CAM-SUBJ",
                "scene_index": s_idx,
                "prim_a_path": cam_path,
                "prim_b_path": subj_path,
                "min_clearance_m": dist_cam_subj,
                "required_clearance_m": 1.2,
                "status": "clear",
                "remediation": "",
            }
        )
        scene_stages.append(
            {
                "scene_index": s_idx,
                "scene_title": s_title,
                "camera_prim_path": cam_path,
                "focal_length_mm": 35.0,
                "horizontal_aperture_mm": 36.0,
                "f_stop": 2.8,
                "focus_distance_m": dist_cam_subj,
                "moco_keyframe_count": 3,
                "light_prim_count": 2,
                "actor_prim_count": 1,
                "min_subject_distance_m": dist_cam_subj,
                "clearance_status": "clear",
                "usd_stage_token": f"[USD-STAGE: SC{s_idx:02d} | prims=4 | f=35.0mm | min_dist={dist_cam_subj:.2f}m | clearance=clear]",
            }
        )

    return {
        "schema": "omni.usd_stage_manifest.v1",
        "project_title": project_title,
        "usd_version": "1.0",
        "up_axis": "Y",
        "meters_per_unit": 1.0,
        "fps": 24.0,
        "total_prims_count": len(prims),
        "led_volume_included": led_included,
        "min_stage_clearance_m": round(min_clearance if min_clearance < 99.0 else 3.5, 3),
        "collision_violations_count": 0,
        "spatial_gate_passed": True,
        "scene_stages": scene_stages,
        "prims": prims,
        "collision_checks": checks,
        "stage_sha256": _sha256_hex(f"usd:{project_title}:{len(prims)}"),
    }


def build_v221_hud_bundle(
    bible: Any,
    scenes_payload: Any = None,
    existing_scout: Any = None,
    existing_usd_stage: Any = None,
) -> Dict[str, str]:
    """Builds Dark-Room Cinema v2.21.0 HUD bundle returning {'css': ..., 'html': ..., 'js': ...}."""
    scout_state = synthesize_v221_location_scout_state(bible, scenes_payload=scenes_payload, existing_scout=existing_scout)
    usd_state = synthesize_v221_usd_stage_state(bible, scenes_payload=scenes_payload, existing_usd_stage=existing_usd_stage)
    moco_paths = _extract_scene_moco_paths(bible, usd_state)

    usda_ascii = ""
    try:
        from omni_director.tools.usd_stage_export import compile_usd_stage_manifest, export_usda_ascii  # type: ignore

        manifest_obj = _get_field(bible, "master_usd_stage", None) or existing_usd_stage
        if manifest_obj is None or not hasattr(manifest_obj, "model_dump"):
            if hasattr(bible, "model_dump") or hasattr(bible, "scenes"):
                manifest_obj = compile_usd_stage_manifest(bible)
        if manifest_obj is not None and hasattr(manifest_obj, "model_dump"):
            usda_ascii = export_usda_ascii(manifest_obj, bible)
    except Exception:
        usda_ascii = ""
    if not usda_ascii:
        usda_ascii = _fallback_usda_ascii(usd_state)

    scout_json = _escape_json_for_script(scout_state)
    usd_json = _escape_json_for_script(usd_state)
    moco_paths_json = _escape_json_for_script(moco_paths)
    usda_ascii_json = _escape_json_for_script(usda_ascii)

    cover_badge_cls = "v221-badge-pass" if scout_state["weather_cover_set_ready"] else "v221-badge-warn"
    cover_badge_lbl = "COVER-SET READY" if scout_state["weather_cover_set_ready"] else "NO COVER SET"

    gate_passed = bool(usd_state.get("spatial_gate_passed", True)) and int(usd_state.get("collision_violations_count", 0)) == 0
    gate_badge_cls = "v221-badge-pass" if gate_passed else "v221-badge-fail"
    gate_badge_lbl = "SPATIAL GATE PASSED" if gate_passed else f"{int(usd_state.get('collision_violations_count', 1))} COLLISION(S)"

    feas_rows_html: List[str] = []
    for row in scout_state.get("scene_feasibilities") or []:
        s_idx = int(row.get("scene_index", 1))
        ac_st = str(row.get("acoustic_status", "quiet_certified"))
        ac_cls = "v221-badge-pass" if ac_st == "quiet_certified" else ("v221-badge-warn" if ac_st == "blanket_mitigation_needed" else "v221-badge-fail")
        feas_rows_html.append(
            f'<tr data-v221-scene="{s_idx}">'
            f"<td><strong>SC{s_idx:02d}</strong> · {html_escape(str(row.get('scene_title', '')))}<br>"
            f"<code class=\"v221-code\">{html_escape(str(row.get('int_ext_tag', 'INT.')))}</code></td>"
            f"<td><code class=\"v221-code\">{html_escape(str(row.get('recommended_call_window', '')))}</code></td>"
            f"<td><code class=\"v221-code\">{int(row.get('target_solar_kelvin', 5600))}K</code></td>"
            f"<td><code class=\"v221-code\">{float(row.get('ambient_noise_dba', 35.0)):.1f} dBA</code><br>"
            f"<span class=\"v221-badge {ac_cls}\">{html_escape(ac_st)}</span></td>"
            f"<td><code class=\"v221-code\">{float(row.get('estimated_power_kw', 18.0)):.1f} kW · {float(row.get('recommended_breaker_amps_3ph', 55.0)):.1f}A 3&phi;</code></td>"
            f"<td><span class=\"v221-sub\">{html_escape(str(row.get('cover_set_contingency', '')))}</span></td>"
            "</tr>"
        )
    feas_tbody_html = "\n".join(feas_rows_html)

    usd_scene_opts: List[str] = []
    for idx, sc in enumerate(usd_state.get("scene_stages") or []):
        s_idx = int(sc.get("scene_index", idx + 1))
        sel_attr = " selected" if idx == 0 else ""
        usd_scene_opts.append(
            f'<option value="{s_idx}"{sel_attr}>SC{s_idx:02d} · {html_escape(str(sc.get("scene_title", ""))[:32])}</option>'
        )
    usd_scene_opts_html = "\n".join(usd_scene_opts)

    chk_rows_html: List[str] = []
    for chk in usd_state.get("collision_checks") or []:
        st_val = str(chk.get("status", "clear"))
        st_cls = "v221-badge-pass" if st_val == "clear" else ("v221-badge-warn" if st_val == "tight_focus_margin" else "v221-badge-fail")
        rem = str(chk.get("remediation") or "").strip()
        rem_html = f'<br><span class="v221-sub">{html_escape(rem)}</span>' if rem else ""
        chk_rows_html.append(
            "<tr>"
            f"<td><code class=\"v221-code\">{html_escape(str(chk.get('check_id', '')))}</code><br>"
            f"<span class=\"v221-sub\">SC{int(chk.get('scene_index', 1)):02d}</span></td>"
            f"<td><code class=\"v221-code\">{html_escape(str(chk.get('prim_a_path', '')))}</code><br>"
            f"<span class=\"v221-sub\">&harr; {html_escape(str(chk.get('prim_b_path', '')))}</span></td>"
            f"<td><code class=\"v221-code\">{float(chk.get('min_clearance_m', 0.0)):.2f} m</code> vs "
            f"<span class=\"v221-sub\">{float(chk.get('required_clearance_m', 0.0)):.2f} m req</span></td>"
            f"<td><span class=\"v221-badge {st_cls}\">{html_escape(st_val)}</span>{rem_html}</td>"
            "</tr>"
        )
    chk_tbody_html = "\n".join(chk_rows_html)

    css_str = """
    /* v2.21.0 Location Scout & Solar Planner (PM-FEAT-041) & OpenUSD 3D Stage HUD (PM-FEAT-042) */
    #locationScoutModal,
    #usdStageModal {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(7, 8, 11, 0.92);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      z-index: 10080;
      align-items: center;
      justify-content: center;
      padding: 20px;
    }
    .v221-modal-card {
      background: #0E1017;
      color: #F8FAFC;
      border: 1px solid #38BDF8;
      border-radius: 10px;
      width: 100%;
      max-width: 1180px;
      max-height: 92vh;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.9);
    }
    .v221-modal-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 14px 20px;
      background: #141722;
      border-bottom: 1px solid #334155;
    }
    .v221-modal-title {
      margin: 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 16px;
      font-weight: 700;
      color: #F8FAFC;
    }
    .v221-modal-sub {
      display: block;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      color: #7DD3FC;
      margin-top: 2px;
    }
    .v221-close-btn {
      min-width: 44px;
      min-height: 44px;
      background: #B91C1C;
      color: #FFFFFF;
      border: 1px solid #F87171;
      border-radius: 5px;
      padding: 8px 14px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }
    .v221-close-btn:hover,
    .v221-close-btn:focus-visible {
      background: #DC2626;
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    .v221-modal-body {
      padding: 18px 20px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }
    .v221-kpi-row {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      background: #141722;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 12px 14px;
    }
    .v221-badge-group {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .v221-badge {
      display: inline-block;
      padding: 4px 9px;
      border-radius: 4px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      font-weight: 700;
    }
    .v221-badge-pass {
      background: #064E3B;
      color: #A7F3D0;
      border: 1px solid #10B981;
    }
    .v221-badge-warn {
      background: #451A03;
      color: #FDE68A;
      border: 1px solid #F59E0B;
    }
    .v221-badge-fail {
      background: #7F1D1D;
      color: #FECACA;
      border: 1px solid #EF4444;
    }
    .v221-badge-info {
      background: #0C4A6E;
      color: #BAE6FD;
      border: 1px solid #38BDF8;
    }
    .v221-code {
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      color: #FDE047;
    }
    .v221-sub {
      font-size: 11.5px;
      color: #E2E8F0;
    }
    .v221-section-title {
      margin: 4px 0 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 13px;
      font-weight: 700;
      color: #BAE6FD;
    }
    .v221-svg-frame {
      background: #05070B;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .v221-svg-frame svg {
      width: 100%;
      height: auto;
      display: block;
      border-radius: 4px;
    }
    .v221-controls-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: center;
      justify-content: space-between;
      background: #0B1120;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 10px 12px;
    }
    .v221-ctrl-group {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
    }
    .v221-select {
      min-height: 44px;
      background: #141722;
      color: #F8FAFC;
      border: 1px solid #475569;
      border-radius: 5px;
      padding: 6px 10px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
    }
    .v221-range {
      min-width: 190px;
      min-height: 44px;
      accent-color: #38BDF8;
      cursor: pointer;
    }
    .v221-select:focus-visible,
    .v221-range:focus-visible,
    #v221-solar-svg g[role="button"]:focus-visible {
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    .v221-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
    }
    .v221-table th,
    .v221-table td {
      border: 1px solid #334155;
      padding: 8px 10px;
      text-align: left;
      vertical-align: top;
    }
    .v221-table th {
      background: #1E293B;
      color: #F8FAFC;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
    }
    .v221-actions-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: flex-end;
    }
    .v221-dl-btn {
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
    .v221-dl-btn:hover {
      background: #0284C7;
    }
    .v221-dl-btn:focus-visible {
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    @media (prefers-reduced-motion: reduce) {
      #locationScoutModal *,
      #usdStageModal * {
        transition: none !important;
      }
    }
    """

    html_str = f"""
<!-- v2.21.0 PM-FEAT-041: Location Scout, Solar Ephemeris, Acoustic Floor & Permit Risk HUD -->
<div id="locationScoutModal" role="dialog" aria-modal="true" aria-labelledby="locationScoutTitle" tabindex="-1">
  <div class="v221-modal-card">
    <div class="v221-modal-header">
      <div>
        <h2 id="locationScoutTitle" class="v221-modal-title">Location Scout, Solar Ephemeris &amp; Permit Planner</h2>
        <span class="v221-modal-sub">{html_escape(str(scout_state["location_name"]))} ({float(scout_state["latitude"]):.2f}, {float(scout_state["longitude"]):.2f}) · Shoot {html_escape(str(scout_state["shoot_date_iso"]))} [@]</span>
      </div>
      <button type="button" class="v221-close-btn" id="locationScoutCloseBtn" onclick="toggleLocationScoutHUD(false)" aria-label="Close Location Scout and Solar Planner HUD">Close [Esc]</button>
    </div>
    <div class="v221-modal-body">
      <div class="v221-kpi-row">
        <div class="v221-badge-group">
          <span class="v221-badge v221-badge-info" id="v221-env-class-badge">ENV: {html_escape(str(scout_state["environment_class"]))}</span>
          <span class="v221-badge v221-badge-info" id="v221-permit-badge">Permit: {html_escape(str(scout_state["permit_tier"]))} ({int(scout_state["permit_lead_days"])}d lead)</span>
          <span class="v221-badge v221-badge-info" id="v221-power-badge">Gen: {float(scout_state["recommended_generator_kva"]):.0f} kVA / Peak {float(scout_state["peak_power_kw"]):.1f} kW</span>
          <span class="v221-badge v221-badge-info" id="v221-acoustic-badge">Acoustic: max {float(scout_state["max_ambient_noise_dba"]):.1f} / {float(scout_state["acoustic_ceiling_dba"]):.1f} dBA</span>
          <span class="v221-badge {cover_badge_cls}" id="v221-cover-set-badge">{cover_badge_lbl}</span>
        </div>
        <span class="v221-sub">Golden Window: <strong class="v221-code">{html_escape(str(scout_state["optimal_golden_window"]))}</strong></span>
      </div>

      <h3 class="v221-section-title">15-Point Solar Ephemeris &amp; Kelvin CCT Curve (06:00–20:00 Local · Click Any Hour Marker)</h3>
      <div class="v221-svg-frame">
        <div class="v221-controls-bar">
          <span class="v221-code" id="v221-solar-readout" aria-live="polite">Select an hour marker (06:00–20:00) to inspect solar elevation, azimuth, shadow ratio &amp; CCT.</span>
          <span class="v221-sub">Basecamp Stalls: <strong class="v221-code">{int(scout_state["basecamp_truck_stalls"])}</strong></span>
        </div>
        <svg id="v221-solar-svg" viewBox="0 0 920 260" role="img" aria-label="Interactive 15-point Solar Elevation and Kelvin CCT Curve from 06:00 to 20:00"></svg>
      </div>

      <h3 class="v221-section-title">Per-Scene Location Feasibility, Acoustics &amp; 3-Phase Power Draw</h3>
      <table class="v221-table" aria-label="Per-Scene Location Scout Feasibility Table">
        <thead>
          <tr>
            <th>Scene / Tag</th>
            <th>Call Window</th>
            <th>Target CCT</th>
            <th>Acoustic Floor</th>
            <th>Power / 3&phi; Breaker</th>
            <th>Cover-Set Contingency</th>
          </tr>
        </thead>
        <tbody id="v221-location-tbody">
          {feas_tbody_html}
        </tbody>
      </table>

      <div class="v221-actions-row">
        <button type="button" class="v221-dl-btn" id="btn-dl-location-scout-json" onclick="downloadLocationScoutJSON()">⤓ location_scout_manifest.json</button>
        <button type="button" class="v221-dl-btn" id="btn-dl-solar-windows-csv" onclick="downloadSolarShootWindowsCSV()">⤓ solar_shoot_windows.csv</button>
        <button type="button" class="v221-dl-btn" id="btn-dl-tech-scout-md" onclick="downloadTechScoutReportMD()">⤓ tech_scout_report.md</button>
      </div>
    </div>
  </div>
</div>

<!-- v2.21.0 PM-FEAT-042: OpenUSD (.usda) 3D Pre-Vis Stage Graph & Spatial Collision Gate HUD -->
<div id="usdStageModal" role="dialog" aria-modal="true" aria-labelledby="usdStageTitle" tabindex="-1">
  <div class="v221-modal-card">
    <div class="v221-modal-header">
      <div>
        <h2 id="usdStageTitle" class="v221-modal-title">OpenUSD (.usda) 3D Pre-Vis Stage &amp; Spatial Collision Gate</h2>
        <span class="v221-modal-sub">Camera Frustum, MoCo Spline, UsdLux Fixtures, UsdGeomCapsule Actors &amp; LED Volume Mesh [~]</span>
      </div>
      <button type="button" class="v221-close-btn" id="usdStageCloseBtn" onclick="toggleUsdStageHUD(false)" aria-label="Close OpenUSD 3D Stage and Collision Gate HUD">Close [Esc]</button>
    </div>
    <div class="v221-modal-body">
      <div class="v221-kpi-row">
        <div class="v221-badge-group">
          <span class="v221-badge v221-badge-info" id="v221-usd-ver-badge">#usda {html_escape(str(usd_state["usd_version"]))} · upAxis={html_escape(str(usd_state["up_axis"]))}</span>
          <span class="v221-badge v221-badge-info" id="v221-usd-prims-badge">Total Prims: {int(usd_state["total_prims_count"])}</span>
          <span class="v221-badge v221-badge-info" id="v221-usd-clearance-badge">Min Clearance: {float(usd_state["min_stage_clearance_m"]):.2f} m</span>
          <span class="v221-badge v221-badge-info" id="v221-usd-violations-badge">Violations: {int(usd_state["collision_violations_count"])}</span>
          <span class="v221-badge {gate_badge_cls}" id="v221-usd-gate-badge">{gate_badge_lbl}</span>
        </div>
        <span class="v221-sub">SHA-256: <strong class="v221-code">{html_escape(str(usd_state["stage_sha256"])[:14])}</strong></span>
      </div>

      <h3 class="v221-section-title">Interactive Isometric 3D Stage Graph Projection</h3>
      <div class="v221-svg-frame">
        <div class="v221-controls-bar">
          <div class="v221-ctrl-group">
            <label for="v221-usd-scene-select" class="v221-sub"><strong>Stage Scene:</strong></label>
            <select id="v221-usd-scene-select" class="v221-select" onchange="renderV221UsdStageSvg()">
              {usd_scene_opts_html}
            </select>
            <label for="v221-usd-orbit-slider" class="v221-sub"><strong>Orbit Azimuth:</strong></label>
            <input type="range" id="v221-usd-orbit-slider" class="v221-range" min="0" max="360" value="35" oninput="renderV221UsdStageSvg()" aria-label="3D Stage Orbit Azimuth Degrees">
          </div>
          <span class="v221-code" id="v221-usd-orbit-readout" aria-live="polite">Azimuth: 35° · SC01</span>
        </div>
        <svg id="v221-usd-stage-svg" viewBox="0 0 920 320" role="img" aria-label="Interactive Isometric 3D OpenUSD Stage Graph showing Camera Frustum, MoCo Spline, UsdLux Lights, UsdGeomCapsule Prims, and LED Volume"></svg>
      </div>

      <h3 class="v221-section-title">Spatial Collision &amp; Minimum-Focus Clearance Gate</h3>
      <table class="v221-table" aria-label="OpenUSD Spatial Collision and Clearance Checks Table">
        <thead>
          <tr>
            <th>Check ID / Scene</th>
            <th>Prim Pair (Prim A &harr; Prim B)</th>
            <th>Min Clearance vs Required</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody id="v221-usd-checks-tbody">
          {chk_tbody_html}
        </tbody>
      </table>

      <div class="v221-actions-row">
        <button type="button" class="v221-dl-btn" id="btn-dl-production-stage-usda" onclick="downloadProductionStageUSDA()">⤓ production_stage.usda</button>
        <button type="button" class="v221-dl-btn" id="btn-dl-usd-stage-json" onclick="downloadUsdStageJSON()">⤓ usd_stage_manifest.json</button>
        <button type="button" class="v221-dl-btn" id="btn-dl-stage-rigging-md" onclick="downloadStageRiggingReportMD()">⤓ stage_rigging_report.md</button>
      </div>
    </div>
  </div>
</div>
"""

    js_template = """
    // v2.21.0 Location Scout & Solar Planner (PM-FEAT-041) & OpenUSD 3D Stage HUD (PM-FEAT-042)
    const V221_LOCATION_SCOUT_STATE = __SCOUT_JSON__;
    const V221_USD_STAGE_STATE = __USD_JSON__;
    const V221_MOCO_PATHS = __MOCO_PATHS_JSON__;
    const V221_USDA_ASCII = __USDA_ASCII_JSON__;
    window.V221_LOCATION_SCOUT_STATE = V221_LOCATION_SCOUT_STATE;
    window.V221_USD_STAGE_STATE = V221_USD_STAGE_STATE;

    let isLocationScoutHUDOpen = false;
    window.isLocationScoutHUDOpen = false;
    let lastLocationScoutOpener = null;
    let _v221SelectedSolarIdx = 12;

    let isUsdStageHUDOpen = false;
    window.isUsdStageHUDOpen = false;
    let lastUsdStageOpener = null;

    let _v221Initialized = false;

    const _v221CmdLS = { id: 'locationscout', name: 'Location Scout, Solar Ephemeris & Permit Planner', dept: 'Prep', key: '@', fn: 'toggleLocationScoutHUD' };
    const _v221CmdUSD = { id: 'usdstage', name: 'OpenUSD (.usda) 3D Stage & Collision Gate', dept: 'Camera', key: '~', fn: 'toggleUsdStageHUD' };
    if (typeof window.registerHudCommand === 'function') {
      window.registerHudCommand(_v221CmdLS);
      window.registerHudCommand(_v221CmdUSD);
    } else if (typeof V216_HUD_COMMANDS !== 'undefined' && Array.isArray(V216_HUD_COMMANDS)) {
      if (!V216_HUD_COMMANDS.some((c) => c.id === 'locationscout')) {
        V216_HUD_COMMANDS.push(_v221CmdLS);
      }
      if (!V216_HUD_COMMANDS.some((c) => c.id === 'usdstage')) {
        V216_HUD_COMMANDS.push(_v221CmdUSD);
      }
    }

    function _v221ShowToast(msg, type) {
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

    function _v221DownloadBlob(content, mime, filename, toastMsg) {
      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      _v221ShowToast(toastMsg);
    }

    function _v221SvgEl(tag, attrs) {
      const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
      Object.keys(attrs || {}).forEach((k) => el.setAttribute(k, String(attrs[k])));
      return el;
    }

    function _v221TrapFocus(modal, onEscape) {
      if (!modal) return;
      modal.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
          e.stopPropagation();
          onEscape();
          return;
        }
        if (e.key !== 'Tab') return;
        if (typeof _handleModalTabFocusTrap === 'function') {
          if (_handleModalTabFocusTrap(e)) return;
        }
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

    function _updateSolarReadout(pt) {
      const el = document.getElementById('v221-solar-readout');
      if (!el || !pt) return;
      const lbl = pt.hour_label || (String(Math.floor(Number(pt.hour_local || 6))).padStart(2, '0') + ':00');
      el.textContent =
        lbl +
        ' · Elev ' + Number(pt.solar_elevation_deg || 0).toFixed(1) + '°' +
        ' · Az ' + Number(pt.solar_azimuth_deg || 0).toFixed(1) + '°' +
        ' · Shadow ' + Number(pt.shadow_length_ratio || 1).toFixed(2) + 'x' +
        ' · CCT ' + Number(pt.estimated_cct_kelvin || 5600) + 'K' +
        ' · [' + String(pt.suitability || 'daylight_diffused') + ']';
    }

    window.selectV221SolarHour = function(idx) {
      const arc = V221_LOCATION_SCOUT_STATE.hourly_solar_arc || [];
      if (!arc.length) return;
      _v221SelectedSolarIdx = Math.max(0, Math.min(arc.length - 1, Number(idx || 0)));
      renderV221SolarSvg();
      _updateSolarReadout(arc[_v221SelectedSolarIdx]);
    };

    function renderV221SolarSvg() {
      const svg = document.getElementById('v221-solar-svg');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const W = 920;
      const H = 260;
      const padL = 56;
      const padR = 64;
      const padT = 26;
      const padB = 42;
      const plotW = W - padL - padR;
      const plotH = H - padT - padB;

      svg.appendChild(_v221SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));
      svg.appendChild(_v221SvgEl('rect', { x: padL, y: padT, width: plotW, height: plotH, fill: '#0A0F1A', stroke: '#334155', 'stroke-width': 1 }));

      const arc = V221_LOCATION_SCOUT_STATE.hourly_solar_arc || [];
      if (!arc.length) return;
      if (_v221SelectedSolarIdx >= arc.length) _v221SelectedSolarIdx = Math.max(0, arc.length - 2);

      const minElev = -10;
      const maxElev = 80;
      const minCct = 2500;
      const maxCct = 8500;
      const xForIdx = (i) => padL + (i / Math.max(1, arc.length - 1)) * plotW;
      const yForElev = (ev) => padT + plotH - ((Math.max(minElev, Math.min(maxElev, ev)) - minElev) / (maxElev - minElev)) * plotH;
      const yForCct = (k) => padT + plotH - ((Math.max(minCct, Math.min(maxCct, k)) - minCct) / (maxCct - minCct)) * plotH;

      // Golden Hour & Blue Hour highlight bands
      const bandW = plotW / Math.max(1, arc.length - 1);
      arc.forEach((pt, idx) => {
        const st = String(pt.suitability || '');
        const bx = Math.max(padL, xForIdx(idx) - bandW * 0.45);
        const bw = Math.min(padL + plotW - bx, bandW * 0.9);
        if (st === 'optimal_golden_hour') {
          svg.appendChild(_v221SvgEl('rect', { x: bx.toFixed(1), y: padT, width: bw.toFixed(1), height: plotH, fill: '#F59E0B', 'fill-opacity': '0.16' }));
          const tag = _v221SvgEl('text', { x: (bx + bw / 2).toFixed(1), y: padT + 13, fill: '#FDE68A', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'text-anchor': 'middle', 'font-weight': 700 });
          tag.textContent = 'GOLDEN';
          svg.appendChild(tag);
        } else if (st === 'optimal_blue_hour') {
          svg.appendChild(_v221SvgEl('rect', { x: bx.toFixed(1), y: padT, width: bw.toFixed(1), height: plotH, fill: '#38BDF8', 'fill-opacity': '0.15' }));
          const tag = _v221SvgEl('text', { x: (bx + bw / 2).toFixed(1), y: padT + 13, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'text-anchor': 'middle', 'font-weight': 700 });
          tag.textContent = 'BLUE';
          svg.appendChild(tag);
        } else if (st === 'harsh_overhead_flag') {
          svg.appendChild(_v221SvgEl('rect', { x: bx.toFixed(1), y: padT, width: bw.toFixed(1), height: plotH, fill: '#EF4444', 'fill-opacity': '0.09' }));
        }
      });

      // Gridlines & Y labels
      [0, 20, 40, 60, 80].forEach((ev) => {
        const gy = yForElev(ev);
        svg.appendChild(_v221SvgEl('line', {
          x1: padL, y1: gy.toFixed(1), x2: padL + plotW, y2: gy.toFixed(1),
          stroke: ev === 0 ? '#64748B' : '#1E293B', 'stroke-width': ev === 0 ? 1.2 : 1,
          'stroke-dasharray': ev === 0 ? '4,3' : ''
        }));
        const yl = _v221SvgEl('text', { x: padL - 8, y: gy + 3, fill: '#FACC15', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'text-anchor': 'end' });
        yl.textContent = ev + '°';
        svg.appendChild(yl);
      });
      [3000, 5000, 7000].forEach((k) => {
        const gy = yForCct(k);
        const yr = _v221SvgEl('text', { x: padL + plotW + 8, y: gy + 3, fill: '#38BDF8', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5 });
        yr.textContent = k + 'K';
        svg.appendChild(yr);
      });

      // Elevation & CCT Curves
      const elevPts = arc.map((pt, i) => xForIdx(i).toFixed(1) + ',' + yForElev(Number(pt.solar_elevation_deg || 0)).toFixed(1)).join(' ');
      const cctPts = arc.map((pt, i) => xForIdx(i).toFixed(1) + ',' + yForCct(Number(pt.estimated_cct_kelvin || 5600)).toFixed(1)).join(' ');
      svg.appendChild(_v221SvgEl('polyline', { points: cctPts, fill: 'none', stroke: '#38BDF8', 'stroke-width': 2, 'stroke-dasharray': '5,3' }));
      svg.appendChild(_v221SvgEl('polyline', { points: elevPts, fill: 'none', stroke: '#FACC15', 'stroke-width': 2.5 }));

      // Selected hour vertical cursor
      const selX = xForIdx(_v221SelectedSolarIdx);
      svg.appendChild(_v221SvgEl('line', { x1: selX.toFixed(1), y1: padT, x2: selX.toFixed(1), y2: padT + plotH, stroke: '#F8FAFC', 'stroke-width': 1, 'stroke-dasharray': '3,3', 'stroke-opacity': '0.65' }));

      // Clickable 15-point hour markers
      arc.forEach((pt, idx) => {
        const mx = xForIdx(idx);
        const my = yForElev(Number(pt.solar_elevation_deg || 0));
        const cy = yForCct(Number(pt.estimated_cct_kelvin || 5600));
        const isSel = idx === _v221SelectedSolarIdx;
        const lbl = pt.hour_label || _v221FormatHr(pt.hour_local);
        const col = pt.suitability === 'optimal_golden_hour' ? '#F59E0B' : (pt.suitability === 'optimal_blue_hour' ? '#38BDF8' : (pt.suitability === 'harsh_overhead_flag' ? '#EF4444' : '#10B981'));

        svg.appendChild(_v221SvgEl('circle', { cx: mx.toFixed(1), cy: cy.toFixed(1), r: isSel ? 4.5 : 3, fill: '#38BDF8', stroke: '#05070B', 'stroke-width': 1 }));

        const grp = _v221SvgEl('g', {
          role: 'button',
          tabindex: '0',
          'aria-label': lbl + ': Elev ' + Number(pt.solar_elevation_deg || 0).toFixed(1) + ' deg, CCT ' + Number(pt.estimated_cct_kelvin || 5600) + 'K, ' + String(pt.suitability || ''),
          style: 'cursor:pointer;'
        });
        grp.appendChild(_v221SvgEl('circle', { cx: mx.toFixed(1), cy: my.toFixed(1), r: 16, fill: 'transparent' }));
        if (isSel) {
          grp.appendChild(_v221SvgEl('circle', { cx: mx.toFixed(1), cy: my.toFixed(1), r: 9, fill: 'none', stroke: '#F8FAFC', 'stroke-width': 1.8 }));
        }
        grp.appendChild(_v221SvgEl('circle', { cx: mx.toFixed(1), cy: my.toFixed(1), r: isSel ? 5.5 : 4.2, fill: col, stroke: '#F8FAFC', 'stroke-width': 1.2 }));
        grp.addEventListener('click', () => window.selectV221SolarHour(idx));
        grp.addEventListener('keydown', (ev) => {
          if (ev.key === 'Enter' || ev.key === ' ') {
            ev.preventDefault();
            window.selectV221SolarHour(idx);
          }
        });
        svg.appendChild(grp);

        const xl = _v221SvgEl('text', { x: mx.toFixed(1), y: H - 16, fill: isSel ? '#FACC15' : '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'text-anchor': 'middle', 'font-weight': isSel ? 700 : 400 });
        xl.textContent = lbl;
        svg.appendChild(xl);
      });

      // Legend
      const leg = _v221SvgEl('text', { x: padL + 10, y: 16, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5 });
      leg.textContent = '━━ Solar Elevation (°)   - - - Estimated Kelvin CCT (K)   [Amber: Golden Hour | Cyan: Blue Hour]';
      svg.appendChild(leg);
      _updateSolarReadout(arc[_v221SelectedSolarIdx]);
    }

    function _v221FormatHr(h) {
      const hh = String(Math.floor(Number(h || 6))).padStart(2, '0');
      return hh + ':00';
    }

    window.renderV221UsdStageSvg = function() {
      const svg = document.getElementById('v221-usd-stage-svg');
      const selEl = document.getElementById('v221-usd-scene-select');
      const orbitEl = document.getElementById('v221-usd-orbit-slider');
      const readoutEl = document.getElementById('v221-usd-orbit-readout');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const W = 920;
      const H = 320;
      svg.appendChild(_v221SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      const stages = V221_USD_STAGE_STATE.scene_stages || [];
      const activeIdx = selEl ? parseInt(selEl.value || '1', 10) : (stages[0] ? stages[0].scene_index : 1);
      const activeStage = stages.find((s) => Number(s.scene_index) === activeIdx) || stages[0] || { scene_index: 1, focal_length_mm: 35, focus_distance_m: 3.5, horizontal_aperture_mm: 36, f_stop: 2.8 };
      const azDeg = orbitEl ? parseFloat(orbitEl.value || '35') : 35;
      if (readoutEl) {
        readoutEl.textContent = 'Azimuth: ' + Math.round(azDeg) + '° · SC' + String(activeStage.scene_index).padStart(2, '0') + ' · ' + Number(activeStage.focal_length_mm || 35).toFixed(0) + 'mm f/' + Number(activeStage.f_stop || 2.8).toFixed(1);
      }

      const upAxis = String(V221_USD_STAGE_STATE.up_axis || 'Y').toUpperCase();
      const azRad = (azDeg * Math.PI) / 180;
      const pitchRad = 0.44;
      const cx = W * 0.5;
      const cy = H * 0.62;
      const scalePx = 38;

      function proj(usdXyz) {
        const x = Number(usdXyz[0] || 0);
        const elev = upAxis === 'Y' ? Number(usdXyz[1] || 0) : Number(usdXyz[2] || 0);
        const depth = upAxis === 'Y' ? Number(usdXyz[2] || 0) : Number(usdXyz[1] || 0);
        const rx = x * Math.cos(azRad) - depth * Math.sin(azRad);
        const rz = x * Math.sin(azRad) + depth * Math.cos(azRad);
        const sx = cx + rx * scalePx;
        const sy = cy - elev * scalePx * Math.cos(pitchRad) + rz * scalePx * Math.sin(pitchRad);
        return { x: sx, y: sy, zDepth: rz };
      }

      function toUsd(wx, wDepth, wElev) {
        return upAxis === 'Y' ? [wx, wElev, wDepth] : [wx, wDepth, wElev];
      }

      // 3D Stage Floor Grid (-5m to +5m)
      for (let g = -5; g <= 5; g += 1) {
        const a = proj(toUsd(g, -5, 0));
        const b = proj(toUsd(g, 5, 0));
        svg.appendChild(_v221SvgEl('line', { x1: a.x.toFixed(1), y1: a.y.toFixed(1), x2: b.x.toFixed(1), y2: b.y.toFixed(1), stroke: g === 0 ? '#334155' : '#111827', 'stroke-width': g === 0 ? 1.2 : 0.9 }));
        const c = proj(toUsd(-5, g, 0));
        const d = proj(toUsd(5, g, 0));
        svg.appendChild(_v221SvgEl('line', { x1: c.x.toFixed(1), y1: c.y.toFixed(1), x2: d.x.toFixed(1), y2: d.y.toFixed(1), stroke: g === 0 ? '#334155' : '#111827', 'stroke-width': g === 0 ? 1.2 : 0.9 }));
      }

      // Curved LED Volume Mesh Arc
      const ledPrims = (V221_USD_STAGE_STATE.prims || []).filter((p) => String(p.prim_path || '').indexOf('/World/Environment/') === 0);
      const showLed = Boolean(V221_USD_STAGE_STATE.led_volume_included) || ledPrims.length > 0;
      const ledRadius = ledPrims.length ? Math.min(8.5, Math.max(4.5, Number(ledPrims[0].bounding_radius_m || 6.0) * 0.55)) : 5.4;
      const arcBotPts = [];
      const arcTopPts = [];
      for (let step = 0; step <= 18; step++) {
        const theta = (-75 + (150 * step) / 18) * (Math.PI / 180);
        const ax = Math.sin(theta) * ledRadius;
        const az = Math.cos(theta) * ledRadius * 0.72 + 1.2;
        arcBotPts.push(proj(toUsd(ax, az, 0)));
        arcTopPts.push(proj(toUsd(ax, az, 3.2)));
      }
      if (showLed) {
        const polyPts = arcBotPts.map((p) => p.x.toFixed(1) + ',' + p.y.toFixed(1)).concat(arcTopPts.slice().reverse().map((p) => p.x.toFixed(1) + ',' + p.y.toFixed(1))).join(' ');
        svg.appendChild(_v221SvgEl('polygon', { points: polyPts, fill: '#38BDF8', 'fill-opacity': '0.09', stroke: '#0284C7', 'stroke-width': 1.2 }));
        for (let s = 0; s < arcBotPts.length; s += 3) {
          svg.appendChild(_v221SvgEl('line', { x1: arcBotPts[s].x.toFixed(1), y1: arcBotPts[s].y.toFixed(1), x2: arcTopPts[s].x.toFixed(1), y2: arcTopPts[s].y.toFixed(1), stroke: '#0EA5E9', 'stroke-width': 0.8, 'stroke-opacity': '0.45' }));
        }
        const ledLblPt = arcTopPts[Math.floor(arcTopPts.length / 2)];
        const ledTxt = _v221SvgEl('text', { x: ledLblPt.x.toFixed(1), y: (ledLblPt.y - 6).toFixed(1), fill: '#7DD3FC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'text-anchor': 'middle' });
        ledTxt.textContent = 'LED_Volume_Wall (Mesh)';
        svg.appendChild(ledTxt);
      }

      // Scene prims
      const scTag = 'SC' + String(activeStage.scene_index).padStart(2, '0');
      const scPrefix = '/World/Scenes/' + scTag + '/';
      const allPrims = V221_USD_STAGE_STATE.prims || [];
      const scenePrims = allPrims.filter((p) => String(p.prim_path || '').indexOf(scPrefix) === 0);

      // MoCo Trajectory Spline
      const mocoPts = (V221_MOCO_PATHS && V221_MOCO_PATHS[String(activeStage.scene_index)]) || [];
      if (mocoPts.length >= 2) {
        const mocoPoly = mocoPts.map((m) => {
          const p = proj(m.xyz || [0, 1.5, -3.5]);
          return p.x.toFixed(1) + ',' + p.y.toFixed(1);
        }).join(' ');
        svg.appendChild(_v221SvgEl('polyline', { points: mocoPoly, fill: 'none', stroke: '#A855F7', 'stroke-width': 2.2, 'stroke-dasharray': '5,3' }));
        mocoPts.forEach((m) => {
          const p = proj(m.xyz || [0, 1.5, -3.5]);
          svg.appendChild(_v221SvgEl('circle', { cx: p.x.toFixed(1), cy: p.y.toFixed(1), r: 3.5, fill: '#C084FC', stroke: '#F8FAFC', 'stroke-width': 0.9 }));
        });
      }

      // UsdGeomCapsule Actors & UsdLux Lights
      scenePrims.forEach((prim) => {
        const pType = String(prim.prim_type || '');
        const pPath = String(prim.prim_path || '');
        const shortName = pPath.split('/').pop() || pType;
        const xyz = prim.translate_xyz || [0, 0, 0];
        const basePt = proj(xyz);

        if (pType === 'Capsule') {
          const floorXyz = upAxis === 'Y' ? [xyz[0], 0, xyz[2]] : [xyz[0], xyz[1], 0];
          const topXyz = upAxis === 'Y' ? [xyz[0], Number(xyz[1] || 0.85) + 0.85, xyz[2]] : [xyz[0], xyz[1], Number(xyz[2] || 0.85) + 0.85];
          const fp = proj(floorXyz);
          const tp = proj(topXyz);
          svg.appendChild(_v221SvgEl('ellipse', { cx: fp.x.toFixed(1), cy: fp.y.toFixed(1), rx: 14, ry: 7, fill: '#10B981', 'fill-opacity': '0.22', stroke: '#10B981', 'stroke-width': 1.2 }));
          svg.appendChild(_v221SvgEl('line', { x1: fp.x.toFixed(1), y1: fp.y.toFixed(1), x2: tp.x.toFixed(1), y2: tp.y.toFixed(1), stroke: '#34D399', 'stroke-width': 6, 'stroke-linecap': 'round' }));
          const lbl = _v221SvgEl('text', { x: tp.x.toFixed(1), y: (tp.y - 9).toFixed(1), fill: '#A7F3D0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'text-anchor': 'middle' });
          lbl.textContent = shortName + ' (Capsule)';
          svg.appendChild(lbl);
        } else if (pType === 'RectLight' || pType === 'DomeLight') {
          const originPt = proj(toUsd(0, 0, 1.1));
          svg.appendChild(_v221SvgEl('line', { x1: basePt.x.toFixed(1), y1: basePt.y.toFixed(1), x2: originPt.x.toFixed(1), y2: originPt.y.toFixed(1), stroke: '#F59E0B', 'stroke-width': 1, 'stroke-dasharray': '3,3', 'stroke-opacity': '0.55' }));
          const diamond = basePt.x.toFixed(1) + ',' + (basePt.y - 7).toFixed(1) + ' ' + (basePt.x + 7).toFixed(1) + ',' + basePt.y.toFixed(1) + ' ' + basePt.x.toFixed(1) + ',' + (basePt.y + 7).toFixed(1) + ' ' + (basePt.x - 7).toFixed(1) + ',' + basePt.y.toFixed(1);
          svg.appendChild(_v221SvgEl('polygon', { points: diamond, fill: '#FACC15', stroke: '#F8FAFC', 'stroke-width': 1 }));
          const lbl = _v221SvgEl('text', { x: basePt.x.toFixed(1), y: (basePt.y - 10).toFixed(1), fill: '#FDE68A', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9, 'text-anchor': 'middle' });
          lbl.textContent = shortName + ' (UsdLux)';
          svg.appendChild(lbl);
        }
      });

      // Camera_Main Frustum Pyramid
      const camPrim = scenePrims.find((p) => String(p.prim_type || '') === 'Camera') || { translate_xyz: toUsd(0, -3.5, 1.55) };
      const cXyz = camPrim.translate_xyz || toUsd(0, -3.5, 1.55);
      const camPt = proj(cXyz);
      const cxRaw = Number(cXyz[0] || 0);
      const cElev = upAxis === 'Y' ? Number(cXyz[1] || 1.55) : Number(cXyz[2] || 1.55);
      const cDepth = upAxis === 'Y' ? Number(cXyz[2] || -3.5) : Number(cXyz[1] || -3.5);
      const tgtDepth = 0.0;
      const dx = -cxRaw;
      const dz = tgtDepth - cDepth;
      const dist = Math.max(0.5, Math.hypot(dx, dz));
      const ux = dx / dist;
      const uz = dz / dist;
      const px = -uz;
      const pz = ux;
      const fDist = Math.min(3.4, dist * 0.85);
      const halfW = (Number(activeStage.horizontal_aperture_mm || 36) / (2 * Math.max(12, Number(activeStage.focal_length_mm || 35)))) * fDist;
      const halfH = halfW * 0.56;
      const fcX = cxRaw + ux * fDist;
      const fcZ = cDepth + uz * fDist;
      const c1 = proj(toUsd(fcX + px * halfW, fcZ + pz * halfW, cElev + halfH));
      const c2 = proj(toUsd(fcX - px * halfW, fcZ - pz * halfW, cElev + halfH));
      const c3 = proj(toUsd(fcX - px * halfW, fcZ - pz * halfW, Math.max(0.1, cElev - halfH)));
      const c4 = proj(toUsd(fcX + px * halfW, fcZ + pz * halfW, Math.max(0.1, cElev - halfH)));

      svg.appendChild(_v221SvgEl('polygon', {
        points: c1.x.toFixed(1) + ',' + c1.y.toFixed(1) + ' ' + c2.x.toFixed(1) + ',' + c2.y.toFixed(1) + ' ' + c3.x.toFixed(1) + ',' + c3.y.toFixed(1) + ' ' + c4.x.toFixed(1) + ',' + c4.y.toFixed(1),
        fill: '#38BDF8', 'fill-opacity': '0.12', stroke: '#38BDF8', 'stroke-width': 1.3
      }));
      [c1, c2, c3, c4].forEach((corner) => {
        svg.appendChild(_v221SvgEl('line', { x1: camPt.x.toFixed(1), y1: camPt.y.toFixed(1), x2: corner.x.toFixed(1), y2: corner.y.toFixed(1), stroke: '#38BDF8', 'stroke-width': 1.2, 'stroke-opacity': '0.8' }));
      });
      svg.appendChild(_v221SvgEl('rect', { x: (camPt.x - 7).toFixed(1), y: (camPt.y - 5).toFixed(1), width: 14, height: 10, rx: 2, fill: '#38BDF8', stroke: '#F8FAFC', 'stroke-width': 1.4 }));
      const camLbl = _v221SvgEl('text', { x: camPt.x.toFixed(1), y: (camPt.y + 18).toFixed(1), fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10, 'text-anchor': 'middle', 'font-weight': 700 });
      camLbl.textContent = '/World/Camera_Main';
      svg.appendChild(camLbl);

      // Spatial Collision Check Line Overlay for active scene
      const checks = (V221_USD_STAGE_STATE.collision_checks || []).filter((chk) => Number(chk.scene_index) === Number(activeStage.scene_index));
      checks.forEach((chk) => {
        const pa = allPrims.find((p) => p.prim_path === chk.prim_a_path);
        const pb = allPrims.find((p) => p.prim_path === chk.prim_b_path);
        if (!pa || !pb) return;
        const p1 = proj(pa.translate_xyz || [0, 0, 0]);
        const p2 = proj(pb.translate_xyz || [0, 0, 0]);
        const stCol = chk.status === 'clear' ? '#10B981' : (chk.status === 'tight_focus_margin' ? '#F59E0B' : '#EF4444');
        svg.appendChild(_v221SvgEl('line', { x1: p1.x.toFixed(1), y1: p1.y.toFixed(1), x2: p2.x.toFixed(1), y2: p2.y.toFixed(1), stroke: stCol, 'stroke-width': 1.5, 'stroke-dasharray': '4,2' }));
      });

      const leg = _v221SvgEl('text', { x: 16, y: 20, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5 });
      leg.textContent = 'Cyan: Camera Frustum · Purple: MoCo Spline · Amber: UsdLux Lights · Green: UsdGeomCapsule · Blue Arc: LED Volume';
      svg.appendChild(leg);
    };

    window.toggleLocationScoutHUD = function(forceState) {
      const modal = document.getElementById('locationScoutModal');
      const btn = document.getElementById('btn-location-scout');
      if (!modal) return;
      const shouldOpen = forceState !== undefined ? Boolean(forceState) : !isLocationScoutHUDOpen;
      if (!shouldOpen && !isLocationScoutHUDOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('locationscout');
        if (isUsdStageHUDOpen) window.toggleUsdStageHUD(false);
      }
      isLocationScoutHUDOpen = shouldOpen;
      window.isLocationScoutHUDOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastLocationScoutOpener = openerEl;
        modal.style.display = 'flex';
        renderV221SolarSvg();
        const closeBtn = document.getElementById('locationScoutCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v221ShowToast('📍 Location Scout & Solar Planner: ACTIVE [@]');
      } else {
        modal.style.display = 'none';
        if (lastLocationScoutOpener && typeof lastLocationScoutOpener.focus === 'function') lastLocationScoutOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.toggleUsdStageHUD = function(forceState) {
      const modal = document.getElementById('usdStageModal');
      const btn = document.getElementById('btn-usd-stage');
      if (!modal) return;
      const shouldOpen = forceState !== undefined ? Boolean(forceState) : !isUsdStageHUDOpen;
      if (!shouldOpen && !isUsdStageHUDOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('usdstage');
        if (isLocationScoutHUDOpen) window.toggleLocationScoutHUD(false);
      }
      isUsdStageHUDOpen = shouldOpen;
      window.isUsdStageHUDOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastUsdStageOpener = openerEl;
        modal.style.display = 'flex';
        window.renderV221UsdStageSvg();
        const closeBtn = document.getElementById('usdStageCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v221ShowToast('🧊 OpenUSD 3D Stage & Collision Gate: ACTIVE [~]');
      } else {
        modal.style.display = 'none';
        if (lastUsdStageOpener && typeof lastUsdStageOpener.focus === 'function') lastUsdStageOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    function _csvCellV221(val) {
      const s = String(val == null ? '' : val);
      return '"' + s.replace(/"/g, '""') + '"';
    }

    window.downloadLocationScoutJSON = function() {
      _v221DownloadBlob(
        JSON.stringify(V221_LOCATION_SCOUT_STATE, null, 2),
        'application/json;charset=utf-8;',
        'location_scout_manifest.json',
        'Downloaded location_scout_manifest.json'
      );
    };

    window.downloadSolarShootWindowsCSV = function() {
      const rows = [['Hour_Local', 'Hour_Label', 'Solar_Elevation_Deg', 'Solar_Azimuth_Deg', 'Shadow_Length_Ratio', 'Estimated_CCT_Kelvin', 'Suitability']];
      (V221_LOCATION_SCOUT_STATE.hourly_solar_arc || []).forEach((pt) => {
        rows.push([
          pt.hour_local,
          pt.hour_label || _v221FormatHr(pt.hour_local),
          pt.solar_elevation_deg,
          pt.solar_azimuth_deg,
          pt.shadow_length_ratio,
          pt.estimated_cct_kelvin,
          pt.suitability
        ]);
      });
      const csvText = rows.map((r) => r.map(_csvCellV221).join(',')).join('\\n') + '\\n';
      _v221DownloadBlob(csvText, 'text/csv;charset=utf-8;', 'solar_shoot_windows.csv', 'Downloaded solar_shoot_windows.csv');
    };

    window.downloadTechScoutReportMD = function() {
      const st = V221_LOCATION_SCOUT_STATE;
      const lines = [
        '# Technical Location Scout Report — ' + String(st.project_title || 'Omni Production'),
        '',
        '- **Location**: `' + String(st.location_name || '') + '` (' + Number(st.latitude || 0).toFixed(4) + ', ' + Number(st.longitude || 0).toFixed(4) + ')',
        '- **Environment Class**: `' + String(st.environment_class || '') + '`',
        '- **Permit Tier**: `' + String(st.permit_tier || '') + '` (' + Number(st.permit_lead_days || 0) + ' days lead)',
        '- **Power**: Peak `' + Number(st.peak_power_kw || 0).toFixed(1) + ' kW` · Recommended Generator `' + Number(st.recommended_generator_kva || 0).toFixed(0) + ' kVA`',
        '- **Acoustic Ceiling**: `' + Number(st.acoustic_ceiling_dba || 40).toFixed(1) + ' dBA` (Max `' + Number(st.max_ambient_noise_dba || 35).toFixed(1) + ' dBA`)',
        '- **Weather Cover-Set Ready**: `' + (st.weather_cover_set_ready ? 'Yes' : 'No') + '`',
        '',
        '## Per-Scene Feasibility Matrix',
        '| Scene | Tag | Call Window | Target CCT | Ambient dBA | Power kW | 3-Ph Amps | Contingency |',
        '|---:|---|---|---:|---:|---:|---:|---|'
      ];
      (st.scene_feasibilities || []).forEach((s) => {
        lines.push(
          '| SC' + String(s.scene_index).padStart(2, '0') + ' | `' + s.int_ext_tag + '` | `' + s.recommended_call_window + '` | ' +
          s.target_solar_kelvin + 'K | ' + Number(s.ambient_noise_dba || 0).toFixed(1) + ' | ' +
          Number(s.estimated_power_kw || 0).toFixed(1) + ' | ' + Number(s.recommended_breaker_amps_3ph || 0).toFixed(1) + 'A | ' +
          String(s.cover_set_contingency || '') + ' |'
        );
      });
      _v221DownloadBlob(lines.join('\\n') + '\\n', 'text/markdown;charset=utf-8;', 'tech_scout_report.md', 'Downloaded tech_scout_report.md');
    };

    window.downloadProductionStageUSDA = function() {
      _v221DownloadBlob(
        String(V221_USDA_ASCII || '#usda 1.0\\n(\\n    defaultPrim = "World"\\n)\\n'),
        'text/plain;charset=utf-8;',
        'production_stage.usda',
        'Downloaded production_stage.usda'
      );
    };

    window.downloadUsdStageJSON = function() {
      _v221DownloadBlob(
        JSON.stringify(V221_USD_STAGE_STATE, null, 2),
        'application/json;charset=utf-8;',
        'usd_stage_manifest.json',
        'Downloaded usd_stage_manifest.json'
      );
    };

    window.downloadStageRiggingReportMD = function() {
      const u = V221_USD_STAGE_STATE;
      const lines = [
        '# OpenUSD 3D Pre-Vis Stage & Spatial Collision Report — ' + String(u.project_title || 'Omni Production'),
        '',
        '- **USD Spec**: `#usda ' + String(u.usd_version || '1.0') + '` (`upAxis=' + String(u.up_axis || 'Y') + '`, `metersPerUnit=' + Number(u.meters_per_unit || 1.0) + '`, `fps=' + Number(u.fps || 24.0) + '`)',
        '- **Total Prims**: `' + Number(u.total_prims_count || 0) + '`',
        '- **Min Stage Clearance**: `' + Number(u.min_stage_clearance_m || 0).toFixed(3) + ' m`',
        '- **Collision Violations**: `' + Number(u.collision_violations_count || 0) + '`',
        '- **Spatial Gate**: `' + (u.spatial_gate_passed ? 'PASSED' : 'FAILED') + '`',
        '',
        '## Spatial Collision Checks',
        '| Check ID | Scene | Prim A | Prim B | Measured | Required | Status |',
        '|---|---:|---|---|---:|---:|---|'
      ];
      (u.collision_checks || []).forEach((chk) => {
        lines.push(
          '| `' + chk.check_id + '` | SC' + String(chk.scene_index).padStart(2, '0') + ' | `' + chk.prim_a_path + '` | `' + chk.prim_b_path + '` | ' +
          Number(chk.min_clearance_m || 0).toFixed(2) + 'm | ' + Number(chk.required_clearance_m || 0).toFixed(2) + 'm | `' + chk.status + '` |'
        );
      });
      _v221DownloadBlob(lines.join('\\n') + '\\n', 'text/markdown;charset=utf-8;', 'stage_rigging_report.md', 'Downloaded stage_rigging_report.md');
    };

    window.initV221HUDs = function() {
      if (_v221Initialized) return;
      _v221Initialized = true;
      const locModal = document.getElementById('locationScoutModal');
      const usdModal = document.getElementById('usdStageModal');
      _v221TrapFocus(locModal, () => toggleLocationScoutHUD(false));
      _v221TrapFocus(usdModal, () => toggleUsdStageHUD(false));
      if (locModal) {
        locModal.addEventListener('click', (e) => {
          if (e.target === locModal) toggleLocationScoutHUD(false);
        });
      }
      if (usdModal) {
        usdModal.addEventListener('click', (e) => {
          if (e.target === usdModal) toggleUsdStageHUD(false);
        });
      }
      if (typeof window.registerHudModal === 'function') {
        window.registerHudModal({
          id: 'locationscout',
          toggleFn: window.toggleLocationScoutHUD,
          closeFn: () => window.toggleLocationScoutHUD(false),
          isOpenFn: () => Boolean(window.isLocationScoutHUDOpen)
        });
        window.registerHudModal({
          id: 'usdstage',
          toggleFn: window.toggleUsdStageHUD,
          closeFn: () => window.toggleUsdStageHUD(false),
          isOpenFn: () => Boolean(window.isUsdStageHUDOpen)
        });
      }
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = Number(evt && typeof evt === 'object' ? evt.sceneIndex : evt);
        if (!sIdx || Number.isNaN(sIdx)) return;
        if (isUsdStageHUDOpen) {
          const selEl = document.getElementById('v221-usd-scene-select');
          if (selEl && Array.from(selEl.options).some((o) => o.value === String(sIdx)) && selEl.value !== String(sIdx)) {
            selEl.value = String(sIdx);
            if (typeof window.renderV221UsdStageSvg === 'function') window.renderV221UsdStageSvg();
          }
        }
        if (isLocationScoutHUDOpen) {
          document.querySelectorAll('#v221-location-tbody tr[data-v221-scene]').forEach((tr) => {
            const match = Number(tr.getAttribute('data-v221-scene')) === sIdx;
            tr.style.outline = match ? '1px solid #00F0FF' : '';
            tr.style.background = match ? 'rgba(0, 240, 255, 0.10)' : '';
          });
        }
      });
      renderV221SolarSvg();
      window.renderV221UsdStageSvg();
    };

    document.addEventListener('DOMContentLoaded', () => {
      if (typeof initV221HUDs === 'function') initV221HUDs();
    });
    """

    js_str = (
        js_template
        .replace("__SCOUT_JSON__", scout_json)
        .replace("__USD_JSON__", usd_json)
        .replace("__MOCO_PATHS_JSON__", moco_paths_json)
        .replace("__USDA_ASCII_JSON__", usda_ascii_json)
    )

    return {
        "css": css_str,
        "html": html_str,
        "js": js_str,
    }


__all__ = [
    "synthesize_v221_location_scout_state",
    "synthesize_v221_usd_stage_state",
    "build_v221_hud_bundle",
]
