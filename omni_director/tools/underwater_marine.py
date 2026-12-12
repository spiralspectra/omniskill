"""PM-FEAT-067: Underwater Cinematography, Submersible Optics & Marine Logistics Engine.

Deterministic hydrodynamic light absorption & Beer-Lambert Law attenuation modeling,
hydrostatic pressure calculations, No-Decompression Limits (NDL) dive safety,
Mode A (static immersion) vs Mode B (continuous depth-gradient) multi-diver safety ratios,
optical dome/flat port refraction compensation, and marine vessel support logistics.
"""

from __future__ import annotations

import csv
import hashlib
import io
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    DiveLogisticsSpec,
    DiveSafetyClearanceEnum,
    MasterProductionBible,
    MasterUnderwaterMarineManifest,
    SceneUnderwaterSpec,
    StorytellingMode,
    UnderwaterHousingTypeEnum,
    UnderwaterOpticsSpec,
    WaterBodyTypeEnum,
)

GRAVITY_MPS2 = 9.80665
ATMOSPHERIC_PRESSURE_BAR = 1.01325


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


def compute_beer_lambert_transmission(alpha_m_inv: float, depth_m: float) -> float:
    """Computes light transmission fraction T = exp(-alpha * depth) under Beer-Lambert law.

    Fail-closed to 0.0 on None, bool, non-finite, negative alpha, or negative depth.
    """
    if alpha_m_inv is None or depth_m is None:
        return 0.0
    if isinstance(alpha_m_inv, bool) or isinstance(depth_m, bool):
        return 0.0
    try:
        a = float(alpha_m_inv)
        d = float(depth_m)
    except (ValueError, TypeError):
        return 0.0
    if not (math.isfinite(a) and math.isfinite(d)):
        return 0.0
    if a < 0.0 or d < 0.0:
        return 0.0
    return round(math.exp(-a * d), 6)


def compute_hydrostatic_pressure_bar(
    depth_m: float,
    water_density_kg_m3: float = 1025.0,
) -> float:
    """Computes absolute hydrostatic pressure in bar: P = P_atm + (rho * g * h) / 100000.

    Fail-closed to 0.0 on invalid, non-finite, negative depth, or non-positive water density.
    """
    if depth_m is None or water_density_kg_m3 is None:
        return 0.0
    if isinstance(depth_m, bool) or isinstance(water_density_kg_m3, bool):
        return 0.0
    try:
        d = float(depth_m)
        rho = float(water_density_kg_m3)
    except (ValueError, TypeError):
        return 0.0
    if not (math.isfinite(d) and math.isfinite(rho)):
        return 0.0
    if d < 0.0 or rho <= 0.0:
        return 0.0
    pressure = ATMOSPHERIC_PRESSURE_BAR + (rho * GRAVITY_MPS2 * d) / 100000.0
    return round(pressure, 4)


def compute_red_compensation_stops(
    depth_m: float,
    alpha_m_inv: float = 0.30,
) -> float:
    """Computes required red-channel optical compensation in stops (capped at 6.0 EV).

    Fail-closed to 0.0 on invalid/negative inputs.
    """
    if depth_m is None or alpha_m_inv is None:
        return 0.0
    if isinstance(depth_m, bool) or isinstance(alpha_m_inv, bool):
        return 0.0
    try:
        d = float(depth_m)
        a = float(alpha_m_inv)
    except (ValueError, TypeError):
        return 0.0
    if not (math.isfinite(d) and math.isfinite(a)):
        return 0.0
    if d < 0.0 or a < 0.0:
        return 0.0
    eff_alpha = max(a, 0.05)
    stops = round(d * eff_alpha * 1.442695, 2)
    return min(6.0, max(0.0, stops))


def compute_no_decompression_limit_min(depth_m: float) -> float:
    """Computes US Navy recreational No-Decompression Limit (NDL) in minutes for a given depth.

    Fail-closed to 0.0 on invalid or negative depth.
    """
    if depth_m is None or isinstance(depth_m, bool):
        return 0.0
    try:
        d = float(depth_m)
    except (ValueError, TypeError):
        return 0.0
    if not math.isfinite(d) or d < 0.0:
        return 0.0
    if d <= 9.0:
        return 120.0
    elif d <= 15.0:
        return 60.0
    elif d <= 18.0:
        return 45.0
    elif d <= 24.0:
        return 25.0
    elif d <= 30.0:
        return 15.0
    else:
        return 5.0


def evaluate_underwater_safety(
    scene_spec: SceneUnderwaterSpec,
    mode_b: bool = False,
) -> Tuple[DiveSafetyClearanceEnum, List[str]]:
    """Audits per-scene underwater housing ratings, NDL, ocean currents, vessel support & diver safety ratios."""
    violations: List[str] = []
    dl = scene_spec.dive_logistics
    depth = dl.target_depth_m
    rating = dl.housing_depth_rating_m
    status = DiveSafetyClearanceEnum.CLEARED

    # 1. Depth rating check: target_depth_m > 0.80 * housing_depth_rating_m
    if depth > (0.80 * rating + 1e-6):
        violations.append(
            f"Target depth ({depth:.2f}m) exceeds 80% of housing depth rating ({rating:.2f}m; limit {0.80 * rating:.2f}m)."
        )
        status = DiveSafetyClearanceEnum.REJECTED

    # 2. Vessel check: vessel_required and support_vessels_count < 1
    if dl.vessel_required and dl.support_vessels_count < 1:
        violations.append(
            f"Offshore marine operation requires at least 1 support vessel (found {dl.support_vessels_count})."
        )
        status = DiveSafetyClearanceEnum.REJECTED

    # 3. Current check: current_speed_knots > 2.5
    if dl.current_speed_knots > 2.5:
        violations.append(
            f"Current speed ({dl.current_speed_knots:.2f} kts) exceeds 2.5 kts safety threshold."
        )
        if status != DiveSafetyClearanceEnum.REJECTED:
            status = DiveSafetyClearanceEnum.CURRENT_HOLD

    # 4. NDL check: bottom_time_minutes > no_decompression_limit_min
    if dl.bottom_time_minutes > dl.no_decompression_limit_min:
        violations.append(
            f"Bottom time ({dl.bottom_time_minutes:.1f} min) exceeds No-Decompression Limit ({dl.no_decompression_limit_min:.1f} min)."
        )
        if status not in (DiveSafetyClearanceEnum.REJECTED, DiveSafetyClearanceEnum.CURRENT_HOLD):
            status = DiveSafetyClearanceEnum.DECOMPRESSION_RESTRICTED

    # 5. Mode B safety diver ratio: submerged > 3.0m requires ratio >= 2.0
    if mode_b and scene_spec.is_submerged and depth > 3.0 and dl.safety_diver_ratio < 2.0:
        violations.append(
            f"Mode B continuous immersion at {depth:.2f}m (>3.0m) requires safety diver ratio >= 2.0 (current {dl.safety_diver_ratio:.2f})."
        )
        if status not in (
            DiveSafetyClearanceEnum.REJECTED,
            DiveSafetyClearanceEnum.CURRENT_HOLD,
            DiveSafetyClearanceEnum.DECOMPRESSION_RESTRICTED,
        ):
            status = DiveSafetyClearanceEnum.SAFETY_TETHER_REQUIRED

    return status, violations


_DEFAULT_DOMAIN_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "water_body_type": WaterBodyTypeEnum.SPLASH_TROUGH_WADING,
        "housing_type": UnderwaterHousingTypeEnum.SPLASH_BAG_SURFACE_HOUSING,
        "housing_model": "HydroShield Splash Bag IP67 + Rain Spinner",
        "port_type": "splash_shield",
        "target_depth_m": 0.35,
        "housing_depth_rating_m": 5.0,
        "alpha_a": 0.06,
        "alpha_b": 0.08,
        "water_density": 1000.0,
        "water_temp_c": 20.0,
        "vessel_required": False,
        "support_vessels": 0,
        "dive_team": 0,
        "safety_diver_ratio": 1.0,
        "is_submerged": False,
    },
    "culinary_asmr": {
        "water_body_type": WaterBodyTypeEnum.TABLETOP_MACRO_IMMERSION,
        "housing_type": UnderwaterHousingTypeEnum.MACRO_SUBMERSIBLE_PROBE,
        "housing_model": "Laowa/Probe IP68 Optical Glass Tip",
        "port_type": "flat",
        "target_depth_m": 0.25,
        "housing_depth_rating_m": 3.0,
        "alpha_a": 0.04,
        "alpha_b": 0.05,
        "water_density": 1000.0,
        "water_temp_c": 22.0,
        "vessel_required": False,
        "support_vessels": 0,
        "dive_team": 0,
        "safety_diver_ratio": 1.0,
        "is_submerged": True,
    },
    "luxury_fashion": {
        "water_body_type": WaterBodyTypeEnum.HEATED_STUDIO_TANK,
        "housing_type": UnderwaterHousingTypeEnum.NAUTICAM_CINEMA_DOME,
        "housing_model": "Nauticam Cinema 250mm Optical Acrylic Dome",
        "port_type": "dome",
        "target_depth_m": 2.5,
        "housing_depth_rating_m": 30.0,
        "alpha_a": 0.05,
        "alpha_b": 0.07,
        "water_density": 1000.0,
        "water_temp_c": 32.0,
        "vessel_required": False,
        "support_vessels": 0,
        "dive_team": 2,
        "safety_diver_ratio": 2.0,
        "is_submerged": True,
    },
    "kinetic_action": {
        "water_body_type": WaterBodyTypeEnum.OPEN_OCEAN_OFFSHORE,
        "housing_type": UnderwaterHousingTypeEnum.HYDROFLEX_SUBMERSIBLE_RIG,
        "housing_model": "HydroFlex DeepWater Cinema Housing (30m)",
        "port_type": "dome",
        "target_depth_m": 12.0,
        "housing_depth_rating_m": 30.0,
        "alpha_a": 0.18,
        "alpha_b": 0.30,
        "water_density": 1025.0,
        "water_temp_c": 18.5,
        "vessel_required": True,
        "support_vessels": 2,
        "dive_team": 4,
        "safety_diver_ratio": 2.0,
        "is_submerged": True,
    },
    "tech_hardware": {
        "water_body_type": WaterBodyTypeEnum.INGRESS_TEST_CHAMBER,
        "housing_type": UnderwaterHousingTypeEnum.BOROSILICATE_LAB_PORT,
        "housing_model": "ISO-IPX8 Borosilicate Optical Viewport",
        "port_type": "flat",
        "target_depth_m": 1.5,
        "housing_depth_rating_m": 15.0,
        "alpha_a": 0.03,
        "alpha_b": 0.04,
        "water_density": 1000.0,
        "water_temp_c": 20.0,
        "vessel_required": False,
        "support_vessels": 0,
        "dive_team": 0,
        "safety_diver_ratio": 1.0,
        "is_submerged": True,
    },
    "architectural_sanctuary": {
        "water_body_type": WaterBodyTypeEnum.REFLECTING_POOL_SKIM,
        "housing_type": UnderwaterHousingTypeEnum.SPLASH_BAG_SURFACE_HOUSING,
        "housing_model": "PoleCam Waterproof Gimbal Splash Housing",
        "port_type": "dome",
        "target_depth_m": 0.5,
        "housing_depth_rating_m": 5.0,
        "alpha_a": 0.05,
        "alpha_b": 0.06,
        "water_density": 1000.0,
        "water_temp_c": 21.0,
        "vessel_required": False,
        "support_vessels": 0,
        "dive_team": 0,
        "safety_diver_ratio": 1.0,
        "is_submerged": False,
    },
}


def get_domain_underwater_marine_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Retrieve default calibration profile for a domain archetype."""
    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "automotive_robotics"
    elif hasattr(domain_or_bible, "domain_archetype"):
        resolved = _resolve_domain_str(domain_or_bible)
    else:
        resolved = str(getattr(domain_or_bible, "value", domain_or_bible)).lower().strip()
    base = _DEFAULT_DOMAIN_PROFILES.get(resolved, _DEFAULT_DOMAIN_PROFILES["automotive_robotics"])
    return dict(base)


def _build_default_scene_underwater_spec(
    scene_index: int,
    prof: Dict[str, Any],
    mode_b: bool,
) -> SceneUnderwaterSpec:
    is_sub = bool(prof.get("is_submerged", False))
    base_depth = float(prof.get("target_depth_m", 0.0))
    rating = float(prof.get("housing_depth_rating_m", 5.0))
    alpha = float(prof.get("alpha_b" if mode_b else "alpha_a", 0.05))
    density = float(prof.get("water_density", prof.get("water_density_kg_m3", 1000.0)))
    temp_c = float(prof.get("water_temp_c", 22.0))
    vessel_req = bool(prof.get("vessel_required", False))
    vessels = int(prof.get("support_vessels", prof.get("support_vessels_count", 0)))
    team = int(prof.get("dive_team", prof.get("dive_team_count", 0)))
    safety_ratio = float(prof.get("safety_diver_ratio", 1.0))

    if mode_b and is_sub:
        depth_step = 0.25 if base_depth < 5.0 else 0.50
        target_depth = round(min(base_depth + (scene_index - 1) * depth_step, rating * 0.75), 2)
        if target_depth > 3.0:
            safety_ratio = max(safety_ratio, 2.0)
    else:
        target_depth = round(base_depth, 2)

    pressure = compute_hydrostatic_pressure_bar(target_depth, density)
    transmission = compute_beer_lambert_transmission(alpha, target_depth)
    red_stops = compute_red_compensation_stops(target_depth, alpha)
    ndl = compute_no_decompression_limit_min(target_depth)
    bottom_time = float(prof.get("bottom_time_minutes", 15.0 if is_sub else 0.0))
    current_kts = float(prof.get("current_speed_knots", 0.5 if (vessel_req and is_sub) else 0.0))

    red_loss = round(
        max(0.0, min(100.0, (1.0 - math.exp(-max(alpha * 2.0, 0.30) * target_depth)) * 100.0)),
        2,
    )

    enum_violations: List[str] = []
    raw_wb_type = prof.get("water_body_type", WaterBodyTypeEnum.SPLASH_TROUGH_WADING)
    if not isinstance(raw_wb_type, WaterBodyTypeEnum):
        try:
            wb_type = WaterBodyTypeEnum(str(raw_wb_type))
        except ValueError:
            enum_violations.append(
                f"Invalid water_body_type override '{raw_wb_type}' - failing closed"
            )
            wb_type = WaterBodyTypeEnum.SPLASH_TROUGH_WADING
    else:
        wb_type = raw_wb_type

    raw_h_type = prof.get("housing_type", UnderwaterHousingTypeEnum.SPLASH_BAG_SURFACE_HOUSING)
    if not isinstance(raw_h_type, UnderwaterHousingTypeEnum):
        try:
            h_type = UnderwaterHousingTypeEnum(str(raw_h_type))
        except ValueError:
            enum_violations.append(
                f"Invalid housing_type override '{raw_h_type}' - failing closed"
            )
            h_type = UnderwaterHousingTypeEnum.SPLASH_BAG_SURFACE_HOUSING
    else:
        h_type = raw_h_type

    optics = UnderwaterOpticsSpec(
        housing_type=h_type,
        housing_model=str(prof.get("housing_model", "Splash Bag IP67")),
        port_type=str(prof.get("port_type", "splash_shield")),
        water_refraction_index=1.333,
        attenuation_alpha_m_inv=round(alpha, 4),
        light_transmission_pct=round(transmission * 100.0, 2),
        red_channel_loss_pct=red_loss,
        red_compensation_stops=round(red_stops, 2),
    )

    dive_logistics = DiveLogisticsSpec(
        target_depth_m=round(target_depth, 2),
        housing_depth_rating_m=round(rating, 2),
        hydrostatic_pressure_bar=round(pressure, 4),
        water_density_kg_m3=round(density, 1),
        bottom_time_minutes=round(bottom_time, 1),
        no_decompression_limit_min=round(ndl, 1),
        water_temp_c=round(temp_c, 1),
        current_speed_knots=round(current_kts, 2),
        vessel_required=vessel_req,
        support_vessels_count=vessels,
        safety_diver_ratio=round(safety_ratio, 2),
        dive_team_count=team,
    )

    dummy_spec = SceneUnderwaterSpec(
        scene_index=scene_index,
        water_body_type=wb_type,
        is_submerged=is_sub,
        optics=optics,
        dive_logistics=dive_logistics,
        clearance_status=DiveSafetyClearanceEnum.CLEARED,
    )
    status, violations = evaluate_underwater_safety(dummy_spec, mode_b=mode_b)
    if enum_violations:
        violations = list(violations) + enum_violations
        status = DiveSafetyClearanceEnum.REJECTED

    token = (
        f"[UNDERWATER_MARINE: {wb_type.value} depth={target_depth:.2f}m "
        f"alpha={alpha:.2f} P={pressure:.2f}bar status={status.value}]"
    )

    return SceneUnderwaterSpec(
        scene_index=scene_index,
        water_body_type=wb_type,
        is_submerged=is_sub,
        optics=optics,
        dive_logistics=dive_logistics,
        clearance_status=status,
        prompt_token=token,
        violations=violations,
    )


def compile_underwater_marine_manifest(
    bible: MasterProductionBible,
    profile: Optional[Dict[str, Any]] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterUnderwaterMarineManifest:
    """Compiles the deterministic MasterUnderwaterMarineManifest for a MasterProductionBible."""
    domain = _resolve_domain_str(bible)
    mode_b = _is_mode_b(bible)
    mode_label = "B" if mode_b else "A"

    prof = dict(_DEFAULT_DOMAIN_PROFILES.get(domain, _DEFAULT_DOMAIN_PROFILES["automotive_robotics"]))
    override_prof = profile if profile is not None else domain_profile
    if isinstance(override_prof, dict):
        prof.update(override_prof)

    scene_specs: List[SceneUnderwaterSpec] = []
    all_violations: List[str] = []
    max_depth = 0.0
    max_pressure = ATMOSPHERIC_PRESSURE_BAR
    housing_rating = float(prof.get("housing_depth_rating_m", 5.0))
    alpha_val = float(prof.get("alpha_b" if mode_b else "alpha_a", 0.05))
    min_trans = 100.0
    max_red_stops = 0.0
    max_dive_team = int(prof.get("dive_team", prof.get("dive_team_count", 0)))
    any_vessel_req = bool(prof.get("vessel_required", False))

    for idx, scene in enumerate(bible.scenes, start=1):
        _raw_s_idx = getattr(scene, "scene_index", None)
        s_idx = int(_raw_s_idx) if _raw_s_idx is not None else idx
        spec = getattr(scene, "underwater_marine_spec", None)
        if spec is None or override_prof is not None:
            spec = _build_default_scene_underwater_spec(s_idx, prof, mode_b)
        else:
            # Recompute physics deterministically on existing spec
            dl = spec.dive_logistics
            opt = spec.optics
            depth = dl.target_depth_m
            density = dl.water_density_kg_m3
            alpha = opt.attenuation_alpha_m_inv

            p = compute_hydrostatic_pressure_bar(depth, density)
            dl.hydrostatic_pressure_bar = p
            ndl = compute_no_decompression_limit_min(depth)
            dl.no_decompression_limit_min = ndl

            trans = compute_beer_lambert_transmission(alpha, depth)
            opt.light_transmission_pct = round(trans * 100.0, 2)
            stops = compute_red_compensation_stops(depth, alpha)
            opt.red_compensation_stops = stops

            status, scene_violations = evaluate_underwater_safety(spec, mode_b=mode_b)
            spec.clearance_status = status
            spec.violations = scene_violations
            spec.prompt_token = (
                f"[UNDERWATER_MARINE: {spec.water_body_type.value} depth={depth:.2f}m "
                f"alpha={alpha:.2f} P={p:.2f}bar status={status.value}]"
            )

        if spec.violations:
            all_violations.extend([f"Scene {s_idx}: {v}" for v in spec.violations])

        scene.underwater_marine_spec = spec
        scene_specs.append(spec)

        max_depth = max(max_depth, spec.dive_logistics.target_depth_m)
        max_pressure = max(max_pressure, spec.dive_logistics.hydrostatic_pressure_bar)
        housing_rating = min(housing_rating, spec.dive_logistics.housing_depth_rating_m)
        min_trans = min(min_trans, spec.optics.light_transmission_pct)
        max_red_stops = max(max_red_stops, spec.optics.red_compensation_stops)
        max_dive_team = max(max_dive_team, spec.dive_logistics.dive_team_count)
        if spec.dive_logistics.vessel_required:
            any_vessel_req = True

    if not scene_specs:
        min_trans = 100.0
        max_depth = float(prof.get("target_depth_m", 0.0))
        max_pressure = compute_hydrostatic_pressure_bar(
            max_depth, float(prof.get("water_density", 1000.0))
        )
        stops = compute_red_compensation_stops(max_depth, alpha_val)
        max_red_stops = stops

    open_holds = len(all_violations)
    cleared = open_holds == 0

    if cleared:
        overall_status = DiveSafetyClearanceEnum.CLEARED
    elif any(s.clearance_status == DiveSafetyClearanceEnum.REJECTED for s in scene_specs):
        overall_status = DiveSafetyClearanceEnum.REJECTED
    elif any(s.clearance_status == DiveSafetyClearanceEnum.CURRENT_HOLD for s in scene_specs):
        overall_status = DiveSafetyClearanceEnum.CURRENT_HOLD
    elif any(s.clearance_status == DiveSafetyClearanceEnum.DECOMPRESSION_RESTRICTED for s in scene_specs):
        overall_status = DiveSafetyClearanceEnum.DECOMPRESSION_RESTRICTED
    elif any(s.clearance_status == DiveSafetyClearanceEnum.SAFETY_TETHER_REQUIRED for s in scene_specs):
        overall_status = DiveSafetyClearanceEnum.SAFETY_TETHER_REQUIRED
    else:
        overall_status = DiveSafetyClearanceEnum.REJECTED

    raw_wb_type = prof.get("water_body_type", WaterBodyTypeEnum.SPLASH_TROUGH_WADING)
    if not isinstance(raw_wb_type, WaterBodyTypeEnum):
        try:
            wb_type = WaterBodyTypeEnum(str(raw_wb_type))
        except ValueError:
            wb_type = WaterBodyTypeEnum.SPLASH_TROUGH_WADING
    else:
        wb_type = raw_wb_type

    sig_payload = (
        f"{bible.project_title}|{domain}|{mode_label}|{wb_type.value}|"
        f"{len(scene_specs)}|{max_depth:.2f}|{max_pressure:.4f}|{alpha_val:.4f}|{cleared}"
    )
    token = f"UM-{hashlib.sha256(sig_payload.encode('utf-8')).hexdigest()[:12].upper()}"

    manifest = MasterUnderwaterMarineManifest(
        underwater_marine_token=token,
        domain_archetype=domain,
        storytelling_mode=mode_label,
        water_body_type=wb_type,
        max_depth_m=round(max_depth, 2),
        housing_depth_rating_m=round(housing_rating, 2),
        max_hydrostatic_pressure_bar=round(max_pressure, 4),
        water_attenuation_alpha=round(alpha_val, 4),
        min_light_transmission_pct=round(min_trans, 2),
        red_compensation_stops=round(max_red_stops, 2),
        dive_team_count=max_dive_team,
        vessel_required=any_vessel_req,
        open_safety_holds=open_holds,
        underwater_marine_cleared=cleared,
        clearance_status=overall_status,
        scene_specs=scene_specs,
        violations=all_violations,
        notes=(
            f"Mode {mode_label} {domain} marine logistics calibrated across {len(scene_specs)} scene(s); "
            f"max depth {max_depth:.2f}m, max pressure {max_pressure:.3f}bar, transmission {min_trans:.1f}%."
        ),
    )

    try:
        bible.master_underwater_marine = manifest
    except Exception:
        pass

    return manifest


# Canonical alias
synthesize_underwater_marine_manifest = compile_underwater_marine_manifest


def compile_underwater_marine_json(
    bible: MasterProductionBible,
    manifest: Optional[MasterUnderwaterMarineManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_underwater_marine", None) or compile_underwater_marine_manifest(bible)
    return manifest.model_dump_json(indent=2)


def compile_hydrodynamic_light_absorption_csv(
    bible: MasterProductionBible,
    manifest: Optional[MasterUnderwaterMarineManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_underwater_marine", None) or compile_underwater_marine_manifest(bible)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Scene",
        "Water Body Type",
        "Is Submerged",
        "Depth (m)",
        "Pressure (bar)",
        "Attenuation Alpha (1/m)",
        "Transmission (%)",
        "Red Loss (%)",
        "Red Compensation (stops)",
        "Status",
    ])
    for s in manifest.scene_specs:
        opt = s.optics
        dl = s.dive_logistics
        writer.writerow([
            _csv_safe(s.scene_index),
            _csv_safe(s.water_body_type.value),
            _csv_safe(s.is_submerged),
            _csv_safe(round(dl.target_depth_m, 2)),
            _csv_safe(round(dl.hydrostatic_pressure_bar, 4)),
            _csv_safe(round(opt.attenuation_alpha_m_inv, 4)),
            _csv_safe(round(opt.light_transmission_pct, 2)),
            _csv_safe(round(opt.red_channel_loss_pct, 2)),
            _csv_safe(round(opt.red_compensation_stops, 2)),
            _csv_safe(s.clearance_status.value),
        ])
    return output.getvalue()


def compile_diver_safety_roster_csv(
    bible: MasterProductionBible,
    manifest: Optional[MasterUnderwaterMarineManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_underwater_marine", None) or compile_underwater_marine_manifest(bible)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Scene",
        "Housing Model",
        "Port Type",
        "Depth (m)",
        "Depth Rating (m)",
        "Bottom Time (min)",
        "NDL (min)",
        "Water Temp (C)",
        "Current (kts)",
        "Vessel Required",
        "Support Vessels",
        "Dive Team",
        "Safety Diver Ratio",
        "Status",
    ])
    for s in manifest.scene_specs:
        opt = s.optics
        dl = s.dive_logistics
        writer.writerow([
            _csv_safe(s.scene_index),
            _csv_safe(opt.housing_model),
            _csv_safe(opt.port_type),
            _csv_safe(round(dl.target_depth_m, 2)),
            _csv_safe(round(dl.housing_depth_rating_m, 2)),
            _csv_safe(round(dl.bottom_time_minutes, 1)),
            _csv_safe(round(dl.no_decompression_limit_min, 1)),
            _csv_safe(round(dl.water_temp_c, 1)),
            _csv_safe(round(dl.current_speed_knots, 2)),
            _csv_safe(dl.vessel_required),
            _csv_safe(dl.support_vessels_count),
            _csv_safe(dl.dive_team_count),
            _csv_safe(round(dl.safety_diver_ratio, 2)),
            _csv_safe(s.clearance_status.value),
        ])
    return output.getvalue()


def compile_underwater_housing_spec_md(
    bible: MasterProductionBible,
    manifest: Optional[MasterUnderwaterMarineManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_underwater_marine", None) or compile_underwater_marine_manifest(bible)

    lines = [
        f"# Underwater Cinematography, Submersible Optics & Marine Logistics — {bible.project_title}",
        "",
        f"- **Manifest Token**: `{manifest.underwater_marine_token}`",
        f"- **Domain Archetype**: `{manifest.domain_archetype}` (Mode `{manifest.storytelling_mode}`)",
        f"- **Water Body Type**: `{manifest.water_body_type.value}`",
        f"- **Clearance Status**: `{manifest.clearance_status.value}`",
        f"- **Underwater Marine Cleared**: `{manifest.underwater_marine_cleared}`",
        f"- **Open Safety Holds**: `{manifest.open_safety_holds}`",
        "",
        "## Submersible Optics & Hydrodynamics Summary",
        f"- **Peak Target Depth**: `{manifest.max_depth_m:.2f} m`",
        f"- **Housing Depth Rating**: `{manifest.housing_depth_rating_m:.1f} m`",
        f"- **Peak Hydrostatic Pressure**: `{manifest.max_hydrostatic_pressure_bar:.4f} bar`",
        f"- **Water Attenuation Alpha**: `{manifest.water_attenuation_alpha:.4f} m⁻¹`",
        f"- **Min Light Transmission**: `{manifest.min_light_transmission_pct:.1f}%`",
        f"- **Red Channel Compensation**: `{manifest.red_compensation_stops:.2f} stops`",
        "",
        "## Marine Logistics & Dive Safety Roster",
        f"- **Vessel Required**: `{manifest.vessel_required}`",
        f"- **Dive Team Size**: `{manifest.dive_team_count}` personnel",
        f"- **Safety Holds**: `{manifest.open_safety_holds}`",
        "",
        "## Scene Immersion & Housing Breakdown",
        "| Scene | Water Body | Submerged | Housing | Depth (m) | Pressure (bar) | Transmission (%) | Red Stops | Status |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for s in manifest.scene_specs:
        opt = s.optics
        dl = s.dive_logistics
        lines.append(
            f"| {s.scene_index} | `{s.water_body_type.value}` | `{s.is_submerged}` | "
            f"{opt.housing_model} ({opt.port_type}) | {dl.target_depth_m:.2f} | "
            f"{dl.hydrostatic_pressure_bar:.4f} | {opt.light_transmission_pct:.1f}% | "
            f"+{opt.red_compensation_stops:.2f} EV | `{s.clearance_status.value}` |"
        )
    if manifest.violations:
        lines.extend(["", "## Safety Violations (Fail-Closed)"])
        for v in manifest.violations:
            lines.append(f"- {v}")
    lines.append("")
    return "\n".join(lines)


def export_underwater_marine_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    fps: int = 24,
    manifest: Optional[MasterUnderwaterMarineManifest] = None,
) -> Dict[str, Path]:
    if manifest is None:
        manifest = getattr(bible, "master_underwater_marine", None) or compile_underwater_marine_manifest(bible)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    manifest_path = out / "underwater_marine_manifest.json"
    manifest_path.write_text(compile_underwater_marine_json(bible, manifest), encoding="utf-8")

    absorption_path = out / "hydrodynamic_light_absorption.csv"
    absorption_path.write_text(
        compile_hydrodynamic_light_absorption_csv(bible, manifest), encoding="utf-8"
    )

    roster_path = out / "diver_safety_roster.csv"
    roster_path.write_text(
        compile_diver_safety_roster_csv(bible, manifest), encoding="utf-8"
    )

    spec_path = out / "underwater_housing_spec.md"
    spec_path.write_text(
        compile_underwater_housing_spec_md(bible, manifest), encoding="utf-8"
    )

    return {
        "underwater_marine_manifest_json": manifest_path,
        "hydrodynamic_light_absorption_csv": absorption_path,
        "diver_safety_roster_csv": roster_path,
        "underwater_housing_spec_md": spec_path,
    }


__all__ = [
    "ATMOSPHERIC_PRESSURE_BAR",
    "GRAVITY_MPS2",
    "WaterBodyTypeEnum",
    "UnderwaterHousingTypeEnum",
    "DiveSafetyClearanceEnum",
    "UnderwaterOpticsSpec",
    "DiveLogisticsSpec",
    "SceneUnderwaterSpec",
    "MasterUnderwaterMarineManifest",
    "get_domain_underwater_marine_profile",
    "compute_beer_lambert_transmission",
    "compute_hydrostatic_pressure_bar",
    "compute_red_compensation_stops",
    "compute_no_decompression_limit_min",
    "evaluate_underwater_safety",
    "compile_underwater_marine_manifest",
    "synthesize_underwater_marine_manifest",
    "compile_underwater_marine_json",
    "compile_hydrodynamic_light_absorption_csv",
    "compile_diver_safety_roster_csv",
    "compile_underwater_housing_spec_md",
    "export_underwater_marine_bundle",
]
