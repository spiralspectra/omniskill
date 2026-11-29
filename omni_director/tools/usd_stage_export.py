"""ASWF OpenUSD (.usda) 3D Pre-Vis Stage Graph & Spatial Collision Gate (PM-FEAT-042).

Compiles camera optics, 6-DOF MoCo trajectory keyframes, overhead blocking entities,
calibrated lighting fixtures, and Virtual Production LED volume geometry into an
industry-standard ASWF OpenUSD (#usda 1.0) stage graph with deterministic 3D
Euclidean clearance & collision checks.
"""

from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    MasterProductionBible,
    MasterUsdStageManifest,
    ScenePromptSpec,
    SceneUsdStageSpec,
    SpatialClearanceStatusEnum,
    SpatialCollisionCheckSpec,
    UsdPrimTransformSpec,
    UsdUpAxisEnum,
)
from omni_director.tools.optical_lens import get_sensor_dimensions

_FALLBACK_DOMAIN_USD_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "up_axis": "Y",
        "min_camera_subject_m": 1.8,
        "min_camera_led_m": 2.5,
        "min_moco_light_m": 1.0,
        "default_camera_distance_m": 4.5,
        "default_focal_length_mm": 35.0,
        "default_f_stop": 2.8,
        "default_sensor_width_mm": 36.70,
    },
    "culinary_asmr": {
        "up_axis": "Y",
        "min_camera_subject_m": 0.35,
        "min_camera_led_m": 2.0,
        "min_moco_light_m": 0.75,
        "default_camera_distance_m": 1.6,
        "default_focal_length_mm": 85.0,
        "default_f_stop": 2.8,
        "default_sensor_width_mm": 36.00,
    },
    "luxury_fashion": {
        "up_axis": "Y",
        "min_camera_subject_m": 1.2,
        "min_camera_led_m": 2.5,
        "min_moco_light_m": 1.0,
        "default_camera_distance_m": 3.2,
        "default_focal_length_mm": 50.0,
        "default_f_stop": 2.0,
        "default_sensor_width_mm": 36.00,
    },
    "kinetic_action": {
        "up_axis": "Y",
        "min_camera_subject_m": 1.5,
        "min_camera_led_m": 2.5,
        "min_moco_light_m": 1.0,
        "default_camera_distance_m": 3.8,
        "default_focal_length_mm": 28.0,
        "default_f_stop": 2.8,
        "default_sensor_width_mm": 24.89,
    },
    "tech_hardware": {
        "up_axis": "Y",
        "min_camera_subject_m": 0.45,
        "min_camera_led_m": 2.0,
        "min_moco_light_m": 0.85,
        "default_camera_distance_m": 2.0,
        "default_focal_length_mm": 65.0,
        "default_f_stop": 4.0,
        "default_sensor_width_mm": 36.00,
    },
    "architectural_sanctuary": {
        "up_axis": "Y",
        "min_camera_subject_m": 2.0,
        "min_camera_led_m": 2.5,
        "min_moco_light_m": 1.0,
        "default_camera_distance_m": 4.0,
        "default_focal_length_mm": 24.0,
        "default_f_stop": 4.0,
        "default_sensor_width_mm": 36.70,
    },
}


def _resolve_domain_usd_profile(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    if domain_profile:
        merged = dict(_FALLBACK_DOMAIN_USD_PROFILES["architectural_sanctuary"])
        merged.update(domain_profile)
        return merged

    raw_arch = str(getattr(bible, "domain_archetype", "") or "architectural_sanctuary").strip().lower()
    if hasattr(getattr(bible, "domain_archetype", None), "value"):
        raw_arch = str(bible.domain_archetype.value).strip().lower()

    try:
        from omni_director.presets import get_domain_usd_stage_profile  # type: ignore

        resolved = get_domain_usd_stage_profile(raw_arch)
        if isinstance(resolved, dict) and resolved:
            merged = dict(_FALLBACK_DOMAIN_USD_PROFILES.get(raw_arch, _FALLBACK_DOMAIN_USD_PROFILES["architectural_sanctuary"]))
            merged.update(resolved)
            return merged
    except (ImportError, AttributeError):
        pass

    return dict(_FALLBACK_DOMAIN_USD_PROFILES.get(raw_arch, _FALLBACK_DOMAIN_USD_PROFILES["architectural_sanctuary"]))


def _sanitize_prim_name(name: str, fallback: str = "Prim") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", str(name or "").strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if not cleaned:
        return fallback
    if cleaned[0].isdigit():
        cleaned = f"P_{cleaned}"
    return cleaned


def _unique_prim_name(name: str, fallback: str, used_prim_names: set[str]) -> str:
    base = _sanitize_prim_name(name, fallback)
    candidate = base
    suffix = 2
    while candidate in used_prim_names:
        candidate = f"{base}_{suffix}"
        suffix += 1
    used_prim_names.add(candidate)
    return candidate


def _to_usd_coords(
    x_m: float,
    depth_y_m: float,
    elev_z_m: float,
    up_axis: UsdUpAxisEnum,
) -> Tuple[float, float, float]:
    """Converts stage coordinates (X lateral, Y depth, Z elevation) into USD stage space."""
    if up_axis == UsdUpAxisEnum.Z:
        return (round(float(x_m), 4), round(float(depth_y_m), 4), round(float(elev_z_m), 4))
    return (round(float(x_m), 4), round(float(elev_z_m), 4), round(float(depth_y_m), 4))


def _dist_3d(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def _classify_clearance(
    clearance_m: float,
    required_m: float,
) -> SpatialClearanceStatusEnum:
    if clearance_m < required_m:
        return SpatialClearanceStatusEnum.COLLISION_VIOLATION
    if clearance_m < required_m * 1.15:
        return SpatialClearanceStatusEnum.TIGHT_FOCUS_MARGIN
    return SpatialClearanceStatusEnum.CLEAR


def _fixture_stage_coords(role_val: str, distance_m: float, idx: int) -> Tuple[float, float, float]:
    """Deterministically places a lighting fixture in 3D stage space (x, depth_y, elev_z)."""
    r = max(1.0, float(distance_m))
    role = role_val.lower()
    if "overhead" in role:
        return (0.0, 0.0, max(3.5, r))
    if "key" in role:
        ang = math.radians(35.0)
        return (r * math.sin(ang), -r * math.cos(ang), 2.8)
    if "fill" in role:
        ang = math.radians(-42.0)
        return (r * math.sin(ang), -r * math.cos(ang), 2.4)
    if "rim" in role or "kicker" in role:
        ang = math.radians(155.0 if "rim" in role else -150.0)
        return (r * math.sin(ang), -r * math.cos(ang), 3.0)
    if "practical" in role:
        return (1.6 + 0.5 * idx, 1.4, 1.5)
    ang = math.radians(25.0 * (idx + 1))
    return (r * math.sin(ang), -r * math.cos(ang), 2.6)


def format_usd_stage_token(scene_spec: SceneUsdStageSpec) -> str:
    """Formats the machine telemetry token for PM-FEAT-042 OpenUSD 3D Pre-Vis Stage."""
    scene_prims = 1 + int(scene_spec.light_prim_count) + int(scene_spec.actor_prim_count)
    clearance_val = (
        scene_spec.clearance_status.value
        if hasattr(scene_spec.clearance_status, "value")
        else str(scene_spec.clearance_status)
    )
    return (
        f"[USD-STAGE: SC{scene_spec.scene_index:02d} | prims={scene_prims} | "
        f"f={scene_spec.focal_length_mm:.1f}mm | min_dist={scene_spec.min_subject_distance_m:.2f}m | "
        f"clearance={clearance_val}]"
    )


def _compute_camera_keyframes(
    scene: ScenePromptSpec,
    bible: MasterProductionBible,
    profile: Dict[str, Any],
    fps: float,
    up_axis: UsdUpAxisEnum,
) -> List[Tuple[int, Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]]:
    """Returns list of (frame, usd_xyz, rot_deg_xyz, raw_stage_xyz) camera keyframes."""
    moco = (
        getattr(scene, "moco_rig", None)
        or (getattr(scene.craft_camera, "moco_rig", None) if getattr(scene, "craft_camera", None) else None)
        or getattr(bible, "master_moco_rig", None)
    )
    blocking = getattr(scene, "blocking_spec", None)

    keyframes: List[Tuple[int, Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]] = []
    if moco is not None and getattr(moco, "waypoints", None):
        kf_by_frame: Dict[int, Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]] = {}
        for wp in moco.waypoints:
            frame = int(round(float(wp.timecode_sec) * fps))
            raw = (float(wp.x_meters), float(wp.y_meters), float(wp.z_meters))
            usd_xyz = _to_usd_coords(raw[0], raw[1], raw[2], up_axis)
            rot = (round(float(wp.pitch_deg), 3), round(float(wp.yaw_deg), 3), round(float(wp.roll_deg), 3))
            kf_by_frame[frame] = (usd_xyz, rot, raw)
        keyframes = [(f, u, r, raw) for f, (u, r, raw) in sorted(kf_by_frame.items())]
        return keyframes

    if blocking is not None and getattr(blocking, "camera", None) is not None:
        cam = blocking.camera
        raw = (float(cam.x_meters), float(cam.y_meters), float(cam.height_meters))
        usd_xyz = _to_usd_coords(raw[0], raw[1], raw[2], up_axis)
        rot = (0.0, round(float(cam.aim_azimuth_deg), 3), 0.0)
        keyframes.append((0, usd_xyz, rot, raw))
        return keyframes

    default_dist = float(profile.get("default_camera_distance_m", 3.5))
    raw = (0.0, -default_dist, 1.55)
    usd_xyz = _to_usd_coords(raw[0], raw[1], raw[2], up_axis)
    keyframes.append((0, usd_xyz, (0.0, 0.0, 0.0), raw))
    return keyframes


def _build_stage_internals(
    bible: MasterProductionBible,
    fps: float = 24.0,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Tuple[
    MasterUsdStageManifest,
    Dict[str, List[Tuple[int, Tuple[float, float, float], Tuple[float, float, float]]]],
    Dict[str, Dict[str, Any]],
]:
    """Builds the MasterUsdStageManifest along with camera timeSamples & light/mesh metadata for USDA export."""
    profile = _resolve_domain_usd_profile(bible, domain_profile)
    up_axis = (
        UsdUpAxisEnum.Z
        if str(profile.get("up_axis", "Y")).strip().upper() == "Z"
        else UsdUpAxisEnum.Y
    )

    min_cam_subj_req = float(profile.get("min_camera_subject_m", 1.2))
    min_cam_led_req = float(profile.get("min_camera_led_m", 2.5))
    min_moco_light_req = float(profile.get("min_moco_light_m", 1.0))

    prims: List[UsdPrimTransformSpec] = [
        UsdPrimTransformSpec(
            prim_path="/World",
            prim_type="Xform",
            translate_xyz=(0.0, 0.0, 0.0),
            bounding_radius_m=0.0,
        ),
        UsdPrimTransformSpec(
            prim_path="/World/Environment",
            prim_type="Xform",
            translate_xyz=(0.0, 0.0, 0.0),
            bounding_radius_m=0.0,
        ),
        UsdPrimTransformSpec(
            prim_path="/World/Scenes",
            prim_type="Xform",
            translate_xyz=(0.0, 0.0, 0.0),
            bounding_radius_m=0.0,
        ),
    ]

    camera_samples: Dict[str, List[Tuple[int, Tuple[float, float, float], Tuple[float, float, float]]]] = {}
    prim_meta: Dict[str, Dict[str, Any]] = {}

    master_vp = getattr(bible, "virtual_production", None)
    scenes = list(getattr(bible, "scenes", None) or [])
    any_vp = master_vp or next((getattr(s, "virtual_production", None) for s in scenes if getattr(s, "virtual_production", None) is not None), None)

    led_volume_included = any_vp is not None
    led_wall_radius_m = 12.0
    led_wall_z_m = 8.0
    led_wall_height_m = 6.5

    if any_vp is not None:
        led_geom = getattr(any_vp, "led_wall", None)
        diam = float(getattr(led_geom, "diameter_meters", 24.0) or 24.0)
        led_wall_radius_m = diam * 0.5
        led_wall_height_m = float(getattr(led_geom, "height_meters", 6.5) or 6.5)
        depth_planes = getattr(any_vp, "parallax_depth_planes", None) or {}
        led_wall_z_m = float(depth_planes.get("led_wall_m", led_wall_radius_m))
        wall_path = "/World/Environment/LED_Volume_Wall"
        prims.append(
            UsdPrimTransformSpec(
                prim_path=wall_path,
                prim_type="Mesh",
                translate_xyz=_to_usd_coords(0.0, led_wall_z_m, led_wall_height_m * 0.5, up_axis),
                bounding_radius_m=round(led_wall_radius_m, 3),
            )
        )
        prim_meta[wall_path] = {
            "diameter_m": diam,
            "height_m": led_wall_height_m,
            "led_wall_m": led_wall_z_m,
            "stage_name": str(getattr(any_vp, "stage_name", "StageCraft Volume Alpha")),
        }
        if bool(getattr(led_geom, "has_ceiling_led", False)):
            ceil_path = "/World/Environment/LED_Volume_Ceiling"
            prims.append(
                UsdPrimTransformSpec(
                    prim_path=ceil_path,
                    prim_type="Mesh",
                    translate_xyz=_to_usd_coords(0.0, 0.0, led_wall_height_m, up_axis),
                    bounding_radius_m=round(led_wall_radius_m * 0.85, 3),
                )
            )
            prim_meta[ceil_path] = {"diameter_m": diam * 0.85, "height_m": 0.2}

    scene_stages: List[SceneUsdStageSpec] = []
    collision_checks: List[SpatialCollisionCheckSpec] = []
    check_counter = 1

    for scene in scenes:
        sc_idx = int(getattr(scene, "scene_index", 1) or 1)
        sc_title = str(getattr(scene, "scene_title", f"Scene {sc_idx}") or f"Scene {sc_idx}")
        sc_root = f"/World/Scenes/SC{sc_idx:02d}"
        prims.append(
            UsdPrimTransformSpec(
                prim_path=sc_root,
                prim_type="Xform",
                translate_xyz=(0.0, 0.0, 0.0),
                bounding_radius_m=0.0,
            )
        )

        # Optics resolution
        craft_cam = getattr(scene, "craft_camera", None)
        lens = (
            getattr(scene, "optical_lens", None)
            or (getattr(craft_cam, "optical_lens", None) if craft_cam is not None else None)
            or getattr(bible, "master_lens_package", None)
        )
        focal_mm = float(
            getattr(lens, "focal_length_mm", None)
            or getattr(craft_cam, "focal_length_mm", None)
            or profile.get("default_focal_length_mm", 35.0)
        )
        if lens is not None and getattr(lens, "sensor_format", None) is not None:
            horiz_ap_mm = float(get_sensor_dimensions(lens.sensor_format)[0])
        else:
            horiz_ap_mm = float(profile.get("default_sensor_width_mm", 36.0))
        f_stop = float(
            getattr(lens, "aperture_t_stop", None)
            or profile.get("default_f_stop", 2.8)
        )

        # Camera keyframes
        cam_kfs = _compute_camera_keyframes(scene, bible, profile, fps=fps, up_axis=up_axis)
        cam_path = f"{sc_root}/Camera_Main"
        first_kf = cam_kfs[0]
        prims.append(
            UsdPrimTransformSpec(
                prim_path=cam_path,
                prim_type="Camera",
                translate_xyz=first_kf[1],
                rotate_xyz_deg=first_kf[2],
                bounding_radius_m=0.35,
            )
        )
        camera_samples[cam_path] = [(f, u, r) for f, u, r, _ in cam_kfs]

        # Subject / Actor prims
        subjects_root = f"{sc_root}/Subjects"
        prims.append(
            UsdPrimTransformSpec(
                prim_path=subjects_root,
                prim_type="Xform",
                translate_xyz=(0.0, 0.0, 0.0),
                bounding_radius_m=0.0,
            )
        )
        blocking = getattr(scene, "blocking_spec", None)
        entities = list(getattr(blocking, "entities", None) or []) if blocking is not None else []
        actor_prims: List[Tuple[str, Tuple[float, float, float], float]] = []
        used_prim_names: set[str] = set()

        if entities:
            for e_idx, ent in enumerate(entities):
                eid = _unique_prim_name(
                    getattr(ent, "entity_id", f"Subject_{e_idx + 1}"),
                    f"Subject_{e_idx + 1}",
                    used_prim_names,
                )
                role = str(getattr(ent, "role", "talent") or "talent").lower()
                is_vehicle = "vehicle" in role
                is_prop = "prop" in role or "product" in role
                radius_m = 1.1 if is_vehicle else (0.35 if is_prop else 0.45)
                elev_m = 0.7 if is_vehicle else (0.5 if is_prop else 0.85)
                ex = float(getattr(ent, "x_meters", 0.0) or 0.0)
                ey = float(getattr(ent, "y_meters", 0.0) or 0.0)
                usd_pos = _to_usd_coords(ex, ey, elev_m, up_axis)
                p_path = f"{subjects_root}/{eid}"
                prims.append(
                    UsdPrimTransformSpec(
                        prim_path=p_path,
                        prim_type="Capsule",
                        translate_xyz=usd_pos,
                        bounding_radius_m=radius_m,
                    )
                )
                prim_meta[p_path] = {"height": 1.7 if not is_prop else 0.6, "radius": radius_m}
                actor_prims.append((p_path, usd_pos, radius_m))
        elif getattr(bible, "characters", None):
            chars = list(bible.characters)
            for c_idx, ch in enumerate(chars):
                cname = _unique_prim_name(
                    getattr(ch, "name", f"Actor_{c_idx + 1}"),
                    f"Actor_{c_idx + 1}",
                    used_prim_names,
                )
                offset_x = (c_idx - (len(chars) - 1) * 0.5) * 1.4
                usd_pos = _to_usd_coords(offset_x, 0.0, 0.85, up_axis)
                p_path = f"{subjects_root}/{cname}"
                prims.append(
                    UsdPrimTransformSpec(
                        prim_path=p_path,
                        prim_type="Capsule",
                        translate_xyz=usd_pos,
                        bounding_radius_m=0.45,
                    )
                )
                prim_meta[p_path] = {"height": 1.7, "radius": 0.45}
                actor_prims.append((p_path, usd_pos, 0.45))
        else:
            usd_pos = _to_usd_coords(0.0, 0.0, 0.85, up_axis)
            p_path = f"{subjects_root}/Hero_Subject"
            prims.append(
                UsdPrimTransformSpec(
                    prim_path=p_path,
                    prim_type="Capsule",
                    translate_xyz=usd_pos,
                    bounding_radius_m=0.45,
                )
            )
            prim_meta[p_path] = {"height": 1.7, "radius": 0.45}
            actor_prims.append((p_path, usd_pos, 0.45))

        # Lighting prims
        lights_root = f"{sc_root}/Lights"
        prims.append(
            UsdPrimTransformSpec(
                prim_path=lights_root,
                prim_type="Xform",
                translate_xyz=(0.0, 0.0, 0.0),
                bounding_radius_m=0.0,
            )
        )
        lighting_rig = getattr(scene, "lighting_rig", None) or getattr(bible, "master_lighting_rig", None)
        fixtures = list(getattr(lighting_rig, "fixtures", None) or []) if lighting_rig is not None else []
        light_prims: List[Tuple[str, Tuple[float, float, float]]] = []
        used_light_names: set[str] = set()

        if fixtures:
            for l_idx, fix in enumerate(fixtures):
                fid = _unique_prim_name(
                    getattr(fix, "fixture_id", f"Light_{l_idx + 1}"),
                    f"Light_{l_idx + 1}",
                    used_light_names,
                )
                role_raw = getattr(fix, "role", "key_light")
                role_val = role_raw.value if hasattr(role_raw, "value") else str(role_raw)
                dist_m = float(getattr(fix, "distance_meters", 3.5) or 3.5)
                cct = int(getattr(fix, "cct_kelvin", 5600) or 5600)
                lux = float(getattr(fix, "lux_intensity", 2500.0) or 2500.0)
                lx, ly, lz = _fixture_stage_coords(role_val, dist_m, l_idx)
                usd_lpos = _to_usd_coords(lx, ly, lz, up_axis)
                p_type = "DomeLight" if "overhead" in role_val.lower() else "RectLight"
                l_path = f"{lights_root}/{fid}"
                prims.append(
                    UsdPrimTransformSpec(
                        prim_path=l_path,
                        prim_type=p_type,
                        translate_xyz=usd_lpos,
                        bounding_radius_m=0.4,
                    )
                )
                prim_meta[l_path] = {"cct_kelvin": cct, "intensity": round(lux / 100.0, 2)}
                light_prims.append((l_path, usd_lpos))
        elif any_vp is not None and getattr(any_vp, "dmx_lighting_rig", None):
            for l_idx, fix in enumerate(any_vp.dmx_lighting_rig):
                fid = _unique_prim_name(
                    getattr(fix, "fixture_id", f"DMX_Light_{l_idx + 1}"),
                    f"DMX_Light_{l_idx + 1}",
                    used_light_names,
                )
                cct = int(getattr(fix, "color_temp_kelvin", 5600) or 5600)
                pct = float(getattr(fix, "intensity_percent", 80.0) or 80.0)
                role_guess = "overhead_ambient" if "ceil" in fid.lower() else ("rim_backlight" if "rim" in fid.lower() else ("fill_light" if "fill" in fid.lower() else "key_light"))
                lx, ly, lz = _fixture_stage_coords(role_guess, 4.0, l_idx)
                usd_lpos = _to_usd_coords(lx, ly, lz, up_axis)
                p_type = "DomeLight" if "overhead" in role_guess else "RectLight"
                l_path = f"{lights_root}/{fid}"
                prims.append(
                    UsdPrimTransformSpec(
                        prim_path=l_path,
                        prim_type=p_type,
                        translate_xyz=usd_lpos,
                        bounding_radius_m=0.4,
                    )
                )
                prim_meta[l_path] = {"cct_kelvin": cct, "intensity": round(pct * 0.25, 2)}
                light_prims.append((l_path, usd_lpos))
        else:
            default_lights = [
                ("KEY_01", "key_light", 3.5, 5600, 32.0, "RectLight"),
                ("FILL_02", "fill_light", 3.8, 5200, 12.0, "RectLight"),
                ("RIM_03", "rim_backlight", 3.6, 6000, 18.0, "RectLight"),
            ]
            for l_idx, (fid, role_val, dist_m, cct, intensity, p_type) in enumerate(default_lights):
                lx, ly, lz = _fixture_stage_coords(role_val, dist_m, l_idx)
                usd_lpos = _to_usd_coords(lx, ly, lz, up_axis)
                l_path = f"{lights_root}/{fid}"
                prims.append(
                    UsdPrimTransformSpec(
                        prim_path=l_path,
                        prim_type=p_type,
                        translate_xyz=usd_lpos,
                        bounding_radius_m=0.4,
                    )
                )
                prim_meta[l_path] = {"cct_kelvin": cct, "intensity": intensity}
                light_prims.append((l_path, usd_lpos))

        # Focus distance resolution
        dof_spec = getattr(scene, "dof_spec", None) or getattr(bible, "master_dof_spec", None)
        explicit_focus = getattr(dof_spec, "focus_distance_m", None) if dof_spec is not None else None
        subj_dists = [
            min(_dist_3d(kf[1], apos) for kf in cam_kfs)
            for _, apos, _ in actor_prims
        ]
        min_subject_dist = min(subj_dists) if subj_dists else float(profile.get("default_camera_distance_m", 3.5))
        focus_distance_m = float(explicit_focus) if explicit_focus is not None else min_subject_dist

        # Spatial Collision Checks
        sc_statuses: List[SpatialClearanceStatusEnum] = []

        # 1. Camera <-> Subject clearance
        for a_path, apos, _arad in actor_prims:
            d_min = min(_dist_3d(kf[1], apos) for kf in cam_kfs)
            st = _classify_clearance(d_min, min_cam_subj_req)
            sc_statuses.append(st)
            remediation = ""
            if st == SpatialClearanceStatusEnum.COLLISION_VIOLATION:
                remediation = (
                    f"Pull {cam_path} back or adjust MoCo trajectory to maintain >= {min_cam_subj_req:.2f}m "
                    f"clearance from {a_path} (measured {d_min:.2f}m)."
                )
            elif st == SpatialClearanceStatusEnum.TIGHT_FOCUS_MARGIN:
                remediation = f"Verify close-focus minimum object distance (MOD) between {cam_path} and {a_path}."
            collision_checks.append(
                SpatialCollisionCheckSpec(
                    check_id=f"CHK_{sc_idx:02d}_{check_counter:03d}",
                    scene_index=sc_idx,
                    prim_a_path=cam_path,
                    prim_b_path=a_path,
                    min_clearance_m=round(d_min, 3),
                    required_clearance_m=round(min_cam_subj_req, 3),
                    status=st,
                    remediation=remediation,
                )
            )
            check_counter += 1

        # 2. Camera <-> LED Volume Wall clearance (when VP included)
        sc_vp = getattr(scene, "virtual_production", None) or master_vp
        if sc_vp is not None or led_volume_included:
            wall_r = led_wall_radius_m
            if sc_vp is not None and getattr(sc_vp, "led_wall", None) is not None:
                wall_r = float(getattr(sc_vp.led_wall, "diameter_meters", 24.0) or 24.0) * 0.5
            led_dists = [abs(wall_r - math.hypot(kf[3][0], kf[3][1])) for kf in cam_kfs]
            d_led = min(led_dists) if led_dists else wall_r
            st_led = _classify_clearance(d_led, min_cam_led_req)
            sc_statuses.append(st_led)
            rem_led = (
                f"Maintain >= {min_cam_led_req:.2f}m camera-to-LED moire/collision buffer (measured {d_led:.2f}m)."
                if st_led != SpatialClearanceStatusEnum.CLEAR
                else ""
            )
            collision_checks.append(
                SpatialCollisionCheckSpec(
                    check_id=f"CHK_{sc_idx:02d}_{check_counter:03d}",
                    scene_index=sc_idx,
                    prim_a_path=cam_path,
                    prim_b_path="/World/Environment/LED_Volume_Wall",
                    min_clearance_m=round(d_led, 3),
                    required_clearance_m=round(min_cam_led_req, 3),
                    status=st_led,
                    remediation=rem_led,
                )
            )
            check_counter += 1

        # 3. MoCo / Camera <-> Lighting fixture clearance
        for l_path, lpos in light_prims:
            d_light = min(_dist_3d(kf[1], lpos) for kf in cam_kfs)
            st_light = _classify_clearance(d_light, min_moco_light_req)
            sc_statuses.append(st_light)
            rem_light = (
                f"Raise or re-rig {l_path} to maintain >= {min_moco_light_req:.2f}m MoCo arm clearance (measured {d_light:.2f}m)."
                if st_light != SpatialClearanceStatusEnum.CLEAR
                else ""
            )
            collision_checks.append(
                SpatialCollisionCheckSpec(
                    check_id=f"CHK_{sc_idx:02d}_{check_counter:03d}",
                    scene_index=sc_idx,
                    prim_a_path=cam_path,
                    prim_b_path=l_path,
                    min_clearance_m=round(d_light, 3),
                    required_clearance_m=round(min_moco_light_req, 3),
                    status=st_light,
                    remediation=rem_light,
                )
            )
            check_counter += 1

        if SpatialClearanceStatusEnum.COLLISION_VIOLATION in sc_statuses:
            sc_status = SpatialClearanceStatusEnum.COLLISION_VIOLATION
        elif SpatialClearanceStatusEnum.TIGHT_FOCUS_MARGIN in sc_statuses:
            sc_status = SpatialClearanceStatusEnum.TIGHT_FOCUS_MARGIN
        else:
            sc_status = SpatialClearanceStatusEnum.CLEAR

        scene_spec = SceneUsdStageSpec(
            scene_index=sc_idx,
            scene_title=sc_title,
            camera_prim_path=cam_path,
            focal_length_mm=round(focal_mm, 2),
            horizontal_aperture_mm=round(horiz_ap_mm, 2),
            f_stop=round(f_stop, 2),
            focus_distance_m=round(focus_distance_m, 3),
            moco_keyframe_count=len(cam_kfs),
            light_prim_count=len(light_prims),
            actor_prim_count=len(actor_prims),
            min_subject_distance_m=round(min_subject_dist, 3),
            clearance_status=sc_status,
            usd_stage_token="",
        )
        scene_spec.usd_stage_token = format_usd_stage_token(scene_spec)
        scene_stages.append(scene_spec)

    violations_count = sum(
        1 for c in collision_checks if c.status == SpatialClearanceStatusEnum.COLLISION_VIOLATION
    )
    min_stage_clearance = (
        round(min(c.min_clearance_m for c in collision_checks), 3)
        if collision_checks
        else 0.0
    )

    manifest = MasterUsdStageManifest(
        usd_version="1.0",
        up_axis=up_axis,
        meters_per_unit=1.0,
        fps=float(fps),
        total_prims_count=len(prims),
        led_volume_included=led_volume_included,
        min_stage_clearance_m=min_stage_clearance,
        collision_violations_count=violations_count,
        spatial_gate_passed=(violations_count == 0),
        scene_stages=scene_stages,
        prims=prims,
        collision_checks=collision_checks,
        stage_sha256="",
    )
    usda_text = _render_usda_ascii(manifest, bible, camera_samples, prim_meta)
    manifest.stage_sha256 = hashlib.sha256(usda_text.encode("utf-8")).hexdigest()
    return manifest, camera_samples, prim_meta


def compile_usd_stage_manifest(
    bible: MasterProductionBible,
    fps: float = 24.0,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterUsdStageManifest:
    """Compiles a MasterUsdStageManifest from Bible optics, MoCo, blocking, lighting, and VP specs (PM-FEAT-042)."""
    manifest, _, _ = _build_stage_internals(bible, fps=fps, domain_profile=domain_profile)
    return manifest


def synthesize_default_usd_stage_manifest(
    bible: MasterProductionBible,
    fps: float = 24.0,
) -> MasterUsdStageManifest:
    """Synthesizes default OpenUSD 3D stage graph and spatial collision manifest (PM-FEAT-042)."""
    return compile_usd_stage_manifest(bible, fps=fps)


def _render_usda_ascii(
    manifest: MasterUsdStageManifest,
    bible: Optional[MasterProductionBible],
    camera_samples: Dict[str, List[Tuple[int, Tuple[float, float, float], Tuple[float, float, float]]]],
    prim_meta: Dict[str, Dict[str, Any]],
) -> str:
    title = str(getattr(bible, "project_title", "Omni Director Stage") or "Omni Director Stage").replace('"', "'")
    up_val = manifest.up_axis.value if hasattr(manifest.up_axis, "value") else str(manifest.up_axis)
    max_frame = 240
    all_frames = [f for kfs in camera_samples.values() for f, _, _ in kfs]
    if all_frames:
        max_frame = max(240, max(all_frames))

    lines: List[str] = [
        "#usda 1.0",
        "(",
        '    defaultPrim = "World"',
        f'    doc = "Omni Movie Director OpenUSD Pre-Vis Stage — {title}"',
        f"    endTimeCode = {max_frame}",
        f"    framesPerSecond = {int(round(manifest.fps))}",
        f"    metersPerUnit = {manifest.meters_per_unit}",
        "    startTimeCode = 0",
        f"    timeCodesPerSecond = {int(round(manifest.fps))}",
        f'    upAxis = "{up_val}"',
        ")",
        "",
        'def Xform "World"',
        "{",
        '    def Xform "Environment"',
        "    {",
    ]

    # Environment LED volume prims
    for p in manifest.prims:
        if not p.prim_path.startswith("/World/Environment/"):
            continue
        name = p.prim_path.rsplit("/", 1)[-1]
        meta = prim_meta.get(p.prim_path, {})
        tx, ty, tz = p.translate_xyz
        if name == "LED_Volume_Wall":
            diam = float(meta.get("diameter_m", 24.0))
            rad = diam * 0.5
            h = float(meta.get("height_m", 6.5))
            hw = round(rad, 3)
            hh = round(h * 0.5, 3)
            lines.extend([
                f'        def Mesh "{name}"',
                "        {",
                f"            int[] faceVertexCounts = [4]",
                f"            int[] faceVertexIndices = [0, 1, 2, 3]",
                f"            point3f[] points = [({-hw}, {-hh}, 0), ({hw}, {-hh}, 0), ({hw}, {hh}, 0), ({-hw}, {hh}, 0)]",
                f"            double3 xformOp:translate = ({tx}, {ty}, {tz})",
                '            uniform token[] xformOpOrder = ["xformOp:translate"]',
                "        }",
            ])
        else:
            lines.extend([
                f'        def Mesh "{name}"',
                "        {",
                "            int[] faceVertexCounts = [4]",
                "            int[] faceVertexIndices = [0, 1, 2, 3]",
                "            point3f[] points = [(-10, 0, -10), (10, 0, -10), (10, 0, 10), (-10, 0, 10)]",
                f"            double3 xformOp:translate = ({tx}, {ty}, {tz})",
                '            uniform token[] xformOpOrder = ["xformOp:translate"]',
                "        }",
            ])

    lines.extend([
        "    }",
        "",
        '    def Xform "Scenes"',
        "    {",
    ])

    for sc in manifest.scene_stages:
        sc_tag = f"SC{sc.scene_index:02d}"
        sc_prefix = f"/World/Scenes/{sc_tag}"
        lines.extend([
            f'        def Xform "{sc_tag}"',
            "        {",
        ])

        # Camera prim
        cam_kfs = camera_samples.get(sc.camera_prim_path, [])
        if not cam_kfs:
            cam_prim = next((p for p in manifest.prims if p.prim_path == sc.camera_prim_path), None)
            if cam_prim is not None:
                cam_kfs = [(0, cam_prim.translate_xyz, cam_prim.rotate_xyz_deg)]
            else:
                cam_kfs = [(0, (0.0, 1.55, -3.5), (0.0, 0.0, 0.0))]

        t_samples_str = ", ".join(f"{f}: ({u[0]}, {u[1]}, {u[2]})" for f, u, _ in cam_kfs)
        r_samples_str = ", ".join(f"{f}: ({r[0]}, {r[1]}, {r[2]})" for f, _, r in cam_kfs)
        lines.extend([
            '            def Camera "Camera_Main"',
            "            {",
            f"                float focalLength = {sc.focal_length_mm}",
            f"                float horizontalAperture = {sc.horizontal_aperture_mm}",
            f"                float fStop = {sc.f_stop}",
            f"                float focusDistance = {sc.focus_distance_m}",
            f"                double3 xformOp:translate.timeSamples = {{ {t_samples_str} }}",
            f"                float3 xformOp:rotateXYZ.timeSamples = {{ {r_samples_str} }}",
            '                uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateXYZ"]',
            "            }",
        ])

        # Subjects
        lines.extend([
            '            def Xform "Subjects"',
            "            {",
        ])
        for p in manifest.prims:
            if not p.prim_path.startswith(f"{sc_prefix}/Subjects/"):
                continue
            name = p.prim_path.rsplit("/", 1)[-1]
            meta = prim_meta.get(p.prim_path, {})
            h = float(meta.get("height", 1.7))
            rad = float(meta.get("radius", p.bounding_radius_m))
            tx, ty, tz = p.translate_xyz
            lines.extend([
                f'                def Capsule "{name}"',
                "                {",
                f"                    double height = {h}",
                f"                    double radius = {rad}",
                f"                    double3 xformOp:translate = ({tx}, {ty}, {tz})",
                '                    uniform token[] xformOpOrder = ["xformOp:translate"]',
                "                }",
            ])
        lines.append("            }")

        # Lights
        lines.extend([
            '            def Xform "Lights"',
            "            {",
        ])
        for p in manifest.prims:
            if not p.prim_path.startswith(f"{sc_prefix}/Lights/"):
                continue
            name = p.prim_path.rsplit("/", 1)[-1]
            meta = prim_meta.get(p.prim_path, {})
            cct = int(meta.get("cct_kelvin", 5600))
            intensity = float(meta.get("intensity", 25.0))
            tx, ty, tz = p.translate_xyz
            lines.extend([
                f'                def {p.prim_type} "{name}"',
                "                {",
                f"                    float inputs:colorTemperature = {cct}",
                "                    bool inputs:enableColorTemperature = 1",
                f"                    float inputs:intensity = {intensity}",
                f"                    double3 xformOp:translate = ({tx}, {ty}, {tz})",
                '                    uniform token[] xformOpOrder = ["xformOp:translate"]',
                "                }",
            ])
        lines.append("            }")
        lines.append("        }")

    lines.extend([
        "    }",
        "}",
        "",
    ])
    return "\n".join(lines)


def export_usda_ascii(
    manifest: MasterUsdStageManifest,
    bible: Optional[MasterProductionBible] = None,
) -> str:
    """Exports a valid ASWF OpenUSD (#usda 1.0) ASCII stage file from a MasterUsdStageManifest."""
    camera_samples: Dict[str, List[Tuple[int, Tuple[float, float, float], Tuple[float, float, float]]]] = {}
    prim_meta: Dict[str, Dict[str, Any]] = {}

    if bible is not None:
        rebuilt_manifest, camera_samples, prim_meta = _build_stage_internals(bible, fps=manifest.fps)
        rebuilt_by_path = {p.prim_path: p for p in rebuilt_manifest.prims}
        for p in manifest.prims:
            rebuilt_p = rebuilt_by_path.get(p.prim_path)
            if p.prim_type == "Camera":
                if rebuilt_p is None or (
                    tuple(p.translate_xyz) != tuple(rebuilt_p.translate_xyz)
                    or tuple(p.rotate_xyz_deg) != tuple(rebuilt_p.rotate_xyz_deg)
                ):
                    camera_samples[p.prim_path] = [(0, p.translate_xyz, p.rotate_xyz_deg)]
            elif p.prim_type == "Capsule":
                if rebuilt_p is None:
                    prim_meta[p.prim_path] = {"height": 1.7, "radius": p.bounding_radius_m}
                elif float(p.bounding_radius_m) != float(rebuilt_p.bounding_radius_m):
                    meta_entry = dict(prim_meta.get(p.prim_path, {}))
                    meta_entry.setdefault("height", 1.7)
                    meta_entry["radius"] = p.bounding_radius_m
                    prim_meta[p.prim_path] = meta_entry
            elif p.prim_type in ("RectLight", "DomeLight") and rebuilt_p is None:
                prim_meta[p.prim_path] = {"cct_kelvin": 5600, "intensity": 25.0}
            elif p.prim_type == "Mesh":
                if rebuilt_p is None:
                    prim_meta[p.prim_path] = {"diameter_m": max(10.0, p.bounding_radius_m * 2.0), "height_m": 6.5}
                elif float(p.bounding_radius_m) != float(rebuilt_p.bounding_radius_m):
                    meta_entry = dict(prim_meta.get(p.prim_path, {}))
                    meta_entry["diameter_m"] = max(10.0, p.bounding_radius_m * 2.0)
                    meta_entry.setdefault("height_m", 6.5)
                    prim_meta[p.prim_path] = meta_entry
        return _render_usda_ascii(manifest, bible, camera_samples, prim_meta)

    for p in manifest.prims:
        if p.prim_type == "Camera":
            camera_samples[p.prim_path] = [(0, p.translate_xyz, p.rotate_xyz_deg)]
        elif p.prim_type == "Capsule":
            prim_meta[p.prim_path] = {"height": 1.7, "radius": p.bounding_radius_m}
        elif p.prim_type in ("RectLight", "DomeLight"):
            prim_meta[p.prim_path] = {"cct_kelvin": 5600, "intensity": 25.0}
        elif p.prim_type == "Mesh":
            prim_meta[p.prim_path] = {"diameter_m": max(10.0, p.bounding_radius_m * 2.0), "height_m": 6.5}

    return _render_usda_ascii(manifest, bible, camera_samples, prim_meta)


def export_usd_manifest_json(manifest: MasterUsdStageManifest) -> str:
    """Serializes MasterUsdStageManifest to formatted JSON."""
    return manifest.model_dump_json(indent=2)


def export_stage_rigging_md(
    manifest: MasterUsdStageManifest,
    bible: Optional[MasterProductionBible] = None,
) -> str:
    """Exports a human-readable Markdown OpenUSD 3D stage rigging & spatial collision report."""
    title = str(getattr(bible, "project_title", "Omni Production") or "Omni Production")
    up_val = manifest.up_axis.value if hasattr(manifest.up_axis, "value") else str(manifest.up_axis)
    lines: List[str] = [
        f"# OpenUSD 3D Pre-Vis Stage & Spatial Collision Report — {title}",
        "",
        f"- **USD Spec**: `#usda {manifest.usd_version}` (`upAxis={up_val}`, `metersPerUnit={manifest.meters_per_unit}`, `fps={manifest.fps}`)",
        f"- **Total Prims**: `{manifest.total_prims_count}`",
        f"- **LED Volume Included**: `{'Yes' if manifest.led_volume_included else 'No'}`",
        f"- **Min Stage Clearance**: `{manifest.min_stage_clearance_m:.3f} m`",
        f"- **Collision Violations**: `{manifest.collision_violations_count}`",
        f"- **Spatial Gate**: `{'PASSED' if manifest.spatial_gate_passed else 'FAILED'}`",
        f"- **Stage SHA-256**: `{manifest.stage_sha256}`",
        "",
        "## Per-Scene OpenUSD Camera & Stage Summary",
        "",
        "| Scene | Camera Prim | Focal / Aperture / f-Stop | Focus Dist | MoCo KFs | Lights | Actors | Min Dist | Status |",
        "|---:|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for sc in manifest.scene_stages:
        st = sc.clearance_status.value if hasattr(sc.clearance_status, "value") else str(sc.clearance_status)
        lines.append(
            f"| SC{sc.scene_index:02d} | `{sc.camera_prim_path}` | "
            f"{sc.focal_length_mm:.1f}mm / {sc.horizontal_aperture_mm:.1f}mm / f/{sc.f_stop:.1f} | "
            f"{sc.focus_distance_m:.2f}m | {sc.moco_keyframe_count} | {sc.light_prim_count} | "
            f"{sc.actor_prim_count} | {sc.min_subject_distance_m:.2f}m | `{st}` |"
        )

    lines.extend([
        "",
        "## Spatial Collision Checks",
        "",
        "| Check ID | Scene | Prim A | Prim B | Measured | Required | Status | Remediation |",
        "|---|---:|---|---|---:|---:|---|---|",
    ])
    for chk in manifest.collision_checks:
        st = chk.status.value if hasattr(chk.status, "value") else str(chk.status)
        rem = chk.remediation or "—"
        lines.append(
            f"| `{chk.check_id}` | SC{chk.scene_index:02d} | `{chk.prim_a_path}` | `{chk.prim_b_path}` | "
            f"{chk.min_clearance_m:.2f}m | {chk.required_clearance_m:.2f}m | `{st}` | {rem} |"
        )
    lines.append("")
    return "\n".join(lines)


def export_usd_stage_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterUsdStageManifest] = None,
    fps: float = 24.0,
) -> Dict[str, Path]:
    """Writes production_stage.usda, usd_stage_manifest.json, and stage_rigging_report.md."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = manifest or getattr(bible, "master_usd_stage", None) or compile_usd_stage_manifest(bible, fps=fps)

    usda_path = out_path / "production_stage.usda"
    json_path = out_path / "usd_stage_manifest.json"
    md_path = out_path / "stage_rigging_report.md"

    usda_path.write_text(export_usda_ascii(resolved, bible), encoding="utf-8")
    json_path.write_text(export_usd_manifest_json(resolved), encoding="utf-8")
    md_path.write_text(export_stage_rigging_md(resolved, bible), encoding="utf-8")

    return {
        "production_stage_usda": usda_path,
        "usd_stage_manifest_json": json_path,
        "stage_rigging_report_md": md_path,
    }


__all__ = [
    "compile_usd_stage_manifest",
    "synthesize_default_usd_stage_manifest",
    "format_usd_stage_token",
    "export_usda_ascii",
    "export_usd_manifest_json",
    "export_stage_rigging_md",
    "export_usd_stage_bundle",
]
