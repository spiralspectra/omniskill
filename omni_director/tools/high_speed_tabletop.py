"""PM-FEAT-071: High-Speed Tabletop Cinematography, Macro Bellows Optics & Flicker/Thermal Safety Engine.

Deterministic macro bellows effective T-stop & light-loss modeling, Phantom/HFR CineMag RAM
burst duration & sustained offload physics, ballast/PWM flicker modulation analysis, radiometric
subject irradiance & temperature-rise thermal safety gates (including Mode B cumulative dwell),
and formula-neutralized production exports.
"""

from __future__ import annotations

import csv
import hashlib
import io
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    FlickerThermalSafetySpec,
    HighSpeedBurstSpec,
    HighSpeedCameraSystemEnum,
    HighSpeedClearanceStatusEnum,
    LightingBallastTypeEnum,
    MacroOpticsBellowsSpec,
    MasterHighSpeedTabletopManifest,
    MasterProductionBible,
    SceneHighSpeedTabletopSpec,
    StorytellingMode,
)

MODE_A_MAX_FLICKER_PCT = 3.0
MODE_B_MAX_FLICKER_PCT = 1.0
MODE_B_FORBIDDEN_BALLASTS = frozenset(
    {
        LightingBallastTypeEnum.AC_MAGNETIC_60HZ,
        LightingBallastTypeEnum.LOW_FREQ_PWM_LED,
    }
)
RAM_BURST_HEADROOM_FACTOR = 1.25
BASE_STUDIO_LUX_24FPS = 250.0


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


def _neutralize_csv_cell(value: Any) -> str:
    """Leading-whitespace-aware CSV formula injection neutralization."""
    if value is None:
        return ""
    raw = str(value)
    stripped = raw.lstrip()
    if stripped.startswith(("=", "+", "-", "@")) or raw.startswith(("\t", "\r", "\n")):
        return f"'{raw}"
    return raw


def _resolve_domain_str(bible: MasterProductionBible) -> str:
    domain = getattr(bible, "domain_archetype", None) or "culinary_asmr"
    return domain.value if hasattr(domain, "value") else str(domain)


def _is_mode_b(bible: MasterProductionBible) -> bool:
    mode = getattr(bible, "storytelling_mode", None)
    if mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
        return True
    mode_str = str(getattr(mode, "value", mode) or "A").strip().upper()
    return (
        mode_str in ("B", "MODE_B", "MODE B")
        or "MODE B" in mode_str
        or "MODE_B" in mode_str
        or "CONTINUOUS" in mode_str
        or "EXTENSION" in mode_str
        or "ONER" in mode_str
    )


def compute_macro_bellows_optics(
    nominal_t_stop: float,
    magnification_ratio: float,
    circle_of_confusion_mm: float = 0.019,
    working_distance_mm: float = 120.0,
) -> MacroOpticsBellowsSpec:
    """Computes effective T-stop, bellows light loss (stops), and thin-lens macro DoF (mm).

    Equations:
      T_eff = T_nom * (1 + m)
      bellows_loss_stops = 2 * log2(1 + m)
      macro_dof_mm = (2 * T_nom * c * (1 + m)) / m^2   (for m > 0)

    Fail-closed on None, bool, non-finite, or out-of-bounds physical parameters.
    """
    t_nom, ok_t = _safe_finite_float(nominal_t_stop)
    m, ok_m = _safe_finite_float(magnification_ratio)
    coc, ok_c = _safe_finite_float(circle_of_confusion_mm)
    wd, ok_w = _safe_finite_float(working_distance_mm)

    if not all((ok_t, ok_m, ok_c, ok_w)) or t_nom <= 0.0 or m < 0.0 or coc <= 0.0 or wd <= 0.0:
        return MacroOpticsBellowsSpec(
            nominal_t_stop=2.8,
            magnification_ratio=0.0,
            effective_t_stop=99.0,
            bellows_light_loss_stops=12.0,
            circle_of_confusion_mm=0.019,
            macro_dof_mm=0.0,
            working_distance_mm=120.0,
        )

    eff_t = t_nom * (1.0 + m)
    loss_stops = 2.0 * math.log2(1.0 + m)
    if m <= 1e-6:
        dof_mm = 10000.0
    else:
        dof_mm = (2.0 * t_nom * coc * (1.0 + m)) / (m * m)
        dof_mm = min(dof_mm, 10000.0)

    if not (math.isfinite(eff_t) and math.isfinite(loss_stops) and math.isfinite(dof_mm)):
        return MacroOpticsBellowsSpec(
            nominal_t_stop=2.8,
            magnification_ratio=0.0,
            effective_t_stop=99.0,
            bellows_light_loss_stops=12.0,
            circle_of_confusion_mm=0.019,
            macro_dof_mm=0.0,
            working_distance_mm=120.0,
        )

    return MacroOpticsBellowsSpec(
        nominal_t_stop=round(t_nom, 3),
        magnification_ratio=round(m, 4),
        effective_t_stop=round(eff_t, 3),
        bellows_light_loss_stops=round(loss_stops, 3),
        circle_of_confusion_mm=round(coc, 4),
        macro_dof_mm=round(dof_mm, 4),
        working_distance_mm=round(wd, 2),
    )


def compute_cinemag_ram_record_sec(
    ram_buffer_gb: float,
    resolution_w: int,
    resolution_h: int,
    bit_depth: int,
    capture_fps: float,
) -> Tuple[float, float]:
    """Computes uncompressed RAW data rate (Gbps) and maximum CineMag RAM burst duration (sec).

    Returns (raw_data_rate_gbps, max_ram_record_sec).
    Fail-closed to (999.0, 0.0) on None, bool, non-finite, or non-positive inputs.
    """
    ram_gb, ok_ram = _safe_finite_float(ram_buffer_gb)
    w, ok_w = _safe_int(resolution_w, min_val=1)
    h, ok_h = _safe_int(resolution_h, min_val=1)
    bd, ok_b = _safe_int(bit_depth, min_val=1)
    fps, ok_fps = _safe_finite_float(capture_fps)

    if not all((ok_ram, ok_w, ok_h, ok_b, ok_fps)) or ram_gb <= 0.0 or fps <= 0.0:
        return 999.0, 0.0

    bits_per_frame = float(w) * float(h) * float(bd)
    raw_gbps = (bits_per_frame * fps) / 1e9
    if not math.isfinite(raw_gbps) or raw_gbps <= 0.0:
        return 999.0, 0.0

    max_sec = (ram_gb * 8.0) / raw_gbps
    if not math.isfinite(max_sec) or max_sec < 0.0:
        return 999.0, 0.0

    return round(raw_gbps, 3), round(max_sec, 3)


def compute_flicker_modulation_pct(
    ballast_type: Union[LightingBallastTypeEnum, str],
    capture_fps: float,
    shutter_angle_deg: float = 180.0,
    mains_hz: float = 60.0,
    pwm_freq_hz: float = 25000.0,
) -> float:
    """Computes luminous flicker modulation percentage (%) under high-speed shutter integration.

    Fail-closed to 99.0% on None, bool, non-finite, out-of-bounds, or unknown ballast inputs.
    """
    if ballast_type is None or isinstance(ballast_type, bool):
        return 99.0
    if isinstance(ballast_type, LightingBallastTypeEnum):
        b_enum = ballast_type
    elif isinstance(ballast_type, str):
        try:
            b_enum = LightingBallastTypeEnum(ballast_type.strip().lower())
        except ValueError:
            return 99.0
    else:
        return 99.0

    fps, ok_fps = _safe_finite_float(capture_fps)
    angle, ok_ang = _safe_finite_float(shutter_angle_deg)
    mains, ok_m = _safe_finite_float(mains_hz)
    pwm, ok_p = _safe_finite_float(pwm_freq_hz)

    if not all((ok_fps, ok_ang, ok_m, ok_p)):
        return 99.0
    if fps <= 0.0 or angle <= 0.0 or angle > 360.0 or mains <= 0.0 or pwm <= 0.0:
        return 99.0

    t_exp = (angle / 360.0) / fps

    def _sinc_abs(cycles: float) -> float:
        if cycles < 1e-6:
            return 1.0
        return abs(math.sin(math.pi * cycles) / (math.pi * cycles))

    if b_enum == LightingBallastTypeEnum.DC_FLICKER_FREE_LED:
        mod_pct = min(0.5, 0.08 + 0.00005 * fps)
    elif b_enum == LightingBallastTypeEnum.HIGH_SPEED_HMI_1000HZ:
        if fps <= 1000.0:
            mod_pct = 0.25 + 0.0002 * fps
        else:
            mod_pct = 0.45 + 2.4 * ((fps - 1000.0) / 1000.0)
    elif b_enum == LightingBallastTypeEnum.TUNGSTEN_CONTINUOUS:
        # Studio filament thermal inertia attenuates 2*mains_hz ripple at low FPS, rises at HFR
        cycles = 2.0 * mains * t_exp
        mod_pct = 0.15 + 2.10 * _sinc_abs(cycles)
    elif b_enum == LightingBallastTypeEnum.AC_MAGNETIC_60HZ:
        cycles = 2.0 * mains * t_exp
        mod_pct = 1.50 + 35.0 * _sinc_abs(cycles)
    elif b_enum == LightingBallastTypeEnum.LOW_FREQ_PWM_LED:
        cycles = pwm * t_exp
        edge_alias = (
            0.0
            if pwm >= 20.0 * fps
            else 12.0 * (1.0 - min(1.0, pwm / (20.0 * fps)))
        )
        mod_pct = 45.0 * _sinc_abs(cycles) + edge_alias
    else:
        return 99.0

    if not math.isfinite(mod_pct):
        return 99.0
    return round(max(0.0, min(99.0, mod_pct)), 3)


def compute_subject_temp_rise_c(
    required_lux: float,
    luminous_efficacy_lm_w: float = 95.0,
    dwell_seconds: float = 12.0,
    areal_heat_capacity_j_m2_k: float = 14000.0,
) -> Tuple[float, float]:
    """Computes radiant irradiance (W/m^2) and projected subject temperature rise (deg C).

    Equations:
      irradiance_w_m2 = required_lux / luminous_efficacy_lm_w
      delta_T_c = (irradiance_w_m2 * dwell_seconds) / areal_heat_capacity_j_m2_k

    Returns (radiant_irradiance_w_m2, subject_temp_rise_c).
    Fail-closed to (99999.0, 99.0) on invalid/non-finite/out-of-bounds inputs.
    """
    lux, ok_l = _safe_finite_float(required_lux)
    eff, ok_e = _safe_finite_float(luminous_efficacy_lm_w)
    dwell, ok_d = _safe_finite_float(dwell_seconds)
    cap, ok_c = _safe_finite_float(areal_heat_capacity_j_m2_k)

    if not all((ok_l, ok_e, ok_d, ok_c)) or lux < 0.0 or eff <= 0.0 or dwell < 0.0 or cap <= 0.0:
        return 99999.0, 99.0

    irradiance = lux / eff
    temp_rise = (irradiance * dwell) / cap
    if not (math.isfinite(irradiance) and math.isfinite(temp_rise)):
        return 99999.0, 99.0

    return round(irradiance, 2), round(temp_rise, 4)


def render_high_speed_tabletop_prompt_token(
    spec_or_manifest: Union[SceneHighSpeedTabletopSpec, MasterHighSpeedTabletopManifest, None],
) -> str:
    """Renders deterministic high-speed tabletop prompt/telemetry token for scene or master manifest."""
    if spec_or_manifest is None:
        return "[HIGH_SPEED_TABLETOP: unconfigured]"
    if isinstance(spec_or_manifest, MasterHighSpeedTabletopManifest) or hasattr(
        spec_or_manifest, "high_speed_token"
    ):
        m = spec_or_manifest
        cam_val = (
            m.primary_camera_system.value
            if hasattr(m.primary_camera_system, "value")
            else str(m.primary_camera_system)
        )
        st_val = (
            m.clearance_status.value
            if hasattr(m.clearance_status, "value")
            else str(m.clearance_status)
        )
        return (
            f"[HIGH_SPEED_TABLETOP_MASTER: token={m.high_speed_token} cam={cam_val} "
            f"peak_fps={m.peak_capture_fps:.0f} max_loss={m.max_light_loss_stops:.2f}stops "
            f"max_flicker={m.max_flicker_modulation_pct:.2f}% max_temp=+{m.max_subject_temp_rise_c:.2f}C "
            f"offload={m.total_burst_offload_gb:.1f}GB status={st_val}]"
        )
    if isinstance(spec_or_manifest, SceneHighSpeedTabletopSpec) or hasattr(spec_or_manifest, "burst"):
        s = spec_or_manifest
        cam_val = (
            s.camera_system.value
            if hasattr(s.camera_system, "value")
            else str(s.camera_system)
        )
        st_val = (
            s.clearance_status.value
            if hasattr(s.clearance_status, "value")
            else str(s.clearance_status)
        )
        return (
            f"[HIGH_SPEED_TABLETOP: cam={cam_val} fps={s.burst.capture_fps:.0f} "
            f"shutter={s.burst.shutter_angle_deg:.0f}deg bellows=+{s.macro_optics.bellows_light_loss_stops:.2f}stops "
            f"loss={s.total_light_loss_stops:.2f}stops flicker={s.flicker_thermal.flicker_modulation_pct:.2f}% "
            f"temp=+{s.flicker_thermal.subject_temp_rise_c:.2f}C "
            f"ram={s.burst.burst_duration_sec:.1f}/{s.burst.max_ram_record_sec:.1f}s status={st_val}]"
        )
    return "[HIGH_SPEED_TABLETOP: unconfigured]"


format_high_speed_tabletop_token = render_high_speed_tabletop_prompt_token


def evaluate_scene_high_speed_tabletop(
    scene_spec: SceneHighSpeedTabletopSpec,
    is_mode_b: bool = False,
    extra_violations: Optional[List[str]] = None,
) -> Tuple[HighSpeedClearanceStatusEnum, List[str]]:
    """Deterministically recomputes optics, CineMag RAM burst, flicker, thermal safety & holds.

    Updates `scene_spec` in-place and returns `(clearance_status, violations)`.
    """
    violations: List[str] = list(extra_violations or [])
    burst = scene_spec.burst
    macro_in = scene_spec.macro_optics
    ft = scene_spec.flicker_thermal

    # 1. Recompute macro bellows optics
    macro = compute_macro_bellows_optics(
        nominal_t_stop=macro_in.nominal_t_stop,
        magnification_ratio=macro_in.magnification_ratio,
        circle_of_confusion_mm=macro_in.circle_of_confusion_mm,
        working_distance_mm=macro_in.working_distance_mm,
    )
    scene_spec.macro_optics = macro

    # 2. Recompute exposure, dilation & CineMag RAM record time
    exposure_us = ((burst.shutter_angle_deg / 360.0) / max(burst.capture_fps, 1e-6)) * 1e6
    burst.exposure_us = round(exposure_us, 2)
    burst.playback_dilation_x = round(burst.capture_fps / max(float(burst.editorial_fps), 1.0), 3)
    raw_gbps, max_ram_sec = compute_cinemag_ram_record_sec(
        ram_buffer_gb=burst.ram_buffer_gb,
        resolution_w=burst.resolution_w,
        resolution_h=burst.resolution_h,
        bit_depth=burst.bit_depth,
        capture_fps=burst.capture_fps,
    )
    burst.raw_data_rate_gbps = raw_gbps
    burst.max_ram_record_sec = max_ram_sec
    scene_spec.camera_system = burst.camera_system

    # 3. Total photometric light loss (FPS + shutter + bellows extension)
    fps_shutter_ratio = (burst.capture_fps / max(float(burst.editorial_fps), 1.0)) * (
        180.0 / max(burst.shutter_angle_deg, 1e-6)
    )
    fps_loss_stops = max(0.0, math.log2(max(1e-6, fps_shutter_ratio)))
    total_loss_stops = round(fps_loss_stops + macro.bellows_light_loss_stops, 3)
    scene_spec.total_light_loss_stops = total_loss_stops

    # 4. Flicker modulation & Mode B ballast lock
    mod_pct = compute_flicker_modulation_pct(
        ballast_type=ft.ballast_type,
        capture_fps=burst.capture_fps,
        shutter_angle_deg=burst.shutter_angle_deg,
        mains_hz=ft.mains_hz,
        pwm_freq_hz=ft.pwm_freq_hz,
    )
    ft.flicker_modulation_pct = mod_pct
    max_flicker = MODE_B_MAX_FLICKER_PCT if is_mode_b else MODE_A_MAX_FLICKER_PCT

    flicker_hold = False
    if is_mode_b and ft.ballast_type in MODE_B_FORBIDDEN_BALLASTS:
        flicker_hold = True
        violations.append(
            f"Mode B continuous chain forbids ballast '{ft.ballast_type.value}' at high-speed capture."
        )
    if mod_pct > max_flicker + 1e-9:
        flicker_hold = True
        violations.append(
            f"Flicker modulation ({mod_pct:.3f}%) exceeds Mode {'B' if is_mode_b else 'A'} limit ({max_flicker:.1f}%)."
        )
    ft.flicker_free_ok = not flicker_hold

    # 5. Radiometric irradiance & subject thermal safety
    irradiance_w_m2, temp_rise_c = compute_subject_temp_rise_c(
        required_lux=ft.required_lux,
        luminous_efficacy_lm_w=ft.luminous_efficacy_lm_w,
        dwell_seconds=ft.dwell_seconds,
    )
    ft.radiant_irradiance_w_m2 = irradiance_w_m2
    ft.subject_temp_rise_c = temp_rise_c

    thermal_hold = False
    if temp_rise_c > ft.max_safe_temp_rise_c + 1e-9:
        thermal_hold = True
        violations.append(
            f"Projected subject temperature rise ({temp_rise_c:.3f} C) exceeds safe threshold ({ft.max_safe_temp_rise_c:.2f} C)."
        )
    ft.thermal_safe_ok = not thermal_hold

    # 6. CineMag RAM burst duration vs sustained stream or 1.25x headroom
    ram_hold = False
    unrounded_raw_gbps = (
        (float(burst.resolution_w) * float(burst.resolution_h) * float(burst.bit_depth) * float(burst.capture_fps))
        / 1e9
        if raw_gbps < 999.0
        else 999.0
    )
    streaming_capable = (
        burst.sustained_stream_gbps > 0.0
        and raw_gbps < 999.0
        and unrounded_raw_gbps > 0.0
        and burst.sustained_stream_gbps >= unrounded_raw_gbps - 1e-9
    )
    required_ram_sec = burst.burst_duration_sec * RAM_BURST_HEADROOM_FACTOR
    if not streaming_capable and burst.max_ram_record_sec < required_ram_sec - 1e-9:
        ram_hold = True
        violations.append(
            f"CineMag RAM capacity ({burst.max_ram_record_sec:.2f}s) below 1.25x burst headroom "
            f"({required_ram_sec:.2f}s required for {burst.burst_duration_sec:.2f}s burst at {burst.raw_data_rate_gbps:.2f} Gbps)."
        )

    # 7. Photometric lux deficit check (warn if severely under-lit for capture_fps + bellows stops)
    min_photometric_lux = BASE_STUDIO_LUX_24FPS * (2.0 ** min(total_loss_stops, 12.0)) * 0.45
    lux_warn = False
    if ft.required_lux < min_photometric_lux - 1e-9:
        lux_warn = True
        violations.append(
            f"Allocated illuminance ({ft.required_lux:.0f} lux) below photometric floor "
            f"({min_photometric_lux:.0f} lux) for +{total_loss_stops:.2f} stops total light loss."
        )

    # Priority-ordered fail-closed clearance status
    if thermal_hold:
        status = HighSpeedClearanceStatusEnum.THERMAL_MELT_HOLD
    elif flicker_hold:
        status = HighSpeedClearanceStatusEnum.FLICKER_BANDING_HOLD
    elif ram_hold:
        status = HighSpeedClearanceStatusEnum.RAM_BUFFER_OVERFLOW_HOLD
    elif lux_warn:
        status = HighSpeedClearanceStatusEnum.LUX_DEFICIT_WARN
    elif violations:
        status = HighSpeedClearanceStatusEnum.FLICKER_BANDING_HOLD
    else:
        status = HighSpeedClearanceStatusEnum.CLEARED

    scene_spec.clearance_status = status
    scene_spec.violations = violations
    scene_spec.prompt_token = render_high_speed_tabletop_prompt_token(scene_spec)
    return status, violations


_DEFAULT_DOMAIN_PROFILES: Dict[str, Dict[str, Any]] = {
    "culinary_asmr": {
        "camera_system": HighSpeedCameraSystemEnum.PHANTOM_FLEX4K,
        "capture_fps_a": 1000.0,
        "capture_fps_b": 1000.0,
        "shutter_angle_deg": 180.0,
        "ram_buffer_gb": 128.0,
        "burst_duration_sec": 2.0,
        "nominal_t_stop": 2.8,
        "magnification_ratio": 0.5,
        "working_distance_mm": 110.0,
        "ballast_type": LightingBallastTypeEnum.DC_FLICKER_FREE_LED,
        "luminous_efficacy_lm_w": 110.0,
        "dwell_seconds": 8.0,
        "max_safe_temp_rise_c": 2.0,
    },
    "automotive_robotics": {
        "camera_system": HighSpeedCameraSystemEnum.PHANTOM_VEO4K,
        "capture_fps_a": 500.0,
        "capture_fps_b": 500.0,
        "shutter_angle_deg": 180.0,
        "ram_buffer_gb": 72.0,
        "burst_duration_sec": 2.5,
        "nominal_t_stop": 2.8,
        "magnification_ratio": 0.25,
        "working_distance_mm": 220.0,
        "ballast_type": LightingBallastTypeEnum.HIGH_SPEED_HMI_1000HZ,
        "luminous_efficacy_lm_w": 95.0,
        "dwell_seconds": 12.0,
        "max_safe_temp_rise_c": 5.0,
    },
    "luxury_fashion": {
        "camera_system": HighSpeedCameraSystemEnum.PHANTOM_FLEX4K,
        "capture_fps_a": 480.0,
        "capture_fps_b": 480.0,
        "shutter_angle_deg": 180.0,
        "ram_buffer_gb": 128.0,
        "burst_duration_sec": 3.0,
        "nominal_t_stop": 2.8,
        "magnification_ratio": 0.35,
        "working_distance_mm": 160.0,
        "ballast_type": LightingBallastTypeEnum.DC_FLICKER_FREE_LED,
        "luminous_efficacy_lm_w": 105.0,
        "dwell_seconds": 10.0,
        "max_safe_temp_rise_c": 3.5,
    },
    "kinetic_action": {
        "camera_system": HighSpeedCameraSystemEnum.PHANTOM_FLEX4K,
        "capture_fps_a": 1000.0,
        "capture_fps_b": 960.0,
        "shutter_angle_deg": 180.0,
        "ram_buffer_gb": 128.0,
        "burst_duration_sec": 2.5,
        "nominal_t_stop": 2.8,
        "magnification_ratio": 0.2,
        "working_distance_mm": 250.0,
        "ballast_type": LightingBallastTypeEnum.HIGH_SPEED_HMI_1000HZ,
        "luminous_efficacy_lm_w": 95.0,
        "dwell_seconds": 12.0,
        "max_safe_temp_rise_c": 5.0,
    },
    "tech_hardware": {
        "camera_system": HighSpeedCameraSystemEnum.PHANTOM_VEO4K,
        "capture_fps_a": 480.0,
        "capture_fps_b": 480.0,
        "shutter_angle_deg": 180.0,
        "ram_buffer_gb": 72.0,
        "burst_duration_sec": 2.0,
        "nominal_t_stop": 4.0,
        "magnification_ratio": 0.75,
        "working_distance_mm": 95.0,
        "ballast_type": LightingBallastTypeEnum.DC_FLICKER_FREE_LED,
        "luminous_efficacy_lm_w": 110.0,
        "dwell_seconds": 10.0,
        "max_safe_temp_rise_c": 4.0,
    },
    "architectural_sanctuary": {
        "camera_system": HighSpeedCameraSystemEnum.ARRI_ALEXA35_HFR,
        "capture_fps_a": 120.0,
        "capture_fps_b": 120.0,
        "shutter_angle_deg": 180.0,
        "ram_buffer_gb": 64.0,
        "burst_duration_sec": 4.0,
        "nominal_t_stop": 2.8,
        "magnification_ratio": 0.15,
        "working_distance_mm": 300.0,
        "ballast_type": LightingBallastTypeEnum.DC_FLICKER_FREE_LED,
        "luminous_efficacy_lm_w": 100.0,
        "dwell_seconds": 12.0,
        "max_safe_temp_rise_c": 4.5,
    },
}


def get_domain_high_speed_tabletop_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Retrieves default high-speed tabletop calibration profile for a domain archetype."""
    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "culinary_asmr"
    elif hasattr(domain_or_bible, "domain_archetype"):
        resolved = _resolve_domain_str(domain_or_bible)
    else:
        resolved = str(getattr(domain_or_bible, "value", domain_or_bible)).lower().strip()
    base = _DEFAULT_DOMAIN_PROFILES.get(resolved, _DEFAULT_DOMAIN_PROFILES["culinary_asmr"])
    return dict(base)


def _build_default_scene_high_speed_spec(
    scene_index: int,
    prof: Dict[str, Any],
    mode_b: bool,
) -> SceneHighSpeedTabletopSpec:
    """Synthesizes a calibrated SceneHighSpeedTabletopSpec with strict fail-closed enum parsing."""
    enum_violations: List[str] = []

    raw_cam = prof.get("camera_system", HighSpeedCameraSystemEnum.PHANTOM_FLEX4K)
    if not isinstance(raw_cam, HighSpeedCameraSystemEnum):
        try:
            cam_sys = HighSpeedCameraSystemEnum(str(raw_cam).strip().lower())
        except ValueError:
            enum_violations.append(f"Invalid camera_system override '{raw_cam}' - failing closed.")
            cam_sys = HighSpeedCameraSystemEnum.PHANTOM_FLEX4K
    else:
        cam_sys = raw_cam

    raw_bal = prof.get("ballast_type", LightingBallastTypeEnum.DC_FLICKER_FREE_LED)
    if not isinstance(raw_bal, LightingBallastTypeEnum):
        try:
            ballast = LightingBallastTypeEnum(str(raw_bal).strip().lower())
        except ValueError:
            enum_violations.append(f"Invalid ballast_type override '{raw_bal}' - failing closed.")
            ballast = LightingBallastTypeEnum.AC_MAGNETIC_60HZ
    else:
        ballast = raw_bal

    raw_fps = prof.get("capture_fps", prof.get("capture_fps_b" if mode_b else "capture_fps_a", 1000.0))
    cap_fps, ok_fps = _safe_finite_float(raw_fps)
    if not ok_fps or cap_fps <= 0.0:
        enum_violations.append(f"Invalid capture_fps override '{raw_fps}' - failing closed.")
        cap_fps = 1000.0

    ed_fps, ok_ed = _safe_int(prof.get("editorial_fps", 24), min_val=1)
    if not ok_ed:
        enum_violations.append(f"Invalid editorial_fps override '{prof.get('editorial_fps')}' - failing closed.")
        ed_fps = 24

    shutter_deg, ok_sh = _safe_finite_float(prof.get("shutter_angle_deg", 180.0))
    if not ok_sh or shutter_deg <= 0.0 or shutter_deg > 360.0:
        enum_violations.append(f"Invalid shutter_angle_deg override '{prof.get('shutter_angle_deg')}' - failing closed.")
        shutter_deg = 180.0

    res_w, ok_rw = _safe_int(prof.get("resolution_w", 4096), min_val=1)
    if not ok_rw:
        enum_violations.append(f"Invalid resolution_w override '{prof.get('resolution_w')}' - failing closed.")
        res_w = 4096

    res_h, ok_rh = _safe_int(prof.get("resolution_h", 2160), min_val=1)
    if not ok_rh:
        enum_violations.append(f"Invalid resolution_h override '{prof.get('resolution_h')}' - failing closed.")
        res_h = 2160

    bit_d, ok_bd = _safe_int(prof.get("bit_depth", 12), min_val=8)
    if not ok_bd:
        enum_violations.append(f"Invalid bit_depth override '{prof.get('bit_depth')}' - failing closed.")
        bit_d = 12

    ram_gb, ok_ram = _safe_finite_float(prof.get("ram_buffer_gb", 128.0))
    if not ok_ram or ram_gb <= 0.0:
        enum_violations.append(f"Invalid ram_buffer_gb override '{prof.get('ram_buffer_gb')}' - failing closed.")
        ram_gb = 1.0

    burst_s, ok_bs = _safe_finite_float(prof.get("burst_duration_sec", 2.0))
    if not ok_bs or burst_s <= 0.0:
        enum_violations.append(f"Invalid burst_duration_sec override '{prof.get('burst_duration_sec')}' - failing closed.")
        burst_s = 20.0

    pre_trig, ok_pt = _safe_finite_float(prof.get("pre_trigger_pct", 50.0))
    if not ok_pt or pre_trig < 0.0 or pre_trig > 100.0:
        enum_violations.append(f"Invalid pre_trigger_pct override '{prof.get('pre_trigger_pct')}' - failing closed.")
        pre_trig = 50.0

    sust_gbps, ok_sg = _safe_finite_float(prof.get("sustained_stream_gbps", 0.0))
    if not ok_sg or sust_gbps < 0.0:
        enum_violations.append(f"Invalid sustained_stream_gbps override '{prof.get('sustained_stream_gbps')}' - failing closed.")
        sust_gbps = 0.0

    t_nom, ok_tn = _safe_finite_float(prof.get("nominal_t_stop", 2.8))
    if not ok_tn or t_nom <= 0.0:
        enum_violations.append(f"Invalid nominal_t_stop override '{prof.get('nominal_t_stop')}' - failing closed.")
        t_nom = 2.8

    mag, ok_mg = _safe_finite_float(prof.get("magnification_ratio", 0.5))
    if not ok_mg or mag < 0.0:
        enum_violations.append(f"Invalid magnification_ratio override '{prof.get('magnification_ratio')}' - failing closed.")
        mag = 0.5

    coc_mm, ok_coc = _safe_finite_float(prof.get("circle_of_confusion_mm", 0.019))
    if not ok_coc or coc_mm <= 0.0:
        enum_violations.append("Invalid circle_of_confusion_mm override - failing closed.")
        coc_mm = 0.019

    wd_mm, ok_wd = _safe_finite_float(prof.get("working_distance_mm", 120.0))
    if not ok_wd or wd_mm <= 0.0:
        enum_violations.append("Invalid working_distance_mm override - failing closed.")
        wd_mm = 120.0

    macro = compute_macro_bellows_optics(t_nom, mag, coc_mm, wd_mm)

    fps_shutter_ratio = (cap_fps / float(ed_fps)) * (180.0 / shutter_deg)
    total_loss_est = max(0.0, math.log2(max(1e-6, fps_shutter_ratio))) + macro.bellows_light_loss_stops
    default_lux = round(BASE_STUDIO_LUX_24FPS * (2.0 ** min(total_loss_est, 10.0)), 1)

    req_lux, ok_lx = _safe_finite_float(prof.get("required_lux", default_lux))
    if not ok_lx or req_lux < 0.0:
        enum_violations.append(f"Invalid required_lux override '{prof.get('required_lux')}' - failing closed.")
        req_lux = 0.0

    eff_lm_w, ok_ef = _safe_finite_float(prof.get("luminous_efficacy_lm_w", 95.0))
    if not ok_ef or eff_lm_w <= 0.0:
        enum_violations.append("Invalid luminous_efficacy_lm_w override - failing closed.")
        eff_lm_w = 10.0

    dwell_s, ok_dw = _safe_finite_float(prof.get("dwell_seconds", 10.0))
    if not ok_dw or dwell_s < 0.0:
        enum_violations.append("Invalid dwell_seconds override - failing closed.")
        dwell_s = 120.0

    max_temp, ok_mt = _safe_finite_float(prof.get("max_safe_temp_rise_c", 4.0))
    if not ok_mt or max_temp <= 0.0:
        enum_violations.append("Invalid max_safe_temp_rise_c override - failing closed.")
        max_temp = 0.5

    mains_hz, ok_mh = _safe_finite_float(prof.get("mains_hz", 60.0))
    if not ok_mh or mains_hz <= 0.0:
        enum_violations.append("Invalid mains_hz override - failing closed.")
        mains_hz = 60.0

    pwm_hz, ok_ph = _safe_finite_float(prof.get("pwm_freq_hz", 25000.0))
    if not ok_ph or pwm_hz <= 0.0:
        enum_violations.append("Invalid pwm_freq_hz override - failing closed.")
        pwm_hz = 400.0

    burst = HighSpeedBurstSpec(
        camera_system=cam_sys,
        capture_fps=cap_fps,
        editorial_fps=ed_fps,
        shutter_angle_deg=shutter_deg,
        exposure_us=round(((shutter_deg / 360.0) / cap_fps) * 1e6, 2),
        resolution_w=res_w,
        resolution_h=res_h,
        bit_depth=bit_d,
        ram_buffer_gb=ram_gb,
        burst_duration_sec=burst_s,
        raw_data_rate_gbps=0.0,
        max_ram_record_sec=0.0,
        playback_dilation_x=round(cap_fps / float(ed_fps), 3),
        pre_trigger_pct=pre_trig,
        sustained_stream_gbps=sust_gbps,
    )

    ft = FlickerThermalSafetySpec(
        ballast_type=ballast,
        mains_hz=mains_hz,
        pwm_freq_hz=pwm_hz,
        flicker_modulation_pct=0.0,
        flicker_free_ok=True,
        required_lux=req_lux,
        luminous_efficacy_lm_w=eff_lm_w,
        radiant_irradiance_w_m2=0.0,
        dwell_seconds=dwell_s,
        subject_temp_rise_c=0.0,
        max_safe_temp_rise_c=max_temp,
        thermal_safe_ok=True,
    )

    spec = SceneHighSpeedTabletopSpec(
        scene_index=scene_index,
        camera_system=cam_sys,
        burst=burst,
        macro_optics=macro,
        flicker_thermal=ft,
    )
    evaluate_scene_high_speed_tabletop(spec, is_mode_b=mode_b, extra_violations=enum_violations)
    return spec


def compile_high_speed_tabletop_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterHighSpeedTabletopManifest:
    """Compiles the deterministic MasterHighSpeedTabletopManifest for a MasterProductionBible.

    Fail-closed on empty `scenes`, mutated scene specs, invalid enum overrides, or Mode B
    cumulative thermal rise exceeding safe subject temperature threshold.
    """
    domain = _resolve_domain_str(bible)
    mode_b = _is_mode_b(bible)
    mode_label = "B" if mode_b else "A"
    project_title = str(getattr(bible, "project_title", "") or "Untitled Project")

    prof = get_domain_high_speed_tabletop_profile(domain)
    if isinstance(domain_profile, dict):
        prof.update(domain_profile)

    raw_scenes = list(getattr(bible, "scenes", None) or [])
    scene_specs: List[SceneHighSpeedTabletopSpec] = []
    all_violations: List[str] = []

    if not raw_scenes:
        all_violations.append("No scenes defined in MasterProductionBible for high-speed tabletop compilation (fail-closed).")
        primary_cam = HighSpeedCameraSystemEnum.PHANTOM_FLEX4K
        sig_payload = f"{project_title}|{domain}|{mode_label}|0|EMPTY|False"
        token = f"HS-{hashlib.sha256(sig_payload.encode('utf-8')).hexdigest()[:12].upper()}"
        manifest = MasterHighSpeedTabletopManifest(
            high_speed_token=token,
            project_title=project_title,
            domain_archetype=domain,
            storytelling_mode=mode_label,
            primary_camera_system=primary_cam,
            peak_capture_fps=1.0,
            max_light_loss_stops=0.0,
            max_flicker_modulation_pct=99.0,
            max_subject_temp_rise_c=99.0,
            total_burst_offload_gb=0.0,
            all_flicker_free=False,
            all_thermal_safe=False,
            high_speed_cleared=False,
            open_high_speed_holds=len(all_violations),
            clearance_status=HighSpeedClearanceStatusEnum.RAM_BUFFER_OVERFLOW_HOLD,
            violations=all_violations,
            scene_specs=[],
        )
        manifest.prompt_token = render_high_speed_tabletop_prompt_token(manifest)
        try:
            bible.master_high_speed_tabletop = manifest
        except Exception:
            pass
        return manifest

    for idx, scene in enumerate(raw_scenes, start=1):
        raw_s_idx = getattr(scene, "scene_index", None)
        s_idx = int(raw_s_idx) if raw_s_idx is not None and int(raw_s_idx) >= 1 else idx
        existing = getattr(scene, "high_speed_tabletop_spec", None)
        if existing is None or domain_profile is not None:
            spec = _build_default_scene_high_speed_spec(s_idx, prof, mode_b=mode_b)
        else:
            spec = existing
            evaluate_scene_high_speed_tabletop(spec, is_mode_b=mode_b)
        scene.high_speed_tabletop_spec = spec
        scene_specs.append(spec)

    for s in scene_specs:
        for v in s.violations:
            all_violations.append(f"Scene {s.scene_index}: {v}")

    # Mode B continuous-chain cumulative thermal rise across all scenes
    cumulative_thermal_hold = False
    if mode_b and scene_specs:
        cum_temp_c = round(sum(s.flicker_thermal.subject_temp_rise_c for s in scene_specs), 4)
        min_safe_cap = min(s.flicker_thermal.max_safe_temp_rise_c for s in scene_specs)
        if cum_temp_c > min_safe_cap + 1e-9:
            cumulative_thermal_hold = True
            all_violations.append(
                f"Mode B cumulative subject temperature rise ({cum_temp_c:.3f} C across {len(scene_specs)} scenes) "
                f"exceeds safe subject cap ({min_safe_cap:.2f} C)."
            )

    primary_cam = scene_specs[0].camera_system
    peak_fps = max(s.burst.capture_fps for s in scene_specs)
    max_loss = max(s.total_light_loss_stops for s in scene_specs)
    max_flicker = max(s.flicker_thermal.flicker_modulation_pct for s in scene_specs)
    max_temp = (
        round(sum(s.flicker_thermal.subject_temp_rise_c for s in scene_specs), 4)
        if mode_b
        else max(s.flicker_thermal.subject_temp_rise_c for s in scene_specs)
    )
    total_offload_gb = round(
        sum((s.burst.raw_data_rate_gbps * s.burst.burst_duration_sec) / 8.0 for s in scene_specs),
        3,
    )
    all_flicker_ok = all(s.flicker_thermal.flicker_free_ok for s in scene_specs)
    all_thermal_ok = all(s.flicker_thermal.thermal_safe_ok for s in scene_specs) and not cumulative_thermal_hold
    open_holds = len(all_violations)
    cleared = open_holds == 0

    if cleared:
        overall_status = HighSpeedClearanceStatusEnum.CLEARED
    elif cumulative_thermal_hold or any(
        s.clearance_status == HighSpeedClearanceStatusEnum.THERMAL_MELT_HOLD for s in scene_specs
    ):
        overall_status = HighSpeedClearanceStatusEnum.THERMAL_MELT_HOLD
    elif any(s.clearance_status == HighSpeedClearanceStatusEnum.FLICKER_BANDING_HOLD for s in scene_specs):
        overall_status = HighSpeedClearanceStatusEnum.FLICKER_BANDING_HOLD
    elif any(s.clearance_status == HighSpeedClearanceStatusEnum.RAM_BUFFER_OVERFLOW_HOLD for s in scene_specs):
        overall_status = HighSpeedClearanceStatusEnum.RAM_BUFFER_OVERFLOW_HOLD
    elif any(s.clearance_status == HighSpeedClearanceStatusEnum.LUX_DEFICIT_WARN for s in scene_specs):
        overall_status = HighSpeedClearanceStatusEnum.LUX_DEFICIT_WARN
    else:
        overall_status = HighSpeedClearanceStatusEnum.FLICKER_BANDING_HOLD

    sig_payload = (
        f"{project_title}|{domain}|{mode_label}|{len(scene_specs)}|{primary_cam.value}|"
        f"{peak_fps:.2f}|{max_loss:.3f}|{max_flicker:.3f}|{max_temp:.4f}|{total_offload_gb:.3f}|{cleared}"
    )
    token = f"HS-{hashlib.sha256(sig_payload.encode('utf-8')).hexdigest()[:12].upper()}"

    manifest = MasterHighSpeedTabletopManifest(
        high_speed_token=token,
        project_title=project_title,
        domain_archetype=domain,
        storytelling_mode=mode_label,
        primary_camera_system=primary_cam,
        peak_capture_fps=round(peak_fps, 2),
        max_light_loss_stops=round(max_loss, 3),
        max_flicker_modulation_pct=round(max_flicker, 3),
        max_subject_temp_rise_c=round(max_temp, 4),
        total_burst_offload_gb=total_offload_gb,
        all_flicker_free=all_flicker_ok,
        all_thermal_safe=all_thermal_ok,
        high_speed_cleared=cleared,
        open_high_speed_holds=open_holds,
        clearance_status=overall_status,
        violations=all_violations,
        scene_specs=scene_specs,
    )
    manifest.prompt_token = render_high_speed_tabletop_prompt_token(manifest)

    try:
        bible.master_high_speed_tabletop = manifest
    except Exception:
        pass

    return manifest


synthesize_high_speed_tabletop_manifest = compile_high_speed_tabletop_manifest


def compile_high_speed_tabletop_json(
    bible: MasterProductionBible,
    manifest: Optional[MasterHighSpeedTabletopManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_high_speed_tabletop", None) or compile_high_speed_tabletop_manifest(bible)
    return manifest.model_dump_json(indent=2)


def compile_phantom_ram_trigger_csv(
    bible: MasterProductionBible,
    manifest: Optional[MasterHighSpeedTabletopManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_high_speed_tabletop", None) or compile_high_speed_tabletop_manifest(bible)

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        [
            "Scene Index",
            "Camera System",
            "Capture FPS",
            "Editorial FPS",
            "Shutter Angle (deg)",
            "Exposure (us)",
            "Resolution",
            "Bit Depth",
            "RAM Buffer (GB)",
            "Burst Duration (s)",
            "Raw Data Rate (Gbps)",
            "Max RAM Record (s)",
            "Playback Dilation (x)",
            "Pre-Trigger (%)",
            "Sustained Stream (Gbps)",
            "Nominal T-Stop",
            "Magnification",
            "Effective T-Stop",
            "Bellows Loss (stops)",
            "Macro DoF (mm)",
            "Total Light Loss (stops)",
            "Clearance Status",
        ]
    )
    for s in manifest.scene_specs:
        b = s.burst
        m = s.macro_optics
        writer.writerow(
            [
                _neutralize_csv_cell(s.scene_index),
                _neutralize_csv_cell(s.camera_system.value),
                _neutralize_csv_cell(round(b.capture_fps, 2)),
                _neutralize_csv_cell(b.editorial_fps),
                _neutralize_csv_cell(round(b.shutter_angle_deg, 1)),
                _neutralize_csv_cell(round(b.exposure_us, 2)),
                _neutralize_csv_cell(f"{b.resolution_w}x{b.resolution_h}"),
                _neutralize_csv_cell(b.bit_depth),
                _neutralize_csv_cell(round(b.ram_buffer_gb, 1)),
                _neutralize_csv_cell(round(b.burst_duration_sec, 2)),
                _neutralize_csv_cell(round(b.raw_data_rate_gbps, 3)),
                _neutralize_csv_cell(round(b.max_ram_record_sec, 3)),
                _neutralize_csv_cell(round(b.playback_dilation_x, 2)),
                _neutralize_csv_cell(round(b.pre_trigger_pct, 1)),
                _neutralize_csv_cell(round(b.sustained_stream_gbps, 2)),
                _neutralize_csv_cell(round(m.nominal_t_stop, 2)),
                _neutralize_csv_cell(round(m.magnification_ratio, 3)),
                _neutralize_csv_cell(round(m.effective_t_stop, 2)),
                _neutralize_csv_cell(round(m.bellows_light_loss_stops, 3)),
                _neutralize_csv_cell(round(m.macro_dof_mm, 4)),
                _neutralize_csv_cell(round(s.total_light_loss_stops, 3)),
                _neutralize_csv_cell(s.clearance_status.value),
            ]
        )
    return out.getvalue()


def compile_flicker_thermal_audit_csv(
    bible: MasterProductionBible,
    manifest: Optional[MasterHighSpeedTabletopManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_high_speed_tabletop", None) or compile_high_speed_tabletop_manifest(bible)

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        [
            "Scene Index",
            "Ballast Type",
            "Mains (Hz)",
            "PWM Freq (Hz)",
            "Flicker Modulation (%)",
            "Flicker Free OK",
            "Required Lux",
            "Luminous Efficacy (lm/W)",
            "Radiant Irradiance (W/m2)",
            "Dwell (s)",
            "Subject Temp Rise (C)",
            "Max Safe Temp Rise (C)",
            "Thermal Safe OK",
            "Clearance Status",
        ]
    )
    for s in manifest.scene_specs:
        ft = s.flicker_thermal
        writer.writerow(
            [
                _neutralize_csv_cell(s.scene_index),
                _neutralize_csv_cell(ft.ballast_type.value),
                _neutralize_csv_cell(round(ft.mains_hz, 1)),
                _neutralize_csv_cell(round(ft.pwm_freq_hz, 1)),
                _neutralize_csv_cell(round(ft.flicker_modulation_pct, 3)),
                _neutralize_csv_cell(ft.flicker_free_ok),
                _neutralize_csv_cell(round(ft.required_lux, 1)),
                _neutralize_csv_cell(round(ft.luminous_efficacy_lm_w, 1)),
                _neutralize_csv_cell(round(ft.radiant_irradiance_w_m2, 2)),
                _neutralize_csv_cell(round(ft.dwell_seconds, 2)),
                _neutralize_csv_cell(round(ft.subject_temp_rise_c, 4)),
                _neutralize_csv_cell(round(ft.max_safe_temp_rise_c, 2)),
                _neutralize_csv_cell(ft.thermal_safe_ok),
                _neutralize_csv_cell(s.clearance_status.value),
            ]
        )
    return out.getvalue()


def compile_high_speed_tabletop_brief_md(
    bible: MasterProductionBible,
    manifest: Optional[MasterHighSpeedTabletopManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_high_speed_tabletop", None) or compile_high_speed_tabletop_manifest(bible)

    lines = [
        f"# High-Speed Tabletop Cinematography & Macro Bellows Brief — {manifest.project_title}",
        "",
        f"- **Manifest Token**: `{manifest.high_speed_token}`",
        f"- **Domain Archetype**: `{manifest.domain_archetype}` (Mode `{manifest.storytelling_mode}`)",
        f"- **Primary Camera System**: `{manifest.primary_camera_system.value}`",
        f"- **Peak Capture FPS**: `{manifest.peak_capture_fps:.1f} fps`",
        f"- **Max Total Light Loss**: `+{manifest.max_light_loss_stops:.2f} stops`",
        f"- **Max Flicker Modulation**: `{manifest.max_flicker_modulation_pct:.3f}%` (All Flicker-Free: `{manifest.all_flicker_free}`)",
        f"- **Max Subject Temp Rise**: `+{manifest.max_subject_temp_rise_c:.3f} C` (All Thermal Safe: `{manifest.all_thermal_safe}`)",
        f"- **Total Burst Offload**: `{manifest.total_burst_offload_gb:.2f} GB`",
        f"- **Clearance Status**: `{manifest.clearance_status.value}` (Cleared: `{manifest.high_speed_cleared}`, Open Holds: `{manifest.open_high_speed_holds}`)",
        "",
        "## Scene High-Speed Burst, Macro Optics & Thermal Summary",
        "| Scene | Camera | FPS | Burst/Max RAM (s) | Eff T-Stop | Bellows Loss | Flicker (%) | Temp Rise (C) | Status |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for s in manifest.scene_specs:
        lines.append(
            f"| {s.scene_index} | `{s.camera_system.value}` | {s.burst.capture_fps:.0f} | "
            f"{s.burst.burst_duration_sec:.1f}/{s.burst.max_ram_record_sec:.2f} | "
            f"T/{s.macro_optics.effective_t_stop:.2f} | +{s.macro_optics.bellows_light_loss_stops:.2f} | "
            f"{s.flicker_thermal.flicker_modulation_pct:.3f} | +{s.flicker_thermal.subject_temp_rise_c:.3f} | "
            f"`{s.clearance_status.value}` |"
        )
    if manifest.violations:
        lines.extend(["", "## High-Speed Tabletop Violations (Fail-Closed)"])
        for v in manifest.violations:
            lines.append(f"- {v}")
    lines.append("")
    return "\n".join(lines)


def export_high_speed_tabletop_json(
    bible: MasterProductionBible,
    output_path: Union[str, Path],
    manifest: Optional[MasterHighSpeedTabletopManifest] = None,
) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(compile_high_speed_tabletop_json(bible, manifest), encoding="utf-8")
    return path


def export_phantom_ram_trigger_csv(
    bible: MasterProductionBible,
    output_path: Union[str, Path],
    manifest: Optional[MasterHighSpeedTabletopManifest] = None,
) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(compile_phantom_ram_trigger_csv(bible, manifest), encoding="utf-8")
    return path


def export_flicker_thermal_audit_csv(
    bible: MasterProductionBible,
    output_path: Union[str, Path],
    manifest: Optional[MasterHighSpeedTabletopManifest] = None,
) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(compile_flicker_thermal_audit_csv(bible, manifest), encoding="utf-8")
    return path


def export_high_speed_tabletop_brief_md(
    bible: MasterProductionBible,
    output_path: Union[str, Path],
    manifest: Optional[MasterHighSpeedTabletopManifest] = None,
) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(compile_high_speed_tabletop_brief_md(bible, manifest), encoding="utf-8")
    return path


def export_high_speed_tabletop_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterHighSpeedTabletopManifest] = None,
) -> Dict[str, Path]:
    """Exports all 4 high-speed tabletop artifacts to `output_dir`."""
    if manifest is None:
        manifest = getattr(bible, "master_high_speed_tabletop", None) or compile_high_speed_tabletop_manifest(bible)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    return {
        "high_speed_json": export_high_speed_tabletop_json(
            bible, out / "high_speed_tabletop_manifest.json", manifest=manifest
        ),
        "phantom_ram_csv": export_phantom_ram_trigger_csv(
            bible, out / "phantom_ram_trigger_schedule.csv", manifest=manifest
        ),
        "flicker_thermal_csv": export_flicker_thermal_audit_csv(
            bible, out / "flicker_ballast_thermal_audit.csv", manifest=manifest
        ),
        "high_speed_brief_md": export_high_speed_tabletop_brief_md(
            bible, out / "tabletop_high_speed_brief.md", manifest=manifest
        ),
    }


__all__ = [
    "MODE_A_MAX_FLICKER_PCT",
    "MODE_B_MAX_FLICKER_PCT",
    "MODE_B_FORBIDDEN_BALLASTS",
    "RAM_BURST_HEADROOM_FACTOR",
    "BASE_STUDIO_LUX_24FPS",
    "HighSpeedCameraSystemEnum",
    "LightingBallastTypeEnum",
    "HighSpeedClearanceStatusEnum",
    "MacroOpticsBellowsSpec",
    "HighSpeedBurstSpec",
    "FlickerThermalSafetySpec",
    "SceneHighSpeedTabletopSpec",
    "MasterHighSpeedTabletopManifest",
    "get_domain_high_speed_tabletop_profile",
    "compute_macro_bellows_optics",
    "compute_cinemag_ram_record_sec",
    "compute_flicker_modulation_pct",
    "compute_subject_temp_rise_c",
    "evaluate_scene_high_speed_tabletop",
    "compile_high_speed_tabletop_manifest",
    "synthesize_high_speed_tabletop_manifest",
    "render_high_speed_tabletop_prompt_token",
    "format_high_speed_tabletop_token",
    "compile_high_speed_tabletop_json",
    "compile_phantom_ram_trigger_csv",
    "compile_flicker_thermal_audit_csv",
    "compile_high_speed_tabletop_brief_md",
    "export_high_speed_tabletop_json",
    "export_phantom_ram_trigger_csv",
    "export_flicker_thermal_audit_csv",
    "export_high_speed_tabletop_brief_md",
    "export_high_speed_tabletop_bundle",
]
