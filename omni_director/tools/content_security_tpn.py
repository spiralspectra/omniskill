"""PM-FEAT-076: MPA TPN Content Security, Forensic Watermarking, Prototype Embargo & Optical Sightline Perimeter Engine.

Industrial-grade Motion Picture Association (MPA) Content Security Program / Trusted Partner Network (TPN v5.1)
deterministic physical, digital, and cryptographic security orchestration engine:
1. Optical Telephoto Ground Sampling Distance (GSD) & Barrier Hoarding Geometry:
   - Hostile Paparazzi / drone standoff line-of-sight exposure model.
   - Closed-form thin-lens pinhole GSD physics: (sensor_pixel_pitch_um * standoff_dist_m) / focal_length_mm.
   - Triangulated vertical line-of-sight perimeter hoarding barrier calculation with 0.30 m safety margin.
   - Strict GSD clearance floor (Mode A >= 2.0 mm/px, Mode B Continuous Oner >= 3.5 mm/px) and fail-closed
     sightline exposure hold (TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD).
2. Perceptual Steganographic Spread-Spectrum Forensic Watermarking:
   - Deterministic extraction duration physics: (payload_bits * spread_factor) / (fps * bits_per_frame).
   - Hard 6.0-second / scene duration extraction ceiling and perceptual VMAF delta threshold
     (Mode A <= 0.50 delta, Mode B <= 0.25 delta).
   - Session A/B variant switching with forensic extraction window enforcement.
3. Cryptographic Storage & NDA / Faraday Pouch Prototype Custody:
   - AES-256-GCM authenticated encryption at rest and in transit with FIPS 140-3 cryptographic modules.
   - 100% On-Set NDA sign-off and RF Faraday device seal tracking for unannounced hardware prototypes.
   - Non-healable fail-closed security holds (TPN_UNENCRYPTED_PROXY_HOLD, EMBARGO_NDA_COVERAGE_HOLD).
4. Multi-Tenant TPN 5-Pillar Compliance Scoring (0-100 pts) & Formatted Export Bundle:
   - JSON manifest, NDA/Faraday Ledger CSV, Forensic Watermark & Sightline Audit CSV, MPA TPN Brief Markdown.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    EmbargoSecurityTierEnum,
    ForensicWatermarkSpec,
    MasterContentSecurityManifest,
    MasterProductionBible,
    OpticalSightlineSpec,
    SceneContentSecuritySpec,
    StorytellingMode,
    TpnAccessControlSpec,
    TpnClearanceStatusEnum,
    WatermarkMethodEnum,
    neutralize_csv_cell,
)

# ---------------------------------------------------------------------------
# Strict Deterministic Physics & Governance Constants
# ---------------------------------------------------------------------------
MODE_A_MIN_SIGHTLINE_GSD_MM: float = 2.0
MODE_B_MIN_SIGHTLINE_GSD_MM: float = 3.5
HOARDING_SAFETY_MARGIN_M: float = 0.30
MAX_WM_EXTRACT_WINDOW_SEC: float = 6.0
MODE_A_MAX_VMAF_DELTA: float = 0.50
MODE_B_MAX_VMAF_DELTA: float = 0.25
MODE_A_MIN_TPN_SCORE: float = 88.0
MODE_B_MIN_TPN_SCORE: float = 92.0

HIGH_EMBARGO_TIERS = frozenset(
    {
        EmbargoSecurityTierEnum.TIER_3_PROTOTYPE_VAULT,
        EmbargoSecurityTierEnum.TIER_4_BLACK_SITE_EMBARGO,
    }
)

_MODE_B_RE = re.compile(r"\bMODE\s*B\b|\bONER\b|\bCONTINUOUS\b", re.IGNORECASE)


# ---------------------------------------------------------------------------
# Fail-Closed Primitive Parsers
# ---------------------------------------------------------------------------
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


def _resolve_domain_str(domain_or_bible: Any) -> str:
    """Extracts normalized lowercase commercial domain archetype string."""
    if domain_or_bible is None:
        return "general"
    if isinstance(domain_or_bible, str):
        return domain_or_bible.strip().lower() or "general"
    domain = getattr(domain_or_bible, "domain_archetype", None) or "general"
    return (domain.value if hasattr(domain, "value") else str(domain)).strip().lower()


def _is_mode_b(bible_or_mode: Any) -> bool:
    """Checks whether the storytelling mode is Mode B (Continuous Oner / Single Take Chain)."""
    if bible_or_mode is None:
        return False
    mode = getattr(bible_or_mode, "storytelling_mode", bible_or_mode)
    if mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
        return True
    mode_str = str(getattr(mode, "value", mode) or "A").strip().upper()
    return (
        mode_str in ("B", "MODE_B", "MODE B")
        or "MODE B" in mode_str
        or "MODE_B" in mode_str
        or "CONTINUOUS" in mode_str
        or bool(_MODE_B_RE.search(mode_str))
    )


def _parse_security_tier(val: Any) -> Tuple[EmbargoSecurityTierEnum, bool]:
    """Parses EmbargoSecurityTierEnum fail-closed.

    Never downgrades unrecognized tier strings to TIER_2_CREW_NDA.
    Returns (tier_enum, is_valid) defaulting to (TIER_4_BLACK_SITE_EMBARGO, False).
    """
    if isinstance(val, EmbargoSecurityTierEnum):
        return val, True
    if isinstance(val, str):
        norm = val.strip().lower()
        for tier in EmbargoSecurityTierEnum:
            if tier.value == norm:
                return tier, True
    return EmbargoSecurityTierEnum.TIER_4_BLACK_SITE_EMBARGO, False


def _parse_watermark_method(val: Any) -> Tuple[WatermarkMethodEnum, bool]:
    """Parses WatermarkMethodEnum fail-closed.

    Never upgrades unrecognized strings to SESSION_AB_FORENSIC.
    Returns (method_enum, is_valid) defaulting to (WatermarkMethodEnum.NONE, False).
    """
    if isinstance(val, WatermarkMethodEnum):
        return val, True
    if isinstance(val, str):
        norm = val.strip().lower()
        for meth in WatermarkMethodEnum:
            if meth.value == norm:
                return meth, True
    return WatermarkMethodEnum.NONE, False


# ---------------------------------------------------------------------------
# Pure Physics & Security Computation Functions (Exported)
# ---------------------------------------------------------------------------
def compute_telephoto_gsd_mm_per_px(
    sensor_pixel_pitch_um: Any,
    standoff_distance_m: Any,
    threat_focal_length_mm: Any,
) -> float:
    """Calculates ground sampling distance (GSD, mm/px) for hostile standoff optics.

    Formula:
        GSD (mm/px) = (sensor_pixel_pitch_um * standoff_distance_m) / threat_focal_length_mm
    Fails closed to 0.0 on invalid, non-finite, negative, or zero parameters.
    """
    pitch, ok1 = _safe_finite_float(sensor_pixel_pitch_um)
    dist, ok2 = _safe_finite_float(standoff_distance_m)
    focal, ok3 = _safe_finite_float(threat_focal_length_mm)
    if not (ok1 and ok2 and ok3):
        return 0.0
    if pitch <= 0.0 or dist <= 0.0 or focal <= 0.0:
        return 0.0
    return (pitch * dist) / focal


def compute_required_hoarding_height_m(
    hero_asset_height_m: Any,
    vantage_height_m: Any,
    barrier_offset_m: Any,
    standoff_distance_m: Any,
) -> float:
    """Calculates minimum hoarding height to obstruct line-of-sight from an elevated hostile vantage point.

    Formula:
        req_h = hero_h + max(0.0, vantage_h - hero_h) * (barrier_offset_m / standoff_dist_m) + HOARDING_SAFETY_MARGIN_M
    Fails closed to 999.0 on invalid, non-finite, out-of-range, or impossible parameters.
    """
    hero, ok1 = _safe_finite_float(hero_asset_height_m)
    vantage, ok2 = _safe_finite_float(vantage_height_m)
    barrier, ok3 = _safe_finite_float(barrier_offset_m)
    dist, ok4 = _safe_finite_float(standoff_distance_m)
    if not (ok1 and ok2 and ok3 and ok4):
        return 999.0
    if dist <= 0.0 or barrier <= 0.0 or barrier > dist or hero < 0.0 or vantage < 0.0:
        return 999.0
    return hero + max(0.0, vantage - hero) * (barrier / dist) + HOARDING_SAFETY_MARGIN_M


def compute_watermark_extraction_sec(
    payload_bits: Any,
    spread_factor: Any,
    frame_rate_fps: Any,
    bits_per_frame: Any,
) -> float:
    """Calculates forensic watermark payload extraction duration in seconds.

    Formula:
        extract_sec = (payload_bits * spread_factor) / (frame_rate_fps * bits_per_frame)
    Fails closed to 999.0 on invalid, non-finite, zero, or negative parameters.
    """
    bits, ok1 = _safe_finite_float(payload_bits)
    spread, ok2 = _safe_finite_float(spread_factor)
    fps, ok3 = _safe_finite_float(frame_rate_fps)
    bpf, ok4 = _safe_finite_float(bits_per_frame)
    if not (ok1 and ok2 and ok3 and ok4):
        return 999.0
    if bits <= 0.0 or spread <= 0.0 or fps <= 0.0 or bpf <= 0.0:
        return 999.0
    return (bits * spread) / (fps * bpf)


def compute_nda_seal_coverage_pct(
    total_onset_headcount: Any,
    nda_signed_count: Any,
    faraday_sealed_count: Any,
) -> float:
    """Calculates minimum coverage percentage between signed NDAs and verified Faraday-pouched personal devices.

    Formula:
        coverage_pct = (min(nda_signed, faraday_sealed) / total_onset_headcount) * 100.0
    Fails closed to 0.0 on invalid integers, negative counts, counts exceeding total, or non-positive total.
    """
    tot, ok1 = _safe_int(total_onset_headcount)
    nda, ok2 = _safe_int(nda_signed_count)
    far, ok3 = _safe_int(faraday_sealed_count)
    if not (ok1 and ok2 and ok3):
        return 0.0
    if tot <= 0 or nda < 0 or far < 0 or nda > tot or far > tot:
        return 0.0
    return (min(nda, far) / float(tot)) * 100.0


def compute_tpn_compliance_score(
    sightline_cleared: Any,
    air_gapped_vlan: Any,
    aes256_gcm_enabled: Any,
    fips_140_3_validated: Any,
    unauthenticated_public_link: Any,
    watermark_cleared: Any,
    nda_seal_coverage_pct: Any,
    custody_tag_valid: Any,
) -> float:
    """Deterministic 5-pillar 0-100 TPN compliance score:

    1. Physical Perimeter (20 pts):
       - 20.0 if sightline_cleared else 0.0
    2. Digital Air-Gap VLAN (20 pts):
       - 20.0 if (air_gapped_vlan and not unauthenticated_public_link)
       - 10.0 if not unauthenticated_public_link
       - 0.0 if unauthenticated_public_link
    3. Encryption (20 pts):
       - 20.0 if (aes256_gcm_enabled and fips_140_3_validated)
       - 12.0 if aes256_gcm_enabled
       - 0.0 otherwise
    4. Forensic Watermark (20 pts):
       - 20.0 if watermark_cleared else 0.0
    5. NDA & Faraday Seal Coverage (20 pts):
       - (nda_seal_coverage_pct / 100.0) * (20.0 if custody_tag_valid else 10.0)
    """
    sl_ok = _parse_strict_bool(sightline_cleared)
    vlan_ok = _parse_strict_bool(air_gapped_vlan)
    aes_ok = _parse_strict_bool(aes256_gcm_enabled)
    fips_ok = _parse_strict_bool(fips_140_3_validated)
    unauth_link = _parse_strict_bool(unauthenticated_public_link)
    wm_ok = _parse_strict_bool(watermark_cleared)

    cov_val, ok_cov = _safe_finite_float(nda_seal_coverage_pct)
    if not ok_cov or cov_val < 0.0:
        cov_val = 0.0
    elif cov_val > 100.0:
        cov_val = 100.0

    if isinstance(custody_tag_valid, bool):
        tag_ok = custody_tag_valid
    elif isinstance(custody_tag_valid, str):
        tag_ok = bool(custody_tag_valid.strip())
    else:
        tag_ok = _parse_strict_bool(custody_tag_valid)

    # 1. Physical Perimeter
    p1 = 20.0 if sl_ok else 0.0

    # 2. Digital Air-Gap VLAN
    if unauth_link:
        p2 = 0.0
    elif vlan_ok:
        p2 = 20.0
    else:
        p2 = 10.0

    # 3. Encryption
    if aes_ok and fips_ok:
        p3 = 20.0
    elif aes_ok:
        p3 = 12.0
    else:
        p3 = 0.0

    # 4. Forensic Watermark
    p4 = 20.0 if wm_ok else 0.0

    # 5. NDA & Faraday Seal Coverage
    p5 = (cov_val / 100.0) * (20.0 if tag_ok else 10.0)

    score = p1 + p2 + p3 + p4 + p5
    return max(0.0, min(100.0, score))


# ---------------------------------------------------------------------------
# Commercial Domain Content Security Profiles
# ---------------------------------------------------------------------------
_LOCAL_DOMAIN_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "embargo_tier": EmbargoSecurityTierEnum.TIER_4_BLACK_SITE_EMBARGO,
        "asset_codename": "CONCEPT-VEHICLE-ALPHA",
        "prototype_custody_tag": "AUTO-PROTO-VAULT-001",
        "indoor_blackout_stage": False,
        "standoff_distance_m": 500.0,
        "threat_focal_length_mm": 600.0,
        "sensor_pixel_pitch_um": 4.5,
        "vantage_height_m": 6.0,
        "hero_asset_height_m": 1.8,
        "barrier_offset_m": 20.0,
        "provided_hoarding_height_m": 4.5,
        "watermark_method": WatermarkMethodEnum.DUAL_FORENSIC_AND_BURNIN,
        "payload_bits": 64,
        "spread_factor": 1.0,
        "frame_rate_fps": 24.0,
        "bits_per_frame": 2.0,
        "perceptual_vmaf_delta": 0.15,
        "total_onset_headcount": 32,
        "air_gapped_vlan": True,
        "aes256_gcm_enabled": True,
        "fips_140_3_validated": True,
        "unauthenticated_public_link": False,
    },
    "culinary_asmr": {
        "embargo_tier": EmbargoSecurityTierEnum.TIER_2_CREW_NDA,
        "asset_codename": "RECIPE-REVELATION",
        "prototype_custody_tag": "CULINARY-SEC-001",
        "indoor_blackout_stage": True,
        "standoff_distance_m": 200.0,
        "threat_focal_length_mm": 300.0,
        "sensor_pixel_pitch_um": 4.2,
        "vantage_height_m": 5.0,
        "hero_asset_height_m": 1.2,
        "barrier_offset_m": 10.0,
        "provided_hoarding_height_m": 3.5,
        "watermark_method": WatermarkMethodEnum.DUAL_FORENSIC_AND_BURNIN,
        "payload_bits": 64,
        "spread_factor": 1.0,
        "frame_rate_fps": 24.0,
        "bits_per_frame": 2.0,
        "perceptual_vmaf_delta": 0.12,
        "total_onset_headcount": 18,
        "air_gapped_vlan": True,
        "aes256_gcm_enabled": True,
        "fips_140_3_validated": True,
        "unauthenticated_public_link": False,
    },
    "luxury_fashion": {
        "embargo_tier": EmbargoSecurityTierEnum.TIER_3_PROTOTYPE_VAULT,
        "asset_codename": "HAUTE-COUTURE-AW26",
        "prototype_custody_tag": "FASHION-NDA-TAG-01",
        "indoor_blackout_stage": True,
        "standoff_distance_m": 300.0,
        "threat_focal_length_mm": 400.0,
        "sensor_pixel_pitch_um": 3.76,
        "vantage_height_m": 6.0,
        "hero_asset_height_m": 1.8,
        "barrier_offset_m": 15.0,
        "provided_hoarding_height_m": 3.8,
        "watermark_method": WatermarkMethodEnum.DUAL_FORENSIC_AND_BURNIN,
        "payload_bits": 64,
        "spread_factor": 1.0,
        "frame_rate_fps": 24.0,
        "bits_per_frame": 2.0,
        "perceptual_vmaf_delta": 0.15,
        "total_onset_headcount": 24,
        "air_gapped_vlan": True,
        "aes256_gcm_enabled": True,
        "fips_140_3_validated": True,
        "unauthenticated_public_link": False,
    },
    "kinetic_action": {
        "embargo_tier": EmbargoSecurityTierEnum.TIER_3_PROTOTYPE_VAULT,
        "asset_codename": "CHOREO-KINETIC-RIG",
        "prototype_custody_tag": "STUNT-CUSTODY-001",
        "indoor_blackout_stage": False,
        "standoff_distance_m": 520.0,
        "threat_focal_length_mm": 600.0,
        "sensor_pixel_pitch_um": 4.5,
        "vantage_height_m": 6.0,
        "hero_asset_height_m": 2.0,
        "barrier_offset_m": 25.0,
        "provided_hoarding_height_m": 4.5,
        "watermark_method": WatermarkMethodEnum.SESSION_AB_FORENSIC,
        "payload_bits": 64,
        "spread_factor": 1.0,
        "frame_rate_fps": 24.0,
        "bits_per_frame": 2.0,
        "perceptual_vmaf_delta": 0.18,
        "total_onset_headcount": 30,
        "air_gapped_vlan": True,
        "aes256_gcm_enabled": True,
        "fips_140_3_validated": True,
        "unauthenticated_public_link": False,
    },
    "tech_hardware": {
        "embargo_tier": EmbargoSecurityTierEnum.TIER_4_BLACK_SITE_EMBARGO,
        "asset_codename": "PROJECT-AEGIS-FLAGSHIP",
        "prototype_custody_tag": "AEGIS-HW-VAULT-991",
        "indoor_blackout_stage": True,
        "standoff_distance_m": 600.0,
        "threat_focal_length_mm": 600.0,
        "sensor_pixel_pitch_um": 4.5,
        "vantage_height_m": 6.0,
        "hero_asset_height_m": 1.8,
        "barrier_offset_m": 25.0,
        "provided_hoarding_height_m": 4.5,
        "watermark_method": WatermarkMethodEnum.DUAL_FORENSIC_AND_BURNIN,
        "payload_bits": 64,
        "spread_factor": 1.0,
        "frame_rate_fps": 24.0,
        "bits_per_frame": 2.0,
        "perceptual_vmaf_delta": 0.12,
        "total_onset_headcount": 28,
        "air_gapped_vlan": True,
        "aes256_gcm_enabled": True,
        "fips_140_3_validated": True,
        "unauthenticated_public_link": False,
    },
    "architectural_sanctuary": {
        "embargo_tier": EmbargoSecurityTierEnum.TIER_2_CREW_NDA,
        "asset_codename": "SANCTUARY-RESIDENCE-UNVEIL",
        "prototype_custody_tag": "ARCH-CUSTODY-001",
        "indoor_blackout_stage": True,
        "standoff_distance_m": 350.0,
        "threat_focal_length_mm": 400.0,
        "sensor_pixel_pitch_um": 4.0,
        "vantage_height_m": 7.0,
        "hero_asset_height_m": 2.4,
        "barrier_offset_m": 20.0,
        "provided_hoarding_height_m": 4.0,
        "watermark_method": WatermarkMethodEnum.SESSION_AB_FORENSIC,
        "payload_bits": 64,
        "spread_factor": 1.0,
        "frame_rate_fps": 24.0,
        "bits_per_frame": 2.0,
        "perceptual_vmaf_delta": 0.15,
        "total_onset_headcount": 22,
        "air_gapped_vlan": True,
        "aes256_gcm_enabled": True,
        "fips_140_3_validated": True,
        "unauthenticated_public_link": False,
    },
}


def get_domain_content_security_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Returns calibrated MPA TPN content security and embargo profile for the commercial domain."""
    dom = _resolve_domain_str(domain_or_bible)
    return dict(_LOCAL_DOMAIN_PROFILES.get(dom, _LOCAL_DOMAIN_PROFILES["tech_hardware"]))


# ---------------------------------------------------------------------------
# Cross-Department Headcount Extractor
# ---------------------------------------------------------------------------
def _extract_bible_onset_headcount(bible: Optional[MasterProductionBible], fallback: int = 25) -> int:
    """Reads live on-set headcount from crew payroll comms, set construction, or casting manifests."""
    fb, ok_fb = _safe_int(fallback)
    safe_fb = fb if (ok_fb and fb > 0) else 25
    if bible is None:
        return safe_fb

    # 1. Master Crew Payroll / Comms manifest: attribute headcount or total_crew_count
    cpc = (
        getattr(bible, "master_crew_payroll_comms", None)
        or getattr(bible, "crew_payroll_comms", None)
        or getattr(bible, "master_crew_payroll", None)
        or getattr(bible, "crew_payroll", None)
    )
    if cpc is not None:
        c, ok = _safe_int(getattr(cpc, "headcount", getattr(cpc, "total_crew_count", None)))
        if ok and c > 0:
            return c

    # 2. Master Set Construction manifest: max_stage_headcount or scene stage_headcount / hvac_thermal.crew_headcount
    sc_m = getattr(bible, "master_set_construction", None) or getattr(bible, "set_construction", None)
    if sc_m is not None:
        msh, ok_msh = _safe_int(getattr(sc_m, "max_stage_headcount", None))
        if ok_msh and msh > 0:
            return msh
        for sc in list(getattr(sc_m, "scene_specs", None) or []):
            sh, ok_sh = _safe_int(getattr(sc, "stage_headcount", None))
            if ok_sh and sh > 0:
                return sh
            hv = getattr(sc, "hvac_thermal", None)
            if hv is not None:
                c, ok = _safe_int(getattr(hv, "crew_headcount", None))
                if ok and c > 0:
                    return c

    # 3. Master Casting HMU manifest: total_cast_count / cast_count / principals_count
    chmu = getattr(bible, "master_casting_hmu", None) or getattr(bible, "casting_hmu", None)
    if chmu is not None:
        for attr in ("total_cast_count", "cast_count", "principals_count"):
            cc, ok_cc = _safe_int(getattr(chmu, attr, None))
            if ok_cc and cc > 0:
                return cc

    return safe_fb


# ---------------------------------------------------------------------------
# Evaluation & Audit
# ---------------------------------------------------------------------------
def evaluate_scene_content_security(
    spec: Union[SceneContentSecuritySpec, int] = 1,
    is_mode_b: bool = False,
    bible: Optional[MasterProductionBible] = None,
    **kwargs: Any,
) -> SceneContentSecuritySpec:
    """Evaluates and recomputes all raw optical sightline, forensic watermark, and TPN security metrics.

    Enforces raw unrounded physics checks and deterministic non-healable hold precedence:
    TPN_UNENCRYPTED_PROXY_HOLD > EMBARGO_NDA_COVERAGE_HOLD > TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD > REMEDIATION_REQUIRED > CLEARED
    """
    if is_mode_b is False and bible is not None:
        is_mode_b = _is_mode_b(bible)

    # Allow constructing spec from scene_index integer
    if isinstance(spec, int) and not isinstance(spec, bool):
        profile = get_domain_content_security_profile(bible)
        scene_idx = spec
        tier_val, _ = _parse_security_tier(kwargs.get("embargo_tier", profile.get("embargo_tier")))
        wm_meth, _ = _parse_watermark_method(kwargs.get("watermark_method", profile.get("watermark_method")))
        headcount = _extract_bible_onset_headcount(
            bible, int(kwargs.get("total_onset_headcount", profile.get("total_onset_headcount", 25)))
        )

        sl_spec = OpticalSightlineSpec(
            indoor_blackout_stage=_parse_strict_bool(
                kwargs.get("indoor_blackout_stage", profile.get("indoor_blackout_stage", True))
            ),
            standoff_distance_m=float(kwargs.get("standoff_distance_m", profile.get("standoff_distance_m", 500.0))),
            threat_focal_length_mm=float(kwargs.get("threat_focal_length_mm", profile.get("threat_focal_length_mm", 600.0))),
            sensor_pixel_pitch_um=float(kwargs.get("sensor_pixel_pitch_um", profile.get("sensor_pixel_pitch_um", 4.5))),
            vantage_height_m=float(kwargs.get("vantage_height_m", profile.get("vantage_height_m", 6.0))),
            hero_asset_height_m=float(kwargs.get("hero_asset_height_m", profile.get("hero_asset_height_m", 1.8))),
            barrier_offset_m=float(kwargs.get("barrier_offset_m", profile.get("barrier_offset_m", 25.0))),
            provided_hoarding_height_m=float(kwargs.get("provided_hoarding_height_m", profile.get("provided_hoarding_height_m", 4.2))),
        )
        wm_spec = ForensicWatermarkSpec(
            watermark_method=wm_meth,
            payload_bits=int(kwargs.get("payload_bits", profile.get("payload_bits", 64))),
            spread_factor=float(kwargs.get("spread_factor", profile.get("spread_factor", 1.0))),
            frame_rate_fps=float(kwargs.get("frame_rate_fps", profile.get("frame_rate_fps", 24.0))),
            bits_per_frame=float(kwargs.get("bits_per_frame", profile.get("bits_per_frame", 2.0))),
            perceptual_vmaf_delta=float(kwargs.get("perceptual_vmaf_delta", profile.get("perceptual_vmaf_delta", 0.15))),
            scene_duration_sec=float(kwargs.get("scene_duration_sec", 8.0)),
        )
        acc_spec = TpnAccessControlSpec(
            embargo_tier=tier_val,
            asset_codename=str(kwargs.get("asset_codename", profile.get("asset_codename", "ASSET-01"))),
            prototype_custody_tag=str(kwargs.get("prototype_custody_tag", profile.get("prototype_custody_tag", "CUSTODY-001"))),
            air_gapped_vlan=_parse_strict_bool(kwargs.get("air_gapped_vlan", profile.get("air_gapped_vlan", True))),
            aes256_gcm_enabled=_parse_strict_bool(kwargs.get("aes256_gcm_enabled", profile.get("aes256_gcm_enabled", True))),
            fips_140_3_validated=_parse_strict_bool(kwargs.get("fips_140_3_validated", profile.get("fips_140_3_validated", True))),
            unauthenticated_public_link=_parse_strict_bool(
                kwargs.get("unauthenticated_public_link", profile.get("unauthenticated_public_link", False))
            ),
            total_onset_headcount=headcount,
            nda_signed_count=int(kwargs.get("nda_signed_count", headcount)),
            faraday_sealed_count=int(kwargs.get("faraday_sealed_count", headcount)),
        )
        spec = SceneContentSecuritySpec(
            scene_index=scene_idx,
            sightline_spec=sl_spec,
            watermark_spec=wm_spec,
            access_control=acc_spec,
        )

    violations: List[str] = []
    has_proxy_hold = False
    has_nda_hold = False
    has_sightline_hold = False

    # Extract sub-specs with dual alias compatibility
    sl = getattr(spec, "sightline_spec", getattr(spec, "sightline", None))
    if sl is None:
        sl = OpticalSightlineSpec()
        spec.sightline_spec = sl

    wm = getattr(spec, "watermark_spec", getattr(spec, "watermark", None))
    if wm is None:
        wm = ForensicWatermarkSpec()
        spec.watermark_spec = wm

    acc = getattr(spec, "access_control", None)
    if acc is None:
        acc = TpnAccessControlSpec()
        spec.access_control = acc

    tier, is_valid_tier = _parse_security_tier(
        getattr(acc, "embargo_tier", getattr(acc, "security_tier", None))
    )
    if not is_valid_tier:
        raw_tier_val = getattr(acc, "embargo_tier", getattr(acc, "security_tier", None))
        violations.append(
            f"Scene S{spec.scene_index:02d} unrecognized or malformed embargo security tier ({raw_tier_val}); "
            f"failing closed to {tier.value}."
        )
    is_high_embargo = tier in HIGH_EMBARGO_TIERS
    dur_raw = getattr(wm, "scene_duration_sec", getattr(spec, "scene_duration_sec", None))
    scene_duration, ok_dur = _safe_finite_float(dur_raw)
    if not ok_dur or scene_duration <= 0.0:
        max_wm_window = 0.0
    else:
        max_wm_window = min(scene_duration, MAX_WM_EXTRACT_WINDOW_SEC)

    # -----------------------------------------------------------------------
    # 1. Optical Telephoto Sightline & Hoarding Physics
    # -----------------------------------------------------------------------
    indoor = _parse_strict_bool(sl.indoor_blackout_stage)
    raw_gsd = compute_telephoto_gsd_mm_per_px(
        sl.sensor_pixel_pitch_um,
        sl.standoff_distance_m,
        sl.threat_focal_length_mm,
    )
    raw_req_hoarding = compute_required_hoarding_height_m(
        sl.hero_asset_height_m,
        sl.vantage_height_m,
        sl.barrier_offset_m,
        sl.standoff_distance_m,
    )
    provided_hoarding, _ = _safe_finite_float(sl.provided_hoarding_height_m)
    min_gsd = MODE_B_MIN_SIGHTLINE_GSD_MM if is_mode_b else MODE_A_MIN_SIGHTLINE_GSD_MM

    sl.hostile_gsd_mm_per_px = round(raw_gsd, 4)
    sl.required_hoarding_height_m = round(raw_req_hoarding, 4)

    focal_v, ok_focal = _safe_finite_float(getattr(sl, "threat_focal_length_mm", None))
    dist_v, ok_dist = _safe_finite_float(getattr(sl, "standoff_distance_m", None))
    vantage_v, ok_vantage = _safe_finite_float(getattr(sl, "vantage_height_m", None))
    spread_v, ok_spread = _safe_finite_float(getattr(wm, "spread_factor", None))

    if indoor:
        sl.sightline_cleared = True
    else:
        gsd_ok = raw_gsd >= min_gsd
        hoarding_ok = provided_hoarding >= raw_req_hoarding
        sl.sightline_cleared = bool(gsd_ok and hoarding_ok)

        if not gsd_ok:
            focal_str = f"{focal_v:.0f}mm" if ok_focal else "invalid"
            dist_str = f"{dist_v:.0f}m" if ok_dist else "invalid"
            msg = (
                f"Scene S{spec.scene_index:02d} optical sightline GSD {raw_gsd:.2f}mm < "
                f"threshold {min_gsd:.2f}mm (focal={focal_str}, standoff={dist_str})."
            )
            violations.append(msg)
            if is_high_embargo:
                has_sightline_hold = True

        if not hoarding_ok:
            vantage_str = f"{vantage_v:.1f}m" if ok_vantage else "invalid"
            msg = (
                f"Scene S{spec.scene_index:02d} provided perimeter hoarding height {provided_hoarding:.2f}m < "
                f"required {raw_req_hoarding:.2f}m (vantage={vantage_str}, margin={HOARDING_SAFETY_MARGIN_M:.2f}m)."
            )
            violations.append(msg)
            if is_high_embargo:
                has_sightline_hold = True

    # -----------------------------------------------------------------------
    # 2. Forensic Spread-Spectrum Watermark Physics
    # -----------------------------------------------------------------------
    wm_method, is_valid_wm = _parse_watermark_method(getattr(wm, "watermark_method", None))
    raw_wm_extract = compute_watermark_extraction_sec(
        getattr(wm, "payload_bits", None),
        getattr(wm, "spread_factor", None),
        getattr(wm, "frame_rate_fps", None),
        getattr(wm, "bits_per_frame", None),
    )
    raw_vmaf, ok_vmaf = _safe_finite_float(getattr(wm, "perceptual_vmaf_delta", getattr(wm, "vmaf_delta", None)))
    max_vmaf = MODE_B_MAX_VMAF_DELTA if is_mode_b else MODE_A_MAX_VMAF_DELTA

    wm.extraction_window_sec = round(raw_wm_extract, 4)
    wm.perceptual_vmaf_delta = round(raw_vmaf, 4) if ok_vmaf else 99.0

    wm_violations: List[str] = []
    if not is_valid_wm:
        wm_violations.append(
            f"Scene S{spec.scene_index:02d} unrecognized or malformed watermark method ({getattr(wm, 'watermark_method', None)}); failing closed to NONE."
        )

    if is_high_embargo and wm_method == WatermarkMethodEnum.NONE:
        wm_violations.append(
            f"Scene S{spec.scene_index:02d} high-embargo tier ({tier.value}) strictly prohibits watermark method NONE."
        )

    if not ok_dur or scene_duration <= 0.0:
        wm_violations.append(
            f"Scene S{spec.scene_index:02d} invalid non-positive or non-finite scene duration ({dur_raw})."
        )

    if raw_wm_extract > max_wm_window or not (ok_dur and scene_duration > 0.0):
        dur_disp = f"{scene_duration:.1f}s" if (ok_dur and scene_duration > 0.0) else "invalid"
        spread_disp = f"{spread_v:.1f}" if ok_spread else "invalid"
        wm_violations.append(
            f"Scene S{spec.scene_index:02d} forensic watermark extraction window {raw_wm_extract:.2f}s > "
            f"limit {max_wm_window:.2f}s (scene_dur={dur_disp}, spread={spread_disp})."
        )

    if not ok_vmaf or raw_vmaf < 0.0 or raw_vmaf > max_vmaf:
        vmaf_disp = f"{raw_vmaf:.3f}" if ok_vmaf else str(getattr(wm, "perceptual_vmaf_delta", getattr(wm, "vmaf_delta", None)))
        wm_violations.append(
            f"Scene S{spec.scene_index:02d} perceptual watermark VMAF delta {vmaf_disp} out of bounds "
            f"(must be [0.0, {max_vmaf:.2f}], mode={'Mode B continuous' if is_mode_b else 'Mode A standard'})."
        )

    wm.watermark_cleared = (
        (len(wm_violations) == 0)
        and (wm_method != WatermarkMethodEnum.NONE or not is_high_embargo)
        and is_valid_wm
        and ok_dur
        and (scene_duration > 0.0)
        and ok_vmaf
        and (0.0 <= raw_vmaf <= max_vmaf)
    )
    violations.extend(wm_violations)

    # -----------------------------------------------------------------------
    # 3. MPA TPN Access Control, NDA & Encryption Custody
    # -----------------------------------------------------------------------
    raw_nda_cov = compute_nda_seal_coverage_pct(
        acc.total_onset_headcount,
        acc.nda_signed_count,
        acc.faraday_sealed_count,
    )
    acc.nda_seal_coverage_pct = round(raw_nda_cov, 4)

    tag_str = str(getattr(acc, "prototype_custody_tag", "") or "").strip()
    tag_valid = bool(tag_str)

    aes_enabled = _parse_strict_bool(acc.aes256_gcm_enabled)
    fips_validated = _parse_strict_bool(acc.fips_140_3_validated)
    unauth_public = _parse_strict_bool(acc.unauthenticated_public_link)
    airgap_vlan = _parse_strict_bool(acc.air_gapped_vlan)

    raw_tpn_score = compute_tpn_compliance_score(
        sl.sightline_cleared,
        airgap_vlan,
        aes_enabled,
        fips_validated,
        unauth_public,
        wm.watermark_cleared,
        raw_nda_cov,
        tag_valid,
    )
    acc.tpn_compliance_score = round(raw_tpn_score, 2)
    min_tpn_score = MODE_B_MIN_TPN_SCORE if is_mode_b else MODE_A_MIN_TPN_SCORE

    # Hold 1: TPN_UNENCRYPTED_PROXY_HOLD (Tier 3/4 with not aes256_gcm_enabled OR unauthenticated_public_link)
    if is_high_embargo and (not aes_enabled or unauth_public):
        has_proxy_hold = True
        msg = (
            f"Scene S{spec.scene_index:02d} TPN UNENCRYPTED PROXY HOLD: High-embargo tier ({tier.value}) "
            f"detected unencrypted proxy or public link (aes256={aes_enabled}, public_link={unauth_public})."
        )
        violations.append(msg)

    # Hold 2: EMBARGO_NDA_COVERAGE_HOLD (Tier 3/4 with raw_nda_cov < 100.0 OR not prototype_custody_tag.strip())
    if is_high_embargo and (raw_nda_cov < 100.0 or not tag_valid):
        has_nda_hold = True
        msg = (
            f"Scene S{spec.scene_index:02d} EMBARGO NDA COVERAGE HOLD: High-embargo tier ({tier.value}) "
            f"requires 100% NDA/Faraday coverage and valid custody tag (cov={raw_nda_cov:.1f}%, tag='{tag_str}')."
        )
        violations.append(msg)

    # Score violation
    if raw_tpn_score < min_tpn_score:
        violations.append(
            f"Scene S{spec.scene_index:02d} TPN compliance score {raw_tpn_score:.1f} < "
            f"required minimum {min_tpn_score:.1f}."
        )

    # -----------------------------------------------------------------------
    # 4. Hold Precedence & Final Clearance Status
    # -----------------------------------------------------------------------
    # Hold precedence:
    # TPN_UNENCRYPTED_PROXY_HOLD > EMBARGO_NDA_COVERAGE_HOLD > TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD > REMEDIATION_REQUIRED > CLEARED
    if has_proxy_hold:
        overall_status = TpnClearanceStatusEnum.TPN_UNENCRYPTED_PROXY_HOLD
    elif has_nda_hold:
        overall_status = TpnClearanceStatusEnum.EMBARGO_NDA_COVERAGE_HOLD
    elif has_sightline_hold:
        overall_status = TpnClearanceStatusEnum.TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD
    elif violations:
        overall_status = TpnClearanceStatusEnum.REMEDIATION_REQUIRED
    else:
        overall_status = TpnClearanceStatusEnum.CLEARED

    spec.clearance_status = overall_status
    spec.security_cleared = (overall_status == TpnClearanceStatusEnum.CLEARED) and (len(violations) == 0)
    spec.violations = violations

    # Prompt token formatting:
    # [CONTENT_SECURITY: S01 | Tier=tier_4_black_site_embargo | TPN=100.0 | GSD=3.75mm | WM=2.67s | NDA=100.0% | CLEARED]
    status_str = overall_status.value.upper()
    spec.prompt_token = (
        f"[CONTENT_SECURITY: S{spec.scene_index:02d} | Tier={tier.value} | "
        f"TPN={raw_tpn_score:.1f} | GSD={raw_gsd:.2f}mm | WM={raw_wm_extract:.2f}s | "
        f"NDA={raw_nda_cov:.1f}% | {status_str}]"
    )
    return spec


def audit_content_security_scene(
    scene_spec: Optional[SceneContentSecuritySpec],
    is_mode_b: bool = False,
    bible: Optional[MasterProductionBible] = None,
) -> Tuple[bool, List[str], TpnClearanceStatusEnum]:
    """Non-mutating fail-closed audit of a SceneContentSecuritySpec recomputing all raw physics.

    Returns:
        Tuple of (cleared: bool, violations: List[str], clearance_status: TpnClearanceStatusEnum)
    """
    if scene_spec is None:
        return (
            False,
            ["SceneContentSecuritySpec is None (fail-closed)."],
            TpnClearanceStatusEnum.REMEDIATION_REQUIRED,
        )

    copy_spec = scene_spec.model_copy(deep=True)
    evaluate_scene_content_security(copy_spec, is_mode_b=is_mode_b, bible=bible)
    errors = list(copy_spec.violations)
    cleared = (copy_spec.clearance_status == TpnClearanceStatusEnum.CLEARED) and (len(errors) == 0)
    return cleared, errors, copy_spec.clearance_status


# ---------------------------------------------------------------------------
# Self-Healing
# ---------------------------------------------------------------------------
def heal_content_security_spec(
    spec: SceneContentSecuritySpec,
    is_mode_b: bool = False,
    bible: Optional[MasterProductionBible] = None,
) -> SceneContentSecuritySpec:
    """Self-heals remediable MPA TPN content security parameters.

    NON-HEALABLE SECURITY INVARIANT:
    NEVER fabricate or override any of the 3 hard security holds:
    - TPN_UNENCRYPTED_PROXY_HOLD
    - EMBARGO_NDA_COVERAGE_HOLD
    - TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD
    If a scene triggers any of those 3 holds, the hold is strictly preserved.
    Does NOT silently flip aes256_gcm_enabled, does NOT forge NDA signatures or custody tags,
    and does NOT fabricate hoarding height or blackout stages.
    """
    if is_mode_b is False and bible is not None:
        is_mode_b = _is_mode_b(bible)

    # Initial evaluation
    evaluated = evaluate_scene_content_security(spec.model_copy(deep=True), is_mode_b=is_mode_b, bible=bible)
    orig_status = evaluated.clearance_status

    healed = spec.model_copy(deep=True)
    wm = getattr(healed, "watermark_spec", getattr(healed, "watermark", None))
    acc = getattr(healed, "access_control", None)

    scene_dur = float(getattr(wm, "scene_duration_sec", 8.0) or 8.0)
    if scene_dur <= 0.0:
        scene_dur = 8.0
    max_wm_window = min(scene_dur, MAX_WM_EXTRACT_WINDOW_SEC)
    max_vmaf = MODE_B_MAX_VMAF_DELTA if is_mode_b else MODE_A_MAX_VMAF_DELTA

    # 1. Heals remediable watermark parameters
    if wm is not None:
        wm_enum, is_valid_wm = _parse_watermark_method(getattr(wm, "watermark_method", None))
        if (wm_enum == WatermarkMethodEnum.NONE or not is_valid_wm) and orig_status not in (
            TpnClearanceStatusEnum.TPN_UNENCRYPTED_PROXY_HOLD,
            TpnClearanceStatusEnum.EMBARGO_NDA_COVERAGE_HOLD,
            TpnClearanceStatusEnum.TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD,
        ):
            wm.watermark_method = WatermarkMethodEnum.SESSION_AB_FORENSIC

        # Tune extraction window if it exceeds limit
        raw_extract = compute_watermark_extraction_sec(
            wm.payload_bits, wm.spread_factor, wm.frame_rate_fps, wm.bits_per_frame
        )
        if raw_extract > max_wm_window:
            wm.payload_bits = 64
            wm.spread_factor = 1.0
            wm.frame_rate_fps = 24.0
            wm.bits_per_frame = 2.0  # (64 * 1.0) / (24 * 2) = 1.33s <= 6.0s

        # Tune VMAF delta if it exceeds limit
        curr_vmaf, _ = _safe_finite_float(getattr(wm, "perceptual_vmaf_delta", 0.15))
        if curr_vmaf > max_vmaf:
            wm.perceptual_vmaf_delta = round(max_vmaf * 0.8, 3)

    # 2. Heals remediable digital network parameters (ONLY if not breaching hard holds)
    if acc is not None:
        # If AES encryption is already genuinely enabled, ensure FIPS-140-3 module validation flag is set
        if _parse_strict_bool(acc.aes256_gcm_enabled) and not _parse_strict_bool(acc.fips_140_3_validated):
            acc.fips_140_3_validated = True

        # If public link is NOT active, ensure air-gapped VLAN is assigned
        if not _parse_strict_bool(acc.unauthenticated_public_link) and not _parse_strict_bool(acc.air_gapped_vlan):
            acc.air_gapped_vlan = True

    # Re-evaluate healed spec
    final_evaluated = evaluate_scene_content_security(healed, is_mode_b=is_mode_b, bible=bible)

    # ENFORCE NON-HEALABLE SECURITY INVARIANT:
    # If the original spec triggered a hard hold, verify it remains held
    if orig_status in (
        TpnClearanceStatusEnum.TPN_UNENCRYPTED_PROXY_HOLD,
        TpnClearanceStatusEnum.EMBARGO_NDA_COVERAGE_HOLD,
        TpnClearanceStatusEnum.TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD,
    ):
        # Hard hold must NOT be cleared by self-healing
        if final_evaluated.clearance_status == TpnClearanceStatusEnum.CLEARED:
            final_evaluated.clearance_status = orig_status
            final_evaluated.security_cleared = False
            if "Non-healable security hold preserved (fail-closed)." not in final_evaluated.violations:
                final_evaluated.violations.append("Non-healable security hold preserved (fail-closed).")

    return final_evaluated


# ---------------------------------------------------------------------------
# Manifest Compilation
# ---------------------------------------------------------------------------
def compile_content_security_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterContentSecurityManifest:
    """Compiles the master MPA TPN content security and embargo manifest across all scenes.

    Pulls cross-department headcount, evaluates every scene spec, aggregates physics KPIs,
    and returns deterministic MasterContentSecurityManifest.
    """
    dom = _resolve_domain_str(bible)
    prof = dict(get_domain_content_security_profile(dom))
    if domain_profile:
        prof.update(domain_profile)

    is_b = _is_mode_b(bible)
    mode_label = "Mode B (Continuous Oner)" if is_b else "Mode A (Multi-Camera Coverage)"
    proj_title = str(getattr(bible, "project_title", "") or "Commercial Production")

    # Pull existing manifest or scene specs if present
    existing_m = getattr(bible, "master_content_security", None) or getattr(bible, "content_security", None)
    raw_scenes = list(getattr(bible, "scenes", None) or [])

    scene_specs: List[SceneContentSecuritySpec] = []
    if raw_scenes:
        existing_lookup: Dict[int, SceneContentSecuritySpec] = {}
        if existing_m is not None and getattr(existing_m, "scene_specs", None):
            for s in existing_m.scene_specs:
                existing_lookup[int(s.scene_index)] = s

        headcount = _extract_bible_onset_headcount(bible, int(prof.get("total_onset_headcount", 25)))
        prof_copy = dict(prof)
        prof_copy["total_onset_headcount"] = headcount
        prof_copy["nda_signed_count"] = headcount
        prof_copy["faraday_sealed_count"] = headcount

        for idx, sc in enumerate(raw_scenes, start=1):
            s_idx = int(getattr(sc, "scene_index", idx) or idx)
            sc_spec = getattr(sc, "content_security_spec", None)

            if sc_spec is not None:
                evaluated_spec = evaluate_scene_content_security(
                    sc_spec.model_copy(deep=True), is_mode_b=is_b, bible=bible
                )
            elif s_idx in existing_lookup:
                evaluated_spec = evaluate_scene_content_security(
                    existing_lookup[s_idx].model_copy(deep=True), is_mode_b=is_b, bible=bible
                )
            else:
                evaluated_spec = evaluate_scene_content_security(
                    s_idx,
                    is_mode_b=is_b,
                    bible=bible,
                    **prof_copy,
                )
            try:
                sc.content_security_spec = evaluated_spec
            except Exception:
                pass
            scene_specs.append(evaluated_spec)

    elif existing_m is not None and getattr(existing_m, "scene_specs", None):
        for s in existing_m.scene_specs:
            scene_specs.append(evaluate_scene_content_security(s.model_copy(deep=True), is_mode_b=is_b, bible=bible))

    else:
        # BOTH bible.scenes and existing_m.scene_specs are empty: FAIL CLOSED!
        token_seed = f"{proj_title}|{dom}|{mode_label}|0|EMPTY"
        token = f"TPN-{hashlib.sha1(token_seed.encode('utf-8')).hexdigest()[:10].upper()}"
        embargo_tier, _ = _parse_security_tier(prof.get("embargo_tier", EmbargoSecurityTierEnum.TIER_2_CREW_NDA))
        violations = ["Empty scene_specs: cannot clear content security manifest without at least one evaluated scene."]
        manifest = MasterContentSecurityManifest(
            content_security_token=token,
            project_title=proj_title,
            domain_archetype=dom,
            storytelling_mode=mode_label,
            embargo_tier=embargo_tier,
            min_tpn_compliance_score=0.0,
            min_sightline_gsd_mm=0.0,
            max_wm_extract_sec=0.0,
            max_vmaf_delta=0.0,
            min_nda_seal_coverage_pct=0.0,
            all_sightlines_cleared=False,
            all_watermarks_cleared=False,
            all_access_controls_cleared=False,
            content_security_cleared=False,
            open_security_holds=1,
            clearance_status=TpnClearanceStatusEnum.REMEDIATION_REQUIRED,
            violations=violations,
            scene_specs=[],
            prompt_token=f"[CONTENT_SECURITY_MASTER: token={token} scenes=0 tier={embargo_tier.value} status=remediation_required]",
        )
        try:
            bible.master_content_security = manifest
        except Exception:
            pass
        return manifest

    # Aggregate metrics
    min_score = min((s.access_control.tpn_compliance_score for s in scene_specs), default=0.0)
    min_gsd = min((s.sightline_spec.hostile_gsd_mm_per_px for s in scene_specs), default=0.0)
    max_wm_sec = max((s.watermark_spec.extraction_window_sec for s in scene_specs), default=0.0)
    max_vmaf = max((s.watermark_spec.perceptual_vmaf_delta for s in scene_specs), default=0.0)
    min_nda_cov = min((s.access_control.nda_seal_coverage_pct for s in scene_specs), default=0.0)

    all_sl = all(s.sightline_spec.sightline_cleared for s in scene_specs)
    all_wm = all(s.watermark_spec.watermark_cleared for s in scene_specs)
    all_acc = all(s.access_control.tpn_compliance_score >= (MODE_B_MIN_TPN_SCORE if is_b else MODE_A_MIN_TPN_SCORE) for s in scene_specs)

    violations: List[str] = []
    open_holds = 0
    statuses = set()
    for s in scene_specs:
        statuses.add(s.clearance_status)
        if s.clearance_status != TpnClearanceStatusEnum.CLEARED:
            open_holds += 1
        violations.extend(s.violations)

    # Determine overall clearance status by hold precedence:
    # TPN_UNENCRYPTED_PROXY_HOLD > EMBARGO_NDA_COVERAGE_HOLD > TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD > REMEDIATION_REQUIRED > CLEARED
    if TpnClearanceStatusEnum.TPN_UNENCRYPTED_PROXY_HOLD in statuses:
        overall_status = TpnClearanceStatusEnum.TPN_UNENCRYPTED_PROXY_HOLD
    elif TpnClearanceStatusEnum.EMBARGO_NDA_COVERAGE_HOLD in statuses:
        overall_status = TpnClearanceStatusEnum.EMBARGO_NDA_COVERAGE_HOLD
    elif TpnClearanceStatusEnum.TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD in statuses:
        overall_status = TpnClearanceStatusEnum.TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD
    elif TpnClearanceStatusEnum.REMEDIATION_REQUIRED in statuses:
        overall_status = TpnClearanceStatusEnum.REMEDIATION_REQUIRED
    else:
        overall_status = TpnClearanceStatusEnum.CLEARED

    cleared = (overall_status == TpnClearanceStatusEnum.CLEARED) and (open_holds == 0) and all_sl and all_wm

    # Deterministic content_security_token: TPN-<SHA1[:10]>
    tok_seed = f"{proj_title}|{dom}|{mode_label}|{len(scene_specs)}|{min_score:.1f}|{min_gsd:.2f}|{max_wm_sec:.2f}|{min_nda_cov:.1f}"
    token = f"TPN-{hashlib.sha1(tok_seed.encode('utf-8')).hexdigest()[:10].upper()}"

    embargo_tier, _ = _parse_security_tier(prof.get("embargo_tier", EmbargoSecurityTierEnum.TIER_2_CREW_NDA))
    if scene_specs:
        embargo_tier, _ = _parse_security_tier(scene_specs[0].access_control.embargo_tier)

    master_prompt_token = (
        f"[CONTENT_SECURITY_MASTER: token={token} scenes={len(scene_specs)} tier={embargo_tier.value} "
        f"min_tpn={min_score:.1f} min_gsd={min_gsd:.2f}mm max_wm={max_wm_sec:.2f}s "
        f"max_vmaf={max_vmaf:.3f} nda={min_nda_cov:.1f}% status={overall_status.value}]"
    )

    manifest = MasterContentSecurityManifest(
        content_security_token=token,
        project_title=proj_title,
        domain_archetype=dom,
        storytelling_mode=mode_label,
        embargo_tier=embargo_tier,
        min_tpn_compliance_score=round(min_score, 2),
        min_sightline_gsd_mm=round(min_gsd, 4),
        max_wm_extract_sec=round(max_wm_sec, 4),
        max_vmaf_delta=round(max_vmaf, 4),
        min_nda_seal_coverage_pct=round(min_nda_cov, 4),
        all_sightlines_cleared=all_sl,
        all_watermarks_cleared=all_wm,
        all_access_controls_cleared=all_acc,
        content_security_cleared=cleared,
        open_security_holds=open_holds,
        clearance_status=overall_status,
        violations=violations,
        scene_specs=scene_specs,
        prompt_token=master_prompt_token,
    )

    # Attach to bible if mutable
    try:
        setattr(bible, "master_content_security", manifest)
    except Exception:
        pass

    return manifest


synthesize_content_security_manifest = compile_content_security_manifest


# ---------------------------------------------------------------------------
# Telemetry
# ---------------------------------------------------------------------------
def get_content_security_telemetry_metrics(
    manifest: MasterContentSecurityManifest,
) -> Dict[str, Any]:
    """Returns exactly the 8 safe telemetry keys for MPA TPN content security."""
    tier_val = getattr(manifest.embargo_tier, "value", str(manifest.embargo_tier))
    return {
        "content_security_token": str(manifest.content_security_token or ""),
        "tpn_compliance_score": float(manifest.min_tpn_compliance_score),
        "tpn_embargo_tier": str(tier_val),
        "tpn_min_sightline_gsd_mm": float(manifest.min_sightline_gsd_mm),
        "tpn_max_wm_extract_sec": float(manifest.max_wm_extract_sec),
        "tpn_max_vmaf_delta": float(manifest.max_vmaf_delta),
        "tpn_nda_seal_coverage_pct": float(manifest.min_nda_seal_coverage_pct),
        "content_security_cleared": bool(manifest.content_security_cleared),
    }


# ---------------------------------------------------------------------------
# Artifact Compilers (JSON, CSV, Markdown)
# ---------------------------------------------------------------------------
def _resolve_manifest(
    bible_or_manifest: Union[MasterProductionBible, MasterContentSecurityManifest],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterContentSecurityManifest] = None,
) -> MasterContentSecurityManifest:
    if manifest is not None:
        return manifest
    if isinstance(bible_or_manifest, MasterContentSecurityManifest):
        return bible_or_manifest
    existing = getattr(bible_or_manifest, "master_content_security", None) or getattr(
        bible_or_manifest, "content_security", None
    )
    if existing is not None and isinstance(existing, MasterContentSecurityManifest):
        return existing
    return compile_content_security_manifest(bible_or_manifest, domain_profile=domain_profile)


def compile_content_security_json(
    bible_or_manifest: Union[MasterProductionBible, MasterContentSecurityManifest],
    manifest: Optional[MasterContentSecurityManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles indented JSON manifest for content_security_tpn_manifest.json."""
    m = _resolve_manifest(bible_or_manifest, domain_profile=domain_profile, manifest=manifest)
    data = m.model_dump(mode="json")
    return json.dumps(data, indent=2)


def compile_tpn_access_nda_seal_ledger_csv(
    bible_or_manifest: Union[MasterProductionBible, MasterContentSecurityManifest],
    manifest: Optional[MasterContentSecurityManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles CSV audit ledger for TPN access control, signed NDAs, and Faraday pouch custody."""
    m = _resolve_manifest(bible_or_manifest, domain_profile=domain_profile, manifest=manifest)
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")

    writer.writerow(
        [
            "Scene",
            "Embargo Tier",
            "Asset Codename",
            "Custody Tag",
            "Headcount",
            "NDA Signed",
            "Faraday Sealed",
            "Coverage (%)",
            "Air Gap VLAN",
            "AES-256 GCM",
            "FIPS 140-3",
            "Public Link",
            "TPN Score",
            "Clearance Status",
        ]
    )

    for sc in m.scene_specs:
        acc = sc.access_control
        writer.writerow(
            [
                sc.scene_index,
                neutralize_csv_cell(acc.embargo_tier.value),
                neutralize_csv_cell(acc.asset_codename),
                neutralize_csv_cell(acc.prototype_custody_tag),
                acc.total_onset_headcount,
                acc.nda_signed_count,
                acc.faraday_sealed_count,
                f"{acc.nda_seal_coverage_pct:.1f}",
                neutralize_csv_cell(str(acc.air_gapped_vlan)),
                neutralize_csv_cell(str(acc.aes256_gcm_enabled)),
                neutralize_csv_cell(str(acc.fips_140_3_validated)),
                neutralize_csv_cell(str(acc.unauthenticated_public_link)),
                f"{acc.tpn_compliance_score:.1f}",
                neutralize_csv_cell(sc.clearance_status.value),
            ]
        )

    return output.getvalue()


def compile_forensic_watermark_sightline_audit_csv(
    bible_or_manifest: Union[MasterProductionBible, MasterContentSecurityManifest],
    manifest: Optional[MasterContentSecurityManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles CSV audit for forensic watermarking parameters and optical sightline hoarding geometry."""
    m = _resolve_manifest(bible_or_manifest, domain_profile=domain_profile, manifest=manifest)
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")

    writer.writerow(
        [
            "Scene",
            "Indoor Blackout",
            "Standoff Dist (m)",
            "Focal Length (mm)",
            "Pixel Pitch (um)",
            "Hostile GSD (mm/px)",
            "Vantage Height (m)",
            "Hero Height (m)",
            "Barrier Offset (m)",
            "Provided Hoarding (m)",
            "Required Hoarding (m)",
            "Sightline Cleared",
            "WM Method",
            "Payload Bits",
            "Spread Factor",
            "FPS",
            "Bits/Frame",
            "Extract Window (s)",
            "VMAF Delta",
            "Watermark Cleared",
            "Clearance Status",
        ]
    )

    for sc in m.scene_specs:
        sl = sc.sightline_spec
        wm = sc.watermark_spec
        writer.writerow(
            [
                sc.scene_index,
                neutralize_csv_cell(str(sl.indoor_blackout_stage)),
                f"{sl.standoff_distance_m:.1f}",
                f"{sl.threat_focal_length_mm:.1f}",
                f"{sl.sensor_pixel_pitch_um:.2f}",
                f"{sl.hostile_gsd_mm_per_px:.4f}",
                f"{sl.vantage_height_m:.2f}",
                f"{sl.hero_asset_height_m:.2f}",
                f"{sl.barrier_offset_m:.2f}",
                f"{sl.provided_hoarding_height_m:.2f}",
                f"{sl.required_hoarding_height_m:.2f}",
                neutralize_csv_cell(str(sl.sightline_cleared)),
                neutralize_csv_cell(wm.watermark_method.value),
                wm.payload_bits,
                f"{wm.spread_factor:.1f}",
                f"{wm.frame_rate_fps:.1f}",
                f"{wm.bits_per_frame:.1f}",
                f"{wm.extraction_window_sec:.2f}",
                f"{wm.perceptual_vmaf_delta:.3f}",
                neutralize_csv_cell(str(wm.watermark_cleared)),
                neutralize_csv_cell(sc.clearance_status.value),
            ]
        )

    return output.getvalue()


def compile_mpa_tpn_security_brief_md(
    bible_or_manifest: Union[MasterProductionBible, MasterContentSecurityManifest],
    manifest: Optional[MasterContentSecurityManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles executive MPA TPN Content Security & Prototype Embargo Brief Markdown."""
    m = _resolve_manifest(bible_or_manifest, domain_profile=domain_profile, manifest=manifest)
    lines: List[str] = [
        f"# MPA TPN Content Security & Prototype Embargo Executive Brief",
        f"**Project**: {m.project_title or 'Untitled Commercial Production'}",
        f"**Security Token**: `{m.content_security_token}` | **Domain Archetype**: `{m.domain_archetype}`",
        f"**Storytelling Mode**: `{m.storytelling_mode}` | **Embargo Tier**: `{m.embargo_tier.value}`",
        "",
        "## Executive Content Security & Physical Perimeter KPI Summary",
        f"- **Min TPN Compliance Score**: `{m.min_tpn_compliance_score:.1f} / 100.0` (Mode A >= `{MODE_A_MIN_TPN_SCORE:.1f}`, Mode B >= `{MODE_B_MIN_TPN_SCORE:.1f}`)",
        f"- **Min Telephoto Sightline GSD**: `{m.min_sightline_gsd_mm:.2f} mm/px` (Mode A >= `{MODE_A_MIN_SIGHTLINE_GSD_MM:.1f} mm/px`, Mode B >= `{MODE_B_MIN_SIGHTLINE_GSD_MM:.1f} mm/px`)",
        f"- **Max Watermark Extraction Window**: `{m.max_wm_extract_sec:.2f} s` (Ceiling <= `{MAX_WM_EXTRACT_WINDOW_SEC:.1f} s` / scene duration)",
        f"- **Max Perceptual VMAF Delta**: `{m.max_vmaf_delta:.3f}` (Mode A <= `{MODE_A_MAX_VMAF_DELTA:.2f}`, Mode B <= `{MODE_B_MAX_VMAF_DELTA:.2f}`)",
        f"- **Min NDA & Faraday Pouch Coverage**: `{m.min_nda_seal_coverage_pct:.1f}%` (Tier 3/4 requires 100.0%)",
        f"- **Physical Sightlines Cleared**: `{m.all_sightlines_cleared}` | **Forensic Watermarks Cleared**: `{m.all_watermarks_cleared}`",
        f"- **Overall Content Security Cleared**: `{m.content_security_cleared}` (Open Holds: `{m.open_security_holds}`, Status: `{m.clearance_status.value}`)",
        "",
        "## Scene-by-Scene Perimeter, Forensic & TPN Audit Ledger",
        "| Scene | Tier | GSD (mm/px) | Hoarding (Prov/Req) | Sightline | Watermark | Extract (s) | VMAF Δ | TPN Score | NDA Seal | Status |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]

    for sc in m.scene_specs:
        sl = sc.sightline_spec
        wm = sc.watermark_spec
        acc = sc.access_control
        hoard_str = "Blackout Stage" if sl.indoor_blackout_stage else f"{sl.provided_hoarding_height_m:.1f}m / {sl.required_hoarding_height_m:.1f}m"
        lines.append(
            f"| S{sc.scene_index:02d} | `{acc.embargo_tier.value}` | `{sl.hostile_gsd_mm_per_px:.2f}` | "
            f"`{hoard_str}` | `{sl.sightline_cleared}` | `{wm.watermark_method.value}` | "
            f"`{wm.extraction_window_sec:.2f}` | `{wm.perceptual_vmaf_delta:.3f}` | "
            f"`{acc.tpn_compliance_score:.1f}` | `{acc.nda_seal_coverage_pct:.1f}%` | "
            f"`{sc.clearance_status.value}` |"
        )

    if m.violations:
        lines.extend(["", "## Content Security & Embargo Violations (Fail-Closed)"])
        for v in m.violations:
            lines.append(f"- {v}")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Bundle Exporters
# ---------------------------------------------------------------------------
def _resolve_export_path(output_dir: Union[str, Path], default_filename: str) -> Path:
    p = Path(output_dir)
    if p.suffix.lower() in (".json", ".csv", ".md") and not p.is_dir():
        p.parent.mkdir(parents=True, exist_ok=True)
        return p
    p.mkdir(parents=True, exist_ok=True)
    return p / default_filename


def export_content_security_json(
    bible_or_manifest: Union[MasterProductionBible, MasterContentSecurityManifest],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterContentSecurityManifest] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "content_security_tpn_manifest.json")
    path.write_text(
        compile_content_security_json(bible_or_manifest, manifest=manifest, domain_profile=domain_profile),
        encoding="utf-8",
    )
    return path


export_content_security_manifest_json = export_content_security_json


def export_tpn_access_nda_seal_ledger_csv(
    bible_or_manifest: Union[MasterProductionBible, MasterContentSecurityManifest],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterContentSecurityManifest] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "tpn_access_nda_seal_ledger.csv")
    path.write_text(
        compile_tpn_access_nda_seal_ledger_csv(bible_or_manifest, manifest=manifest, domain_profile=domain_profile),
        encoding="utf-8",
    )
    return path


def export_forensic_watermark_sightline_audit_csv(
    bible_or_manifest: Union[MasterProductionBible, MasterContentSecurityManifest],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterContentSecurityManifest] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "forensic_watermark_sightline_audit.csv")
    path.write_text(
        compile_forensic_watermark_sightline_audit_csv(bible_or_manifest, manifest=manifest, domain_profile=domain_profile),
        encoding="utf-8",
    )
    return path


def export_mpa_tpn_security_brief_md(
    bible_or_manifest: Union[MasterProductionBible, MasterContentSecurityManifest],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterContentSecurityManifest] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "mpa_tpn_security_brief.md")
    path.write_text(
        compile_mpa_tpn_security_brief_md(bible_or_manifest, manifest=manifest, domain_profile=domain_profile),
        encoding="utf-8",
    )
    return path


def export_content_security_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterContentSecurityManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    """Exports all 4 PM-FEAT-076 MPA TPN Content Security & Embargo artifacts to output_dir."""
    m = _resolve_manifest(bible, manifest=manifest, domain_profile=domain_profile)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    return {
        "content_security_tpn_manifest_json": str(
            export_content_security_json(bible, out / "content_security_tpn_manifest.json", manifest=m)
        ),
        "tpn_access_nda_seal_ledger_csv": str(
            export_tpn_access_nda_seal_ledger_csv(bible, out / "tpn_access_nda_seal_ledger.csv", manifest=m)
        ),
        "forensic_watermark_sightline_audit_csv": str(
            export_forensic_watermark_sightline_audit_csv(
                bible, out / "forensic_watermark_sightline_audit.csv", manifest=m
            )
        ),
        "mpa_tpn_security_brief_md": str(
            export_mpa_tpn_security_brief_md(bible, out / "mpa_tpn_security_brief.md", manifest=m)
        ),
    }


__all__ = [
    "MODE_A_MIN_SIGHTLINE_GSD_MM",
    "MODE_B_MIN_SIGHTLINE_GSD_MM",
    "HOARDING_SAFETY_MARGIN_M",
    "MAX_WM_EXTRACT_WINDOW_SEC",
    "MODE_A_MAX_VMAF_DELTA",
    "MODE_B_MAX_VMAF_DELTA",
    "MODE_A_MIN_TPN_SCORE",
    "MODE_B_MIN_TPN_SCORE",
    "HIGH_EMBARGO_TIERS",
    "EmbargoSecurityTierEnum",
    "WatermarkMethodEnum",
    "TpnClearanceStatusEnum",
    "OpticalSightlineSpec",
    "ForensicWatermarkSpec",
    "TpnAccessControlSpec",
    "SceneContentSecuritySpec",
    "MasterContentSecurityManifest",
    "compute_telephoto_gsd_mm_per_px",
    "compute_required_hoarding_height_m",
    "compute_watermark_extraction_sec",
    "compute_nda_seal_coverage_pct",
    "compute_tpn_compliance_score",
    "evaluate_scene_content_security",
    "audit_content_security_scene",
    "heal_content_security_spec",
    "get_domain_content_security_profile",
    "compile_content_security_manifest",
    "synthesize_content_security_manifest",
    "get_content_security_telemetry_metrics",
    "compile_content_security_json",
    "compile_tpn_access_nda_seal_ledger_csv",
    "compile_forensic_watermark_sightline_audit_csv",
    "compile_mpa_tpn_security_brief_md",
    "export_content_security_json",
    "export_content_security_manifest_json",
    "export_tpn_access_nda_seal_ledger_csv",
    "export_forensic_watermark_sightline_audit_csv",
    "export_mpa_tpn_security_brief_md",
    "export_content_security_bundle",
]
