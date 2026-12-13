"""PM-FEAT-069: On-Set RF Spectrum Coordination, IMD3 Collision Analysis & Genlock/PTP Sync Engine.

Deterministic Friis RF link-budget fade margin modeling, 2-tone & 3-tone third-order
intermodulation (IMD3) collision detection, FCC Part 74 / 600 MHz prohibited band enforcement,
IEEE 1588 PTP (SMPTE ST 2059) / Tri-Level Genlock frame-drift physics, Mode A vs Mode B
continuous-chain sync enforcement, and formula-neutralized frequency coordination exports.
"""

from __future__ import annotations

import bisect
import csv
import hashlib
import io
import math
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple, Union

from omni_director.schemas import (
    GenlockClockSpec,
    GenlockSyncSourceEnum,
    MasterProductionBible,
    MasterRfSpectrumManifest,
    RfBandClassEnum,
    RfChannelAssignmentSpec,
    RfClearanceStatusEnum,
    SceneRfSpectrumSpec,
    StorytellingMode,
)

SPEED_OF_LIGHT_MPS = 299792458.0
FCC_PROHIBITED_MIN_MHZ = 608.0
FCC_PROHIBITED_MAX_MHZ = 698.0
MAX_LEGAL_FREQ_MHZ = 7125.0
DEFAULT_IMD3_GUARD_MHZ = 0.250
MODE_A_MIN_FADE_MARGIN_DB = 15.0
MODE_B_MIN_FADE_MARGIN_DB = 20.0
MODE_A_MAX_DRIFT_FRAMES = 0.50
MODE_B_MAX_DRIFT_FRAMES = 0.10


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
    """Fail-closed integer parser rejecting None, bool, NaN, +/-Inf, and out-of-range values."""
    f, ok = _safe_finite_float(val)
    if not ok or abs(f - round(f)) > 1e-6:
        return 0, False
    i = int(round(f))
    if min_val is not None and i < min_val:
        return 0, False
    if max_val is not None and i > max_val:
        return 0, False
    return i, True


def _csv_safe(value: Any) -> str:
    """Neutralizes CSV formula injection while preserving benign leading spaces."""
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


def compute_rf_link_margin_db(
    freq_mhz: float,
    distance_m: float,
    tx_power_mw: float,
    wall_loss_db: float = 0.0,
    tx_gain_dbi: float = 0.0,
    rx_gain_dbi: float = 3.0,
    noise_floor_dbm: float = -95.0,
    min_snr_db: float = 20.0,
) -> float:
    """Computes RF fade margin (dB) above minimum required SNR via Friis free-space path loss.

    Fail-closed to -99.0 dB on None, bool, non-finite, or out-of-bounds physical parameters.
    """
    f, ok_f = _safe_finite_float(freq_mhz)
    d, ok_d = _safe_finite_float(distance_m)
    p_mw, ok_p = _safe_finite_float(tx_power_mw)
    w_loss, ok_w = _safe_finite_float(wall_loss_db)
    g_tx, ok_gt = _safe_finite_float(tx_gain_dbi)
    g_rx, ok_gr = _safe_finite_float(rx_gain_dbi)
    nf, ok_nf = _safe_finite_float(noise_floor_dbm)
    snr_req, ok_snr = _safe_finite_float(min_snr_db)

    if not all((ok_f, ok_d, ok_p, ok_w, ok_gt, ok_gr, ok_nf, ok_snr)):
        return -99.0
    if f <= 0.0 or f > MAX_LEGAL_FREQ_MHZ or d < 0.0 or p_mw <= 0.0 or w_loss < 0.0 or snr_req < 0.0:
        return -99.0

    tx_dbm = 10.0 * math.log10(p_mw)
    if d == 0.0:
        fspl_db = 0.0
    else:
        fspl_raw = 20.0 * math.log10((4.0 * math.pi * d * f * 1e6) / SPEED_OF_LIGHT_MPS)
        fspl_db = max(0.0, fspl_raw)

    rx_dbm = tx_dbm + g_tx + g_rx - fspl_db - w_loss
    snr_db = rx_dbm - nf
    margin_db = snr_db - snr_req
    if not math.isfinite(margin_db):
        return -99.0
    return round(margin_db, 2)


def _detect_imd3_collisions_with_indices(
    freqs_mhz: Iterable[float],
    guard_mhz: float = DEFAULT_IMD3_GUARD_MHZ,
) -> Tuple[List[str], Set[int]]:
    """Detects direct, 2-tone (2*f_i - f_j), and 3-tone (f_i + f_j - f_k) IMD3 collisions in O(N^3 log N).

    Returns (sorted_collision_messages, collided_carrier_indices) using exact index tracking.
    Fail-closed returning an error description string on invalid/malformed inputs.
    """
    g, ok_g = _safe_finite_float(guard_mhz)
    if not ok_g or g < 0.0:
        return ["Invalid guard_mhz: expected finite non-negative float (fail-closed)."], set()

    if freqs_mhz is None or isinstance(freqs_mhz, (str, bytes)):
        return ["Invalid freqs_mhz: expected iterable of finite positive frequencies (fail-closed)."], set()

    try:
        raw_list = list(freqs_mhz)
    except TypeError:
        return ["Invalid freqs_mhz: non-iterable input (fail-closed)."], set()

    parsed: List[float] = []
    for item in raw_list:
        val, ok = _safe_finite_float(item)
        if not ok or val <= 0.0 or val > MAX_LEGAL_FREQ_MHZ:
            return [
                f"Invalid frequency value '{item}': expected finite float in (0, {MAX_LEGAL_FREQ_MHZ}] MHz (fail-closed)."
            ], set(range(len(raw_list)))
        parsed.append(val)

    n = len(parsed)
    if n < 2:
        return [], set()

    eps = g + 1e-9
    # Sort carriers with original indices for O(log N) bisect lookups
    sorted_pairs = sorted((f, idx) for idx, f in enumerate(parsed))
    sorted_freqs = [p[0] for p in sorted_pairs]
    sorted_orig = [p[1] for p in sorted_pairs]

    collisions: Set[str] = set()
    conflict_indices: Set[int] = set()

    # Co-channel / guard-band adjacency collisions via sorted sweep
    for s_i in range(n):
        f_i = sorted_freqs[s_i]
        orig_i = sorted_orig[s_i]
        hi_pos = bisect.bisect_right(sorted_freqs, f_i + eps, lo=s_i + 1)
        for s_j in range(s_i + 1, hi_pos):
            f_j = sorted_freqs[s_j]
            orig_j = sorted_orig[s_j]
            delta = abs(f_j - f_i)
            collisions.add(
                f"Direct carrier collision: {f_i:.3f} MHz vs {f_j:.3f} MHz "
                f"(delta={delta:.3f} MHz <= guard {g:.3f} MHz)"
            )
            conflict_indices.add(orig_i)
            conflict_indices.add(orig_j)

    # 2-tone IMD3: 2 * f_i - f_j hitting any distinct active carrier f_k (O(N^2 log N))
    for i in range(n):
        f_i = parsed[i]
        for j in range(n):
            if i == j:
                continue
            imd2 = 2.0 * f_i - parsed[j]
            if imd2 <= 0.0:
                continue
            lo = bisect.bisect_left(sorted_freqs, imd2 - eps)
            hi = bisect.bisect_right(sorted_freqs, imd2 + eps)
            for s_k in range(lo, hi):
                orig_k = sorted_orig[s_k]
                if orig_k == i or orig_k == j:
                    continue
                delta = abs(imd2 - sorted_freqs[s_k])
                collisions.add(
                    f"2-tone IMD3 collision: 2*{f_i:.3f} - {parsed[j]:.3f} = {imd2:.3f} MHz "
                    f"hits carrier {sorted_freqs[s_k]:.3f} MHz (delta={delta:.3f} MHz <= guard {g:.3f} MHz)"
                )
                conflict_indices.add(i)
                conflict_indices.add(j)
                conflict_indices.add(orig_k)

    # 3-tone IMD3: f_i + f_j - f_k hitting any distinct active carrier f_m (O(N^3 log N))
    if n >= 4:
        for i in range(n):
            f_i = parsed[i]
            for j in range(i + 1, n):
                f_j = parsed[j]
                f_sum = f_i + f_j
                for k in range(n):
                    if k == i or k == j:
                        continue
                    imd3 = f_sum - parsed[k]
                    if imd3 <= 0.0:
                        continue
                    lo = bisect.bisect_left(sorted_freqs, imd3 - eps)
                    hi = bisect.bisect_right(sorted_freqs, imd3 + eps)
                    for s_m in range(lo, hi):
                        orig_m = sorted_orig[s_m]
                        if orig_m == i or orig_m == j or orig_m == k:
                            continue
                        delta = abs(imd3 - sorted_freqs[s_m])
                        f_a, f_b = (f_i, f_j) if f_i <= f_j else (f_j, f_i)
                        collisions.add(
                            f"3-tone IMD3 collision: {f_a:.3f} + {f_b:.3f} - {parsed[k]:.3f} = {imd3:.3f} MHz "
                            f"hits carrier {sorted_freqs[s_m]:.3f} MHz (delta={delta:.3f} MHz <= guard {g:.3f} MHz)"
                        )
                        conflict_indices.add(i)
                        conflict_indices.add(j)
                        conflict_indices.add(k)
                        conflict_indices.add(orig_m)

    return sorted(collisions), conflict_indices


def detect_imd3_collisions(
    freqs_mhz: Iterable[float],
    guard_mhz: float = DEFAULT_IMD3_GUARD_MHZ,
) -> List[str]:
    """Detects direct, 2-tone (2*f_i - f_j), and 3-tone (f_i + f_j - f_k) IMD3 collisions.

    Fail-closed returning an error description string on invalid/malformed inputs.
    """
    msgs, _ = _detect_imd3_collisions_with_indices(freqs_mhz, guard_mhz=guard_mhz)
    return msgs


def allocate_imd3_free_uhf_channels(
    count: int,
    avoid_freqs_mhz: Iterable[float] = (),
    guard_mhz: float = DEFAULT_IMD3_GUARD_MHZ,
    walkie_guard_mhz: float = 0.55,
    base_mhz: float = 472.125,
) -> List[float]:
    """Deterministically allocates up to `count` FCC-legal IMD3-free UHF channels strictly in [470.5, 607.5] MHz.

    Guarantees:
    - Every allocated frequency satisfies 470.5 <= f <= 607.5 and is_fcc_part74_legal_freq(f).
    - Avoids all `avoid_freqs_mhz` (e.g. crew walkie frequencies) by > `walkie_guard_mhz`.
    - Zero direct, 2-tone, or 3-tone IMD3 collisions within `guard_mhz`.
    """
    n_req, ok_n = _safe_int(count, min_val=0)
    if not ok_n or n_req == 0:
        return []

    avoid: List[float] = []
    for af in avoid_freqs_mhz or ():
        v, ok_v = _safe_finite_float(af)
        if ok_v and v > 0.0:
            avoid.append(v)

    uhf_min = 470.500
    uhf_max = 607.500
    step_mhz = 0.125
    eps = max(0.0, float(guard_mhz)) + 1e-6

    # Build deterministic candidate pool strictly inside [470.500, 607.500] MHz
    start_f = max(uhf_min, min(uhf_max - 1.0, float(base_mhz)))
    total_steps = int(round((uhf_max - uhf_min) / step_mhz)) + 1
    all_raster = [round(uhf_min + i * step_mhz, 3) for i in range(total_steps)]
    # Start scanning from start_f upward, then wrap around below start_f
    start_idx = bisect.bisect_left(all_raster, start_f)
    ordered_raster = all_raster[start_idx:] + all_raster[:start_idx]

    def _is_candidate_compatible(cand: float, chosen: List[float]) -> bool:
        if not (uhf_min <= cand <= uhf_max and is_fcc_part74_legal_freq(cand)):
            return False
        for af in avoid:
            if abs(cand - af) <= walkie_guard_mhz + 1e-9:
                return False
        for c in chosen:
            if abs(cand - c) <= eps:
                return False
        k = len(chosen)
        if k >= 2:
            # 2-tone checks involving cand:
            # 1) 2*cand - c_i == c_j  <=>  cand == (c_i + c_j)/2
            # 2) 2*c_i - cand == c_j  <=>  cand == 2*c_i - c_j
            # 3) 2*c_i - c_j == cand
            for i in range(k):
                ci = chosen[i]
                for j in range(k):
                    if i == j:
                        continue
                    cj = chosen[j]
                    if abs(2.0 * cand - ci - cj) <= eps:
                        return False
                    if abs((2.0 * ci - cj) - cand) <= eps:
                        return False
        if k >= 3:
            # 3-tone checks involving cand:
            # cand + c_a - c_b == c_c  <=>  cand == c_b + c_c - c_a (all permutations covered by c_a + c_b - c_c)
            for a in range(k):
                ca = chosen[a]
                for b in range(a + 1, k):
                    cab = ca + chosen[b]
                    for c in range(k):
                        if c == a or c == b:
                            continue
                        if abs((cab - chosen[c]) - cand) <= eps:
                            return False
        return True

    chosen: List[float] = []
    # Use a prime-stepped stride first for wide spectral separation, then fine raster fallback
    for stride in (11, 5, 1):
        for idx in range(0, len(ordered_raster), stride):
            if len(chosen) >= n_req:
                break
            cand = ordered_raster[idx]
            if _is_candidate_compatible(cand, chosen):
                chosen.append(cand)
        if len(chosen) >= n_req:
            break

    return sorted(chosen[:n_req])


def is_fcc_part74_legal_freq(freq_mhz: float) -> bool:
    """Validates FCC Part 74 / unlicensed production RF legality.

    Rejects None, bool, non-finite, <= 0.0, > 7125.0, and the prohibited 600 MHz band [608.0, 698.0].
    """
    f, ok = _safe_finite_float(freq_mhz)
    if not ok:
        return False
    if f <= 0.0 or f > MAX_LEGAL_FREQ_MHZ:
        return False
    if FCC_PROHIBITED_MIN_MHZ <= f <= FCC_PROHIBITED_MAX_MHZ:
        return False
    return True


def compute_genlock_drift_frames(
    ppm_drift: float,
    shoot_hours: float = 10.0,
    fps: float = 24.0,
) -> float:
    """Computes projected cumulative genlock/timecode clock drift in frames over a shoot day.

    Fail-closed to 99.0 frames on None, bool, non-finite, negative drift/hours, or fps <= 0.
    """
    ppm, ok_ppm = _safe_finite_float(ppm_drift)
    hrs, ok_hrs = _safe_finite_float(shoot_hours)
    rate, ok_fps = _safe_finite_float(fps)

    if not (ok_ppm and ok_hrs and ok_fps):
        return 99.0
    if ppm < 0.0 or hrs < 0.0 or rate <= 0.0:
        return 99.0

    drift_seconds = (ppm * 1e-6) * (hrs * 3600.0)
    drift_frames = drift_seconds * rate
    if not math.isfinite(drift_frames):
        return 99.0
    return round(drift_frames, 4)


# Provably IMD3-free Golomb-stepped UHF offsets (min pairwise diff gap >= 0.500 MHz > 0.250 MHz guard)
_UHF_GOLOMB_OFFSETS_MHZ: Tuple[float, ...] = (0.0, 1.500, 4.750, 11.250, 23.000)

_DEFAULT_DOMAIN_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "uhf_base_mhz": 482.125,
        "sync_source_a": GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER,
        "sync_source_b": GenlockSyncSourceEnum.PTP_IEEE1588_ST2059,
        "ppm_a": 0.08,
        "ppm_b": 0.04,
        "shoot_hours": 10.0,
        "distance_m": 30.0,
        "wall_loss_db": 2.0,
        "video_freq_mhz": 5785.0,
        "video_band": RfBandClassEnum.UNII_5GHZ_VIDEO,
        "fiz_freq_mhz": 2442.0,
        "comms_freq_mhz": 1924.200,
        "cameras_synced": 3,
    },
    "culinary_asmr": {
        "uhf_base_mhz": 518.125,
        "sync_source_a": GenlockSyncSourceEnum.AMBIENT_LOCKIT_TCXO,
        "sync_source_b": GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER,
        "ppm_a": 0.20,
        "ppm_b": 0.05,
        "shoot_hours": 10.0,
        "distance_m": 15.0,
        "wall_loss_db": 0.0,
        "video_freq_mhz": 6345.0,
        "video_band": RfBandClassEnum.UNII_6GHZ_VIDEO,
        "fiz_freq_mhz": 2422.0,
        "comms_freq_mhz": 1926.100,
        "cameras_synced": 2,
    },
    "luxury_fashion": {
        "uhf_base_mhz": 530.125,
        "sync_source_a": GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER,
        "sync_source_b": GenlockSyncSourceEnum.PTP_IEEE1588_ST2059,
        "ppm_a": 0.08,
        "ppm_b": 0.04,
        "shoot_hours": 10.0,
        "distance_m": 25.0,
        "wall_loss_db": 1.5,
        "video_freq_mhz": 5805.0,
        "video_band": RfBandClassEnum.UNII_5GHZ_VIDEO,
        "fiz_freq_mhz": 2452.0,
        "comms_freq_mhz": 1922.400,
        "cameras_synced": 2,
    },
    "kinetic_action": {
        "uhf_base_mhz": 494.125,
        "sync_source_a": GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER,
        "sync_source_b": GenlockSyncSourceEnum.PTP_IEEE1588_ST2059,
        "ppm_a": 0.06,
        "ppm_b": 0.03,
        "shoot_hours": 12.0,
        "distance_m": 35.0,
        "wall_loss_db": 2.0,
        "video_freq_mhz": 5765.0,
        "video_band": RfBandClassEnum.UNII_5GHZ_VIDEO,
        "fiz_freq_mhz": 2437.0,
        "comms_freq_mhz": 1928.000,
        "cameras_synced": 4,
    },
    "tech_hardware": {
        "uhf_base_mhz": 542.125,
        "sync_source_a": GenlockSyncSourceEnum.PTP_IEEE1588_ST2059,
        "sync_source_b": GenlockSyncSourceEnum.PTP_IEEE1588_ST2059,
        "ppm_a": 0.05,
        "ppm_b": 0.03,
        "shoot_hours": 10.0,
        "distance_m": 18.0,
        "wall_loss_db": 0.5,
        "video_freq_mhz": 6425.0,
        "video_band": RfBandClassEnum.UNII_6GHZ_VIDEO,
        "fiz_freq_mhz": 2462.0,
        "comms_freq_mhz": 1925.500,
        "cameras_synced": 2,
    },
    "architectural_sanctuary": {
        "uhf_base_mhz": 554.125,
        "sync_source_a": GenlockSyncSourceEnum.AMBIENT_LOCKIT_TCXO,
        "sync_source_b": GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER,
        "ppm_a": 0.18,
        "ppm_b": 0.05,
        "shoot_hours": 10.0,
        "distance_m": 28.0,
        "wall_loss_db": 2.0,
        "video_freq_mhz": 5825.0,
        "video_band": RfBandClassEnum.UNII_5GHZ_VIDEO,
        "fiz_freq_mhz": 2412.0,
        "comms_freq_mhz": 1923.300,
        "cameras_synced": 2,
    },
}


def get_domain_rf_spectrum_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Retrieve default RF spectrum & genlock calibration profile for a domain archetype."""
    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "automotive_robotics"
    elif hasattr(domain_or_bible, "domain_archetype"):
        resolved = _resolve_domain_str(domain_or_bible)
    else:
        resolved = str(getattr(domain_or_bible, "value", domain_or_bible)).lower().strip()
    base = _DEFAULT_DOMAIN_PROFILES.get(resolved, _DEFAULT_DOMAIN_PROFILES["automotive_robotics"])
    return dict(base)


def format_rf_spectrum_token(
    spec_or_manifest: Union[SceneRfSpectrumSpec, MasterRfSpectrumManifest, None],
) -> str:
    """Formats deterministic RF spectrum prompt/telemetry token for scene or master manifest."""
    if spec_or_manifest is None:
        return "[RF_SPECTRUM: unconfigured]"
    if isinstance(spec_or_manifest, MasterRfSpectrumManifest) or hasattr(
        spec_or_manifest, "rf_spectrum_token"
    ):
        m = spec_or_manifest
        sync_val = m.sync_source.value if hasattr(m.sync_source, "value") else str(m.sync_source)
        status_val = (
            m.clearance_status.value
            if hasattr(m.clearance_status, "value")
            else str(m.clearance_status)
        )
        return (
            f"[RF_SPECTRUM_MASTER: token={m.rf_spectrum_token} ch={m.total_rf_channels} "
            f"margin={m.min_fade_margin_db:.1f}dB imd3={m.imd3_collisions_count} "
            f"sync={sync_val} drift={m.max_projected_drift_frames:.4f}f status={status_val}]"
        )
    if isinstance(spec_or_manifest, SceneRfSpectrumSpec) or hasattr(spec_or_manifest, "channels"):
        s = spec_or_manifest
        sync_src = getattr(s.genlock, "sync_source", GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER)
        sync_val = sync_src.value if hasattr(sync_src, "value") else str(sync_src)
        status_val = (
            s.clearance_status.value
            if hasattr(s.clearance_status, "value")
            else str(s.clearance_status)
        )
        return (
            f"[RF_SPECTRUM: ch={len(s.channels)} margin={s.min_fade_margin_db:.1f}dB "
            f"imd3={s.imd3_collisions_count} sync={sync_val} "
            f"drift={s.projected_drift_frames:.4f}f status={status_val}]"
        )
    return "[RF_SPECTRUM: unconfigured]"


def _evaluate_and_refresh_scene_rf_spec(
    spec: SceneRfSpectrumSpec,
    mode_b: bool,
    extra_violations: Optional[List[str]] = None,
) -> SceneRfSpectrumSpec:
    """Deterministically recomputes link margins, IMD3 collisions, FCC legality, genlock drift & holds."""
    violations: List[str] = list(extra_violations or [])
    channels = list(spec.channels or [])

    min_margin_req = MODE_B_MIN_FADE_MARGIN_DB if mode_b else MODE_A_MIN_FADE_MARGIN_DB
    max_drift_req = MODE_B_MAX_DRIFT_FRAMES if mode_b else MODE_A_MAX_DRIFT_FRAMES

    fcc_ok = True
    freqs: List[float] = []
    margins: List[float] = []

    if not channels:
        violations.append("No RF channels assigned to scene (fail-closed).")
        min_margin = -99.0
        imd3_details: List[str] = []
        fcc_ok = False
    else:
        for ch in channels:
            legal = is_fcc_part74_legal_freq(ch.frequency_mhz)
            ch.fcc_part74_legal = legal
            if not legal:
                fcc_ok = False
                violations.append(
                    f"Channel {ch.channel_id} ({ch.frequency_mhz:.3f} MHz) violates FCC Part 74 / prohibited 608-698 MHz band."
                )

            margin = compute_rf_link_margin_db(
                freq_mhz=ch.frequency_mhz,
                distance_m=ch.distance_m,
                tx_power_mw=ch.tx_power_mw,
                wall_loss_db=ch.wall_loss_db,
                tx_gain_dbi=ch.tx_gain_dbi,
                rx_gain_dbi=ch.rx_gain_dbi,
                noise_floor_dbm=ch.noise_floor_dbm,
                min_snr_db=ch.min_snr_db,
            )
            ch.fade_margin_db = margin
            margins.append(margin)
            freqs.append(ch.frequency_mhz)

            if margin < min_margin_req:
                violations.append(
                    f"Channel {ch.channel_id} ({ch.device_role}) fade margin {margin:.2f} dB "
                    f"below Mode {'B' if mode_b else 'A'} minimum ({min_margin_req:.1f} dB)."
                )

        min_margin = min(margins) if margins else -99.0
        imd3_details, conflict_indices = _detect_imd3_collisions_with_indices(
            freqs, guard_mhz=DEFAULT_IMD3_GUARD_MHZ
        )

        # Mark conflicting channels using exact carrier indices (zero substring false positives)
        for ch_idx, ch in enumerate(channels):
            ch.imd3_conflict = ch_idx in conflict_indices

        for detail in imd3_details:
            violations.append(detail)

    gl = spec.genlock
    drift_frames = compute_genlock_drift_frames(
        ppm_drift=gl.ppm_drift,
        shoot_hours=gl.shoot_hours,
        fps=gl.reference_fps,
    )
    gl.projected_drift_frames = drift_frames
    gl.st2059_locked = gl.sync_source in (
        GenlockSyncSourceEnum.PTP_IEEE1588_ST2059,
        GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER,
    )

    genlock_violation = False
    if mode_b:
        if gl.sync_source not in (
            GenlockSyncSourceEnum.PTP_IEEE1588_ST2059,
            GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER,
        ):
            genlock_violation = True
            violations.append(
                f"Mode B continuous chain requires PTP IEEE 1588 ST 2059 or Tri-Level Master genlock "
                f"(found '{gl.sync_source.value}')."
            )
        if drift_frames > max_drift_req + 1e-9:
            genlock_violation = True
            violations.append(
                f"Mode B projected genlock drift ({drift_frames:.4f} frames) exceeds {max_drift_req:.2f}-frame ceiling."
            )
    else:
        if drift_frames >= max_drift_req - 1e-9:
            genlock_violation = True
            violations.append(
                f"Mode A projected genlock drift ({drift_frames:.4f} frames) reaches or exceeds {max_drift_req:.2f}-frame limit."
            )

    # Determine fail-closed clearance status by severity priority
    if not fcc_ok:
        status = RfClearanceStatusEnum.FCC_PROHIBITED_BAND_HOLD
    elif len(imd3_details) > 0:
        status = RfClearanceStatusEnum.IMD3_COLLISION_HOLD
    elif genlock_violation:
        status = RfClearanceStatusEnum.GENLOCK_DRIFT_HOLD
    elif min_margin < min_margin_req:
        status = RfClearanceStatusEnum.MARGIN_DEGRADED_WARN
    elif violations:
        status = RfClearanceStatusEnum.GENLOCK_DRIFT_HOLD
    else:
        status = RfClearanceStatusEnum.CLEARED

    spec.channels = channels
    spec.min_fade_margin_db = round(min_margin, 2)
    spec.imd3_collisions_count = len(imd3_details)
    spec.imd3_collision_details = imd3_details
    spec.fcc_band_compliant = fcc_ok
    spec.projected_drift_frames = drift_frames
    spec.clearance_status = status
    spec.violations = violations
    spec.prompt_token = format_rf_spectrum_token(spec)
    return spec


def _build_default_scene_rf_spec(
    scene_index: int,
    prof: Dict[str, Any],
    mode_b: bool,
) -> SceneRfSpectrumSpec:
    """Synthesizes a provably IMD3-free default RF spectrum & genlock spec for a scene."""
    enum_violations: List[str] = []

    raw_sync = prof.get(
        "sync_source",
        prof.get("sync_source_b" if mode_b else "sync_source_a", GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER),
    )
    if not isinstance(raw_sync, GenlockSyncSourceEnum):
        try:
            sync_source = GenlockSyncSourceEnum(str(raw_sync))
        except ValueError:
            enum_violations.append(
                f"Invalid sync_source override '{raw_sync}' - failing closed."
            )
            sync_source = GenlockSyncSourceEnum.FREE_RUN_INTERNAL
    else:
        sync_source = raw_sync

    raw_vband = prof.get("video_band", RfBandClassEnum.UNII_5GHZ_VIDEO)
    if not isinstance(raw_vband, RfBandClassEnum):
        try:
            video_band = RfBandClassEnum(str(raw_vband))
        except ValueError:
            enum_violations.append(
                f"Invalid video_band override '{raw_vband}' - failing closed."
            )
            video_band = RfBandClassEnum.UNII_5GHZ_VIDEO
    else:
        video_band = raw_vband

    raw_band_override = prof.get("band_class")
    uhf_band = RfBandClassEnum.UHF_TV_470_608
    if raw_band_override is not None:
        if not isinstance(raw_band_override, RfBandClassEnum):
            try:
                uhf_band = RfBandClassEnum(str(raw_band_override))
            except ValueError:
                enum_violations.append(
                    f"Invalid band_class override '{raw_band_override}' - failing closed."
                )
        else:
            uhf_band = raw_band_override

    uhf_base, ok_base = _safe_finite_float(prof.get("uhf_base_mhz", 512.125))
    if not ok_base or uhf_base <= 0.0:
        enum_violations.append("Invalid uhf_base_mhz override - failing closed.")
        uhf_base = 512.125

    dist_m, ok_dist = _safe_finite_float(prof.get("distance_m", 25.0))
    if not ok_dist or dist_m < 0.0:
        enum_violations.append("Invalid distance_m override - failing closed.")
        dist_m = 25.0

    wall_loss, ok_wall = _safe_finite_float(prof.get("wall_loss_db", 1.0))
    if not ok_wall or wall_loss < 0.0:
        enum_violations.append("Invalid wall_loss_db override - failing closed.")
        wall_loss = 1.0

    tx_power_uhf, ok_tx = _safe_finite_float(prof.get("tx_power_mw", 50.0))
    if not ok_tx or tx_power_uhf <= 0.0:
        enum_violations.append("Invalid tx_power_mw override - failing closed.")
        tx_power_uhf = 50.0

    ppm_val, ok_ppm = _safe_finite_float(
        prof.get("ppm_drift", prof.get("ppm_b" if mode_b else "ppm_a", 0.05))
    )
    if not ok_ppm or ppm_val < 0.0:
        enum_violations.append("Invalid ppm_drift override - failing closed.")
        ppm_val = 5.0

    shoot_hrs, ok_hrs = _safe_finite_float(prof.get("shoot_hours", 10.0))
    if not ok_hrs or shoot_hrs < 0.0:
        enum_violations.append("Invalid shoot_hours override - failing closed.")
        shoot_hrs = 10.0

    video_freq, ok_vf = _safe_finite_float(prof.get("video_freq_mhz", 5785.0))
    if not ok_vf or video_freq <= 0.0 or video_freq > MAX_LEGAL_FREQ_MHZ:
        enum_violations.append(f"Invalid video_freq_mhz override '{prof.get('video_freq_mhz')}' - failing closed.")
        video_freq = 650.0

    fiz_freq, ok_ff = _safe_finite_float(prof.get("fiz_freq_mhz", 2442.0))
    if not ok_ff or fiz_freq <= 0.0 or fiz_freq > MAX_LEGAL_FREQ_MHZ:
        enum_violations.append(f"Invalid fiz_freq_mhz override '{prof.get('fiz_freq_mhz')}' - failing closed.")
        fiz_freq = 652.0

    comms_freq, ok_cf = _safe_finite_float(prof.get("comms_freq_mhz", 1924.200))
    if not ok_cf or comms_freq <= 0.0 or comms_freq > MAX_LEGAL_FREQ_MHZ:
        enum_violations.append(f"Invalid comms_freq_mhz override '{prof.get('comms_freq_mhz')}' - failing closed.")
        comms_freq = 654.0

    # Custom frequency list override (explicit empty list fails closed!)
    has_custom_freqs = "frequencies_mhz" in prof and prof.get("frequencies_mhz") is not None
    custom_freqs = prof.get("frequencies_mhz")
    channels: List[RfChannelAssignmentSpec] = []

    if has_custom_freqs:
        if not isinstance(custom_freqs, list) or len(custom_freqs) == 0:
            enum_violations.append("Explicit frequencies_mhz override is empty or non-list - failing closed.")
        else:
            for c_idx, cf in enumerate(custom_freqs, start=1):
                f_val, ok_val = _safe_finite_float(cf)
                if not ok_val or f_val <= 0.0 or f_val > MAX_LEGAL_FREQ_MHZ:
                    enum_violations.append(f"Invalid frequency override '{cf}' - failing closed.")
                    f_val = 650.0  # Force FCC prohibited hold
                channels.append(
                    RfChannelAssignmentSpec(
                        channel_id=f"RF-S{scene_index:02d}-CH{c_idx:02d}",
                        department="Sound",
                        device_role=f"Custom TX {c_idx}",
                        band_class=uhf_band,
                        frequency_mhz=round(f_val, 3),
                        bandwidth_khz=200.0,
                        tx_power_mw=tx_power_uhf,
                        distance_m=dist_m,
                        wall_loss_db=wall_loss,
                        tx_gain_dbi=0.0,
                        rx_gain_dbi=3.0,
                    )
                )
    else:
        uhf_roles = [
            ("Sound", "Hero Talent Lav 1"),
            ("Sound", "Boom Operator TX"),
            ("Sound", "Co-Lead Talent Lav 2"),
            ("Production", "Director IFB Feed"),
        ]
        for c_idx, (dept, role) in enumerate(uhf_roles):
            freq = round(uhf_base + _UHF_GOLOMB_OFFSETS_MHZ[c_idx], 3)
            channels.append(
                RfChannelAssignmentSpec(
                    channel_id=f"RF-S{scene_index:02d}-UHF{c_idx + 1:02d}",
                    department=dept,
                    device_role=role,
                    band_class=uhf_band,
                    frequency_mhz=freq,
                    bandwidth_khz=200.0,
                    tx_power_mw=tx_power_uhf,
                    distance_m=dist_m,
                    wall_loss_db=wall_loss,
                    tx_gain_dbi=0.0,
                    rx_gain_dbi=3.0,
                )
            )

        # DECT 1.9GHz Production Comms
        channels.append(
            RfChannelAssignmentSpec(
                channel_id=f"RF-S{scene_index:02d}-DECT01",
                department="Comms",
                device_role="Crew Duplex Intercom Base",
                band_class=RfBandClassEnum.DECT_1920,
                frequency_mhz=round(comms_freq, 3),
                bandwidth_khz=1728.0,
                tx_power_mw=100.0,
                distance_m=dist_m,
                wall_loss_db=wall_loss,
                tx_gain_dbi=2.0,
                rx_gain_dbi=3.0,
            )
        )

        # ISM 2.4GHz Wireless FIZ Lens Control
        channels.append(
            RfChannelAssignmentSpec(
                channel_id=f"RF-S{scene_index:02d}-FIZ01",
                department="Camera",
                device_role="1st AC Wireless FIZ Handset",
                band_class=RfBandClassEnum.ISM_2400_FIZ,
                frequency_mhz=round(fiz_freq, 3),
                bandwidth_khz=2000.0,
                tx_power_mw=100.0,
                distance_m=dist_m,
                wall_loss_db=wall_loss,
                tx_gain_dbi=2.0,
                rx_gain_dbi=3.0,
            )
        )

        # UNII 5GHz/6GHz Zero-Delay Video Village
        channels.append(
            RfChannelAssignmentSpec(
                channel_id=f"RF-S{scene_index:02d}-VID01",
                department="Video Village",
                device_role="Zero-Delay Cinema Video TX",
                band_class=video_band,
                frequency_mhz=round(video_freq, 3),
                bandwidth_khz=40000.0,
                tx_power_mw=200.0,
                distance_m=dist_m,
                wall_loss_db=wall_loss,
                tx_gain_dbi=3.0,
                rx_gain_dbi=6.0,
            )
        )

    cams_synced, ok_cams = _safe_int(prof.get("cameras_synced", 2), min_val=1)
    if not ok_cams:
        enum_violations.append(f"Invalid cameras_synced override '{prof.get('cameras_synced')}' - failing closed.")
        cams_synced = 1

    ref_fps, ok_rfps = _safe_finite_float(prof.get("reference_fps", 24.0))
    if not ok_rfps or ref_fps <= 0.0:
        enum_violations.append(f"Invalid reference_fps override '{prof.get('reference_fps')}' - failing closed.")
        ref_fps = 24.0

    ptp_dom, ok_ptp = _safe_int(prof.get("ptp_domain_number", 127), min_val=0, max_val=255)
    if not ok_ptp:
        enum_violations.append(f"Invalid ptp_domain_number override '{prof.get('ptp_domain_number')}' - failing closed.")
        ptp_dom = 127

    wc_hz, ok_wc = _safe_int(prof.get("word_clock_hz", 48000), min_val=8000)
    if not ok_wc:
        enum_violations.append(f"Invalid word_clock_hz override '{prof.get('word_clock_hz')}' - failing closed.")
        wc_hz = 48000

    genlock = GenlockClockSpec(
        sync_source=sync_source,
        master_clock_id=f"CLK-S{scene_index:02d}-MASTER",
        reference_fps=ref_fps,
        ppm_drift=ppm_val,
        shoot_hours=shoot_hrs,
        ptp_domain_number=ptp_dom,
        cameras_synced=cams_synced,
        word_clock_hz=wc_hz,
    )

    spec = SceneRfSpectrumSpec(
        scene_index=scene_index,
        channels=channels,
        genlock=genlock,
    )
    return _evaluate_and_refresh_scene_rf_spec(spec, mode_b=mode_b, extra_violations=enum_violations)


def compile_rf_spectrum_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterRfSpectrumManifest:
    """Compiles the deterministic MasterRfSpectrumManifest for a MasterProductionBible.

    ALWAYS recomputes link margins, IMD3 collisions, FCC legality, genlock drift, and violations
    even when scene.rf_spectrum_spec already exists (fail-closed against mutated specs).
    """
    domain = _resolve_domain_str(bible)
    mode_b = _is_mode_b(bible)
    mode_label = "B" if mode_b else "A"

    prof = dict(_DEFAULT_DOMAIN_PROFILES.get(domain, _DEFAULT_DOMAIN_PROFILES["automotive_robotics"]))
    # Default word_clock_hz from master_audio_turnover.sample_rate_hz when available and valid
    audio_to = getattr(bible, "master_audio_turnover", None) or getattr(bible, "audio_turnover", None)
    if audio_to is not None:
        sr_val, ok_sr = _safe_int(getattr(audio_to, "sample_rate_hz", None), min_val=8000)
        if ok_sr:
            prof["word_clock_hz"] = sr_val
    if isinstance(domain_profile, dict):
        prof.update(domain_profile)

    scene_specs: List[SceneRfSpectrumSpec] = []
    raw_scenes = getattr(bible, "scenes", [])

    if raw_scenes:
        for idx, scene in enumerate(raw_scenes, start=1):
            raw_s_idx = getattr(scene, "scene_index", None)
            s_idx = int(raw_s_idx) if raw_s_idx is not None and int(raw_s_idx) >= 1 else idx
            existing = getattr(scene, "rf_spectrum_spec", None)
            if existing is None or domain_profile is not None:
                spec = _build_default_scene_rf_spec(s_idx, prof, mode_b=mode_b)
            else:
                spec = _evaluate_and_refresh_scene_rf_spec(existing, mode_b=mode_b)
            scene.rf_spectrum_spec = spec
            scene_specs.append(spec)
    else:
        spec = _build_default_scene_rf_spec(1, prof, mode_b=mode_b)
        scene_specs.append(spec)

    all_violations: List[str] = []
    for s in scene_specs:
        for v in s.violations:
            all_violations.append(f"Scene {s.scene_index}: {v}")

    total_channels = sum(len(s.channels) for s in scene_specs)
    min_margin = min((s.min_fade_margin_db for s in scene_specs), default=-99.0)
    total_imd3 = sum(s.imd3_collisions_count for s in scene_specs)
    all_fcc_ok = all(s.fcc_band_compliant for s in scene_specs)
    max_drift = max((s.projected_drift_frames for s in scene_specs), default=0.0)
    primary_sync = (
        scene_specs[0].genlock.sync_source
        if scene_specs
        else GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER
    )
    primary_wc_hz = (
        int(scene_specs[0].genlock.word_clock_hz)
        if scene_specs
        else int(prof.get("word_clock_hz", 48000))
    )

    open_holds = len(all_violations)
    cleared = open_holds == 0

    if cleared:
        overall_status = RfClearanceStatusEnum.CLEARED
    elif any(s.clearance_status == RfClearanceStatusEnum.FCC_PROHIBITED_BAND_HOLD for s in scene_specs):
        overall_status = RfClearanceStatusEnum.FCC_PROHIBITED_BAND_HOLD
    elif any(s.clearance_status == RfClearanceStatusEnum.IMD3_COLLISION_HOLD for s in scene_specs):
        overall_status = RfClearanceStatusEnum.IMD3_COLLISION_HOLD
    elif any(s.clearance_status == RfClearanceStatusEnum.GENLOCK_DRIFT_HOLD for s in scene_specs):
        overall_status = RfClearanceStatusEnum.GENLOCK_DRIFT_HOLD
    elif any(s.clearance_status == RfClearanceStatusEnum.MARGIN_DEGRADED_WARN for s in scene_specs):
        overall_status = RfClearanceStatusEnum.MARGIN_DEGRADED_WARN
    else:
        overall_status = RfClearanceStatusEnum.GENLOCK_DRIFT_HOLD

    sig_payload = (
        f"{bible.project_title}|{domain}|{mode_label}|{len(scene_specs)}|"
        f"{total_channels}|{min_margin:.2f}|{total_imd3}|{all_fcc_ok}|"
        f"{primary_sync.value}|{max_drift:.4f}|{cleared}"
    )
    token = f"RF-{hashlib.sha256(sig_payload.encode('utf-8')).hexdigest()[:12].upper()}"

    manifest = MasterRfSpectrumManifest(
        rf_spectrum_token=token,
        domain_archetype=domain,
        storytelling_mode=mode_label,
        total_rf_channels=total_channels,
        min_fade_margin_db=round(min_margin, 2),
        imd3_collisions_count=total_imd3,
        fcc_band_compliant=all_fcc_ok,
        sync_source=primary_sync,
        max_projected_drift_frames=round(max_drift, 4),
        word_clock_hz=primary_wc_hz,
        open_rf_holds=open_holds,
        rf_spectrum_cleared=cleared,
        clearance_status=overall_status,
        scene_specs=scene_specs,
        violations=all_violations,
        notes=(
            f"Mode {mode_label} {domain} RF coordination across {len(scene_specs)} scene(s): "
            f"{total_channels} channels, min fade margin {min_margin:.2f} dB, "
            f"IMD3 collisions {total_imd3}, max genlock drift {max_drift:.4f} frames ({primary_sync.value})."
        ),
    )

    try:
        bible.master_rf_spectrum = manifest
    except Exception:
        pass

    return manifest


synthesize_rf_spectrum_manifest = compile_rf_spectrum_manifest


def compile_rf_spectrum_json(
    bible: MasterProductionBible,
    manifest: Optional[MasterRfSpectrumManifest] = None,
) -> str:
    """Serializes the MasterRfSpectrumManifest to formatted JSON."""
    if manifest is None:
        manifest = getattr(bible, "master_rf_spectrum", None) or compile_rf_spectrum_manifest(bible)
    return manifest.model_dump_json(indent=2)


def compile_rf_frequency_csv(
    bible: MasterProductionBible,
    manifest: Optional[MasterRfSpectrumManifest] = None,
) -> str:
    """Compiles formula-neutralized RF frequency coordination CSV across all scenes."""
    if manifest is None:
        manifest = getattr(bible, "master_rf_spectrum", None) or compile_rf_spectrum_manifest(bible)

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([
        "Scene Index",
        "Channel ID",
        "Department",
        "Device Role",
        "Band Class",
        "Frequency (MHz)",
        "Bandwidth (kHz)",
        "TX Power (mW)",
        "Distance (m)",
        "Wall Loss (dB)",
        "Fade Margin (dB)",
        "FCC Part 74 Legal",
        "IMD3 Conflict",
        "Scene Status",
    ])
    for s in manifest.scene_specs:
        for ch in s.channels:
            writer.writerow([
                _csv_safe(s.scene_index),
                _csv_safe(ch.channel_id),
                _csv_safe(ch.department),
                _csv_safe(ch.device_role),
                _csv_safe(ch.band_class.value),
                _csv_safe(f"{ch.frequency_mhz:.3f}"),
                _csv_safe(round(ch.bandwidth_khz, 1)),
                _csv_safe(round(ch.tx_power_mw, 1)),
                _csv_safe(round(ch.distance_m, 1)),
                _csv_safe(round(ch.wall_loss_db, 1)),
                _csv_safe(round(ch.fade_margin_db, 2)),
                _csv_safe(ch.fcc_part74_legal),
                _csv_safe(ch.imd3_conflict),
                _csv_safe(s.clearance_status.value),
            ])
    return out.getvalue()


def compile_genlock_topology_csv(
    bible: MasterProductionBible,
    manifest: Optional[MasterRfSpectrumManifest] = None,
) -> str:
    """Compiles formula-neutralized genlock / PTP IEEE 1588 clock topology CSV."""
    if manifest is None:
        manifest = getattr(bible, "master_rf_spectrum", None) or compile_rf_spectrum_manifest(bible)

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([
        "Scene Index",
        "Master Clock ID",
        "Sync Source",
        "Reference FPS",
        "PPM Drift",
        "Shoot Hours",
        "Projected Drift (frames)",
        "PTP Domain",
        "ST2059 Locked",
        "Cameras Synced",
        "Clearance Status",
    ])
    for s in manifest.scene_specs:
        gl = s.genlock
        writer.writerow([
            _csv_safe(s.scene_index),
            _csv_safe(gl.master_clock_id),
            _csv_safe(gl.sync_source.value),
            _csv_safe(round(gl.reference_fps, 3)),
            _csv_safe(round(gl.ppm_drift, 4)),
            _csv_safe(round(gl.shoot_hours, 2)),
            _csv_safe(round(gl.projected_drift_frames, 4)),
            _csv_safe(gl.ptp_domain_number),
            _csv_safe(gl.st2059_locked),
            _csv_safe(gl.cameras_synced),
            _csv_safe(s.clearance_status.value),
        ])
    return out.getvalue()


def compile_rf_coordination_brief_md(
    bible: MasterProductionBible,
    manifest: Optional[MasterRfSpectrumManifest] = None,
) -> str:
    """Compiles a Markdown RF spectrum coordination & genlock engineering brief."""
    if manifest is None:
        manifest = getattr(bible, "master_rf_spectrum", None) or compile_rf_spectrum_manifest(bible)

    lines = [
        f"# On-Set RF Spectrum Coordination & Genlock/PTP Sync Brief — {bible.project_title}",
        "",
        f"- **Manifest Token**: `{manifest.rf_spectrum_token}`",
        f"- **Domain Archetype**: `{manifest.domain_archetype}` (Mode `{manifest.storytelling_mode}`)",
        f"- **Clearance Status**: `{manifest.clearance_status.value}` (Cleared: `{manifest.rf_spectrum_cleared}`)",
        f"- **Total RF Channels**: `{manifest.total_rf_channels}`",
        f"- **Min Fade Margin**: `{manifest.min_fade_margin_db:.2f} dB`",
        f"- **IMD3 Collisions**: `{manifest.imd3_collisions_count}`",
        f"- **FCC Part 74 Compliant**: `{manifest.fcc_band_compliant}`",
        f"- **Primary Sync Source**: `{manifest.sync_source.value}`",
        f"- **Max Projected Genlock Drift**: `{manifest.max_projected_drift_frames:.4f} frames`",
        f"- **Open RF Holds**: `{manifest.open_rf_holds}`",
        "",
        "## Scene RF & Clock Synchronization Summary",
        "| Scene | Channels | Min Fade Margin (dB) | IMD3 | FCC Legal | Sync Source | Drift (frames) | Status |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for s in manifest.scene_specs:
        lines.append(
            f"| {s.scene_index} | {len(s.channels)} | {s.min_fade_margin_db:.2f} | "
            f"{s.imd3_collisions_count} | `{s.fcc_band_compliant}` | `{s.genlock.sync_source.value}` | "
            f"{s.projected_drift_frames:.4f} | `{s.clearance_status.value}` |"
        )
    if manifest.violations:
        lines.extend(["", "## RF & Genlock Violations (Fail-Closed)"])
        for v in manifest.violations:
            lines.append(f"- {v}")
    lines.append("")
    return "\n".join(lines)


def export_rf_spectrum_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterRfSpectrumManifest] = None,
    fps: int = 24,
) -> Dict[str, Path]:
    """Exports RF spectrum coordination & genlock sync artifacts to output_dir."""
    if manifest is None:
        manifest = getattr(bible, "master_rf_spectrum", None) or compile_rf_spectrum_manifest(bible)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    json_path = out / "rf_spectrum_manifest.json"
    json_path.write_text(compile_rf_spectrum_json(bible, manifest), encoding="utf-8")

    freq_csv_path = out / "rf_frequency_coordination.csv"
    freq_csv_path.write_text(compile_rf_frequency_csv(bible, manifest), encoding="utf-8")

    genlock_csv_path = out / "genlock_sync_topology.csv"
    genlock_csv_path.write_text(compile_genlock_topology_csv(bible, manifest), encoding="utf-8")

    brief_md_path = out / "rf_coordination_brief.md"
    brief_md_path.write_text(compile_rf_coordination_brief_md(bible, manifest), encoding="utf-8")

    return {
        "rf_spectrum_json": json_path,
        "rf_freq_csv": freq_csv_path,
        "genlock_csv": genlock_csv_path,
        "rf_brief_md": brief_md_path,
    }


__all__ = [
    "SPEED_OF_LIGHT_MPS",
    "FCC_PROHIBITED_MIN_MHZ",
    "FCC_PROHIBITED_MAX_MHZ",
    "MAX_LEGAL_FREQ_MHZ",
    "DEFAULT_IMD3_GUARD_MHZ",
    "MODE_A_MIN_FADE_MARGIN_DB",
    "MODE_B_MIN_FADE_MARGIN_DB",
    "MODE_A_MAX_DRIFT_FRAMES",
    "MODE_B_MAX_DRIFT_FRAMES",
    "RfBandClassEnum",
    "GenlockSyncSourceEnum",
    "RfClearanceStatusEnum",
    "RfChannelAssignmentSpec",
    "GenlockClockSpec",
    "SceneRfSpectrumSpec",
    "MasterRfSpectrumManifest",
    "get_domain_rf_spectrum_profile",
    "compute_rf_link_margin_db",
    "detect_imd3_collisions",
    "allocate_imd3_free_uhf_channels",
    "is_fcc_part74_legal_freq",
    "compute_genlock_drift_frames",
    "format_rf_spectrum_token",
    "compile_rf_spectrum_manifest",
    "synthesize_rf_spectrum_manifest",
    "compile_rf_spectrum_json",
    "compile_rf_frequency_csv",
    "compile_genlock_topology_csv",
    "compile_rf_coordination_brief_md",
    "export_rf_spectrum_bundle",
]
