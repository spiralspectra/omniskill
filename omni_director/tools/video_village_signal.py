"""PM-FEAT-072: Video Village Signal Topology, 12G-SDI / SMPTE ST 2110 IP Routing & Reference Monitor Calibration Engine.

Deterministic 12G/6G/3G-SDI coaxial insertion-loss & digital cliff attenuation modeling,
uncompressed SMPTE ST 2110-20 IP bitrate & switch fabric headroom analysis, IEEE 1588 PTP
(ST 2059) cross-department lock verification against RF genlock, Mode A vs Mode B glass-to-glass
latency & proxy Wi-Fi enforcement, ITU-R BT.2100 Grade-1/Grade-2 monitor calibration QA,
and formula-neutralized DIT routing exports.
"""

from __future__ import annotations

import csv
import hashlib
import io
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    CoaxCableTypeEnum,
    GenlockSyncSourceEnum,
    MasterProductionBible,
    MasterVideoVillageManifest,
    MonitorCalibrationGradeEnum,
    ReferenceMonitorSpec,
    SceneVideoVillageSpec,
    SignalLinkSpec,
    StorytellingMode,
    VideoSignalClearanceEnum,
    VideoTransportProtocolEnum,
)

SDI_SAFE_LOSS_DB = 32.0
SDI_CLIFF_LOSS_DB = 40.0
MODE_A_MAX_LATENCY_MS = 83.3
MODE_B_MAX_LATENCY_MS = 41.7
MODE_A_MAX_FABRIC_UTIL_PCT = 80.0
MODE_B_MAX_FABRIC_UTIL_PCT = 70.0

# Reference insertion loss (dB per 100 m) at 6.0 GHz (12G-SDI Nyquist frequency).
# Lower SDI Nyquist frequencies scale by skin-effect factor sqrt(f_nyq / 6.0).
COAX_ATTENUATION_DB_PER_100M: Dict[CoaxCableTypeEnum, float] = {
    CoaxCableTypeEnum.BELDEN_4794R_12G: 37.0,
    CoaxCableTypeEnum.BELDEN_1694A_RG6: 49.5,
    CoaxCableTypeEnum.BELDEN_1855A_MINI: 78.0,
    CoaxCableTypeEnum.SINGLE_MODE_OS2_FIBER: 0.04,
    CoaxCableTypeEnum.CAT6A_25GBE_DAC: 15.0,
    CoaxCableTypeEnum.WIRELESS_RF: 0.0,
}

_PROTOCOL_NYQUIST_GHZ: Dict[VideoTransportProtocolEnum, float] = {
    VideoTransportProtocolEnum.SDI_12G_ST2082: 6.0,
    VideoTransportProtocolEnum.SDI_6G_ST2081: 3.0,
    VideoTransportProtocolEnum.SDI_3G_ST424: 1.5,
    VideoTransportProtocolEnum.SMPTE_ST2110_20_IP: 6.0,
    VideoTransportProtocolEnum.SMPTE_311M_FIBER: 6.0,
    VideoTransportProtocolEnum.WIRELESS_ZERO_DELAY_6G: 6.0,
    VideoTransportProtocolEnum.PROXY_WIFI_HLS: 2.4,
}

_SDI_PROTOCOLS = frozenset(
    {
        VideoTransportProtocolEnum.SDI_12G_ST2082,
        VideoTransportProtocolEnum.SDI_6G_ST2081,
        VideoTransportProtocolEnum.SDI_3G_ST424,
    }
)

_WIRED_PROTOCOLS = frozenset(
    {
        VideoTransportProtocolEnum.SDI_12G_ST2082,
        VideoTransportProtocolEnum.SDI_6G_ST2081,
        VideoTransportProtocolEnum.SDI_3G_ST424,
        VideoTransportProtocolEnum.SMPTE_ST2110_20_IP,
        VideoTransportProtocolEnum.SMPTE_311M_FIBER,
    }
)

_COPPER_COAX_CABLES = frozenset(
    {
        CoaxCableTypeEnum.BELDEN_4794R_12G,
        CoaxCableTypeEnum.BELDEN_1694A_RG6,
        CoaxCableTypeEnum.BELDEN_1855A_MINI,
    }
)

_CHROMA_MULTIPLIER: Dict[str, float] = {
    "4:4:4": 3.0,
    "4:2:2": 2.0,
    "4:2:0": 1.5,
}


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


def _parse_strict_bool(val: Any, default: bool = False) -> bool:
    """Fail-closed strict boolean parser rejecting arbitrary truthy strings like 'false' or '0'."""
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        if not math.isfinite(val):
            return False
        if val == 1:
            return True
        if val == 0:
            return False
        return False
    if isinstance(val, str):
        norm = val.strip().lower()
        if norm in ("true", "1", "yes", "on"):
            return True
        if norm in ("false", "0", "no", "off"):
            return False
        return False
    return False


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
    domain = getattr(bible, "domain_archetype", None) or "automotive_robotics"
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


def _parse_protocol(val: Any) -> Optional[VideoTransportProtocolEnum]:
    if isinstance(val, VideoTransportProtocolEnum):
        return val
    if isinstance(val, str):
        try:
            return VideoTransportProtocolEnum(val.strip().lower())
        except ValueError:
            return None
    return None


def _parse_cable(val: Any) -> Optional[CoaxCableTypeEnum]:
    if isinstance(val, CoaxCableTypeEnum):
        return val
    if isinstance(val, str):
        try:
            return CoaxCableTypeEnum(val.strip().lower())
        except ValueError:
            return None
    return None


def _parse_grade(val: Any) -> Optional[MonitorCalibrationGradeEnum]:
    if isinstance(val, MonitorCalibrationGradeEnum):
        return val
    if isinstance(val, str):
        try:
            return MonitorCalibrationGradeEnum(val.strip().lower())
        except ValueError:
            return None
    return None


def compute_sdi_insertion_loss_db(
    cable_type: Union[CoaxCableTypeEnum, str],
    cable_length_m: float,
    protocol: Union[VideoTransportProtocolEnum, str],
) -> float:
    """Computes coaxial/fiber SDI insertion loss (dB) at the protocol Nyquist frequency.

    Fail-closed to 99.0 dB on None, bool, non-finite, negative cable length, or unknown enums.
    """
    cable_enum = _parse_cable(cable_type)
    proto_enum = _parse_protocol(protocol)
    length_m, ok_len = _safe_finite_float(cable_length_m)

    if cable_enum is None or proto_enum is None or not ok_len or length_m < 0.0:
        return 99.0

    # Fail-closed: wired transport protocols cannot run over WIRELESS_RF
    if proto_enum in _WIRED_PROTOCOLS and cable_enum == CoaxCableTypeEnum.WIRELESS_RF:
        return 99.0

    # Fail-closed: SMPTE 311M hybrid fiber cannot run over copper coaxial cable
    if proto_enum == VideoTransportProtocolEnum.SMPTE_311M_FIBER and cable_enum in _COPPER_COAX_CABLES:
        return 99.0

    if proto_enum in (
        VideoTransportProtocolEnum.WIRELESS_ZERO_DELAY_6G,
        VideoTransportProtocolEnum.PROXY_WIFI_HLS,
    ):
        return 0.0

    base_db_per_100m = COAX_ATTENUATION_DB_PER_100M.get(cable_enum)
    if base_db_per_100m is None:
        return 99.0

    if cable_enum == CoaxCableTypeEnum.SINGLE_MODE_OS2_FIBER:
        loss = (0.04 * length_m) / 100.0
    else:
        nyquist_ghz = _PROTOCOL_NYQUIST_GHZ.get(proto_enum, 6.0)
        freq_scale = math.sqrt(nyquist_ghz / 6.0)
        loss = (base_db_per_100m * freq_scale * length_m) / 100.0

    if not math.isfinite(loss) or loss < 0.0:
        return 99.0
    return round(loss, 3)


def compute_st2110_bitrate_gbps(
    resolution_w: int,
    resolution_h: int,
    fps: float,
    bit_depth: int = 10,
    chroma_subsampling: str = "4:2:2",
) -> float:
    """Computes uncompressed SMPTE ST 2110-20 video stream bitrate (Gbps) with RTP/IP overhead.

    Fail-closed to 999.0 Gbps on None, bool, non-finite, non-positive values, or unknown chroma.
    """
    w, ok_w = _safe_int(resolution_w, min_val=1)
    h, ok_h = _safe_int(resolution_h, min_val=1)
    rate, ok_fps = _safe_finite_float(fps)
    bd, ok_bd = _safe_int(bit_depth, min_val=1)

    if not all((ok_w, ok_h, ok_fps, ok_bd)) or rate <= 0.0:
        return 999.0
    if not isinstance(chroma_subsampling, str):
        return 999.0

    chroma_mult = _CHROMA_MULTIPLIER.get(chroma_subsampling.strip())
    if chroma_mult is None:
        return 999.0

    # 5.5% RTP / UDP / IPv4 / Ethernet overhead factor per SMPTE ST 2110-20 active-video packing
    gbps = (float(w) * float(h) * rate * float(bd) * chroma_mult * 1.055) / 1e9
    if not math.isfinite(gbps) or gbps <= 0.0:
        return 999.0
    return round(gbps, 3)


def render_video_village_prompt_token(
    spec_or_manifest: Union[SceneVideoVillageSpec, MasterVideoVillageManifest, None],
) -> str:
    """Renders deterministic video village prompt/telemetry token for scene or master manifest."""
    if spec_or_manifest is None:
        return "[VIDEO_VILLAGE: unconfigured]"
    if isinstance(spec_or_manifest, MasterVideoVillageManifest) or hasattr(
        spec_or_manifest, "video_village_token"
    ):
        m = spec_or_manifest
        st_val = (
            m.clearance_status.value
            if hasattr(m.clearance_status, "value")
            else str(m.clearance_status)
        )
        return (
            f"[VIDEO_VILLAGE_MASTER: token={m.video_village_token} links={m.total_signal_links} "
            f"mons={m.total_reference_monitors} max_loss={m.max_sdi_loss_db:.1f}dB "
            f"st2110={m.peak_st2110_utilization_pct:.1f}% max_lat={m.max_latency_ms:.1f}ms "
            f"max_dE={m.max_monitor_delta_e:.2f} status={st_val}]"
        )
    if isinstance(spec_or_manifest, SceneVideoVillageSpec) or hasattr(spec_or_manifest, "links"):
        s = spec_or_manifest
        st_val = (
            s.clearance_status.value
            if hasattr(s.clearance_status, "value")
            else str(s.clearance_status)
        )
        ptp_str = "LOCKED" if (not s.ptp_st2059_required or s.ptp_st2059_locked) else "UNLOCKED"
        return (
            f"[VIDEO_VILLAGE: links={len(s.links)} mons={len(s.monitors)} "
            f"sdi_loss={s.max_insertion_loss_db:.1f}dB st2110={s.fabric_utilization_pct:.1f}% "
            f"lat={s.max_glass_to_glass_ms:.1f}ms dE={s.max_monitor_delta_e:.2f} "
            f"ptp={ptp_str} status={st_val}]"
        )
    return "[VIDEO_VILLAGE: unconfigured]"


format_video_village_token = render_video_village_prompt_token


def _check_external_ptp_sync_lock(
    bible: Optional[MasterProductionBible],
    scene_index: int,
) -> Tuple[bool, Optional[str]]:
    """Cross-checks bible.master_rf_spectrum for IEEE 1588 PTP (SMPTE ST 2059) lock."""
    if bible is None:
        return True, None
    rf_master = getattr(bible, "master_rf_spectrum", None) or getattr(bible, "rf_spectrum", None)
    if rf_master is None:
        return True, None

    # Check scene-specific genlock first, then fall back to master sync_source
    scene_gl = None
    for sc in list(getattr(bible, "scenes", None) or []):
        if int(getattr(sc, "scene_index", 0) or 0) == scene_index:
            sc_rf = getattr(sc, "rf_spectrum_spec", None)
            if sc_rf is not None:
                scene_gl = getattr(sc_rf, "genlock", None)
            break
    if scene_gl is None:
        for sp in list(getattr(rf_master, "scene_specs", None) or []):
            if int(getattr(sp, "scene_index", 0) or 0) == scene_index:
                scene_gl = getattr(sp, "genlock", None)
                break

    if scene_gl is not None:
        src = getattr(scene_gl, "sync_source", None)
        st2059_ok = _parse_strict_bool(getattr(scene_gl, "st2059_locked", False), default=False)
        if src != GenlockSyncSourceEnum.PTP_IEEE1588_ST2059 or not st2059_ok:
            return (
                False,
                f"SMPTE ST 2110-20 requires IEEE 1588 PTP (ST 2059) grandmaster lock, but Scene {scene_index} "
                f"RF genlock is '{getattr(src, 'value', src)}' (st2059_locked={st2059_ok}).",
            )
        return True, None

    master_src = getattr(rf_master, "sync_source", None)
    if master_src != GenlockSyncSourceEnum.PTP_IEEE1588_ST2059:
        return (
            False,
            f"SMPTE ST 2110-20 requires IEEE 1588 PTP (ST 2059) grandmaster lock, but master_rf_spectrum "
            f"sync_source is '{getattr(master_src, 'value', master_src)}'.",
        )
    return True, None


def _bible_requires_hdr_pq(bible: Optional[MasterProductionBible]) -> bool:
    if bible is None:
        return False
    hdr = getattr(bible, "master_hdr_spec", None)
    if hdr is None:
        return False
    peak = getattr(hdr, "peak_luminance_nits", getattr(hdr, "max_cll_nits", 0.0))
    peak_f, ok_p = _safe_finite_float(peak)
    tf = str(getattr(hdr, "transfer_function", getattr(hdr, "eotf", "")) or "").lower()
    return (ok_p and peak_f >= 600.0) or ("pq" in tf) or ("2084" in tf) or ("dolby" in tf)


def evaluate_scene_video_village(
    scene_spec: SceneVideoVillageSpec,
    is_mode_b: bool = False,
    bible: Optional[MasterProductionBible] = None,
    extra_violations: Optional[List[str]] = None,
) -> Tuple[VideoSignalClearanceEnum, List[str]]:
    """Deterministically evaluates SDI attenuation, ST 2110 fabric, PTP lock, latency & monitor calibration.

    Updates `scene_spec` in-place and returns `(clearance_status, violations)`.
    Fail-closed on empty links or empty monitors.
    """
    violations: List[str] = list(extra_violations or [])
    links = list(scene_spec.links or [])
    monitors = list(scene_spec.monitors or [])

    sdi_cliff_hold = False
    congestion_hold = False
    latency_hold = False
    monitor_hold = False
    ptp_hold = False

    if not links:
        sdi_cliff_hold = True
        violations.append("No video signal links configured in scene video village (fail-closed).")
    if not monitors:
        monitor_hold = True
        violations.append("No reference monitors configured in scene video village (fail-closed).")

    max_lat_budget = MODE_B_MAX_LATENCY_MS if is_mode_b else MODE_A_MAX_LATENCY_MS
    max_fabric_util = MODE_B_MAX_FABRIC_UTIL_PCT if is_mode_b else MODE_A_MAX_FABRIC_UTIL_PCT
    has_field_focus_mon = any(m.grade == MonitorCalibrationGradeEnum.FIELD_FOCUS_7IN for m in monitors)

    max_sdi_loss = 0.0
    max_lat_ms = 0.0
    st2110_links: List[SignalLinkSpec] = []

    for lk in links:
        lk.nyquist_ghz = _PROTOCOL_NYQUIST_GHZ.get(lk.protocol, 6.0)
        loss_db = compute_sdi_insertion_loss_db(lk.cable_type, lk.cable_length_m, lk.protocol)
        lk.insertion_loss_db = loss_db
        bitrate_gbps = compute_st2110_bitrate_gbps(
            lk.resolution_w, lk.resolution_h, lk.fps, lk.bit_depth, lk.chroma_subsampling
        )
        lk.bitrate_gbps = bitrate_gbps
        lk_ok = True

        if lk.protocol in _WIRED_PROTOCOLS:
            max_sdi_loss = max(max_sdi_loss, loss_db)
            safe_cap = min(lk.max_safe_loss_db, SDI_SAFE_LOSS_DB)
            if loss_db > safe_cap + 1e-9:
                lk.fiber_cutover_required = True
                lk_ok = False
                sdi_cliff_hold = True
                cliff_note = " (EXCEEDS 40 dB DIGITAL CLIFF)" if loss_db > SDI_CLIFF_LOSS_DB else ""
                violations.append(
                    f"Link {lk.link_id} ({lk.protocol.value} on {lk.cable_type.value}, {lk.cable_length_m:.1f}m) "
                    f"insertion loss {loss_db:.2f} dB exceeds safe ceiling {safe_cap:.1f} dB{cliff_note}; fiber cutover required."
                )
            else:
                lk.fiber_cutover_required = False
        else:
            lk.fiber_cutover_required = False

        if lk.protocol == VideoTransportProtocolEnum.SMPTE_ST2110_20_IP:
            st2110_links.append(lk)

        max_lat_ms = max(max_lat_ms, lk.link_latency_ms)
        if lk.link_latency_ms > max_lat_budget + 1e-9:
            lk_ok = False
            latency_hold = True
            violations.append(
                f"Link {lk.link_id} glass-to-glass latency ({lk.link_latency_ms:.1f} ms) exceeds "
                f"Mode {'B' if is_mode_b else 'A'} budget ({max_lat_budget:.1f} ms)."
            )

        if lk.protocol == VideoTransportProtocolEnum.PROXY_WIFI_HLS:
            if is_mode_b:
                lk_ok = False
                latency_hold = True
                violations.append(
                    f"Link {lk.link_id} uses forbidden proxy_wifi_hls transport in Mode B continuous chain."
                )
            elif has_field_focus_mon or "focus" in lk.destination_device.lower():
                lk_ok = False
                latency_hold = True
                violations.append(
                    f"Link {lk.link_id} uses forbidden proxy_wifi_hls transport with 1st AC field_focus_7in monitoring."
                )

        lk.link_cleared = lk_ok

    # ST 2110 fabric bandwidth & IEEE 1588 PTP (ST 2059) verification
    ptp_required = len(st2110_links) > 0
    scene_spec.ptp_st2059_required = ptp_required

    raw_total_st2110_gbps = sum(lk.bitrate_gbps for lk in st2110_links)
    total_st2110_gbps = round(raw_total_st2110_gbps, 3)
    if st2110_links:
        min_fabric_cap = min(lk.fabric_capacity_gbps for lk in st2110_links)
        raw_util_pct = (raw_total_st2110_gbps / max(min_fabric_cap, 1e-6)) * 100.0
        util_pct = round(raw_util_pct, 2)
        if raw_util_pct > max_fabric_util + 1e-9:
            congestion_hold = True
            for lk in st2110_links:
                lk.link_cleared = False
            violations.append(
                f"SMPTE ST 2110-20 fabric utilization ({util_pct:.2f}%, {total_st2110_gbps:.2f}/{min_fabric_cap:.1f} Gbps) "
                f"exceeds Mode {'B' if is_mode_b else 'A'} headroom cap ({max_fabric_util:.1f}%)."
            )

        if not scene_spec.ptp_st2059_locked:
            ptp_hold = True
            violations.append("SMPTE ST 2110-20 active but scene ptp_st2059_locked is False (PTP_SYNC_MISSING_HOLD).")
        else:
            ext_ptp_ok, ext_ptp_msg = _check_external_ptp_sync_lock(bible, scene_spec.scene_index)
            if not ext_ptp_ok:
                scene_spec.ptp_st2059_locked = False
                ptp_hold = True
                violations.append(ext_ptp_msg or "External RF genlock is not locked to IEEE 1588 PTP ST 2059.")
    else:
        util_pct = 0.0

    # Reference monitor calibration checks
    hdr_pq_needed = _bible_requires_hdr_pq(bible)
    max_de = 0.0
    for mon in monitors:
        max_de = max(max_de, mon.delta_e_2000)
        mon_ok = True

        if mon.grade == MonitorCalibrationGradeEnum.GRADE1_OLED_REFERENCE:
            max_age = 7 if is_mode_b else 14
            max_de_lim = 1.0
            max_duv = 0.0020
            max_amb = 5.0
            if not mon.lut_box_active:
                mon_ok = False
                violations.append(f"Grade-1 monitor {mon.monitor_id} requires active 3D LUT box.")
            if hdr_pq_needed and (not mon.supports_hdr_pq or mon.panel_peak_nits < 600.0):
                mon_ok = False
                violations.append(
                    f"Grade-1 monitor {mon.monitor_id} lacks HDR PQ capability ({mon.panel_peak_nits:.0f} nits, "
                    f"supports_hdr_pq={mon.supports_hdr_pq}) required by master_hdr_spec."
                )
        elif mon.grade == MonitorCalibrationGradeEnum.GRADE2_CLIENT_VILLAGE:
            max_age = 14 if is_mode_b else 30
            max_de_lim = 1.5 if is_mode_b else 2.0
            max_duv = 0.0030
            max_amb = 15.0
        else:
            max_age = 30
            max_de_lim = 3.0
            max_duv = 0.0040
            max_amb = 50.0

        if mon.calibration_age_days > max_age:
            mon_ok = False
            violations.append(
                f"Monitor {mon.monitor_id} ({mon.grade.value}) calibration age ({mon.calibration_age_days}d) "
                f"exceeds maximum ({max_age}d)."
            )
        if mon.delta_e_2000 > max_de_lim + 1e-9:
            mon_ok = False
            violations.append(
                f"Monitor {mon.monitor_id} Delta-E 2000 ({mon.delta_e_2000:.2f}) exceeds {max_de_lim:.2f} limit."
            )
        if mon.whitepoint_duv > max_duv + 1e-9:
            mon_ok = False
            violations.append(
                f"Monitor {mon.monitor_id} whitepoint Duv ({mon.whitepoint_duv:.4f}) exceeds {max_duv:.4f} limit."
            )
        if mon.ambient_surround_nits > max_amb + 1e-9:
            mon_ok = False
            violations.append(
                f"Monitor {mon.monitor_id} ambient surround ({mon.ambient_surround_nits:.1f} nits) exceeds {max_amb:.1f} nits."
            )

        mon.calibration_cleared = mon_ok
        if not mon_ok:
            monitor_hold = True

    # Priority-ordered fail-closed clearance status
    if ptp_hold:
        status = VideoSignalClearanceEnum.PTP_SYNC_MISSING_HOLD
    elif sdi_cliff_hold:
        status = VideoSignalClearanceEnum.SDI_ATTENUATION_CLIFF_HOLD
    elif congestion_hold:
        status = VideoSignalClearanceEnum.ST2110_FABRIC_CONGESTION_HOLD
    elif latency_hold:
        status = VideoSignalClearanceEnum.LATENCY_BUDGET_HOLD
    elif monitor_hold:
        status = VideoSignalClearanceEnum.MONITOR_CALIBRATION_HOLD
    elif violations:
        status = VideoSignalClearanceEnum.SDI_ATTENUATION_CLIFF_HOLD
    else:
        status = VideoSignalClearanceEnum.CLEARED

    scene_spec.links = links
    scene_spec.monitors = monitors
    scene_spec.max_insertion_loss_db = round(max_sdi_loss, 3)
    scene_spec.total_st2110_bitrate_gbps = total_st2110_gbps
    scene_spec.fabric_utilization_pct = util_pct
    scene_spec.max_glass_to_glass_ms = round(max_lat_ms, 2)
    scene_spec.max_monitor_delta_e = round(max_de, 3)
    scene_spec.clearance_status = status
    scene_spec.violations = violations
    scene_spec.prompt_token = render_video_village_prompt_token(scene_spec)
    return status, violations


_DEFAULT_DOMAIN_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "primary_protocol_a": VideoTransportProtocolEnum.SDI_12G_ST2082,
        "primary_protocol_b": VideoTransportProtocolEnum.SMPTE_ST2110_20_IP,
        "cable_type_a": CoaxCableTypeEnum.BELDEN_4794R_12G,
        "cable_type_b": CoaxCableTypeEnum.SINGLE_MODE_OS2_FIBER,
        "cable_length_m": 45.0,
        "fabric_capacity_gbps": 25.0,
        "wireless_latency_ms": 18.0,
        "grade1_peak_nits": 1000.0,
        "grade1_delta_e": 0.65,
        "calibration_age_days": 4,
    },
    "culinary_asmr": {
        "primary_protocol_a": VideoTransportProtocolEnum.SDI_12G_ST2082,
        "primary_protocol_b": VideoTransportProtocolEnum.SDI_12G_ST2082,
        "cable_type_a": CoaxCableTypeEnum.BELDEN_4794R_12G,
        "cable_type_b": CoaxCableTypeEnum.BELDEN_4794R_12G,
        "cable_length_m": 25.0,
        "fabric_capacity_gbps": 25.0,
        "wireless_latency_ms": 14.0,
        "grade1_peak_nits": 1000.0,
        "grade1_delta_e": 0.55,
        "calibration_age_days": 3,
    },
    "luxury_fashion": {
        "primary_protocol_a": VideoTransportProtocolEnum.SDI_12G_ST2082,
        "primary_protocol_b": VideoTransportProtocolEnum.SMPTE_ST2110_20_IP,
        "cable_type_a": CoaxCableTypeEnum.BELDEN_4794R_12G,
        "cable_type_b": CoaxCableTypeEnum.SINGLE_MODE_OS2_FIBER,
        "cable_length_m": 40.0,
        "fabric_capacity_gbps": 25.0,
        "wireless_latency_ms": 16.0,
        "grade1_peak_nits": 1000.0,
        "grade1_delta_e": 0.60,
        "calibration_age_days": 4,
    },
    "kinetic_action": {
        "primary_protocol_a": VideoTransportProtocolEnum.SMPTE_311M_FIBER,
        "primary_protocol_b": VideoTransportProtocolEnum.SMPTE_ST2110_20_IP,
        "cable_type_a": CoaxCableTypeEnum.SINGLE_MODE_OS2_FIBER,
        "cable_type_b": CoaxCableTypeEnum.SINGLE_MODE_OS2_FIBER,
        "cable_length_m": 95.0,
        "fabric_capacity_gbps": 25.0,
        "wireless_latency_ms": 15.0,
        "grade1_peak_nits": 1000.0,
        "grade1_delta_e": 0.72,
        "calibration_age_days": 5,
    },
    "tech_hardware": {
        "primary_protocol_a": VideoTransportProtocolEnum.SMPTE_ST2110_20_IP,
        "primary_protocol_b": VideoTransportProtocolEnum.SMPTE_ST2110_20_IP,
        "cable_type_a": CoaxCableTypeEnum.SINGLE_MODE_OS2_FIBER,
        "cable_type_b": CoaxCableTypeEnum.SINGLE_MODE_OS2_FIBER,
        "cable_length_m": 30.0,
        "fabric_capacity_gbps": 25.0,
        "wireless_latency_ms": 12.0,
        "grade1_peak_nits": 1000.0,
        "grade1_delta_e": 0.58,
        "calibration_age_days": 3,
    },
    "architectural_sanctuary": {
        "primary_protocol_a": VideoTransportProtocolEnum.SDI_12G_ST2082,
        "primary_protocol_b": VideoTransportProtocolEnum.SMPTE_311M_FIBER,
        "cable_type_a": CoaxCableTypeEnum.BELDEN_4794R_12G,
        "cable_type_b": CoaxCableTypeEnum.SINGLE_MODE_OS2_FIBER,
        "cable_length_m": 55.0,
        "fabric_capacity_gbps": 25.0,
        "wireless_latency_ms": 20.0,
        "grade1_peak_nits": 1000.0,
        "grade1_delta_e": 0.70,
        "calibration_age_days": 5,
    },
}


def get_domain_video_village_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Retrieves default video village signal routing profile for a domain archetype."""
    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "automotive_robotics"
    elif hasattr(domain_or_bible, "domain_archetype"):
        resolved = _resolve_domain_str(domain_or_bible)
    else:
        resolved = str(getattr(domain_or_bible, "value", domain_or_bible)).lower().strip()
    base = _DEFAULT_DOMAIN_PROFILES.get(resolved, _DEFAULT_DOMAIN_PROFILES["automotive_robotics"])
    return dict(base)


def _build_default_scene_video_village_spec(
    scene_index: int,
    prof: Dict[str, Any],
    mode_b: bool,
    bible: Optional[MasterProductionBible] = None,
) -> SceneVideoVillageSpec:
    """Synthesizes a calibrated SceneVideoVillageSpec with strict fail-closed enum parsing."""
    enum_violations: List[str] = []

    raw_proto = prof.get(
        "protocol",
        prof.get("primary_protocol_b" if mode_b else "primary_protocol_a", VideoTransportProtocolEnum.SDI_12G_ST2082),
    )
    proto = _parse_protocol(raw_proto)
    if proto is None:
        enum_violations.append(f"Invalid protocol override '{raw_proto}' - failing closed.")
        proto = VideoTransportProtocolEnum.SDI_12G_ST2082

    raw_cable = prof.get(
        "cable_type",
        prof.get("cable_type_b" if mode_b else "cable_type_a", CoaxCableTypeEnum.BELDEN_4794R_12G),
    )
    cable = _parse_cable(raw_cable)
    if cable is None:
        enum_violations.append(f"Invalid cable_type override '{raw_cable}' - failing closed.")
        cable = CoaxCableTypeEnum.BELDEN_1855A_MINI

    cable_len, ok_len = _safe_finite_float(prof.get("cable_length_m", 45.0))
    if not ok_len or cable_len < 0.0:
        enum_violations.append(f"Invalid cable_length_m override '{prof.get('cable_length_m')}' - failing closed.")
        cable_len = 150.0

    fab_cap, ok_fc = _safe_finite_float(prof.get("fabric_capacity_gbps", 25.0))
    if not ok_fc or fab_cap <= 0.0:
        enum_violations.append("Invalid fabric_capacity_gbps override - failing closed.")
        fab_cap = 1.0

    wl_lat, ok_wl = _safe_finite_float(prof.get("wireless_latency_ms", 16.0))
    if not ok_wl or wl_lat < 0.0:
        enum_violations.append("Invalid wireless_latency_ms override - failing closed.")
        wl_lat = 250.0

    fps_val, ok_fps = _safe_finite_float(prof.get("fps", 24.0))
    if not ok_fps or fps_val <= 0.0:
        enum_violations.append("Invalid fps override - failing closed.")
        fps_val = 24.0

    res_w, ok_rw = _safe_int(prof.get("resolution_w", 3840), min_val=1)
    if not ok_rw:
        enum_violations.append("Invalid resolution_w override - failing closed.")
        res_w = 3840

    res_h, ok_rh = _safe_int(prof.get("resolution_h", 2160), min_val=1)
    if not ok_rh:
        enum_violations.append("Invalid resolution_h override - failing closed.")
        res_h = 2160

    bit_d, ok_bd = _safe_int(prof.get("bit_depth", 10), min_val=8)
    if not ok_bd:
        enum_violations.append("Invalid bit_depth override - failing closed.")
        bit_d = 10

    chroma = str(prof.get("chroma_subsampling", "4:2:2"))
    if chroma not in _CHROMA_MULTIPLIER:
        enum_violations.append(f"Invalid chroma_subsampling override '{chroma}' - failing closed.")
        chroma = "4:2:2"

    g1_nits, ok_gn = _safe_finite_float(prof.get("grade1_peak_nits", 1000.0))
    if not ok_gn or g1_nits <= 0.0:
        enum_violations.append("Invalid grade1_peak_nits override - failing closed.")
        g1_nits = 100.0

    g1_de, ok_de = _safe_finite_float(prof.get("grade1_delta_e", 0.65))
    if not ok_de or g1_de < 0.0:
        enum_violations.append("Invalid grade1_delta_e override - failing closed.")
        g1_de = 5.0

    cal_age, ok_ca = _safe_int(prof.get("calibration_age_days", 4), min_val=0)
    if not ok_ca:
        enum_violations.append("Invalid calibration_age_days override - failing closed.")
        cal_age = 90

    # If external RF manifest is NOT PTP-locked and user didn't explicitly force ST2110, keep SDI/fiber
    if (
        proto == VideoTransportProtocolEnum.SMPTE_ST2110_20_IP
        and "protocol" not in prof
        and bible is not None
    ):
        ext_ok, _ = _check_external_ptp_sync_lock(bible, scene_index)
        if not ext_ok:
            if cable_len > 75.0:
                proto = VideoTransportProtocolEnum.SMPTE_311M_FIBER
                cable = CoaxCableTypeEnum.SINGLE_MODE_OS2_FIBER
            else:
                proto = VideoTransportProtocolEnum.SDI_12G_ST2082
                cable = CoaxCableTypeEnum.BELDEN_4794R_12G

    # Support explicit links/monitors overrides (including empty-list fail-closed probes!)
    if "links" in prof:
        raw_links = prof["links"]
        if not isinstance(raw_links, list):
            enum_violations.append("Invalid links override (non-list) - failing closed.")
            links: List[SignalLinkSpec] = []
        else:
            links = list(raw_links)
    else:
        links = [
            SignalLinkSpec(
                link_id=f"VV-S{scene_index:02d}-CAM-DIT",
                source_device="A-Cam Main Out",
                destination_device="DIT Cart 12G/IP Router",
                protocol=proto,
                cable_type=cable,
                cable_length_m=cable_len,
                resolution_w=res_w,
                resolution_h=res_h,
                fps=fps_val,
                bit_depth=bit_d,
                chroma_subsampling=chroma,
                fabric_capacity_gbps=fab_cap,
                link_latency_ms=8.0 if proto != VideoTransportProtocolEnum.PROXY_WIFI_HLS else 450.0,
            ),
            SignalLinkSpec(
                link_id=f"VV-S{scene_index:02d}-DIT-VILLAGE",
                source_device="DIT LUT Box Output",
                destination_device="Client Village Grade-2 OLED",
                protocol=VideoTransportProtocolEnum.SDI_12G_ST2082,
                cable_type=CoaxCableTypeEnum.BELDEN_4794R_12G,
                cable_length_m=min(cable_len, 40.0),
                resolution_w=res_w,
                resolution_h=res_h,
                fps=fps_val,
                bit_depth=bit_d,
                chroma_subsampling=chroma,
                fabric_capacity_gbps=fab_cap,
                link_latency_ms=12.0,
            ),
            SignalLinkSpec(
                link_id=f"VV-S{scene_index:02d}-WL-DIR",
                source_device="A-Cam Zero-Delay TX",
                destination_device="Director Handheld & 1st AC Focus",
                protocol=VideoTransportProtocolEnum.WIRELESS_ZERO_DELAY_6G,
                cable_type=CoaxCableTypeEnum.WIRELESS_RF,
                cable_length_m=0.0,
                resolution_w=1920,
                resolution_h=1080,
                fps=fps_val,
                bit_depth=10,
                chroma_subsampling="4:2:2",
                fabric_capacity_gbps=fab_cap,
                link_latency_ms=wl_lat,
            ),
        ]

    if "monitors" in prof:
        raw_mons = prof["monitors"]
        if not isinstance(raw_mons, list):
            enum_violations.append("Invalid monitors override (non-list) - failing closed.")
            monitors: List[ReferenceMonitorSpec] = []
        else:
            monitors = list(raw_mons)
    else:
        raw_grade = prof.get("monitor_grade", MonitorCalibrationGradeEnum.GRADE1_OLED_REFERENCE)
        g1_grade = _parse_grade(raw_grade)
        if g1_grade is None:
            enum_violations.append(f"Invalid monitor_grade override '{raw_grade}' - failing closed.")
            g1_grade = MonitorCalibrationGradeEnum.GRADE1_OLED_REFERENCE

        monitors = [
            ReferenceMonitorSpec(
                monitor_id=f"MON-S{scene_index:02d}-DIT-G1",
                role_label="DIT Cart Grade-1 Reference OLED",
                grade=g1_grade,
                panel_peak_nits=g1_nits,
                supports_hdr_pq=True,
                calibration_age_days=cal_age,
                delta_e_2000=g1_de,
                whitepoint_duv=0.0011,
                ambient_surround_nits=4.0,
                lut_box_active=True,
            ),
            ReferenceMonitorSpec(
                monitor_id=f"MON-S{scene_index:02d}-CLIENT-G2",
                role_label="Agency / Client Village OLED",
                grade=MonitorCalibrationGradeEnum.GRADE2_CLIENT_VILLAGE,
                panel_peak_nits=800.0,
                supports_hdr_pq=True,
                calibration_age_days=min(cal_age + 2, 10),
                delta_e_2000=min(g1_de + 0.35, 1.2),
                whitepoint_duv=0.0018,
                ambient_surround_nits=8.0,
                lut_box_active=True,
            ),
            ReferenceMonitorSpec(
                monitor_id=f"MON-S{scene_index:02d}-AC-FOCUS",
                role_label="1st AC 7-inch High-Bright Focus Monitor",
                grade=MonitorCalibrationGradeEnum.FIELD_FOCUS_7IN,
                panel_peak_nits=2200.0,
                supports_hdr_pq=False,
                calibration_age_days=min(cal_age + 5, 18),
                delta_e_2000=1.6,
                whitepoint_duv=0.0024,
                ambient_surround_nits=25.0,
                lut_box_active=True,
            ),
        ]

    ptp_locked = (
        _parse_strict_bool(prof["ptp_st2059_locked"], default=False)
        if "ptp_st2059_locked" in prof
        else True
    )
    spec = SceneVideoVillageSpec(
        scene_index=scene_index,
        links=links,
        monitors=monitors,
        ptp_st2059_locked=ptp_locked,
    )
    evaluate_scene_video_village(spec, is_mode_b=mode_b, bible=bible, extra_violations=enum_violations)
    return spec


def compile_video_village_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterVideoVillageManifest:
    """Compiles the deterministic MasterVideoVillageManifest for a MasterProductionBible.

    Fail-closed on empty `scenes`, empty `links`/`monitors`, mutated scene specs, invalid enums,
    SDI attenuation > 32 dB, ST 2110 congestion, missing PTP lock, latency overruns, or monitor drift.
    """
    domain = _resolve_domain_str(bible)
    mode_b = _is_mode_b(bible)
    mode_label = "B" if mode_b else "A"
    project_title = str(getattr(bible, "project_title", "") or "Untitled Project")

    prof = get_domain_video_village_profile(domain)
    if isinstance(domain_profile, dict):
        prof.update(domain_profile)

    raw_scenes = list(getattr(bible, "scenes", None) or [])
    scene_specs: List[SceneVideoVillageSpec] = []
    all_violations: List[str] = []

    if not raw_scenes:
        all_violations.append("No scenes defined in MasterProductionBible for video village compilation (fail-closed).")
        sig_payload = f"{project_title}|{domain}|{mode_label}|0|EMPTY|False"
        token = f"VV-{hashlib.sha256(sig_payload.encode('utf-8')).hexdigest()[:12].upper()}"
        manifest = MasterVideoVillageManifest(
            video_village_token=token,
            project_title=project_title,
            domain_archetype=domain,
            storytelling_mode=mode_label,
            total_signal_links=0,
            total_reference_monitors=0,
            max_sdi_loss_db=99.0,
            peak_st2110_utilization_pct=0.0,
            max_latency_ms=999.0,
            max_monitor_delta_e=99.0,
            all_monitors_calibrated=False,
            video_village_cleared=False,
            open_signal_holds=len(all_violations),
            clearance_status=VideoSignalClearanceEnum.SDI_ATTENUATION_CLIFF_HOLD,
            violations=all_violations,
            scene_specs=[],
        )
        manifest.prompt_token = render_video_village_prompt_token(manifest)
        try:
            bible.master_video_village = manifest
        except Exception:
            pass
        return manifest

    for idx, scene in enumerate(raw_scenes, start=1):
        raw_s_idx = getattr(scene, "scene_index", None)
        s_idx = int(raw_s_idx) if raw_s_idx is not None and int(raw_s_idx) >= 1 else idx
        existing = getattr(scene, "video_village_spec", None)
        if existing is None or domain_profile is not None:
            spec = _build_default_scene_video_village_spec(s_idx, prof, mode_b=mode_b, bible=bible)
        else:
            spec = existing
            evaluate_scene_video_village(spec, is_mode_b=mode_b, bible=bible)
        scene.video_village_spec = spec
        scene_specs.append(spec)

    for s in scene_specs:
        for v in s.violations:
            all_violations.append(f"Scene {s.scene_index}: {v}")

    total_links = sum(len(s.links) for s in scene_specs)
    total_mons = sum(len(s.monitors) for s in scene_specs)
    max_sdi_loss = max((s.max_insertion_loss_db for s in scene_specs), default=0.0)
    peak_util = max((s.fabric_utilization_pct for s in scene_specs), default=0.0)
    max_lat = max((s.max_glass_to_glass_ms for s in scene_specs), default=0.0)
    max_de = max((s.max_monitor_delta_e for s in scene_specs), default=0.0)
    all_mons_cal = bool(total_mons > 0) and all(
        bool(s.monitors) and all(m.calibration_cleared for m in s.monitors)
        for s in scene_specs
    )

    open_holds = len(all_violations)
    cleared = open_holds == 0

    if cleared:
        overall_status = VideoSignalClearanceEnum.CLEARED
    elif any(s.clearance_status == VideoSignalClearanceEnum.PTP_SYNC_MISSING_HOLD for s in scene_specs):
        overall_status = VideoSignalClearanceEnum.PTP_SYNC_MISSING_HOLD
    elif any(s.clearance_status == VideoSignalClearanceEnum.SDI_ATTENUATION_CLIFF_HOLD for s in scene_specs):
        overall_status = VideoSignalClearanceEnum.SDI_ATTENUATION_CLIFF_HOLD
    elif any(s.clearance_status == VideoSignalClearanceEnum.ST2110_FABRIC_CONGESTION_HOLD for s in scene_specs):
        overall_status = VideoSignalClearanceEnum.ST2110_FABRIC_CONGESTION_HOLD
    elif any(s.clearance_status == VideoSignalClearanceEnum.LATENCY_BUDGET_HOLD for s in scene_specs):
        overall_status = VideoSignalClearanceEnum.LATENCY_BUDGET_HOLD
    elif any(s.clearance_status == VideoSignalClearanceEnum.MONITOR_CALIBRATION_HOLD for s in scene_specs):
        overall_status = VideoSignalClearanceEnum.MONITOR_CALIBRATION_HOLD
    else:
        overall_status = VideoSignalClearanceEnum.SDI_ATTENUATION_CLIFF_HOLD

    sig_payload = (
        f"{project_title}|{domain}|{mode_label}|{len(scene_specs)}|{total_links}|{total_mons}|"
        f"{max_sdi_loss:.3f}|{peak_util:.2f}|{max_lat:.2f}|{max_de:.3f}|{all_mons_cal}|{cleared}"
    )
    token = f"VV-{hashlib.sha256(sig_payload.encode('utf-8')).hexdigest()[:12].upper()}"

    manifest = MasterVideoVillageManifest(
        video_village_token=token,
        project_title=project_title,
        domain_archetype=domain,
        storytelling_mode=mode_label,
        total_signal_links=total_links,
        total_reference_monitors=total_mons,
        max_sdi_loss_db=round(max_sdi_loss, 3),
        peak_st2110_utilization_pct=round(peak_util, 2),
        max_latency_ms=round(max_lat, 2),
        max_monitor_delta_e=round(max_de, 3),
        all_monitors_calibrated=all_mons_cal,
        video_village_cleared=cleared,
        open_signal_holds=open_holds,
        clearance_status=overall_status,
        violations=all_violations,
        scene_specs=scene_specs,
    )
    manifest.prompt_token = render_video_village_prompt_token(manifest)

    try:
        bible.master_video_village = manifest
    except Exception:
        pass

    return manifest


synthesize_video_village_manifest = compile_video_village_manifest


def compile_video_village_json(
    bible: MasterProductionBible,
    manifest: Optional[MasterVideoVillageManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_video_village", None) or compile_video_village_manifest(bible)
    return manifest.model_dump_json(indent=2)


def compile_sdi_st2110_routing_csv(
    bible: MasterProductionBible,
    manifest: Optional[MasterVideoVillageManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_video_village", None) or compile_video_village_manifest(bible)

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        [
            "Scene Index",
            "Link ID",
            "Source Device",
            "Destination Device",
            "Protocol",
            "Cable Type",
            "Length (m)",
            "Resolution",
            "FPS",
            "Bit Depth",
            "Chroma",
            "Nyquist (GHz)",
            "Insertion Loss (dB)",
            "Max Safe Loss (dB)",
            "Fiber Cutover Required",
            "Bitrate (Gbps)",
            "Fabric Capacity (Gbps)",
            "Latency (ms)",
            "Link Cleared",
            "Scene Status",
        ]
    )
    for s in manifest.scene_specs:
        for lk in s.links:
            writer.writerow(
                [
                    _neutralize_csv_cell(s.scene_index),
                    _neutralize_csv_cell(lk.link_id),
                    _neutralize_csv_cell(lk.source_device),
                    _neutralize_csv_cell(lk.destination_device),
                    _neutralize_csv_cell(lk.protocol.value),
                    _neutralize_csv_cell(lk.cable_type.value),
                    _neutralize_csv_cell(round(lk.cable_length_m, 1)),
                    _neutralize_csv_cell(f"{lk.resolution_w}x{lk.resolution_h}"),
                    _neutralize_csv_cell(round(lk.fps, 2)),
                    _neutralize_csv_cell(lk.bit_depth),
                    _neutralize_csv_cell(lk.chroma_subsampling),
                    _neutralize_csv_cell(round(lk.nyquist_ghz, 2)),
                    _neutralize_csv_cell(round(lk.insertion_loss_db, 3)),
                    _neutralize_csv_cell(round(lk.max_safe_loss_db, 1)),
                    _neutralize_csv_cell(lk.fiber_cutover_required),
                    _neutralize_csv_cell(round(lk.bitrate_gbps, 3)),
                    _neutralize_csv_cell(round(lk.fabric_capacity_gbps, 1)),
                    _neutralize_csv_cell(round(lk.link_latency_ms, 2)),
                    _neutralize_csv_cell(lk.link_cleared),
                    _neutralize_csv_cell(s.clearance_status.value),
                ]
            )
    return out.getvalue()


def compile_monitor_calibration_csv(
    bible: MasterProductionBible,
    manifest: Optional[MasterVideoVillageManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_video_village", None) or compile_video_village_manifest(bible)

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        [
            "Scene Index",
            "Monitor ID",
            "Role Label",
            "Grade",
            "Peak Nits",
            "HDR PQ",
            "Calibration Age (days)",
            "Delta-E 2000",
            "Whitepoint Duv",
            "Ambient Surround (nits)",
            "LUT Box Active",
            "Calibration Cleared",
            "Scene Status",
        ]
    )
    for s in manifest.scene_specs:
        for m in s.monitors:
            writer.writerow(
                [
                    _neutralize_csv_cell(s.scene_index),
                    _neutralize_csv_cell(m.monitor_id),
                    _neutralize_csv_cell(m.role_label),
                    _neutralize_csv_cell(m.grade.value),
                    _neutralize_csv_cell(round(m.panel_peak_nits, 1)),
                    _neutralize_csv_cell(m.supports_hdr_pq),
                    _neutralize_csv_cell(m.calibration_age_days),
                    _neutralize_csv_cell(round(m.delta_e_2000, 3)),
                    _neutralize_csv_cell(round(m.whitepoint_duv, 4)),
                    _neutralize_csv_cell(round(m.ambient_surround_nits, 1)),
                    _neutralize_csv_cell(m.lut_box_active),
                    _neutralize_csv_cell(m.calibration_cleared),
                    _neutralize_csv_cell(s.clearance_status.value),
                ]
            )
    return out.getvalue()


def compile_dit_signal_topology_brief_md(
    bible: MasterProductionBible,
    manifest: Optional[MasterVideoVillageManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_video_village", None) or compile_video_village_manifest(bible)

    lines = [
        f"# Video Village Signal Topology & DIT Reference Monitor Brief — {manifest.project_title}",
        "",
        f"- **Manifest Token**: `{manifest.video_village_token}`",
        f"- **Domain Archetype**: `{manifest.domain_archetype}` (Mode `{manifest.storytelling_mode}`)",
        f"- **Total Signal Links**: `{manifest.total_signal_links}`",
        f"- **Total Reference Monitors**: `{manifest.total_reference_monitors}` (All Calibrated: `{manifest.all_monitors_calibrated}`)",
        f"- **Max SDI Insertion Loss**: `{manifest.max_sdi_loss_db:.2f} dB` (Safe <= `{SDI_SAFE_LOSS_DB:.1f} dB`, Cliff `{SDI_CLIFF_LOSS_DB:.1f} dB`)",
        f"- **Peak ST 2110 Fabric Utilization**: `{manifest.peak_st2110_utilization_pct:.1f}%`",
        f"- **Max Glass-to-Glass Latency**: `{manifest.max_latency_ms:.1f} ms`",
        f"- **Max Monitor Delta-E 2000**: `{manifest.max_monitor_delta_e:.2f}`",
        f"- **Clearance Status**: `{manifest.clearance_status.value}` (Cleared: `{manifest.video_village_cleared}`, Open Holds: `{manifest.open_signal_holds}`)",
        "",
        "## Scene Signal Routing & Monitor Calibration Summary",
        "| Scene | Links | Monitors | Max SDI Loss (dB) | ST 2110 Util (%) | Max Latency (ms) | Max Delta-E | PTP Locked | Status |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for s in manifest.scene_specs:
        ptp_disp = f"`{s.ptp_st2059_locked}`" if s.ptp_st2059_required else "`N/A`"
        lines.append(
            f"| {s.scene_index} | {len(s.links)} | {len(s.monitors)} | "
            f"{s.max_insertion_loss_db:.2f} | {s.fabric_utilization_pct:.1f} | "
            f"{s.max_glass_to_glass_ms:.1f} | {s.max_monitor_delta_e:.2f} | "
            f"{ptp_disp} | `{s.clearance_status.value}` |"
        )
    if manifest.violations:
        lines.extend(["", "## Video Village & Signal Violations (Fail-Closed)"])
        for v in manifest.violations:
            lines.append(f"- {v}")
    lines.append("")
    return "\n".join(lines)


def export_video_village_json(
    bible: MasterProductionBible,
    output_path: Union[str, Path],
    manifest: Optional[MasterVideoVillageManifest] = None,
) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(compile_video_village_json(bible, manifest), encoding="utf-8")
    return path


def export_sdi_st2110_routing_csv(
    bible: MasterProductionBible,
    output_path: Union[str, Path],
    manifest: Optional[MasterVideoVillageManifest] = None,
) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(compile_sdi_st2110_routing_csv(bible, manifest), encoding="utf-8")
    return path


def export_monitor_calibration_csv(
    bible: MasterProductionBible,
    output_path: Union[str, Path],
    manifest: Optional[MasterVideoVillageManifest] = None,
) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(compile_monitor_calibration_csv(bible, manifest), encoding="utf-8")
    return path


def export_dit_signal_topology_brief_md(
    bible: MasterProductionBible,
    output_path: Union[str, Path],
    manifest: Optional[MasterVideoVillageManifest] = None,
) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(compile_dit_signal_topology_brief_md(bible, manifest), encoding="utf-8")
    return path


def export_video_village_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterVideoVillageManifest] = None,
) -> Dict[str, Path]:
    """Exports all 4 video village signal topology artifacts to `output_dir`."""
    if manifest is None:
        manifest = getattr(bible, "master_video_village", None) or compile_video_village_manifest(bible)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    return {
        "video_village_json": export_video_village_json(
            bible, out / "video_village_signal_manifest.json", manifest=manifest
        ),
        "sdi_st2110_csv": export_sdi_st2110_routing_csv(
            bible, out / "sdi_st2110_routing_matrix.csv", manifest=manifest
        ),
        "monitor_cal_csv": export_monitor_calibration_csv(
            bible, out / "monitor_calibration_ledger.csv", manifest=manifest
        ),
        "dit_brief_md": export_dit_signal_topology_brief_md(
            bible, out / "dit_signal_topology_brief.md", manifest=manifest
        ),
    }


__all__ = [
    "SDI_SAFE_LOSS_DB",
    "SDI_CLIFF_LOSS_DB",
    "MODE_A_MAX_LATENCY_MS",
    "MODE_B_MAX_LATENCY_MS",
    "MODE_A_MAX_FABRIC_UTIL_PCT",
    "MODE_B_MAX_FABRIC_UTIL_PCT",
    "COAX_ATTENUATION_DB_PER_100M",
    "VideoTransportProtocolEnum",
    "CoaxCableTypeEnum",
    "MonitorCalibrationGradeEnum",
    "VideoSignalClearanceEnum",
    "SignalLinkSpec",
    "ReferenceMonitorSpec",
    "SceneVideoVillageSpec",
    "MasterVideoVillageManifest",
    "get_domain_video_village_profile",
    "compute_sdi_insertion_loss_db",
    "compute_st2110_bitrate_gbps",
    "evaluate_scene_video_village",
    "compile_video_village_manifest",
    "synthesize_video_village_manifest",
    "render_video_village_prompt_token",
    "format_video_village_token",
    "compile_video_village_json",
    "compile_sdi_st2110_routing_csv",
    "compile_monitor_calibration_csv",
    "compile_dit_signal_topology_brief_md",
    "export_video_village_json",
    "export_sdi_st2110_routing_csv",
    "export_monitor_calibration_csv",
    "export_dit_signal_topology_brief_md",
    "export_video_village_bundle",
]
