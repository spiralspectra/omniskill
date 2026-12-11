"""PM-FEAT-065: Picture Car Fleet, Insert Trailer & Rolling Roadblock Logistics Engine.

Deterministic on-set automotive tracking vehicle physics, insert trailer payload-degraded
friction & braking distances, Highway Patrol Intermittent Traffic Control (ITC) rolling
roadblock permits, Mode A (static lock-off / montage) vs Mode B (continuous dynamic convoy)
spacing locks, and reconciliation against stunt stopping distance bounds.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    MasterPictureCarManifest,
    MasterProductionBible,
    PictureCarClassEnum,
    RollingRoadblockItcSpec,
    RollingRoadblockStatusEnum,
    SceneConvoySpec,
    StorytellingMode,
    TowingPayloadSpec,
)

GRAVITY_MPS2 = 9.80665
MIN_SAFE_FRICTION_MU = 0.10
MIN_DRAWBAR_SAFETY_FACTOR = 3.0


def _safe_finite_float(val: Any, default: Optional[float] = None) -> float:
    """Fail-closed finite-float converter rejecting NaN, +Inf, and -Inf."""
    try:
        if isinstance(val, bool):
            raise ValueError("Boolean not permitted as numeric float")
        f = float(val)
        if math.isfinite(f):
            return f
    except (ValueError, TypeError):
        pass
    if default is not None:
        return default
    raise ValueError("Value must be a finite float (NaN and Inf rejected)")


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
    domain = getattr(bible, "domain_archetype", None) or "automotive_robotics"
    return domain.value if hasattr(domain, "value") else str(domain)


def _is_mode_b(bible: MasterProductionBible) -> bool:
    mode = getattr(bible, "storytelling_mode", None)
    if mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
        return True
    mode_str = mode.value if hasattr(mode, "value") else str(mode or "A")
    return "B" in mode_str.upper() or "CONTINUOUS" in mode_str.upper()


def compute_load_degraded_mu(
    base_mu: float,
    payload_kg: float,
    tow_rating_kg: float,
) -> float:
    """Deterministically computes payload-degraded effective tire friction coefficient mu.

    Heavy insert-trailer payloads degrade effective tire-road friction; exceeding the
    tow vehicle rating applies steep overload degradation so extreme overloads (e.g.
    50,000 kg) collapse mu below the 0.10 fail-closed safety floor.
    """
    base = _safe_finite_float(base_mu, default=-1.0)
    payload = _safe_finite_float(payload_kg, default=-1.0)
    rating = _safe_finite_float(tow_rating_kg, default=-1.0)
    if base <= 0.0 or payload < 0.0 or rating <= 0.0:
        return 0.0

    degradation = max(0.0, payload - 1200.0) * 0.000018
    if payload > rating:
        degradation += (payload - rating) * 0.00012

    return round(max(0.0, min(1.5, base - degradation)), 4)


def compute_convoy_braking_distance_m(
    speed_mps: float,
    reaction_time_sec: float,
    effective_mu: float,
    gravity: float = GRAVITY_MPS2,
) -> float:
    """Computes total convoy stopping distance: d = v * t_r + v^2 / (2 * mu * g)."""
    v = _safe_finite_float(speed_mps, default=-1.0)
    t_r = _safe_finite_float(reaction_time_sec, default=-1.0)
    mu = _safe_finite_float(effective_mu, default=0.0)
    g = _safe_finite_float(gravity, default=0.0)

    if v < 0.0 or t_r <= 0.0 or g <= 0.0:
        return 999999.0
    if v == 0.0:
        return 0.0
    if mu < MIN_SAFE_FRICTION_MU:
        return 999999.0

    return round((v * t_r) + (v ** 2) / (2.0 * mu * g), 2)


def compute_min_safe_convoy_gap_m(
    speed_mps: float,
    braking_distance_m: float,
    is_static_lockoff: bool = False,
    mode_b: bool = False,
) -> float:
    """Computes minimum safe convoy spacing gap in meters.

    Static lock-offs enforce 0.0m spacing; dynamic convoys enforce at least
    max(v * 1.5 + 10.0, braking_distance * safety_multiplier).
    """
    v = _safe_finite_float(speed_mps, default=-1.0)
    bd = _safe_finite_float(braking_distance_m, default=-1.0)
    if is_static_lockoff and v == 0.0:
        return 0.0
    if v < 0.0 or bd < 0.0:
        return 999999.0
    mult = 1.25 if mode_b else 1.15
    return round(max(v * 1.5 + 10.0, bd * mult), 2)


def evaluate_convoy_safety(
    scene_spec: SceneConvoySpec,
    stunt_max_stopping_m: Optional[float] = None,
) -> Tuple[RollingRoadblockStatusEnum, List[str]]:
    """Audits per-scene picture car convoy & insert trailer physics fail-closed."""
    violations: List[str] = []
    pl = scene_spec.towing_payload

    recomputed_mu = compute_load_degraded_mu(
        pl.base_friction_mu, pl.payload_kg, pl.tow_rating_kg
    )
    eff_mu = min(scene_spec.effective_friction_mu, recomputed_mu)

    if eff_mu < MIN_SAFE_FRICTION_MU:
        violations.append(
            f"Effective friction mu ({eff_mu:.3f}) dropped below fail-closed floor ({MIN_SAFE_FRICTION_MU:.2f})."
        )
    if pl.payload_kg > pl.tow_rating_kg:
        violations.append(
            f"Insert trailer payload ({pl.payload_kg:.1f}kg) exceeds tow rating ({pl.tow_rating_kg:.1f}kg)."
        )
    if pl.drawbar_safety_factor < MIN_DRAWBAR_SAFETY_FACTOR:
        violations.append(
            f"Drawbar safety factor ({pl.drawbar_safety_factor:.2f}x) below {MIN_DRAWBAR_SAFETY_FACTOR:.1f}x floor."
        )
    if scene_spec.is_static_lockoff and scene_spec.convoy_speed_mps > 0.0:
        violations.append(
            f"Static lock-off scene cannot run non-zero convoy speed ({scene_spec.convoy_speed_mps:.2f} m/s)."
        )
    if not scene_spec.is_static_lockoff and scene_spec.planned_convoy_gap_m < scene_spec.min_safe_convoy_gap_m:
        violations.append(
            f"Planned convoy gap ({scene_spec.planned_convoy_gap_m:.2f}m) < min safe gap ({scene_spec.min_safe_convoy_gap_m:.2f}m)."
        )
    if (
        stunt_max_stopping_m is not None
        and math.isfinite(stunt_max_stopping_m)
        and stunt_max_stopping_m > 0.0
        and scene_spec.braking_distance_m > stunt_max_stopping_m + 1e-6
    ):
        violations.append(
            f"Convoy braking distance ({scene_spec.braking_distance_m:.2f}m) exceeds stunt stopping envelope ({stunt_max_stopping_m:.2f}m)."
        )

    if violations:
        return RollingRoadblockStatusEnum.REJECTED, violations
    return RollingRoadblockStatusEnum.CLEARED, violations


_DEFAULT_DOMAIN_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "picture_car_class": PictureCarClassEnum.CAMERA_TRACKING_ARM_CAR,
        "is_static_lockoff": False,
        "convoy_speed_mps": 16.5,
        "reaction_time_sec": 0.72,
        "base_friction_mu": 0.78,
        "tow_vehicle_model": "Ford F-450 Super Duty Process Tractor",
        "trailer_type": "Low-Loader Hydro-Drop Insert Trailer",
        "payload_kg": 2450.0,
        "tow_rating_kg": 6800.0,
        "gross_combined_weight_kg": 6950.0,
        "tongue_weight_pct": 12.5,
        "drawbar_safety_factor": 5.2,
        "itc_required": True,
        "permit_authority": "CHP Film Media Unit / Municipal DOT",
        "escort_motor_units": 4,
        "lockup_window_minutes": 18.0,
        "closure_corridor_km": 3.4,
        "itc_radio_channel": "CH-14 ITC / Precision Driver",
    },
    "kinetic_action": {
        "picture_car_class": PictureCarClassEnum.STUNT_SAFETY_CHASE_UNIT,
        "is_static_lockoff": False,
        "convoy_speed_mps": 14.0,
        "reaction_time_sec": 0.70,
        "base_friction_mu": 0.74,
        "tow_vehicle_model": "Mercedes-AMG ML63 Russian Arm Tracking Car",
        "trailer_type": "Twin-Axle Precision Stunt Process Trailer",
        "payload_kg": 2100.0,
        "tow_rating_kg": 5400.0,
        "gross_combined_weight_kg": 5300.0,
        "tongue_weight_pct": 11.8,
        "drawbar_safety_factor": 5.0,
        "itc_required": True,
        "permit_authority": "Metro Highway Patrol ITC Bureau",
        "escort_motor_units": 4,
        "lockup_window_minutes": 15.0,
        "closure_corridor_km": 2.6,
        "itc_radio_channel": "CH-14 ITC / Stunt Convoy",
    },
    "luxury_fashion": {
        "picture_car_class": PictureCarClassEnum.STATIC_STUDIO_TURNTABLE,
        "is_static_lockoff": True,
        "convoy_speed_mps": 0.0,
        "reaction_time_sec": 0.75,
        "base_friction_mu": 0.85,
        "tow_vehicle_model": "Electric Silent Studio Tow Tug",
        "trailer_type": "Enclosed Air-Ride Gallery Display Platform",
        "payload_kg": 650.0,
        "tow_rating_kg": 3200.0,
        "gross_combined_weight_kg": 2150.0,
        "tongue_weight_pct": 10.5,
        "drawbar_safety_factor": 6.5,
        "itc_required": False,
        "permit_authority": "Private Soundstage / Gallery Perimeter Control",
        "escort_motor_units": 0,
        "lockup_window_minutes": 0.0,
        "closure_corridor_km": 0.0,
        "itc_radio_channel": "CH-08 Stage Transport",
    },
    "culinary_asmr": {
        "picture_car_class": PictureCarClassEnum.STATIC_STUDIO_TURNTABLE,
        "is_static_lockoff": True,
        "convoy_speed_mps": 0.0,
        "reaction_time_sec": 0.75,
        "base_friction_mu": 0.85,
        "tow_vehicle_model": "Acoustic-Isolated Studio Dolly Cart",
        "trailer_type": "Zero-Vibration Tabletop Studio Stage",
        "payload_kg": 420.0,
        "tow_rating_kg": 2500.0,
        "gross_combined_weight_kg": 1420.0,
        "tongue_weight_pct": 10.0,
        "drawbar_safety_factor": 7.0,
        "itc_required": False,
        "permit_authority": "Closed Soundstage Acoustic Lockup",
        "escort_motor_units": 0,
        "lockup_window_minutes": 0.0,
        "closure_corridor_km": 0.0,
        "itc_radio_channel": "CH-06 Quiet Stage",
    },
    "tech_hardware": {
        "picture_car_class": PictureCarClassEnum.ELECTRIC_SILENT_TRACKING_RIG,
        "is_static_lockoff": True,
        "convoy_speed_mps": 0.0,
        "reaction_time_sec": 0.75,
        "base_friction_mu": 0.84,
        "tow_vehicle_model": "Cleanroom Electric Linear Track Carrier",
        "trailer_type": "Anti-Static ISO-5 Transport Skid",
        "payload_kg": 580.0,
        "tow_rating_kg": 3000.0,
        "gross_combined_weight_kg": 1880.0,
        "tongue_weight_pct": 11.0,
        "drawbar_safety_factor": 6.8,
        "itc_required": False,
        "permit_authority": "Cleanroom Lab Facility Access Control",
        "escort_motor_units": 0,
        "lockup_window_minutes": 0.0,
        "closure_corridor_km": 0.0,
        "itc_radio_channel": "CH-09 Lab Logistics",
    },
    "architectural_sanctuary": {
        "picture_car_class": PictureCarClassEnum.ELECTRIC_SILENT_TRACKING_RIG,
        "is_static_lockoff": False,
        "convoy_speed_mps": 6.5,
        "reaction_time_sec": 0.75,
        "base_friction_mu": 0.82,
        "tow_vehicle_model": "Zero-Emission Electric Silent Tracking Buggy",
        "trailer_type": "Low-Decibel Architectural Camera Insert Pod",
        "payload_kg": 980.0,
        "tow_rating_kg": 3500.0,
        "gross_combined_weight_kg": 2680.0,
        "tongue_weight_pct": 11.2,
        "drawbar_safety_factor": 6.0,
        "itc_required": True,
        "permit_authority": "Civic Park & Eco-Corridor Film Permit Office",
        "escort_motor_units": 2,
        "lockup_window_minutes": 10.0,
        "closure_corridor_km": 1.1,
        "itc_radio_channel": "CH-12 Eco-Corridor Lockup",
    },
}


def _build_default_scene_convoy_spec(
    scene_index: int,
    prof: Dict[str, Any],
    mode_b: bool,
    stunt_max_stopping_m: Optional[float],
) -> SceneConvoySpec:
    is_static = bool(prof.get("is_static_lockoff", False))
    raw_speed = 0.0 if is_static else float(prof.get("convoy_speed_mps", 12.0))
    if not is_static:
        # Slight deterministic progression across scenes, damped for Mode B continuous smoothness
        delta = (scene_index - 1) * (0.4 if mode_b else 0.75)
        raw_speed = round(max(4.0, raw_speed - (1.2 if mode_b else 0.0) + delta), 2)

    base_mu = float(prof.get("base_friction_mu", 0.78))
    payload_kg = float(prof.get("payload_kg", 1800.0))
    tow_rating_kg = float(prof.get("tow_rating_kg", 5500.0))
    reaction_s = float(prof.get("reaction_time_sec", 0.75))

    eff_mu = compute_load_degraded_mu(base_mu, payload_kg, tow_rating_kg)
    bd = compute_convoy_braking_distance_m(raw_speed, reaction_s, eff_mu)

    # Cap speed cleanly within stunt stopping envelope if upstream stunt manifest is tighter
    if (
        not is_static
        and stunt_max_stopping_m is not None
        and math.isfinite(stunt_max_stopping_m)
        and stunt_max_stopping_m > 5.0
        and bd > stunt_max_stopping_m
    ):
        # Solve v*t_r + v^2/(2*mu*g) <= stunt_max_stopping_m * 0.92
        target_d = stunt_max_stopping_m * 0.92
        a = 1.0 / (2.0 * max(MIN_SAFE_FRICTION_MU, eff_mu) * GRAVITY_MPS2)
        b = reaction_s
        disc = b * b + 4.0 * a * target_d
        raw_speed = round(max(0.0, (-b + math.sqrt(max(0.0, disc))) / (2.0 * a)), 2)
        bd = compute_convoy_braking_distance_m(raw_speed, reaction_s, eff_mu)

    min_gap = compute_min_safe_convoy_gap_m(raw_speed, bd, is_static_lockoff=is_static, mode_b=mode_b)
    planned_gap = 0.0 if is_static else round(min_gap * 1.18 + 2.0, 2)

    car_cls = prof.get("picture_car_class", PictureCarClassEnum.CAMERA_TRACKING_ARM_CAR)
    if not isinstance(car_cls, PictureCarClassEnum):
        car_cls = PictureCarClassEnum(str(car_cls))

    payload_spec = TowingPayloadSpec(
        tow_vehicle_model=str(prof.get("tow_vehicle_model", "Process Tracking Tractor")),
        trailer_type=str(prof.get("trailer_type", "Low-Loader Insert Trailer")),
        payload_kg=payload_kg,
        tow_rating_kg=tow_rating_kg,
        gross_combined_weight_kg=float(prof.get("gross_combined_weight_kg", payload_kg + 3200.0)),
        base_friction_mu=base_mu,
        effective_friction_mu=eff_mu,
        tongue_weight_pct=float(prof.get("tongue_weight_pct", 12.0)),
        drawbar_safety_factor=float(prof.get("drawbar_safety_factor", 5.0)),
    )
    token = (
        f"[PICTURE_CAR: class={car_cls.value} | v={raw_speed:.1f}m/s | "
        f"mu={eff_mu:.2f} | brake={bd:.1f}m | gap={planned_gap:.1f}m]"
    )
    return SceneConvoySpec(
        scene_index=scene_index,
        picture_car_class=car_cls,
        is_static_lockoff=is_static,
        convoy_speed_mps=raw_speed,
        reaction_time_sec=reaction_s,
        effective_friction_mu=eff_mu,
        braking_distance_m=bd,
        min_safe_convoy_gap_m=min_gap,
        planned_convoy_gap_m=planned_gap,
        mode_b_continuous_lock=mode_b,
        towing_payload=payload_spec,
        clearance_status=RollingRoadblockStatusEnum.CLEARED,
        prompt_token=token,
    )


def compile_picture_car_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterPictureCarManifest:
    """Compiles the deterministic MasterPictureCarManifest for a MasterProductionBible."""
    domain = _resolve_domain_str(bible)
    mode_b = _is_mode_b(bible)
    mode_label = "B" if mode_b else "A"

    prof = dict(_DEFAULT_DOMAIN_PROFILES.get(domain, _DEFAULT_DOMAIN_PROFILES["automotive_robotics"]))
    if isinstance(domain_profile, dict):
        prof.update(domain_profile)

    stunt_manifest = getattr(bible, "master_stunt_sfx", None)
    stunt_max_stopping_m: Optional[float] = None
    if stunt_manifest is not None:
        cand = getattr(stunt_manifest, "max_stopping_distance_m", None)
        if cand is not None:
            try:
                cand_f = _safe_finite_float(cand)
                if cand_f > 0.0:
                    stunt_max_stopping_m = cand_f
            except ValueError:
                stunt_max_stopping_m = None

    roadblock_itc = RollingRoadblockItcSpec(
        itc_required=bool(prof.get("itc_required", False)),
        permit_authority=str(prof.get("permit_authority", "Local Film Office / Highway Patrol")),
        escort_motor_units=int(prof.get("escort_motor_units", 0)),
        lockup_window_minutes=float(prof.get("lockup_window_minutes", 0.0)),
        closure_corridor_km=float(prof.get("closure_corridor_km", 0.0)),
        itc_radio_channel=str(prof.get("itc_radio_channel", "CH-14 ITC / Safety")),
        clearance_status=RollingRoadblockStatusEnum.CLEARED,
    )

    scene_specs: List[SceneConvoySpec] = []
    violations: List[str] = []
    max_speed = 0.0
    max_braking = 0.0
    max_payload = 0.0
    min_mu = 1.5

    for idx, scene in enumerate(bible.scenes, start=1):
        _raw_s_idx = getattr(scene, "scene_index", None)
        s_idx = int(_raw_s_idx) if _raw_s_idx is not None else idx
        spec = getattr(scene, "picture_car_spec", None)
        if spec is None:
            spec = _build_default_scene_convoy_spec(s_idx, prof, mode_b, stunt_max_stopping_m)
        else:
            # Recompute physics deterministically on existing spec
            eff_mu = compute_load_degraded_mu(
                spec.towing_payload.base_friction_mu,
                spec.towing_payload.payload_kg,
                spec.towing_payload.tow_rating_kg,
            )
            spec.effective_friction_mu = eff_mu
            spec.towing_payload.effective_friction_mu = eff_mu
            bd = compute_convoy_braking_distance_m(
                spec.convoy_speed_mps, spec.reaction_time_sec, eff_mu
            )
            spec.braking_distance_m = bd
            mg = compute_min_safe_convoy_gap_m(
                spec.convoy_speed_mps,
                bd,
                is_static_lockoff=spec.is_static_lockoff,
                mode_b=spec.mode_b_continuous_lock,
            )
            spec.min_safe_convoy_gap_m = mg
            if not spec.prompt_token:
                spec.prompt_token = (
                    f"[PICTURE_CAR: class={spec.picture_car_class.value} | "
                    f"v={spec.convoy_speed_mps:.1f}m/s | mu={eff_mu:.2f} | "
                    f"brake={bd:.1f}m | gap={spec.planned_convoy_gap_m:.1f}m]"
                )

        status, scene_violations = evaluate_convoy_safety(spec, stunt_max_stopping_m)
        spec.clearance_status = status
        if scene_violations:
            violations.extend([f"Scene {s_idx}: {msg}" for msg in scene_violations])

        scene.picture_car_spec = spec
        scene_specs.append(spec)

        max_speed = max(max_speed, spec.convoy_speed_mps)
        max_braking = max(max_braking, spec.braking_distance_m)
        max_payload = max(max_payload, spec.towing_payload.payload_kg)
        min_mu = min(min_mu, spec.effective_friction_mu)

    if not scene_specs:
        min_mu = float(prof.get("base_friction_mu", 0.78))

    cleared = len(violations) == 0
    overall_status = (
        RollingRoadblockStatusEnum.CLEARED if cleared else RollingRoadblockStatusEnum.REJECTED
    )
    roadblock_itc.clearance_status = overall_status

    sig_payload = (
        f"{bible.project_title}|{domain}|{mode_label}|"
        f"{len(scene_specs)}|{max_speed:.2f}|{max_braking:.2f}|{max_payload:.1f}|{min_mu:.4f}|{cleared}"
    )
    token = f"PICCAR-{hashlib.sha256(sig_payload.encode('utf-8')).hexdigest()[:12].upper()}"

    manifest = MasterPictureCarManifest(
        picture_car_token=token,
        domain_archetype=domain,
        storytelling_mode=mode_label,
        fleet_unit_count=len(scene_specs),
        convoy_max_speed_mps=round(max_speed, 2),
        max_braking_distance_m=round(max_braking, 2),
        trailer_payload_kg=round(max_payload, 2),
        min_effective_mu=round(min_mu, 4),
        itc_clearance_passed=cleared,
        picture_car_cleared=cleared,
        clearance_status=overall_status,
        roadblock_itc=roadblock_itc,
        scene_specs=scene_specs,
        violations=violations,
        notes=(
            f"Mode {mode_label} {domain} fleet calibrated across {len(scene_specs)} scene(s); "
            f"max speed {max_speed:.1f} m/s, max braking {max_braking:.1f} m, min mu {min_mu:.3f}."
        ),
    )
    return manifest


def compile_picture_car_json(
    bible: MasterProductionBible,
    manifest: Optional[MasterPictureCarManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_picture_car", None) or compile_picture_car_manifest(bible)
    return manifest.model_dump_json(indent=2)


def compile_convoy_spacing_physics_csv(
    bible: MasterProductionBible,
    manifest: Optional[MasterPictureCarManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_picture_car", None) or compile_picture_car_manifest(bible)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Scene",
        "Picture Car Class",
        "Static Lockoff",
        "Speed (m/s)",
        "Reaction (s)",
        "Eff Mu",
        "Braking Dist (m)",
        "Min Safe Gap (m)",
        "Planned Gap (m)",
        "Mode B Continuous",
        "Status",
    ])
    for s in manifest.scene_specs:
        writer.writerow([
            _csv_safe(s.scene_index),
            _csv_safe(s.picture_car_class.value),
            _csv_safe(s.is_static_lockoff),
            _csv_safe(round(s.convoy_speed_mps, 2)),
            _csv_safe(round(s.reaction_time_sec, 2)),
            _csv_safe(round(s.effective_friction_mu, 4)),
            _csv_safe(round(s.braking_distance_m, 2)),
            _csv_safe(round(s.min_safe_convoy_gap_m, 2)),
            _csv_safe(round(s.planned_convoy_gap_m, 2)),
            _csv_safe(s.mode_b_continuous_lock),
            _csv_safe(s.clearance_status.value),
        ])
    return output.getvalue()


def compile_insert_trailer_load_sheet_csv(
    bible: MasterProductionBible,
    manifest: Optional[MasterPictureCarManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_picture_car", None) or compile_picture_car_manifest(bible)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Scene",
        "Tow Vehicle",
        "Insert Trailer",
        "Payload (kg)",
        "Tow Rating (kg)",
        "GCW (kg)",
        "Base Mu",
        "Eff Mu",
        "Tongue Weight (%)",
        "Drawbar Safety Factor",
    ])
    for s in manifest.scene_specs:
        pl = s.towing_payload
        writer.writerow([
            _csv_safe(s.scene_index),
            _csv_safe(pl.tow_vehicle_model),
            _csv_safe(pl.trailer_type),
            _csv_safe(round(pl.payload_kg, 2)),
            _csv_safe(round(pl.tow_rating_kg, 2)),
            _csv_safe(round(pl.gross_combined_weight_kg, 2)),
            _csv_safe(round(pl.base_friction_mu, 4)),
            _csv_safe(round(pl.effective_friction_mu, 4)),
            _csv_safe(round(pl.tongue_weight_pct, 2)),
            _csv_safe(round(pl.drawbar_safety_factor, 2)),
        ])
    return output.getvalue()


def compile_rolling_roadblock_itc_md(
    bible: MasterProductionBible,
    manifest: Optional[MasterPictureCarManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_picture_car", None) or compile_picture_car_manifest(bible)

    itc = manifest.roadblock_itc
    lines = [
        f"# Rolling Roadblock ITC & Picture Car Logistics Brief — {bible.project_title}",
        "",
        f"- **Manifest Token**: `{manifest.picture_car_token}`",
        f"- **Domain Archetype**: `{manifest.domain_archetype}` (Mode `{manifest.storytelling_mode}`)",
        f"- **Clearance Status**: `{manifest.clearance_status.value}`",
        f"- **Fleet Units**: `{manifest.fleet_unit_count}`",
        f"- **Max Convoy Speed**: `{manifest.convoy_max_speed_mps:.2f} m/s`",
        f"- **Max Braking Distance**: `{manifest.max_braking_distance_m:.2f} m`",
        f"- **Peak Insert Trailer Payload**: `{manifest.trailer_payload_kg:.1f} kg`",
        f"- **Min Effective Tire Friction (mu)**: `{manifest.min_effective_mu:.4f}`",
        "",
        "## Highway Patrol Intermittent Traffic Control (ITC) Permit",
        f"- **ITC Required**: `{itc.itc_required}`",
        f"- **Authority**: {itc.permit_authority}",
        f"- **Escort Motor Units**: `{itc.escort_motor_units}`",
        f"- **Lockup Window**: `{itc.lockup_window_minutes:.1f} min`",
        f"- **Closure Corridor**: `{itc.closure_corridor_km:.2f} km`",
        f"- **ITC Radio Channel**: `{itc.itc_radio_channel}`",
        "",
        "## Scene Convoy Schedule",
        "| Scene | Class | Speed (m/s) | Eff Mu | Braking (m) | Min Gap (m) | Planned Gap (m) | Status |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for s in manifest.scene_specs:
        lines.append(
            f"| {s.scene_index} | `{s.picture_car_class.value}` | {s.convoy_speed_mps:.2f} | "
            f"{s.effective_friction_mu:.3f} | {s.braking_distance_m:.2f} | "
            f"{s.min_safe_convoy_gap_m:.2f} | {s.planned_convoy_gap_m:.2f} | `{s.clearance_status.value}` |"
        )
    if manifest.violations:
        lines.extend(["", "## Safety Violations (Fail-Closed)"])
        for v in manifest.violations:
            lines.append(f"- {v}")
    lines.append("")
    return "\n".join(lines)


def export_picture_car_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterPictureCarManifest] = None,
) -> Dict[str, Path]:
    if manifest is None:
        manifest = getattr(bible, "master_picture_car", None) or compile_picture_car_manifest(bible)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    manifest_path = out / "picture_car_manifest.json"
    manifest_path.write_text(compile_picture_car_json(bible, manifest), encoding="utf-8")

    physics_csv_path = out / "convoy_spacing_physics.csv"
    physics_csv_path.write_text(
        compile_convoy_spacing_physics_csv(bible, manifest), encoding="utf-8"
    )

    load_csv_path = out / "insert_trailer_load_sheet.csv"
    load_csv_path.write_text(
        compile_insert_trailer_load_sheet_csv(bible, manifest), encoding="utf-8"
    )

    itc_path = out / "rolling_roadblock_itc.md"
    itc_path.write_text(compile_rolling_roadblock_itc_md(bible, manifest), encoding="utf-8")

    return {
        "picture_car_json": manifest_path,
        "convoy_physics_csv": physics_csv_path,
        "trailer_load_csv": load_csv_path,
        "roadblock_itc_md": itc_path,
    }


__all__ = [
    "GRAVITY_MPS2",
    "MIN_SAFE_FRICTION_MU",
    "MIN_DRAWBAR_SAFETY_FACTOR",
    "compute_load_degraded_mu",
    "compute_convoy_braking_distance_m",
    "compute_min_safe_convoy_gap_m",
    "evaluate_convoy_safety",
    "compile_picture_car_manifest",
    "compile_picture_car_json",
    "compile_convoy_spacing_physics_csv",
    "compile_insert_trailer_load_sheet_csv",
    "compile_rolling_roadblock_itc_md",
    "export_picture_car_bundle",
]
