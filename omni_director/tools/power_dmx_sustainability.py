"""Set Power Load, DMX512 Patching & Carbon Sustainability Telemetry Engine (PM-FEAT-048).

Provides deterministic LPT 3-phase load balancing with vector neutral current and NEC 80%
continuous-duty breaker headroom checks, collision-free DMX512 universe/channel patching
(1..512), emission-factor carbon telemetry (BESS 0.08, HVO100 0.11, Studio Grid 0.21,
Tier-4 Diesel 0.78 kg CO2e/kWh), [POWER_DMX: ...] tokens, and JSON/CSV/Markdown exports.
"""

from __future__ import annotations

import csv
import io
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    DmxPatchChannelSpec,
    DmxProtocolEnum,
    GreenCertificationTierEnum,
    MasterPowerDmxSustainabilityManifest,
    MasterProductionBible,
    PhaseLoadBalanceSpec,
    PowerSourceTypeEnum,
    ScenePowerDmxSpec,
    ScenePromptSpec,
    VoltageSystemEnum,
    __version__,
)

EMISSION_FACTORS_KG_PER_KWH: Dict[PowerSourceTypeEnum, float] = {
    PowerSourceTypeEnum.BESS_LITHIUM_BATTERY: 0.08,
    PowerSourceTypeEnum.HVO100_RENEWABLE_DIESEL_GEN: 0.11,
    PowerSourceTypeEnum.STUDIO_GRID_CLEAN: 0.21,
    PowerSourceTypeEnum.TIER4_DIESEL_GENERATOR: 0.78,
}

_FALLBACK_DOMAIN_POWER_DMX_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "power_source": PowerSourceTypeEnum.HVO100_RENEWABLE_DIESEL_GEN,
        "voltage_system": VoltageSystemEnum.V208_THREE_PHASE_WYE,
        "dmx_protocol": DmxProtocolEnum.SACN_E1_31,
        "feeder_amps": 100.0,
        "shoot_hours_per_scene": 2.5,
        "default_moco_watts": 1800.0,
    },
    "culinary_asmr": {
        "power_source": PowerSourceTypeEnum.STUDIO_GRID_CLEAN,
        "voltage_system": VoltageSystemEnum.V208_THREE_PHASE_WYE,
        "dmx_protocol": DmxProtocolEnum.DMX512_A_5PIN,
        "feeder_amps": 100.0,
        "shoot_hours_per_scene": 2.0,
        "default_moco_watts": 1200.0,
    },
    "luxury_fashion": {
        "power_source": PowerSourceTypeEnum.BESS_LITHIUM_BATTERY,
        "voltage_system": VoltageSystemEnum.V400_EU_THREE_PHASE,
        "dmx_protocol": DmxProtocolEnum.CRMX_WIRELESS,
        "feeder_amps": 100.0,
        "shoot_hours_per_scene": 2.2,
        "default_moco_watts": 1350.0,
    },
    "kinetic_action": {
        "power_source": PowerSourceTypeEnum.BESS_LITHIUM_BATTERY,
        "voltage_system": VoltageSystemEnum.V208_THREE_PHASE_WYE,
        "dmx_protocol": DmxProtocolEnum.CRMX_WIRELESS,
        "feeder_amps": 100.0,
        "shoot_hours_per_scene": 2.5,
        "default_moco_watts": 1650.0,
    },
    "tech_hardware": {
        "power_source": PowerSourceTypeEnum.STUDIO_GRID_CLEAN,
        "voltage_system": VoltageSystemEnum.V208_THREE_PHASE_WYE,
        "dmx_protocol": DmxProtocolEnum.ARTNET_4,
        "feeder_amps": 100.0,
        "shoot_hours_per_scene": 2.0,
        "default_moco_watts": 1400.0,
    },
    "architectural_sanctuary": {
        "power_source": PowerSourceTypeEnum.BESS_LITHIUM_BATTERY,
        "voltage_system": VoltageSystemEnum.V208_THREE_PHASE_WYE,
        "dmx_protocol": DmxProtocolEnum.DMX512_A_5PIN,
        "feeder_amps": 100.0,
        "shoot_hours_per_scene": 2.5,
        "default_moco_watts": 1200.0,
    },
}


def _coerce_voltage(v: Any) -> VoltageSystemEnum:
    if isinstance(v, VoltageSystemEnum):
        return v
    s = str(v or "v208_three_phase_wye").strip().lower()
    return next((m for m in VoltageSystemEnum if m.value == s), VoltageSystemEnum.V208_THREE_PHASE_WYE)


def _coerce_power_source(v: Any) -> PowerSourceTypeEnum:
    if isinstance(v, PowerSourceTypeEnum):
        return v
    s = str(v or "bess_lithium_battery").strip().lower()
    return next((m for m in PowerSourceTypeEnum if m.value == s), PowerSourceTypeEnum.BESS_LITHIUM_BATTERY)


def _coerce_dmx_protocol(v: Any) -> DmxProtocolEnum:
    if isinstance(v, DmxProtocolEnum):
        return v
    s = str(v or "dmx512_a_5pin").strip().lower()
    return next((m for m in DmxProtocolEnum if m.value == s), DmxProtocolEnum.DMX512_A_5PIN)


def estimate_fixture_watts_and_dmx_footprint(
    fixture_type: str,
    role: str = "",
) -> Tuple[float, int]:
    """Deterministically estimates lamphead wattage (W) and DMX512 channel footprint."""
    ft = str(fixture_type or "").lower()
    r = str(role or "").lower()
    if "s360" in ft or "360-c" in ft:
        return 1600.0, 20
    if "s120" in ft or "120-c" in ft or "s60" in ft or "60-c" in ft:
        return 420.0, 16
    if "m18" in ft or "1800" in ft:
        return 1800.0, 8
    if "evoke 1200" in ft or "1200d" in ft:
        return 1200.0, 12
    if "vortex8" in ft or "600d" in ft:
        return 650.0, 16
    if "orbiter" in ft:
        return 400.0, 24
    if "titan" in ft or "astera" in ft:
        return 72.0, 16
    if "dedolight" in ft or "dled" in ft:
        return 90.0, 8
    if "litemat" in ft:
        return 200.0, 12
    if "key" in r:
        return 1200.0, 16
    if "fill" in r:
        return 400.0, 16
    if "rim" in r or "kicker" in r:
        return 150.0, 12
    return 300.0, 12


def estimate_lighting_rig_watts(rig: Any) -> float:
    """Computes total lighting rig wattage from StudioLightFixtureSpec entries."""
    if rig is None:
        return 0.0
    fixtures = list(getattr(rig, "fixtures", None) or [])
    if not fixtures:
        return 0.0
    total = 0.0
    for fx in fixtures:
        explicit_w = getattr(fx, "watt_draw", None) or getattr(fx, "wattage", None)
        if explicit_w is not None and float(explicit_w) > 0:
            total += float(explicit_w)
        else:
            ft = str(getattr(fx, "fixture_type", "") or "")
            rl = str(getattr(getattr(fx, "role", ""), "value", getattr(fx, "role", "")) or "")
            w, _ = estimate_fixture_watts_and_dmx_footprint(ft, rl)
            total += w
    return round(total, 1)


def balance_three_phase_loads(
    fixture_watts: List[Tuple[str, float]],
    voltage_system: VoltageSystemEnum,
    power_factor: float = 0.95,
    feeder_amps: float = 100.0,
) -> Tuple[Dict[str, str], PhaseLoadBalanceSpec]:
    """Balances loads across A/B/C phase legs via greedy LPT and checks NEC 80% headroom."""
    vsys = _coerce_voltage(voltage_system)
    pf = max(0.5, min(1.0, float(power_factor or 0.95)))
    feeder = max(15.0, float(feeder_amps or 100.0))

    is_single_phase = vsys in (
        VoltageSystemEnum.V120_SINGLE_PHASE,
        VoltageSystemEnum.V230_240_EU_SINGLE,
    )
    if vsys in (VoltageSystemEnum.V120_SINGLE_PHASE, VoltageSystemEnum.V208_THREE_PHASE_WYE):
        v_leg = 120.0
    else:
        v_leg = 230.0

    sorted_loads = sorted(
        [(str(fid), max(0.0, float(w))) for fid, w in (fixture_watts or [])],
        key=lambda item: (-item[1], item[0]),
    )

    leg_map: Dict[str, str] = {}
    if is_single_phase:
        total_w = sum(w for _, w in sorted_loads)
        for fid, _ in sorted_loads:
            leg_map[fid] = "A"
        ia = round(total_w / (v_leg * pf), 2)
        ib = 0.0
        ic = 0.0
        neutral_amps = ia
        imbalance_pct = 0.0
        max_leg = ia
    else:
        leg_watts = {"A": 0.0, "B": 0.0, "C": 0.0}
        for fid, w in sorted_loads:
            target_leg = min(("A", "B", "C"), key=lambda leg: (leg_watts[leg], leg))
            leg_map[fid] = target_leg
            leg_watts[target_leg] += w
        ia = round(leg_watts["A"] / (v_leg * pf), 2)
        ib = round(leg_watts["B"] / (v_leg * pf), 2)
        ic = round(leg_watts["C"] / (v_leg * pf), 2)
        neutral_sq = max(0.0, ia * ia + ib * ib + ic * ic - ia * ib - ib * ic - ia * ic)
        neutral_amps = round(math.sqrt(neutral_sq), 2)
        mean_leg = (ia + ib + ic) / 3.0
        max_leg = max(ia, ib, ic)
        imbalance_pct = round(
            ((max_leg - mean_leg) / mean_leg * 100.0) if mean_leg > 0 else 0.0,
            2,
        )
        total_w = sum(leg_watts.values())

    total_kva = round((total_w / pf) / 1000.0, 3)
    nec_limit = feeder * 0.80
    headroom_pct = round(
        max(0.0, ((nec_limit - max_leg) / nec_limit) * 100.0) if nec_limit > 0 else 0.0,
        2,
    )
    breaker_safe = bool(
        (max_leg <= nec_limit) and (imbalance_pct <= 15.0 or is_single_phase)
    )

    return leg_map, PhaseLoadBalanceSpec(
        leg_a_amps=ia,
        leg_b_amps=ib,
        leg_c_amps=ic,
        neutral_estimate_amps=neutral_amps,
        phase_imbalance_pct=imbalance_pct,
        total_kva=total_kva,
        nec_80pct_headroom_pct=headroom_pct,
        breaker_safe=breaker_safe,
    )


def detect_dmx_collisions(patches: List[DmxPatchChannelSpec]) -> int:
    """Detects overlapping DMX512 channel ranges within any universe or out-of-512 bounds."""
    if not patches:
        return 0
    collisions = 0
    by_universe: Dict[int, List[DmxPatchChannelSpec]] = {}
    for p in patches:
        if p.start_channel < 1 or p.end_channel > 512 or p.end_channel < p.start_channel:
            collisions += 1
        by_universe.setdefault(int(p.dmx_universe), []).append(p)

    for univ_patches in by_universe.values():
        n = len(univ_patches)
        for i in range(n):
            for j in range(i + 1, n):
                p1, p2 = univ_patches[i], univ_patches[j]
                if max(p1.start_channel, p2.start_channel) <= min(p1.end_channel, p2.end_channel):
                    collisions += 1
    return collisions


def _extract_fixture_info(
    item: Any,
    idx: int,
    default_protocol: DmxProtocolEnum,
) -> Tuple[str, str, int, float, DmxProtocolEnum]:
    if isinstance(item, DmxPatchChannelSpec):
        return (
            item.fixture_id,
            item.fixture_name,
            max(1, int(item.channel_footprint or 16)),
            max(0.0, float(item.watt_draw or 0.0)),
            _coerce_dmx_protocol(item.protocol),
        )
    if isinstance(item, dict):
        fid = str(item.get("fixture_id") or f"FIX_{idx:02d}")
        fname = str(item.get("fixture_name") or item.get("fixture_type") or fid)
        est_w, est_fp = estimate_fixture_watts_and_dmx_footprint(fname, str(item.get("role", "")))
        fp = int(item.get("channel_footprint") or est_fp)
        watts = float(item.get("watt_draw") if item.get("watt_draw") is not None else est_w)
        proto = _coerce_dmx_protocol(item.get("protocol") or default_protocol)
        return fid, fname, max(1, fp), max(0.0, watts), proto
    if isinstance(item, (tuple, list)):
        if len(item) >= 4:
            return (
                str(item[0]),
                str(item[1]),
                max(1, int(item[2])),
                max(0.0, float(item[3])),
                default_protocol,
            )
        if len(item) == 3:
            return (
                str(item[0]),
                str(item[0]),
                max(1, int(item[1])),
                max(0.0, float(item[2])),
                default_protocol,
            )
        fid = str(item[0])
        return fid, fid, 16, 300.0, default_protocol

    fid = str(getattr(item, "fixture_id", f"FIX_{idx:02d}") or f"FIX_{idx:02d}")
    fname = str(getattr(item, "fixture_type", getattr(item, "fixture_name", fid)) or fid)
    role_val = str(getattr(getattr(item, "role", ""), "value", getattr(item, "role", "")) or "")
    est_w, est_fp = estimate_fixture_watts_and_dmx_footprint(fname, role_val)
    fp = int(getattr(item, "channel_footprint", None) or est_fp)
    explicit_w = getattr(item, "watt_draw", None) or getattr(item, "wattage", None)
    watts = float(explicit_w) if explicit_w is not None else est_w
    proto = _coerce_dmx_protocol(getattr(item, "protocol", None) or default_protocol)
    return fid, fname, max(1, fp), max(0.0, watts), proto


def allocate_dmx512_patches(
    fixtures: List[Any],
    scene_index: int = 1,
    default_protocol: DmxProtocolEnum = DmxProtocolEnum.DMX512_A_5PIN,
    leg_map: Optional[Dict[str, str]] = None,
) -> Tuple[List[DmxPatchChannelSpec], int]:
    """Packs fixtures sequentially into 512-channel DMX universes with zero collisions."""
    proto_default = _coerce_dmx_protocol(default_protocol)
    lmap = leg_map or {}
    patches: List[DmxPatchChannelSpec] = []
    universe = 1
    next_ch = 1

    for idx, fx in enumerate(fixtures or [], start=1):
        fid, fname, footprint, watts, proto = _extract_fixture_info(fx, idx, proto_default)
        footprint = max(1, min(512, footprint))
        if next_ch + footprint - 1 > 512:
            universe += 1
            next_ch = 1
        start_ch = next_ch
        end_ch = start_ch + footprint - 1
        next_ch = end_ch + 1
        patches.append(
            DmxPatchChannelSpec(
                fixture_id=fid,
                fixture_name=fname,
                scene_index=int(scene_index),
                dmx_universe=universe,
                start_channel=start_ch,
                channel_footprint=footprint,
                end_channel=end_ch,
                protocol=proto,
                watt_draw=round(watts, 1),
                assigned_phase_leg=str(lmap.get(fid, "A")),
            )
        )

    return patches, detect_dmx_collisions(patches)


def compute_scene_carbon_telemetry(
    total_watts: float,
    power_source: PowerSourceTypeEnum,
    shoot_hours_est: float = 2.5,
) -> Tuple[float, float, float]:
    """Computes (scene_kwh, scene_co2e_kg, diesel_baseline_co2e_kg) from emission factors."""
    src = _coerce_power_source(power_source)
    factor = EMISSION_FACTORS_KG_PER_KWH.get(src, 0.21)
    watts = max(0.0, float(total_watts or 0.0))
    hours = max(0.0, float(shoot_hours_est or 0.0))
    scene_kwh = round((watts / 1000.0) * hours, 3)
    scene_co2e_kg = round(scene_kwh * factor, 3)
    diesel_baseline_co2e_kg = round(scene_kwh * EMISSION_FACTORS_KG_PER_KWH[PowerSourceTypeEnum.TIER4_DIESEL_GENERATOR], 3)
    return scene_kwh, scene_co2e_kg, diesel_baseline_co2e_kg


def _resolve_domain_profile(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    raw_arch = str(getattr(bible, "domain_archetype", "") or "architectural_sanctuary").strip().lower()
    if hasattr(getattr(bible, "domain_archetype", None), "value"):
        raw_arch = str(bible.domain_archetype.value).strip().lower()
    if raw_arch not in _FALLBACK_DOMAIN_POWER_DMX_PROFILES:
        corpus = f"{getattr(bible, 'project_title', '')} {getattr(bible, 'logline', '')}".lower()
        if any(k in corpus for k in ("car", "auto", "vehicle", "robot", "ev ", "motor")):
            raw_arch = "automotive_robotics"
        elif any(k in corpus for k in ("food", "culinary", "kitchen", "coffee", "chef", "asmr")):
            raw_arch = "culinary_asmr"
        elif any(k in corpus for k in ("fashion", "luxury", "couture", "perfume", "watch")):
            raw_arch = "luxury_fashion"
        elif any(k in corpus for k in ("stunt", "parkour", "action", "sport", "sprint")):
            raw_arch = "kinetic_action"
        elif any(k in corpus for k in ("phone", "laptop", "chip", "hardware", "device", "tech")):
            raw_arch = "tech_hardware"
        else:
            raw_arch = "architectural_sanctuary"

    merged = dict(_FALLBACK_DOMAIN_POWER_DMX_PROFILES[raw_arch])
    merged["domain_archetype"] = raw_arch
    if domain_profile:
        merged.update(domain_profile)
    return merged


def _estimate_vp_led_watts(vp_stage: Any) -> float:
    if vp_stage is None:
        return 0.0
    led_wall = getattr(vp_stage, "led_wall", None)
    if led_wall is not None:
        diam = float(getattr(led_wall, "diameter_meters", 16.0) or 16.0)
        h = float(getattr(led_wall, "height_meters", 5.0) or 5.0)
        area_m2 = min(140.0, diam * 0.55 * h)
        # Active calibrated LED volume average draw ~85 W/m^2 during cinema key frames
        return round(max(1200.0, area_m2 * 85.0), 1)
    return 2400.0


def _estimate_moco_watts(moco_rig: Any, fallback_watts: float) -> float:
    if moco_rig is None:
        return float(fallback_watts)
    payload = float(getattr(moco_rig, "payload_kg", 15.0) or 15.0)
    vel = float(getattr(moco_rig, "max_velocity_mps", 4.5) or 4.5)
    return round(max(850.0, 900.0 + payload * 28.0 + vel * 60.0), 1)


def format_power_dmx_token(scene_spec: ScenePowerDmxSpec) -> str:
    """Formats the machine-parseable [POWER_DMX: ...] telemetry token (PM-FEAT-048)."""
    pb = scene_spec.phase_balance
    return (
        f"[POWER_DMX: SC{scene_spec.scene_index:02d} | {scene_spec.total_watts:.0f}W | "
        f"kva={pb.total_kva:.2f} | imbal={pb.phase_imbalance_pct:.1f}% | "
        f"dmx_col={scene_spec.dmx_collision_count} | "
        f"co2e={scene_spec.scene_co2e_kg:.2f}kg | safe={pb.breaker_safe}]"
    )


def _classify_green_tier(carbon_savings_pct: float) -> GreenCertificationTierEnum:
    if carbon_savings_pct >= 70.0:
        return GreenCertificationTierEnum.EMA_GOLD_SEAL
    if carbon_savings_pct >= 45.0:
        return GreenCertificationTierEnum.ALBERT_3_STAR
    if carbon_savings_pct >= 20.0:
        return GreenCertificationTierEnum.ALBERT_2_STAR
    return GreenCertificationTierEnum.UNRATED_HIGH_CARBON


def compile_power_dmx_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterPowerDmxSustainabilityManifest:
    """Compiles MasterPowerDmxSustainabilityManifest across lighting, VP LED & MoCo loads."""
    profile = _resolve_domain_profile(bible, domain_profile)
    arch = str(profile.get("domain_archetype", "architectural_sanctuary"))
    primary_source = _coerce_power_source(profile.get("power_source"))
    voltage_sys = _coerce_voltage(profile.get("voltage_system"))
    default_proto = _coerce_dmx_protocol(profile.get("dmx_protocol"))
    feeder_amps = float(profile.get("feeder_amps", 100.0))
    shoot_hours = float(profile.get("shoot_hours_per_scene", 2.5))
    default_moco_watts = float(profile.get("default_moco_watts", 1200.0))

    master_rig = getattr(bible, "master_lighting_rig", None)
    master_vp = getattr(bible, "master_vp_stage", None)
    master_moco = getattr(bible, "master_moco_rig", None)

    scenes: List[ScenePromptSpec] = list(getattr(bible, "scenes", None) or [])
    scene_specs: List[ScenePowerDmxSpec] = []
    diesel_baseline_total = 0.0
    max_universe_used = 1

    for idx, sc in enumerate(scenes, start=1):
        sc_idx = int(getattr(sc, "scene_index", idx) or idx)
        sc_title = str(getattr(sc, "scene_title", f"Scene {sc_idx}") or f"Scene {sc_idx}")
        rig = getattr(sc, "lighting_rig", None) or master_rig
        vp = getattr(sc, "vp_stage", None) or master_vp
        moco = getattr(sc, "moco_rig", None) or master_moco

        rig_fixtures = list(getattr(rig, "fixtures", None) or []) if rig is not None else []
        if not rig_fixtures:
            rig_fixtures = [
                ("KEY_01", "ARRI SkyPanel S360-C", 20, 1600.0),
                ("FILL_01", "ARRI SkyPanel S120-C", 16, 420.0),
                ("RIM_01", "Astera Titan Tube FP1", 16, 72.0),
                ("KICKER_01", "Dedolight DLED9-BI", 8, 90.0),
                ("AMBIENT_01", "LiteMat Plus 4", 12, 200.0),
            ]
            lighting_watts = 2382.0
        else:
            lighting_watts = estimate_lighting_rig_watts(rig)

        vp_dmx_fixtures = list(getattr(vp, "dmx_lighting_rig", None) or []) if vp is not None else []
        vp_led_watts = _estimate_vp_led_watts(vp)
        moco_aux_watts = _estimate_moco_watts(moco, default_moco_watts)
        # Include standard camera village / DIT / hazer distro circuit in auxiliary power if needed
        village_aux_watts = 1400.0
        total_moco_aux_watts = round(moco_aux_watts + village_aux_watts, 1)
        total_watts = round(lighting_watts + vp_led_watts + total_moco_aux_watts, 1)

        # Assemble combined phase-balancing circuit list (lighting fixtures + VP LED racks + MoCo/DIT aux)
        dmx_source_fixtures = []
        seen_fids: Dict[str, int] = {}
        phase_circuits: List[Tuple[str, float]] = []
        for fx_i, fx in enumerate(list(rig_fixtures) + list(vp_dmx_fixtures), start=1):
            fid, fname, footprint, fx_w, proto = _extract_fixture_info(fx, fx_i, default_proto)
            if fid in seen_fids:
                seen_fids[fid] += 1
                fid = f"{fid}_{seen_fids[fid]:02d}"
            else:
                seen_fids[fid] = 1
            dmx_source_fixtures.append((fid, fname, footprint, fx_w))
            phase_circuits.append((fid, fx_w))

        if vp_led_watts > 0:
            rack_w = round(vp_led_watts / 3.0, 1)
            phase_circuits.extend([
                ("VP_LED_RACK_1", rack_w),
                ("VP_LED_RACK_2", rack_w),
                ("VP_LED_RACK_3", round(vp_led_watts - 2 * rack_w, 1)),
            ])
        phase_circuits.append(("MOCO_DRIVE_01", round(moco_aux_watts, 1)))
        phase_circuits.append(("CAMERA_DIT_VILLAGE_01", village_aux_watts))

        leg_map, phase_balance = balance_three_phase_loads(
            phase_circuits,
            voltage_system=voltage_sys,
            power_factor=0.95,
            feeder_amps=feeder_amps,
        )
        patches, dmx_collisions = allocate_dmx512_patches(
            dmx_source_fixtures,
            scene_index=sc_idx,
            default_protocol=default_proto,
            leg_map=leg_map,
        )
        for p in patches:
            max_universe_used = max(max_universe_used, int(p.dmx_universe))

        scene_kwh, scene_co2e_kg, scene_diesel_kg = compute_scene_carbon_telemetry(
            total_watts=total_watts,
            power_source=primary_source,
            shoot_hours_est=shoot_hours,
        )
        diesel_baseline_total += scene_diesel_kg

        sc_spec = ScenePowerDmxSpec(
            scene_index=sc_idx,
            scene_title=sc_title,
            voltage_system=voltage_sys,
            power_source=primary_source,
            lighting_watts=lighting_watts,
            vp_led_watts=vp_led_watts,
            moco_aux_watts=total_moco_aux_watts,
            total_watts=total_watts,
            phase_balance=phase_balance,
            dmx_patches=patches,
            dmx_collision_count=dmx_collisions,
            scene_kwh=scene_kwh,
            scene_co2e_kg=scene_co2e_kg,
            power_dmx_token="",
        )
        sc_spec.power_dmx_token = format_power_dmx_token(sc_spec)
        scene_specs.append(sc_spec)

    total_kwh = round(sum(s.scene_kwh for s in scene_specs), 3)
    total_co2e = round(sum(s.scene_co2e_kg for s in scene_specs), 3)
    diesel_baseline = round(diesel_baseline_total, 3)
    runtime_sec = max(1.0, float(getattr(bible, "total_runtime_seconds", 32) or 32))
    co2e_per_sec = round(total_co2e / runtime_sec, 4)
    savings_pct = round(
        ((diesel_baseline - total_co2e) / diesel_baseline * 100.0) if diesel_baseline > 0 else 0.0,
        2,
    )
    cert_tier = _classify_green_tier(savings_pct)
    max_kva = max((s.phase_balance.total_kva for s in scene_specs), default=12.0)
    rec_gen_kva = round(max(10.0, max_kva * 1.25), 2)
    bess_kwh = round(max(20.0, total_kwh * 1.25), 2)
    total_collisions = sum(s.dmx_collision_count for s in scene_specs)
    all_safe = all(s.phase_balance.breaker_safe for s in scene_specs)

    sustainability_token = (
        f"[POWER_DMX_MASTER: kva={max_kva:.2f} | kwh={total_kwh:.2f} | "
        f"co2e={total_co2e:.2f}kg | savings={savings_pct:.1f}% | "
        f"tier={cert_tier.value} | dmx_col={total_collisions} | safe={all_safe}]"
    )

    return MasterPowerDmxSustainabilityManifest(
        project_title=str(getattr(bible, "project_title", "Omni Production") or "Omni Production"),
        manifest_version=__version__,
        domain_archetype=arch,
        primary_power_source=primary_source,
        recommended_generator_kva=rec_gen_kva,
        bess_battery_kwh=bess_kwh,
        total_kwh=total_kwh,
        total_co2e_kg=total_co2e,
        co2e_per_finished_second=co2e_per_sec,
        diesel_baseline_co2e_kg=diesel_baseline,
        carbon_savings_pct=savings_pct,
        green_certification_tier=cert_tier,
        dmx_universes_used=max_universe_used,
        total_dmx_collisions=total_collisions,
        all_phases_nec_safe=all_safe,
        scene_specs=scene_specs,
        sustainability_token=sustainability_token,
    )


def synthesize_default_power_dmx_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterPowerDmxSustainabilityManifest:
    """Synthesizes default Set Power Load, DMX512 Patch & Sustainability Manifest (PM-FEAT-048)."""
    return compile_power_dmx_manifest(bible, domain_profile=domain_profile)


def _resolve_manifest(
    bible: MasterProductionBible,
    manifest: Optional[MasterPowerDmxSustainabilityManifest],
) -> MasterPowerDmxSustainabilityManifest:
    if isinstance(manifest, MasterPowerDmxSustainabilityManifest):
        return manifest
    existing = getattr(bible, "master_power_dmx", None)
    if isinstance(existing, MasterPowerDmxSustainabilityManifest) and existing.scene_specs:
        return existing
    return compile_power_dmx_manifest(bible)


def export_power_dmx_json(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterPowerDmxSustainabilityManifest] = None,
) -> Path:
    """Writes power_dmx_sustainability.json to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    dest = out_path / "power_dmx_sustainability.json"
    dest.write_text(resolved.model_dump_json(indent=2), encoding="utf-8")
    return dest


def export_dmx_patch_csv(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterPowerDmxSustainabilityManifest] = None,
) -> Path:
    """Writes dmx512_universe_patch.csv to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "scene_index",
        "fixture_id",
        "fixture_name",
        "dmx_universe",
        "start_channel",
        "channel_footprint",
        "end_channel",
        "protocol",
        "watt_draw",
        "assigned_phase_leg",
    ])
    for sc in resolved.scene_specs:
        for p in sc.dmx_patches:
            writer.writerow([
                p.scene_index,
                p.fixture_id,
                p.fixture_name,
                p.dmx_universe,
                p.start_channel,
                p.channel_footprint,
                p.end_channel,
                p.protocol.value if hasattr(p.protocol, "value") else str(p.protocol),
                p.watt_draw,
                p.assigned_phase_leg,
            ])
    dest = out_path / "dmx512_universe_patch.csv"
    dest.write_text(buf.getvalue(), encoding="utf-8")
    return dest


def export_power_phase_csv(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterPowerDmxSustainabilityManifest] = None,
) -> Path:
    """Writes power_load_phase_schedule.csv to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "scene_index",
        "scene_title",
        "voltage_system",
        "power_source",
        "total_watts",
        "leg_a_amps",
        "leg_b_amps",
        "leg_c_amps",
        "neutral_estimate_amps",
        "phase_imbalance_pct",
        "total_kva",
        "nec_80pct_headroom_pct",
        "breaker_safe",
        "dmx_collision_count",
        "scene_kwh",
        "scene_co2e_kg",
    ])
    for sc in resolved.scene_specs:
        pb = sc.phase_balance
        writer.writerow([
            sc.scene_index,
            sc.scene_title,
            sc.voltage_system.value if hasattr(sc.voltage_system, "value") else str(sc.voltage_system),
            sc.power_source.value if hasattr(sc.power_source, "value") else str(sc.power_source),
            sc.total_watts,
            pb.leg_a_amps,
            pb.leg_b_amps,
            pb.leg_c_amps,
            pb.neutral_estimate_amps,
            pb.phase_imbalance_pct,
            pb.total_kva,
            pb.nec_80pct_headroom_pct,
            str(pb.breaker_safe).lower(),
            sc.dmx_collision_count,
            sc.scene_kwh,
            sc.scene_co2e_kg,
        ])
    dest = out_path / "power_load_phase_schedule.csv"
    dest.write_text(buf.getvalue(), encoding="utf-8")
    return dest


def export_carbon_audit_md(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterPowerDmxSustainabilityManifest] = None,
) -> Path:
    """Writes green_production_carbon_audit.md to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    src_val = (
        resolved.primary_power_source.value
        if hasattr(resolved.primary_power_source, "value")
        else str(resolved.primary_power_source)
    )
    tier_val = (
        resolved.green_certification_tier.value
        if hasattr(resolved.green_certification_tier, "value")
        else str(resolved.green_certification_tier)
    )
    lines = [
        f"# Green Production Carbon & Electrical Distribution Audit — {resolved.project_title}",
        "",
        f"- **Manifest Version**: `{resolved.manifest_version}`",
        f"- **Domain Archetype**: `{resolved.domain_archetype}`",
        f"- **Primary Power Source**: `{src_val}`",
        f"- **Recommended Generator / BESS Capacity**: `{resolved.recommended_generator_kva:.2f} kVA` / `{resolved.bess_battery_kwh:.2f} kWh`",
        f"- **Total Energy / CO2e**: `{resolved.total_kwh:.3f} kWh` / `{resolved.total_co2e_kg:.3f} kg CO2e` (`{resolved.co2e_per_finished_second:.4f} kg/s`)",
        f"- **Tier-4 Diesel Baseline / Savings**: `{resolved.diesel_baseline_co2e_kg:.3f} kg CO2e` (`{resolved.carbon_savings_pct:.1f}%` reduction)",
        f"- **Certification Tier**: `{tier_val}`",
        f"- **DMX512 Universes / Collisions / NEC 80% Safe**: `{resolved.dmx_universes_used}` / `{resolved.total_dmx_collisions}` / `{resolved.all_phases_nec_safe}`",
        "",
        "## Per-Scene Electrical Load & Sustainability Summary",
        "| Scene | Total Watts | kVA | Imbalance % | NEC Headroom % | Safe | DMX Collisions | kWh | CO2e (kg) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for sc in resolved.scene_specs:
        pb = sc.phase_balance
        lines.append(
            f"| SC{sc.scene_index:02d} ({sc.scene_title}) | {sc.total_watts:.0f} | {pb.total_kva:.2f} | "
            f"{pb.phase_imbalance_pct:.1f}% | {pb.nec_80pct_headroom_pct:.1f}% | `{pb.breaker_safe}` | "
            f"{sc.dmx_collision_count} | {sc.scene_kwh:.3f} | {sc.scene_co2e_kg:.3f} |"
        )
    lines.append("")
    dest = out_path / "green_production_carbon_audit.md"
    dest.write_text("\n".join(lines), encoding="utf-8")
    return dest


def export_power_dmx_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterPowerDmxSustainabilityManifest] = None,
) -> Dict[str, Path]:
    """Exports all 4 PM-FEAT-048 power, DMX512, and carbon sustainability deliverables."""
    resolved = _resolve_manifest(bible, manifest)
    return {
        "power_dmx_sustainability_json": export_power_dmx_json(bible, output_dir, resolved),
        "dmx512_universe_patch_csv": export_dmx_patch_csv(bible, output_dir, resolved),
        "power_load_phase_schedule_csv": export_power_phase_csv(bible, output_dir, resolved),
        "green_production_carbon_audit_md": export_carbon_audit_md(bible, output_dir, resolved),
    }


__all__ = [
    "EMISSION_FACTORS_KG_PER_KWH",
    "estimate_fixture_watts_and_dmx_footprint",
    "estimate_lighting_rig_watts",
    "balance_three_phase_loads",
    "detect_dmx_collisions",
    "allocate_dmx512_patches",
    "compute_scene_carbon_telemetry",
    "format_power_dmx_token",
    "compile_power_dmx_manifest",
    "synthesize_default_power_dmx_manifest",
    "export_power_dmx_json",
    "export_dmx_patch_csv",
    "export_power_phase_csv",
    "export_carbon_audit_md",
    "export_power_dmx_bundle",
]
