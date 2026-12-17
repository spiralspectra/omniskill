"""PM-FEAT-078: OpenColorIO OCIO v2.4 ACES 2.0 Pipeline, IDT Matrix Conditioning, Spectral Metamerism & AP1 Gamut Engine.

Deterministic fail-closed cinema color-science and OpenColorIO v2.4 ACES 2.0 pipeline engine:
1. Camera IDT 3x3 Color Matrix Conditioning & White-Point Neutrality:
   - Exact 3x3 determinant, adjugate inverse, normalized Frobenius condition number (1/3 * ||M||_F * ||M^-1||_F),
     and D60/D65 achromatic white-point neutrality error max_i(|sum_j(M_ij) - 1.0|).
   - Non-healable hard hold: OCIO_SINGULAR_IDT_MATRIX_HOLD (|det| < 0.05 or malformed/non-finite matrix).
2. Spectral Metamerism & Lighting CRI/SSI/TLCI Colorimetric Fidelity:
   - Mixed-CCT and mixed-camera-vendor metamerism penalty model:
     delta_cct = 2.5 * |key_cct - fill_cct| / 1000.0; delta_cam = 3.0 if mixed vendors without matched IDT LUT.
   - Non-healable hard hold: SPECTRAL_METAMERISM_HOLD (SSI_eff < 60.0 or TLCI_eff < 70.0).
3. ACEScg AP1 Gamut Excursion & Reference Gamut Compression (RGC):
   - Achromatic distance d_c = (max(RGB) - c) / max(RGB) normalized against ACES RGC limits (1.147, 1.164, 1.264).
   - Non-healable hard hold: AP1_GAMUT_CLIP_HOLD (excursion_ratio > 1.15 OR negative AP1 channel with RGC disabled
     and raw_passthrough_locked=True).
4. Codec Bit-Depth Quantization (Code Values per Stop) & OCIO v2.4 YAML Config Synthesis:
   - 16-bit half-float EXR -> 1024.0 CV/stop; integer log codecs -> (2^bit_depth * 0.72) / dynamic_range_stops.
   - Non-healable hard hold: BIT_DEPTH_QUANTIZATION_HOLD (bit_depth <= 8 or cv_per_stop < 32.0).
   - YAML-injection-hardened OCIO v2.4 configuration (aces_pipeline_config.ocio) and formula-neutralized CSV/MD exports.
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
    CameraIdtSpaceEnum,
    GamutQuantizationSpec,
    IdtMatrixSpec,
    MasterOcioAcesManifest,
    MasterProductionBible,
    OcioClearanceStatusEnum,
    OdtDisplayTargetEnum,
    SceneOcioAcesSpec,
    SpectralMetamerismSpec,
    StorytellingMode,
    neutralize_csv_cell,
)

# ---------------------------------------------------------------------------
# Strict OCIO v2.4 / ACES 2.0 Color Science Constants
# ---------------------------------------------------------------------------
OCIO_PROFILE_VERSION: str = "2.4"
ACES_VERSION: str = "2.0"
DEFAULT_WORKING_SPACE: str = "ACEScg"

# ACES Reference Gamut Compression (RGC) cyan/magenta/yellow distance limits
ACES_RGC_LIMITS: Tuple[float, float, float] = (1.147, 1.164, 1.264)

# Non-healable hard hold ceilings
SINGULAR_IDT_DET_FLOOR: float = 0.05
HARD_MIN_SSI_EFFECTIVE: float = 60.0
HARD_MIN_TLCI_EFFECTIVE: float = 70.0
HARD_MAX_AP1_EXCURSION: float = 1.15
HARD_MIN_CODEC_BIT_DEPTH: int = 9  # <= 8 triggers BIT_DEPTH_QUANTIZATION_HOLD
HARD_MIN_CV_PER_STOP: float = 32.0

# Mode A vs Mode B operational ceilings
MODE_A_MAX_IDT_COND: float = 4.5
MODE_B_MAX_IDT_COND: float = 3.5
MODE_A_MAX_WP_ERR: float = 0.010
MODE_B_MAX_WP_ERR: float = 0.005
MODE_A_MIN_SSI: float = 75.0
MODE_B_MIN_SSI: float = 82.0
MODE_A_MIN_TLCI: float = 85.0
MODE_B_MIN_TLCI: float = 90.0
MODE_A_MAX_AP1_EXCURSION: float = 1.00
MODE_B_MAX_AP1_EXCURSION: float = 0.92
MODE_A_MIN_CV_PER_STOP: float = 64.0
MODE_B_MIN_CV_PER_STOP: float = 128.0

_MODE_A_EXACT = frozenset({"A", "MODE_A", "MODE A", "MONTAGE", "STANDARD", "MULTI_CAMERA", "MULTI-CAMERA"})
_MODE_B_RE = re.compile(
    r"\bMODE[\s_-]*B\b|\bONER\b|\bOWNER\b|\bCONTINUOUS\b|\bHYBRID\b|\bEXTENSION\b",
    re.IGNORECASE,
)

# Calibrated row-normalized 3x3 Camera-to-ACEScg (AP1) IDT matrices
CAMERA_IDT_MATRICES: Dict[str, List[List[float]]] = {
    CameraIdtSpaceEnum.ARRI_LOGC4_AWG4.value: [
        [0.8589, 0.1072, 0.0339],
        [0.0474, 0.9038, 0.0488],
        [0.0149, 0.0721, 0.9130],
    ],
    CameraIdtSpaceEnum.SONY_SLOG3_SGAMUT3CINE.value: [
        [0.8412, 0.1284, 0.0304],
        [0.0428, 0.9126, 0.0446],
        [0.0085, 0.0891, 0.9024],
    ],
    CameraIdtSpaceEnum.RED_LOG3G10_RWG.value: [
        [0.9124, 0.0681, 0.0195],
        [0.0312, 0.9284, 0.0404],
        [0.0106, 0.0594, 0.9300],
    ],
    CameraIdtSpaceEnum.ACESCCT_AP1.value: [
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
    ],
    CameraIdtSpaceEnum.ACESCG_EXR_16F.value: [
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
    ],
}

NON_HEALABLE_HOLD_CODES = frozenset(
    {
        "OCIO_SINGULAR_IDT_MATRIX_HOLD",
        "SPECTRAL_METAMERISM_HOLD",
        "AP1_GAMUT_CLIP_HOLD",
        "BIT_DEPTH_QUANTIZATION_HOLD",
    }
)

# YAML injection sanitization regexes (strips control chars, YAML directives/flow/env-var tokens)
_YAML_CTRL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")
_YAML_UNSAFE_CHARS_RE = re.compile(r"[:#\{\}\[\]!&\*%@`\|>'\"\\,\?~\$]")
_YAML_WHITESPACE_RE = re.compile(r"\s+")


# ---------------------------------------------------------------------------
# Fail-Closed Primitive Parsers & Safe YAML Sanitizer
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


def _parse_strict_bool(
    val: Any,
    default: bool = False,
    default_on_invalid: Optional[bool] = None,
) -> bool:
    """Fail-closed strict boolean parser supporting explicit fail-closed default_on_invalid."""
    invalid_ret = default if default_on_invalid is None else default_on_invalid
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        if not math.isfinite(val):
            return invalid_ret
        if val == 1:
            return True
        if val == 0:
            return False
        return invalid_ret
    if isinstance(val, str):
        norm = val.strip().lower()
        if norm in ("true", "1", "yes", "on"):
            return True
        if norm in ("false", "0", "no", "off"):
            return False
        return invalid_ret
    return invalid_ret


def _resolve_domain_str(domain_or_bible: Any) -> str:
    if domain_or_bible is None:
        return "tech_hardware"
    if isinstance(domain_or_bible, str):
        s = domain_or_bible.strip().lower()
        return "tech_hardware" if s in ("", "general") else s
    domain = getattr(domain_or_bible, "domain_archetype", None) or "tech_hardware"
    s = (domain.value if hasattr(domain, "value") else str(domain)).strip().lower()
    return "tech_hardware" if s in ("", "general") else s


def normalize_storytelling_mode(bible_or_mode: Any) -> str:
    """Normalizes storytelling mode to 'A' or 'B' (fail-closed to 'B' on ambiguous/hybrid/oner modes)."""
    if bible_or_mode is None:
        return "A"
    if isinstance(bible_or_mode, bool):
        return "B"
    mode = getattr(bible_or_mode, "storytelling_mode", bible_or_mode)
    if mode is None:
        return "A"
    if isinstance(mode, bool):
        return "B"
    if mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
        return "B"
    if mode == StorytellingMode.MODE_A_PARALLEL_CUT:
        return "A"
    raw_val = getattr(mode, "value", mode)
    if not isinstance(raw_val, str):
        return "B"
    mode_str = raw_val.strip().upper()
    if not mode_str:
        return "A"
    if _MODE_B_RE.search(mode_str) or mode_str in ("B", "MODE_B", "MODE B", "HYBRID", "ONER", "OWNER", "CONTINUOUS"):
        return "B"
    if mode_str in _MODE_A_EXACT or mode_str.startswith("MODE A") or mode_str.startswith("MODE_A"):
        return "A"
    return "B"


def _parse_camera_idt_space(val: Any) -> Tuple[Optional[CameraIdtSpaceEnum], bool]:
    if isinstance(val, CameraIdtSpaceEnum):
        return val, True
    if isinstance(val, str):
        norm = val.strip().lower()
        for item in CameraIdtSpaceEnum:
            if item.value == norm or item.name.lower() == norm:
                return item, True
    return None, False


def _parse_odt_display_target(val: Any) -> Tuple[Optional[OdtDisplayTargetEnum], bool]:
    if isinstance(val, OdtDisplayTargetEnum):
        return val, True
    if isinstance(val, str):
        norm = val.strip().lower()
        for item in OdtDisplayTargetEnum:
            if item.value == norm or item.name.lower() == norm:
                return item, True
    return None, False


def sanitize_ocio_yaml_string(value: Any, fallback: str = "unnamed") -> str:
    """Strips control chars, newlines, and YAML injection syntax to guarantee safe OCIO v2.4 YAML scalars."""
    if value is None:
        return fallback
    s = str(value)
    s = _YAML_CTRL_RE.sub(" ", s)
    s = s.replace("---", " ").replace("...", " ")
    s = _YAML_UNSAFE_CHARS_RE.sub(" ", s)
    s = _YAML_WHITESPACE_RE.sub(" ", s).strip()
    if not s:
        return fallback
    # Cap length to prevent abuse in generated OCIO config comments/descriptions
    return s[:96]


# ---------------------------------------------------------------------------
# Pure Fail-Closed Color Science Math Functions
# ---------------------------------------------------------------------------
def _compute_idt_matrix_metrics_raw(matrix_3x3: Any) -> Tuple[float, float, float, bool]:
    """Computes unrounded (det, condition_number, white_point_neutrality_err, ok)."""
    if not isinstance(matrix_3x3, (list, tuple)) or len(matrix_3x3) != 3:
        return 0.0, 999.0, 99.0, False
    m: List[List[float]] = []
    for row in matrix_3x3:
        if not isinstance(row, (list, tuple)) or len(row) != 3:
            return 0.0, 999.0, 99.0, False
        parsed_row: List[float] = []
        for cell in row:
            v, ok = _safe_finite_float(cell)
            if not ok:
                return 0.0, 999.0, 99.0, False
            parsed_row.append(v)
        m.append(parsed_row)

    try:
        # Cofactors of row 0
        c00 = m[1][1] * m[2][2] - m[1][2] * m[2][1]
        c01 = -(m[1][0] * m[2][2] - m[1][2] * m[2][0])
        c02 = m[1][0] * m[2][1] - m[1][1] * m[2][0]

        det = m[0][0] * c00 + m[0][1] * c01 + m[0][2] * c02
        if not math.isfinite(det) or det < SINGULAR_IDT_DET_FLOOR:
            if not math.isfinite(det) or abs(det) < 1e-12:
                return 0.0, 999.0, 99.0, False
            # Reject negative-determinant reflection / handedness-inverting and near-singular matrices fail-closed
            return det, 999.0, 99.0, False

        # Remaining cofactors
        c10 = -(m[0][1] * m[2][2] - m[0][2] * m[2][1])
        c11 = m[0][0] * m[2][2] - m[0][2] * m[2][0]
        c12 = -(m[0][0] * m[2][1] - m[0][1] * m[2][0])

        c20 = m[0][1] * m[1][2] - m[0][2] * m[1][1]
        c21 = -(m[0][0] * m[1][2] - m[0][2] * m[1][0])
        c22 = m[0][0] * m[1][1] - m[0][1] * m[1][0]

        # Adjugate inverse = transpose(cofactor) / det
        inv = [
            [c00 / det, c10 / det, c20 / det],
            [c01 / det, c11 / det, c21 / det],
            [c02 / det, c12 / det, c22 / det],
        ]

        frob_m = math.sqrt(sum(m[i][j] * m[i][j] for i in range(3) for j in range(3)))
        frob_inv = math.sqrt(sum(inv[i][j] * inv[i][j] for i in range(3) for j in range(3)))
        cond = (1.0 / 3.0) * frob_m * frob_inv
        wp_err = max(abs(sum(row) - 1.0) for row in m)

        if not (math.isfinite(cond) and math.isfinite(wp_err)):
            return 0.0, 999.0, 99.0, False
        return det, cond, wp_err, True
    except Exception:
        return 0.0, 999.0, 99.0, False


def compute_idt_matrix_metrics(matrix_3x3: Any) -> Tuple[float, float, float]:
    """Computes (determinant, normalized_frobenius_condition_number, white_point_neutrality_err).

    Normalized Frobenius condition number is (1/3) * ||M||_F * ||M^-1||_F (exact 1.0 for I_3).
    Fails closed to (0.0, 999.0, 99.0) on malformed, non-finite, or singular (|det| < 1e-12) matrices.
    """
    det, cond, wp_err, ok = _compute_idt_matrix_metrics_raw(matrix_3x3)
    if not ok:
        return 0.0, 999.0, 99.0
    return round(det, 6), round(cond, 4), round(wp_err, 6)


def _compute_spectral_metamerism_raw(
    ssi_base: Any,
    tlci_base: Any,
    key_cct_k: Any,
    fill_cct_k: Any,
    mixed_camera_vendors: Any = False,
    matched_idt_lut_applied: Any = True,
) -> Tuple[float, float, bool]:
    ssi_b, ok_ssi = _safe_finite_float(ssi_base)
    tlci_b, ok_tlci = _safe_finite_float(tlci_base)
    key_k, ok_key = _safe_finite_float(key_cct_k)
    fill_k, ok_fill = _safe_finite_float(fill_cct_k)
    if not (ok_ssi and ok_tlci and ok_key and ok_fill):
        return 0.0, 0.0, False
    if ssi_b < 0.0 or ssi_b > 100.0 or tlci_b < 0.0 or tlci_b > 100.0:
        return 0.0, 0.0, False
    if key_k <= 0.0 or key_k > 50000.0 or fill_k <= 0.0 or fill_k > 50000.0:
        return 0.0, 0.0, False

    if isinstance(mixed_camera_vendors, bool):
        mixed = mixed_camera_vendors
    elif isinstance(mixed_camera_vendors, str) and mixed_camera_vendors.strip().lower() in (
        "true",
        "false",
        "1",
        "0",
        "yes",
        "no",
    ):
        mixed = _parse_strict_bool(mixed_camera_vendors)
    else:
        return 0.0, 0.0, False

    if isinstance(matched_idt_lut_applied, bool):
        matched = matched_idt_lut_applied
    elif isinstance(matched_idt_lut_applied, str) and matched_idt_lut_applied.strip().lower() in (
        "true",
        "false",
        "1",
        "0",
        "yes",
        "no",
    ):
        matched = _parse_strict_bool(matched_idt_lut_applied)
    else:
        return 0.0, 0.0, False

    delta_cct = 2.5 * abs(key_k - fill_k) / 1000.0
    delta_cam = 3.0 if (mixed and not matched) else 0.0
    ssi_eff = max(0.0, min(100.0, ssi_b - delta_cct - delta_cam))
    tlci_eff = max(0.0, min(100.0, tlci_b - delta_cct - delta_cam))
    return ssi_eff, tlci_eff, True


def compute_spectral_metamerism_scores(
    ssi_base: Any,
    tlci_base: Any,
    key_cct_k: Any,
    fill_cct_k: Any,
    mixed_camera_vendors: Any = False,
    matched_idt_lut_applied: Any = True,
) -> Tuple[float, float]:
    """Computes effective (ssi_effective, tlci_effective) accounting for CCT mismatch and camera metamerism.

    Fails closed to (0.0, 0.0) on invalid, non-finite, or out-of-range parameters.
    """
    ssi_eff, tlci_eff, ok = _compute_spectral_metamerism_raw(
        ssi_base, tlci_base, key_cct_k, fill_cct_k, mixed_camera_vendors, matched_idt_lut_applied
    )
    if not ok:
        return 0.0, 0.0
    return round(ssi_eff, 2), round(tlci_eff, 2)


def _compute_ap1_gamut_excursion_raw(peak_ap1_rgb: Any) -> Tuple[float, bool, bool]:
    """Computes unrounded (excursion_ratio, has_negative_channel, ok)."""
    if not isinstance(peak_ap1_rgb, (list, tuple)) or len(peak_ap1_rgb) != 3:
        return 99.0, True, False
    rgb: List[float] = []
    for c in peak_ap1_rgb:
        v, ok = _safe_finite_float(c)
        if not ok:
            return 99.0, True, False
        rgb.append(v)

    achromatic = max(rgb)
    if achromatic <= 0.0 or not math.isfinite(achromatic):
        return 99.0, True, False

    d_r = (achromatic - rgb[0]) / achromatic
    d_g = (achromatic - rgb[1]) / achromatic
    d_b = (achromatic - rgb[2]) / achromatic
    excursion = max(
        d_r / ACES_RGC_LIMITS[0],
        d_g / ACES_RGC_LIMITS[1],
        d_b / ACES_RGC_LIMITS[2],
    )
    has_neg = any(c < 0.0 for c in rgb)
    if not math.isfinite(excursion):
        return 99.0, True, False
    return excursion, has_neg, True


def compute_ap1_gamut_excursion(peak_ap1_rgb: Any) -> Tuple[float, bool]:
    """Computes ACEScg AP1 gamut excursion ratio relative to RGC limits (1.147, 1.164, 1.264) and negative channel flag.

    Fails closed to (99.0, True) on malformed, non-finite, or non-positive peak RGB triplets.
    """
    excursion, has_neg, ok = _compute_ap1_gamut_excursion_raw(peak_ap1_rgb)
    if not ok:
        return 99.0, True
    return round(excursion, 4), has_neg


def _compute_cv_per_stop_raw(
    codec_bit_depth: Any,
    dynamic_range_stops: Any,
    is_half_float_exr: Any = False,
) -> Tuple[float, bool]:
    bd, ok_bd = _safe_int(codec_bit_depth, min_val=1, max_val=32)
    dr, ok_dr = _safe_finite_float(dynamic_range_stops)
    if not (ok_bd and ok_dr) or dr <= 0.0 or dr > 64.0:
        return 0.0, False
    if isinstance(is_half_float_exr, bool):
        exr = is_half_float_exr
    elif isinstance(is_half_float_exr, str) and is_half_float_exr.strip().lower() in (
        "true",
        "false",
        "1",
        "0",
        "yes",
        "no",
    ):
        exr = _parse_strict_bool(is_half_float_exr)
    else:
        return 0.0, False

    if exr and bd >= 16:
        return 1024.0, True
    cv = ((2.0 ** bd) * 0.72) / dr
    if not math.isfinite(cv) or cv <= 0.0:
        return 0.0, False
    return cv, True


def compute_cv_per_stop(
    codec_bit_depth: Any,
    dynamic_range_stops: Any,
    is_half_float_exr: Any = False,
) -> float:
    """Computes effective code values per photographic stop.

    16-bit half-float EXR returns 1024.0 CV/stop. Integer log codecs return (2^bit_depth * 0.72) / DR.
    Fails closed to 0.0 on invalid, non-finite, or non-positive inputs.
    """
    cv, ok = _compute_cv_per_stop_raw(codec_bit_depth, dynamic_range_stops, is_half_float_exr)
    if not ok:
        return 0.0
    return round(cv, 2)


# ---------------------------------------------------------------------------
# Prompt Token Builder
# ---------------------------------------------------------------------------
def build_ocio_aces_prompt_token(
    spec_or_manifest: Union[SceneOcioAcesSpec, MasterOcioAcesManifest, None],
) -> str:
    """Formats deterministic prompt token for a SceneOcioAcesSpec or MasterOcioAcesManifest."""
    if spec_or_manifest is None:
        return "[OCIO_ACES: unconfigured]"
    if isinstance(spec_or_manifest, MasterOcioAcesManifest):
        m = spec_or_manifest
        st_val = m.clearance_status.value if hasattr(m.clearance_status, "value") else str(m.clearance_status)
        if not m.scenes:
            rgc_master = "N/A"
        else:
            rgc_flags = [
                _parse_strict_bool(s.gamut.rgc_enabled, default=False, default_on_invalid=False)
                for s in m.scenes
            ]
            if all(rgc_flags):
                rgc_master = "ON"
            elif not any(rgc_flags):
                rgc_master = "OFF"
            else:
                rgc_master = "PARTIAL"
        return (
            f"[OCIO_ACES: IDT=ACES{m.aces_version} | Cond={float(m.max_idt_condition_number):.2f} | "
            f"SSI={float(m.min_ssi_effective):.1f} | TLCI={float(m.min_tlci_effective):.1f} | "
            f"RGC={rgc_master} | CV/Stop={float(m.min_cv_per_stop):.1f} | Status={st_val.upper()}]"
        )
    s = spec_or_manifest
    idt_val = s.idt.camera_space.value if hasattr(s.idt.camera_space, "value") else str(s.idt.camera_space)
    st_val = s.clearance_status.value if hasattr(s.clearance_status, "value") else str(s.clearance_status)
    rgc_str = "ON" if _parse_strict_bool(s.gamut.rgc_enabled, default=False, default_on_invalid=False) else "OFF"
    return (
        f"[OCIO_ACES: IDT={idt_val} | Cond={float(s.idt.condition_number):.2f} | "
        f"SSI={float(s.spectral.ssi_effective):.1f} | TLCI={float(s.spectral.tlci_effective):.1f} | "
        f"RGC={rgc_str} | CV/Stop={float(s.gamut.cv_per_stop):.1f} | Status={st_val.upper()}]"
    )


render_ocio_aces_prompt_token = build_ocio_aces_prompt_token


# ---------------------------------------------------------------------------
# Commercial Domain OCIO v2.4 / ACES 2.0 Profiles
# ---------------------------------------------------------------------------
_DEFAULT_DOMAIN_OCIO_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "camera_space": CameraIdtSpaceEnum.ARRI_LOGC4_AWG4,
        "key_cct_k": 5600.0,
        "fill_cct_k": 5400.0,
        "mixed_camera_vendors": True,
        "matched_idt_lut_applied": True,
        "ssi_base": 89.0,
        "tlci_base": 96.0,
        "peak_ap1_rgb": [0.92, 0.72, 0.44],
        "rgc_enabled": True,
        "raw_passthrough_locked": False,
        "codec_bit_depth": 12,
        "is_half_float_exr": False,
        "dynamic_range_stops": 15.0,
        "odt_display_target": OdtDisplayTargetEnum.REC2020_PQ_1000NIT,
    },
    "culinary_asmr": {
        "camera_space": CameraIdtSpaceEnum.RED_LOG3G10_RWG,
        "key_cct_k": 5600.0,
        "fill_cct_k": 5200.0,
        "mixed_camera_vendors": False,
        "matched_idt_lut_applied": True,
        "ssi_base": 91.0,
        "tlci_base": 97.0,
        "peak_ap1_rgb": [0.88, 0.64, 0.36],
        "rgc_enabled": True,
        "raw_passthrough_locked": False,
        "codec_bit_depth": 12,
        "is_half_float_exr": False,
        "dynamic_range_stops": 14.5,
        "odt_display_target": OdtDisplayTargetEnum.REC2020_PQ_1000NIT,
    },
    "luxury_fashion": {
        "camera_space": CameraIdtSpaceEnum.ARRI_LOGC4_AWG4,
        "key_cct_k": 5600.0,
        "fill_cct_k": 5600.0,
        "mixed_camera_vendors": False,
        "matched_idt_lut_applied": True,
        "ssi_base": 90.0,
        "tlci_base": 96.0,
        "peak_ap1_rgb": [0.86, 0.68, 0.52],
        "rgc_enabled": True,
        "raw_passthrough_locked": False,
        "codec_bit_depth": 12,
        "is_half_float_exr": False,
        "dynamic_range_stops": 15.0,
        "odt_display_target": OdtDisplayTargetEnum.DCI_P3_D65_48NIT,
    },
    "kinetic_action": {
        "camera_space": CameraIdtSpaceEnum.SONY_SLOG3_SGAMUT3CINE,
        "key_cct_k": 5600.0,
        "fill_cct_k": 5000.0,
        "mixed_camera_vendors": True,
        "matched_idt_lut_applied": True,
        "ssi_base": 88.0,
        "tlci_base": 95.0,
        "peak_ap1_rgb": [0.95, 0.62, 0.38],
        "rgc_enabled": True,
        "raw_passthrough_locked": False,
        "codec_bit_depth": 12,
        "is_half_float_exr": False,
        "dynamic_range_stops": 15.0,
        "odt_display_target": OdtDisplayTargetEnum.REC2020_PQ_1000NIT,
    },
    "tech_hardware": {
        "camera_space": CameraIdtSpaceEnum.ACESCG_EXR_16F,
        "key_cct_k": 5600.0,
        "fill_cct_k": 5500.0,
        "mixed_camera_vendors": False,
        "matched_idt_lut_applied": True,
        "ssi_base": 92.0,
        "tlci_base": 97.0,
        "peak_ap1_rgb": [0.84, 0.70, 0.60],
        "rgc_enabled": True,
        "raw_passthrough_locked": False,
        "codec_bit_depth": 16,
        "is_half_float_exr": True,
        "dynamic_range_stops": 16.0,
        "odt_display_target": OdtDisplayTargetEnum.REC2020_PQ_1000NIT,
    },
    "architectural_sanctuary": {
        "camera_space": CameraIdtSpaceEnum.ARRI_LOGC4_AWG4,
        "key_cct_k": 5500.0,
        "fill_cct_k": 5200.0,
        "mixed_camera_vendors": False,
        "matched_idt_lut_applied": True,
        "ssi_base": 90.0,
        "tlci_base": 96.0,
        "peak_ap1_rgb": [0.82, 0.74, 0.58],
        "rgc_enabled": True,
        "raw_passthrough_locked": False,
        "codec_bit_depth": 12,
        "is_half_float_exr": False,
        "dynamic_range_stops": 15.0,
        "odt_display_target": OdtDisplayTargetEnum.REC2020_HLG_1000NIT,
    },
}


def get_domain_ocio_aces_profile(domain_or_bible: Any = "tech_hardware") -> Dict[str, Any]:
    """Returns calibrated OCIO v2.4 / ACES 2.0 profile for a commercial domain archetype."""
    dom = _resolve_domain_str(domain_or_bible)
    prof = dict(_DEFAULT_DOMAIN_OCIO_PROFILES.get(dom, _DEFAULT_DOMAIN_OCIO_PROFILES["tech_hardware"]))
    cam_space = prof["camera_space"]
    cam_key = cam_space.value if hasattr(cam_space, "value") else str(cam_space)
    prof["matrix_3x3"] = [list(row) for row in CAMERA_IDT_MATRICES.get(cam_key, CAMERA_IDT_MATRICES["acescg_exr_16f"])]
    prof["peak_ap1_rgb"] = list(prof["peak_ap1_rgb"])
    return prof


# ---------------------------------------------------------------------------
# Fail-Closed Scene Evaluation, Manifest Validation & Safe Self-Healing
# ---------------------------------------------------------------------------
def evaluate_scene_ocio_aces(
    scene_spec: SceneOcioAcesSpec,
    storytelling_mode: Any = "A",
) -> Dict[str, Any]:
    """Evaluates a SceneOcioAcesSpec by recomputing all IDT matrix, spectral, gamut, and CV/stop math from raw inputs.

    Never trusts cached derived fields. Returns rich audit dict and updates scene_spec in place.
    """
    eff_mode = normalize_storytelling_mode(
        storytelling_mode if storytelling_mode is not None else getattr(scene_spec, "storytelling_mode", "A")
    )
    is_b = eff_mode == "B"
    max_cond = MODE_B_MAX_IDT_COND if is_b else MODE_A_MAX_IDT_COND
    max_wp_err = MODE_B_MAX_WP_ERR if is_b else MODE_A_MAX_WP_ERR
    min_ssi = MODE_B_MIN_SSI if is_b else MODE_A_MIN_SSI
    min_tlci = MODE_B_MIN_TLCI if is_b else MODE_A_MIN_TLCI
    max_excursion = MODE_B_MAX_AP1_EXCURSION if is_b else MODE_A_MAX_AP1_EXCURSION
    min_cv = MODE_B_MIN_CV_PER_STOP if is_b else MODE_A_MIN_CV_PER_STOP

    issues: List[str] = []
    non_healable_holds: List[str] = []
    remediation_notes: List[str] = []

    idt = scene_spec.idt
    sp = scene_spec.spectral
    gm = scene_spec.gamut

    # 1. IDT 3x3 Matrix Conditioning & White-Point Neutrality
    cam_enum, ok_cam = _parse_camera_idt_space(idt.camera_space)
    det, cond, wp_err, ok_mat = _compute_idt_matrix_metrics_raw(idt.matrix_3x3)
    idt.determinant = round(det, 6)
    idt.condition_number = round(cond, 4)
    idt.white_point_neutrality_err = round(wp_err, 6)

    if not ok_cam or cam_enum is None:
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} unrecognized camera IDT space ({idt.camera_space})."
        )
        remediation_notes.append("Assign an approved ACES 2.0 camera IDT space.")

    if not ok_mat or det < SINGULAR_IDT_DET_FLOOR:
        non_healable_holds.append("OCIO_SINGULAR_IDT_MATRIX_HOLD")
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} singular, reflection (det<=0), or malformed 3x3 IDT matrix "
            f"(det={det:.6f} < {SINGULAR_IDT_DET_FLOOR:.2f}); non-healable OCIO_SINGULAR_IDT_MATRIX_HOLD."
        )
    else:
        if cond > max_cond:
            issues.append(
                f"Scene S{scene_spec.scene_number:02d} IDT condition number {cond:.3f} exceeds Mode {eff_mode} "
                f"ceiling ({max_cond:.1f})."
            )
            remediation_notes.append("Recalibrate camera IDT 3x3 matrix against ColorChecker 24 to reduce noise amplification.")
        if wp_err > max_wp_err:
            issues.append(
                f"Scene S{scene_spec.scene_number:02d} IDT white-point neutrality error {wp_err:.5f} exceeds Mode {eff_mode} "
                f"ceiling ({max_wp_err:.3f})."
            )
            remediation_notes.append("Row-normalize 3x3 IDT matrix so D60/D65 neutral gray maps with zero chromatic cast.")

    # 2. Spectral Metamerism (SSI & TLCI)
    mixed_vendors = _parse_strict_bool(sp.mixed_camera_vendors, default=False, default_on_invalid=True)
    matched_lut = _parse_strict_bool(sp.matched_idt_lut_applied, default=False, default_on_invalid=False)
    ssi_eff, tlci_eff, ok_sp = _compute_spectral_metamerism_raw(
        sp.ssi_base,
        sp.tlci_base,
        sp.key_cct_k,
        sp.fill_cct_k,
        mixed_vendors,
        matched_lut,
    )
    sp.ssi_effective = round(ssi_eff, 2)
    sp.tlci_effective = round(tlci_eff, 2)

    if not ok_sp:
        non_healable_holds.append("SPECTRAL_METAMERISM_HOLD")
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} invalid spectral metamerism parameters "
            f"(SSI={sp.ssi_base}, TLCI={sp.tlci_base}, Key={sp.key_cct_k}K, Fill={sp.fill_cct_k}K); "
            "fail-closed SPECTRAL_METAMERISM_HOLD."
        )
    elif ssi_eff < HARD_MIN_SSI_EFFECTIVE or tlci_eff < HARD_MIN_TLCI_EFFECTIVE:
        non_healable_holds.append("SPECTRAL_METAMERISM_HOLD")
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} severe spectral metamerism collapse "
            f"(SSI_eff={ssi_eff:.1f} < {HARD_MIN_SSI_EFFECTIVE:.0f} or TLCI_eff={tlci_eff:.1f} < {HARD_MIN_TLCI_EFFECTIVE:.0f})."
        )
    else:
        if ssi_eff < min_ssi:
            issues.append(
                f"Scene S{scene_spec.scene_number:02d} effective SSI {ssi_eff:.1f} below Mode {eff_mode} floor ({min_ssi:.1f})."
            )
            remediation_notes.append("Apply matched cross-vendor IDT LUT and tighten key/fill CCT spread.")
        if tlci_eff < min_tlci:
            issues.append(
                f"Scene S{scene_spec.scene_number:02d} effective TLCI {tlci_eff:.1f} below Mode {eff_mode} floor ({min_tlci:.1f})."
            )
            remediation_notes.append("Verify full-spectrum fixtures and matched camera IDT transform.")

    # 3. ACEScg AP1 Gamut Excursion & RGC
    excursion, has_neg, ok_gamut = _compute_ap1_gamut_excursion_raw(gm.peak_ap1_rgb)
    rgc_on = _parse_strict_bool(gm.rgc_enabled, default=False, default_on_invalid=False)
    raw_locked = _parse_strict_bool(gm.raw_passthrough_locked, default=False, default_on_invalid=True)
    odt_enum, ok_odt = _parse_odt_display_target(gm.odt_display_target)

    gm.ap1_gamut_excursion_ratio = round(excursion, 4)
    gm.has_negative_ap1_channel = bool(has_neg)

    if not ok_odt or odt_enum is None:
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} unrecognized ODT display target ({gm.odt_display_target})."
        )

    if not ok_gamut:
        non_healable_holds.append("AP1_GAMUT_CLIP_HOLD")
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} malformed or non-positive AP1 RGB triplet ({gm.peak_ap1_rgb}); "
            "fail-closed AP1_GAMUT_CLIP_HOLD."
        )
    elif excursion > HARD_MAX_AP1_EXCURSION or (has_neg and not rgc_on and raw_locked):
        non_healable_holds.append("AP1_GAMUT_CLIP_HOLD")
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} non-healable AP1 gamut clip hold "
            f"(excursion={excursion:.4f}, has_neg={has_neg}, rgc={rgc_on}, raw_locked={raw_locked})."
        )
    else:
        if has_neg and not rgc_on:
            issues.append(
                f"Scene S{scene_spec.scene_number:02d} negative AP1 channel detected with ACES RGC disabled."
            )
            remediation_notes.append("Enable ACES Reference Gamut Compression (RGC) LMT in OCIO v2.4 config.")
        if excursion > max_excursion:
            issues.append(
                f"Scene S{scene_spec.scene_number:02d} AP1 gamut excursion {excursion:.4f} exceeds Mode {eff_mode} "
                f"ceiling ({max_excursion:.2f})."
            )
            remediation_notes.append("Verify narrow-band LED saturation or engage ACES 2.0 RGC cyan/blue compression.")

    # 4. Codec Bit-Depth Quantization (CV/stop)
    bd_int, ok_bd = _safe_int(gm.codec_bit_depth, min_val=1, max_val=32)
    exr_flag = _parse_strict_bool(gm.is_half_float_exr, default=False, default_on_invalid=False)
    cv_stop, ok_cv = _compute_cv_per_stop_raw(gm.codec_bit_depth, gm.dynamic_range_stops, exr_flag)
    gm.cv_per_stop = round(cv_stop, 2)

    if not ok_bd or not ok_cv or bd_int < HARD_MIN_CODEC_BIT_DEPTH or cv_stop < HARD_MIN_CV_PER_STOP:
        non_healable_holds.append("BIT_DEPTH_QUANTIZATION_HOLD")
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} bit-depth quantization failure "
            f"(bit_depth={gm.codec_bit_depth}, cv_per_stop={cv_stop:.2f} < {HARD_MIN_CV_PER_STOP:.1f}); "
            "non-healable BIT_DEPTH_QUANTIZATION_HOLD."
        )
    elif cv_stop < min_cv:
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} code values per stop ({cv_stop:.2f}) below Mode {eff_mode} "
            f"floor ({min_cv:.1f} CV/stop)."
        )
        remediation_notes.append("Upgrade acquisition codec to 12-bit RAW or 16-bit half-float ACEScg EXR.")

    # Priority-ordered non-healable holds
    dedup_holds: List[str] = [
        h
        for h in (
            "OCIO_SINGULAR_IDT_MATRIX_HOLD",
            "SPECTRAL_METAMERISM_HOLD",
            "AP1_GAMUT_CLIP_HOLD",
            "BIT_DEPTH_QUANTIZATION_HOLD",
        )
        if h in non_healable_holds
    ]

    if "OCIO_SINGULAR_IDT_MATRIX_HOLD" in dedup_holds:
        clearance = OcioClearanceStatusEnum.OCIO_SINGULAR_IDT_MATRIX_HOLD
    elif "SPECTRAL_METAMERISM_HOLD" in dedup_holds:
        clearance = OcioClearanceStatusEnum.SPECTRAL_METAMERISM_HOLD
    elif "AP1_GAMUT_CLIP_HOLD" in dedup_holds:
        clearance = OcioClearanceStatusEnum.AP1_GAMUT_CLIP_HOLD
    elif "BIT_DEPTH_QUANTIZATION_HOLD" in dedup_holds:
        clearance = OcioClearanceStatusEnum.BIT_DEPTH_QUANTIZATION_HOLD
    elif issues:
        clearance = OcioClearanceStatusEnum.REMEDIATION_REQUIRED
    else:
        clearance = OcioClearanceStatusEnum.CLEARED

    compliant = (clearance == OcioClearanceStatusEnum.CLEARED) and (len(issues) == 0) and (len(dedup_holds) == 0)

    scene_spec.storytelling_mode = eff_mode
    scene_spec.clearance_status = clearance
    scene_spec.non_healable_holds = list(dedup_holds)
    scene_spec.remediation_notes = list(remediation_notes)
    scene_spec.prompt_token = build_ocio_aces_prompt_token(scene_spec)

    return {
        "scene_number": scene_spec.scene_number,
        "scene_title": scene_spec.scene_title,
        "storytelling_mode": eff_mode,
        "compliant": compliant,
        "cleared": compliant,
        "clearance_status": clearance,
        "issues": list(issues),
        "non_healable_holds": list(dedup_holds),
        "remediation_notes": list(remediation_notes),
        "determinant": round(det, 6),
        "condition_number": round(cond, 4),
        "white_point_neutrality_err": round(wp_err, 6),
        "ssi_effective": round(ssi_eff, 2),
        "tlci_effective": round(tlci_eff, 2),
        "ap1_gamut_excursion_ratio": round(excursion, 4),
        "has_negative_ap1_channel": bool(has_neg),
        "cv_per_stop": round(cv_stop, 2),
        "prompt_token": scene_spec.prompt_token,
    }


def validate_ocio_aces_manifest(
    manifest: MasterOcioAcesManifest,
    storytelling_mode: Optional[Any] = None,
) -> Dict[str, Any]:
    """Recomputes every scene from raw OCIO/ACES color math (never trusts cached fields) and returns audit dict."""
    eff_mode = normalize_storytelling_mode(
        storytelling_mode if storytelling_mode is not None else getattr(manifest, "storytelling_mode", "A")
    )

    if not manifest.scenes:
        manifest.storytelling_mode = eff_mode
        manifest.cleared = False
        manifest.clearance_status = OcioClearanceStatusEnum.REMEDIATION_REQUIRED
        manifest.non_healable_holds = []
        manifest.violations = [
            "Empty OCIO ACES scenes list: cannot clear color pipeline manifest without evaluated scenes."
        ]
        manifest.summary = "OCIO v2.4 ACES 2.0 manifest FAIL-CLOSED (0 scenes evaluated)."
        return {
            "compliant": False,
            "cleared": False,
            "storytelling_mode": eff_mode,
            "clearance_status": OcioClearanceStatusEnum.REMEDIATION_REQUIRED,
            "issues": list(manifest.violations),
            "non_healable_holds": [],
            "scene_reports": [],
            "min_ssi_effective": 0.0,
            "min_tlci_effective": 0.0,
            "max_idt_condition_number": 999.0,
            "max_ap1_gamut_excursion": 99.0,
            "min_cv_per_stop": 0.0,
        }

    scene_reports: List[Dict[str, Any]] = []
    all_issues: List[str] = []
    agg_holds: List[str] = []
    statuses: set[OcioClearanceStatusEnum] = set()

    for sc in manifest.scenes:
        rep = evaluate_scene_ocio_aces(sc, storytelling_mode=eff_mode)
        scene_reports.append(rep)
        all_issues.extend(rep["issues"])
        for h in rep["non_healable_holds"]:
            if h not in agg_holds:
                agg_holds.append(h)
        statuses.add(rep["clearance_status"])

    ordered_holds = [
        h
        for h in (
            "OCIO_SINGULAR_IDT_MATRIX_HOLD",
            "SPECTRAL_METAMERISM_HOLD",
            "AP1_GAMUT_CLIP_HOLD",
            "BIT_DEPTH_QUANTIZATION_HOLD",
        )
        if h in agg_holds
    ]

    if OcioClearanceStatusEnum.OCIO_SINGULAR_IDT_MATRIX_HOLD in statuses:
        overall_status = OcioClearanceStatusEnum.OCIO_SINGULAR_IDT_MATRIX_HOLD
    elif OcioClearanceStatusEnum.SPECTRAL_METAMERISM_HOLD in statuses:
        overall_status = OcioClearanceStatusEnum.SPECTRAL_METAMERISM_HOLD
    elif OcioClearanceStatusEnum.AP1_GAMUT_CLIP_HOLD in statuses:
        overall_status = OcioClearanceStatusEnum.AP1_GAMUT_CLIP_HOLD
    elif OcioClearanceStatusEnum.BIT_DEPTH_QUANTIZATION_HOLD in statuses:
        overall_status = OcioClearanceStatusEnum.BIT_DEPTH_QUANTIZATION_HOLD
    elif all_issues:
        overall_status = OcioClearanceStatusEnum.REMEDIATION_REQUIRED
    else:
        overall_status = OcioClearanceStatusEnum.CLEARED

    min_ssi = min((r["ssi_effective"] for r in scene_reports), default=0.0)
    min_tlci = min((r["tlci_effective"] for r in scene_reports), default=0.0)
    max_cond = max((r["condition_number"] for r in scene_reports), default=1.0)
    max_exc = max((r["ap1_gamut_excursion_ratio"] for r in scene_reports), default=0.0)
    min_cv = min((r["cv_per_stop"] for r in scene_reports), default=0.0)
    cleared = (overall_status == OcioClearanceStatusEnum.CLEARED) and (len(all_issues) == 0) and (len(ordered_holds) == 0)

    manifest.storytelling_mode = eff_mode
    manifest.ocio_profile_version = OCIO_PROFILE_VERSION
    manifest.aces_version = ACES_VERSION
    manifest.min_ssi_effective = round(min_ssi, 2)
    manifest.min_tlci_effective = round(min_tlci, 2)
    manifest.max_idt_condition_number = round(max_cond, 4)
    manifest.max_ap1_gamut_excursion = round(max_exc, 4)
    manifest.min_cv_per_stop = round(min_cv, 2)
    manifest.cleared = cleared
    manifest.clearance_status = overall_status
    manifest.non_healable_holds = list(ordered_holds)
    manifest.violations = list(all_issues)

    if not manifest.ocio_aces_token:
        seed = (
            f"{manifest.project_title}|{manifest.domain_archetype}|{eff_mode}|"
            f"{len(manifest.scenes)}|{min_ssi:.1f}|{min_tlci:.1f}|{max_cond:.3f}|{min_cv:.1f}"
        )
        manifest.ocio_aces_token = f"OCIO-{hashlib.sha1(seed.encode('utf-8')).hexdigest()[:10].upper()}"

    manifest.prompt_token = build_ocio_aces_prompt_token(manifest)
    manifest.summary = (
        f"OCIO v{manifest.ocio_profile_version} / ACES {manifest.aces_version} ({eff_mode}): "
        f"{len(manifest.scenes)} scenes | Min SSI={min_ssi:.1f} | Min TLCI={min_tlci:.1f} | "
        f"Max Cond={max_cond:.2f} | Max AP1 Exc={max_exc:.3f} | Min CV/Stop={min_cv:.1f} | "
        f"Status={overall_status.value.upper()}"
    )

    return {
        "compliant": cleared,
        "cleared": cleared,
        "storytelling_mode": eff_mode,
        "clearance_status": overall_status,
        "issues": list(all_issues),
        "non_healable_holds": list(ordered_holds),
        "scene_reports": scene_reports,
        "min_ssi_effective": manifest.min_ssi_effective,
        "min_tlci_effective": manifest.min_tlci_effective,
        "max_idt_condition_number": manifest.max_idt_condition_number,
        "max_ap1_gamut_excursion": manifest.max_ap1_gamut_excursion,
        "min_cv_per_stop": manifest.min_cv_per_stop,
    }


def heal_ocio_aces_manifest(
    manifest: MasterOcioAcesManifest,
    storytelling_mode: Optional[Any] = None,
) -> MasterOcioAcesManifest:
    """Safely remediates healable OCIO v2.4 / ACES 2.0 issues while STRICTLY preserving all 4 non-healable holds.

    Healable remediations:
    - Enable RGC (`rgc_enabled = True`) when negative AP1 channels exist AND `raw_passthrough_locked` is False
      and `AP1_GAMUT_CLIP_HOLD` was not triggered.
    - Enable matched IDT LUT (`matched_idt_lut_applied = True`) when `mixed_camera_vendors` is True
      and `SPECTRAL_METAMERISM_HOLD` was not triggered.

    Non-healable holds (NEVER masked or forged):
    - OCIO_SINGULAR_IDT_MATRIX_HOLD (never replaces singular matrix_3x3)
    - SPECTRAL_METAMERISM_HOLD (never forges SSI/TLCI or CCT values)
    - AP1_GAMUT_CLIP_HOLD (never overrides raw_passthrough_locked or edits peak_ap1_rgb)
    - BIT_DEPTH_QUANTIZATION_HOLD (never fabricates codec_bit_depth or dynamic_range_stops)
    """
    eff_mode = normalize_storytelling_mode(
        storytelling_mode if storytelling_mode is not None else getattr(manifest, "storytelling_mode", "A")
    )
    healed = manifest.model_copy(deep=True)
    initial_holds_by_idx: Dict[int, List[str]] = {}

    for idx, sc in enumerate(healed.scenes):
        pre_rep = evaluate_scene_ocio_aces(sc, storytelling_mode=eff_mode)
        orig_holds = list(pre_rep["non_healable_holds"])
        initial_holds_by_idx[idx] = orig_holds

        # 1. Healable RGC enablement (only if not raw_passthrough_locked and not already AP1_GAMUT_CLIP_HOLD)
        if (
            pre_rep["has_negative_ap1_channel"]
            and not _parse_strict_bool(sc.gamut.rgc_enabled, default=False, default_on_invalid=False)
            and not _parse_strict_bool(sc.gamut.raw_passthrough_locked, default=False, default_on_invalid=True)
            and "AP1_GAMUT_CLIP_HOLD" not in orig_holds
        ):
            sc.gamut.rgc_enabled = True

        # 2. Healable cross-vendor matched IDT LUT enablement (only if not already SPECTRAL_METAMERISM_HOLD)
        if (
            _parse_strict_bool(sc.spectral.mixed_camera_vendors, default=False, default_on_invalid=True)
            and not _parse_strict_bool(sc.spectral.matched_idt_lut_applied, default=False, default_on_invalid=False)
            and "SPECTRAL_METAMERISM_HOLD" not in orig_holds
        ):
            sc.spectral.matched_idt_lut_applied = True

    validate_ocio_aces_manifest(healed, storytelling_mode=eff_mode)

    # Hard invariant guarantee: preserve any original non-healable holds keyed by positional index
    for idx, sc in enumerate(healed.scenes):
        orig_holds = initial_holds_by_idx.get(idx, [])
        for h in orig_holds:
            if h not in sc.non_healable_holds:
                sc.non_healable_holds.append(h)
            if h not in healed.non_healable_holds:
                healed.non_healable_holds.append(h)
        if orig_holds and sc.clearance_status == OcioClearanceStatusEnum.CLEARED:
            sc.clearance_status = OcioClearanceStatusEnum(orig_holds[0].lower())
    if healed.non_healable_holds:
        healed.cleared = False
        if healed.clearance_status == OcioClearanceStatusEnum.CLEARED:
            healed.clearance_status = OcioClearanceStatusEnum(healed.non_healable_holds[0].lower())

    return healed


# ---------------------------------------------------------------------------
# Manifest Compilation & Telemetry Extraction
# ---------------------------------------------------------------------------
def compile_ocio_aces_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterOcioAcesManifest:
    """Compiles and validates MasterOcioAcesManifest across all scenes in MasterProductionBible."""
    dom = _resolve_domain_str(bible)
    prof = get_domain_ocio_aces_profile(dom)
    if domain_profile:
        prof.update(domain_profile)

    eff_mode = normalize_storytelling_mode(bible)
    proj_title = str(getattr(bible, "project_title", "") or "Commercial Production")
    existing_m = (
        getattr(bible, "master_ocio_aces", None)
        or getattr(bible, "ocio_aces_manifest", None)
        or getattr(bible, "ocio_pipeline", None)
    )
    raw_scenes = list(getattr(bible, "scenes", None) or [])

    scene_specs: List[SceneOcioAcesSpec] = []
    if raw_scenes:
        existing_lookup: Dict[int, SceneOcioAcesSpec] = {}
        if existing_m is not None and getattr(existing_m, "scenes", None):
            for s in existing_m.scenes:
                existing_lookup[int(s.scene_number)] = s

        cam_enum, _ = _parse_camera_idt_space(prof.get("camera_space", CameraIdtSpaceEnum.ARRI_LOGC4_AWG4))
        odt_enum, _ = _parse_odt_display_target(prof.get("odt_display_target", OdtDisplayTargetEnum.REC2020_PQ_1000NIT))
        cam_val = cam_enum or CameraIdtSpaceEnum.ARRI_LOGC4_AWG4
        odt_val = odt_enum or OdtDisplayTargetEnum.REC2020_PQ_1000NIT
        mat_3x3 = prof.get("matrix_3x3") or CAMERA_IDT_MATRICES[cam_val.value]

        for idx, sc in enumerate(raw_scenes, start=1):
            _raw_idx = getattr(sc, "scene_index", None)
            s_num = int(_raw_idx) if _raw_idx is not None else idx
            s_title = str(getattr(sc, "scene_title", f"Scene {s_num}") or f"Scene {s_num}")
            sc_spec = getattr(sc, "ocio_aces_spec", None)

            if sc_spec is not None:
                spec_copy = sc_spec.model_copy(deep=True)
            elif s_num in existing_lookup:
                spec_copy = existing_lookup[s_num].model_copy(deep=True)
            else:
                spec_copy = SceneOcioAcesSpec(
                    scene_number=s_num,
                    scene_title=s_title,
                    storytelling_mode=eff_mode,
                    idt=IdtMatrixSpec(
                        camera_space=cam_val,
                        matrix_3x3=[list(r) for r in mat_3x3],
                        working_space=DEFAULT_WORKING_SPACE,
                    ),
                    spectral=SpectralMetamerismSpec(
                        key_cct_k=float(prof["key_cct_k"]),
                        fill_cct_k=float(prof["fill_cct_k"]),
                        mixed_camera_vendors=_parse_strict_bool(prof.get("mixed_camera_vendors", False), default=False, default_on_invalid=True),
                        matched_idt_lut_applied=_parse_strict_bool(prof.get("matched_idt_lut_applied", True), default=True, default_on_invalid=False),
                        ssi_base=float(prof["ssi_base"]),
                        tlci_base=float(prof["tlci_base"]),
                    ),
                    gamut=GamutQuantizationSpec(
                        peak_ap1_rgb=list(prof["peak_ap1_rgb"]),
                        rgc_enabled=_parse_strict_bool(prof.get("rgc_enabled", True), default=True, default_on_invalid=False),
                        raw_passthrough_locked=_parse_strict_bool(prof.get("raw_passthrough_locked", False), default=False, default_on_invalid=True),
                        codec_bit_depth=int(prof["codec_bit_depth"]),
                        is_half_float_exr=_parse_strict_bool(prof.get("is_half_float_exr", False), default=False, default_on_invalid=False),
                        dynamic_range_stops=float(prof["dynamic_range_stops"]),
                        odt_display_target=odt_val,
                    ),
                )
            evaluate_scene_ocio_aces(spec_copy, storytelling_mode=eff_mode)
            try:
                sc.ocio_aces_spec = spec_copy
            except Exception:
                pass
            scene_specs.append(spec_copy)
    elif existing_m is not None and getattr(existing_m, "scenes", None):
        for s in existing_m.scenes:
            spec_copy = s.model_copy(deep=True)
            evaluate_scene_ocio_aces(spec_copy, storytelling_mode=eff_mode)
            scene_specs.append(spec_copy)

    manifest = MasterOcioAcesManifest(
        project_title=proj_title,
        domain_archetype=dom,
        storytelling_mode=eff_mode,
        ocio_profile_version=OCIO_PROFILE_VERSION,
        aces_version=ACES_VERSION,
        working_space=DEFAULT_WORKING_SPACE,
        scenes=scene_specs,
    )
    validate_ocio_aces_manifest(manifest, storytelling_mode=eff_mode)

    try:
        setattr(bible, "master_ocio_aces", manifest)
    except Exception:
        pass
    return manifest


synthesize_ocio_aces_manifest = compile_ocio_aces_manifest


def get_ocio_aces_telemetry_metrics(manifest: MasterOcioAcesManifest) -> Dict[str, Any]:
    """Returns exactly the 8 zero-leak SAFE_KEYS telemetry metrics for PM-FEAT-078 OCIO v2.4 ACES 2.0."""
    return {
        "ocio_aces_token": str(manifest.ocio_aces_token or ""),
        "ocio_min_ssi_score": float(manifest.min_ssi_effective),
        "ocio_min_tlci_score": float(manifest.min_tlci_effective),
        "ocio_max_matrix_cond": float(manifest.max_idt_condition_number),
        "ocio_max_gamut_excursion": float(manifest.max_ap1_gamut_excursion),
        "ocio_min_cv_per_stop": float(manifest.min_cv_per_stop),
        "ocio_aces_version": f"OCIO-{manifest.ocio_profile_version}/ACES-{manifest.aces_version}",
        "ocio_aces_cleared": bool(manifest.cleared),
    }


# ---------------------------------------------------------------------------
# Artifact Compilers & Exporters (JSON, OCIO v2.4 YAML, CSV, Markdown)
# ---------------------------------------------------------------------------
def _resolve_manifest(
    manifest_or_bible: Union[MasterOcioAcesManifest, MasterProductionBible],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterOcioAcesManifest] = None,
) -> MasterOcioAcesManifest:
    if manifest is not None:
        return manifest
    if isinstance(manifest_or_bible, MasterOcioAcesManifest):
        return manifest_or_bible
    existing = (
        getattr(manifest_or_bible, "master_ocio_aces", None)
        or getattr(manifest_or_bible, "ocio_aces_manifest", None)
        or getattr(manifest_or_bible, "ocio_pipeline", None)
    )
    if existing is not None and isinstance(existing, MasterOcioAcesManifest):
        return existing
    return compile_ocio_aces_manifest(manifest_or_bible, domain_profile=domain_profile)


def _resolve_export_path(output_dir: Union[str, Path], default_filename: str) -> Path:
    p = Path(output_dir)
    if p.suffix.lower() in (".json", ".ocio", ".csv", ".md") and not p.is_dir():
        p.parent.mkdir(parents=True, exist_ok=True)
        return p
    p.mkdir(parents=True, exist_ok=True)
    return p / default_filename


def _pad_3x3_to_4x4(matrix_3x3: List[List[float]]) -> List[float]:
    """Pads a 3x3 color matrix into a flat 16-element row-major 4x4 homogeneous MatrixTransform array."""
    safe_rows: List[List[float]] = []
    for r_idx in range(3):
        row = matrix_3x3[r_idx] if r_idx < len(matrix_3x3) else [0.0, 0.0, 0.0]
        vals = []
        for c_idx in range(3):
            v, ok = _safe_finite_float(row[c_idx] if c_idx < len(row) else 0.0)
            vals.append(round(v, 6) if ok else (1.0 if r_idx == c_idx else 0.0))
        safe_rows.append(vals)
    return [
        safe_rows[0][0], safe_rows[0][1], safe_rows[0][2], 0.0,
        safe_rows[1][0], safe_rows[1][1], safe_rows[1][2], 0.0,
        safe_rows[2][0], safe_rows[2][1], safe_rows[2][2], 0.0,
        0.0, 0.0, 0.0, 1.0,
    ]


def compile_ocio_aces_json(
    manifest_or_bible: Union[MasterOcioAcesManifest, MasterProductionBible],
    manifest: Optional[MasterOcioAcesManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles indented JSON string for ocio_aces_pipeline_manifest.json."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    return json.dumps(m.model_dump(mode="json"), indent=2)


def compile_aces_pipeline_config_ocio(
    manifest_or_bible: Union[MasterOcioAcesManifest, MasterProductionBible],
    manifest: Optional[MasterOcioAcesManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles YAML-injection-hardened OpenColorIO v2.4 ACES 2.0 configuration (aces_pipeline_config.ocio)."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    safe_proj = sanitize_ocio_yaml_string(m.project_title or "Omni Commercial Production", "Omni Production")
    safe_domain = sanitize_ocio_yaml_string(m.domain_archetype, "tech_hardware")
    safe_token = sanitize_ocio_yaml_string(m.ocio_aces_token or "OCIO-ACES-20", "OCIO-ACES-20")

    # Collect active camera IDTs from scenes without dropping distinct 3x3 matrices sharing the same camera_space
    cam_matrices: Dict[str, List[List[float]]] = {}
    cam_matrix_sigs: Dict[str, Tuple[float, ...]] = {}
    scene_notes: List[str] = []
    for pos_idx, sc in enumerate(m.scenes, start=1):
        cam_key = sc.idt.camera_space.value if hasattr(sc.idt.camera_space, "value") else str(sc.idt.camera_space)
        cam_key_safe = sanitize_ocio_yaml_string(cam_key, "arri_logc4_awg4")
        mat_sig = tuple(_pad_3x3_to_4x4(sc.idt.matrix_3x3))
        if cam_key_safe not in cam_matrices:
            entry_name = cam_key_safe
            cam_matrices[entry_name] = sc.idt.matrix_3x3
            cam_matrix_sigs[entry_name] = mat_sig
        elif cam_matrix_sigs[cam_key_safe] == mat_sig:
            entry_name = cam_key_safe
        else:
            # Distinct 3x3 matrix for same camera_space: register distinct scene-qualified IDT colorspace
            candidate = f"{cam_key_safe}_S{int(sc.scene_number):02d}"
            if candidate in cam_matrices and cam_matrix_sigs[candidate] != mat_sig:
                candidate = f"{cam_key_safe}_S{int(sc.scene_number):02d}_{pos_idx}"
            entry_name = candidate
            cam_matrices[entry_name] = sc.idt.matrix_3x3
            cam_matrix_sigs[entry_name] = mat_sig
        safe_title = sanitize_ocio_yaml_string(sc.scene_title, f"Scene {sc.scene_number}")
        scene_notes.append(f"S{sc.scene_number:02d} {safe_title} ({entry_name})")

    if not cam_matrices:
        cam_matrices["arri_logc4_awg4"] = CAMERA_IDT_MATRICES[CameraIdtSpaceEnum.ARRI_LOGC4_AWG4.value]

    lines: List[str] = [
        "ocio_profile_version: 2.4",
        "",
        "environment: {}",
        "search_path: luts",
        "strictparsing: true",
        "luma: [0.2722287168, 0.6740817658, 0.0536895174]",
        f'name: "OmniDirector_ACES_2_0_{safe_domain}"',
        f'description: "ACES 2.0 OCIO v2.4 Pipeline for {safe_proj} token {safe_token}"',
        "",
        "roles:",
        "  color_picking: ACEScct",
        "  color_timing: ACEScct",
        "  compositing_linear: ACEScg",
        "  compositing_log: ACEScct",
        "  data: Raw",
        "  default: ACEScg",
        "  matte_paint: ACEScg",
        "  reference: ACEScg",
        "  rendering: ACEScg",
        "  scene_linear: ACEScg",
        "  texture_paint: ACEScg",
        "",
        "displays:",
        "  Rec2020_PQ_1000nit:",
        "    - !<View> {name: ACES 2.0 HDR 1000nit, colorspace: ODT_Rec2020_PQ_1000nit, looks: +ACES_RGC}",
        "    - !<View> {name: Raw, colorspace: Raw}",
        "  Rec2020_HLG_1000nit:",
        "    - !<View> {name: ACES 2.0 HLG 1000nit, colorspace: ODT_Rec2020_HLG_1000nit, looks: +ACES_RGC}",
        "  DCI_P3_D65_48nit:",
        "    - !<View> {name: ACES 2.0 Theatrical P3, colorspace: ODT_DCI_P3_D65_48nit, looks: +ACES_RGC}",
        "  Rec709_100nit:",
        "    - !<View> {name: ACES 2.0 SDR Rec709, colorspace: ODT_Rec709_100nit, looks: +ACES_RGC}",
        "",
        "active_displays: [Rec2020_PQ_1000nit, Rec2020_HLG_1000nit, DCI_P3_D65_48nit, Rec709_100nit]",
        "active_views: [ACES 2.0 HDR 1000nit, ACES 2.0 HLG 1000nit, ACES 2.0 Theatrical P3, ACES 2.0 SDR Rec709, Raw]",
        "",
        "looks:",
        "  - !<Look>",
        "    name: ACES_RGC",
        "    process_space: ACEScg",
        '    description: "ACES Reference Gamut Compression LMT (limits 1.147 1.164 1.264)"',
        "    transform: !<BuiltinTransform> {style: ACES-LMT_-_ACES_1.3_Reference_Gamut_Compression}",
        "",
        "colorspaces:",
        "  - !<ColorSpace>",
        "    name: ACEScg",
        "    family: ACES",
        "    equalitygroup: \"\"",
        "    bitdepth: 16f",
        '    description: "ACES 2.0 AP1 scene-linear working space"',
        "    isdata: false",
        "    allocation: lg2",
        "    allocationvars: [-8, 5, 0.00390625]",
        "",
        "  - !<ColorSpace>",
        "    name: ACEScct",
        "    family: ACES",
        "    equalitygroup: \"\"",
        "    bitdepth: 32f",
        '    description: "ACEScct AP1 logarithmic grading space"',
        "    isdata: false",
        "    allocation: uniform",
        "    allocationvars: [0, 1]",
        "    to_scene_reference: !<BuiltinTransform> {style: ACEScct_to_ACEScg}",
        "",
        "  - !<ColorSpace>",
        "    name: Raw",
        "    family: Utility",
        "    equalitygroup: \"\"",
        "    bitdepth: 32f",
        '    description: "Non-color utility data space"',
        "    isdata: true",
    ]

    for cam_name, mat3 in cam_matrices.items():
        mat4 = _pad_3x3_to_4x4(mat3)
        mat4_str = ", ".join(f"{v:.6f}" for v in mat4)
        lines.extend(
            [
                "",
                "  - !<ColorSpace>",
                f'    name: "IDT_{cam_name}"',
                "    family: Input/Camera",
                "    equalitygroup: \"\"",
                "    bitdepth: 16f",
                f'    description: "Camera IDT {cam_name} to ACEScg AP1"',
                "    isdata: false",
                f"    to_scene_reference: !<MatrixTransform> {{matrix: [{mat4_str}]}}",
            ]
        )

    odt_specs = [
        ("ODT_Rec2020_PQ_1000nit", "Rec.2020 ST2084 PQ 1000-nit HDR display ODT"),
        ("ODT_Rec2020_HLG_1000nit", "Rec.2020 HLG 1000-nit Broadcast HDR display ODT"),
        ("ODT_DCI_P3_D65_48nit", "DCI-P3 D65 48-nit Theatrical projection ODT"),
        ("ODT_Rec709_100nit", "Rec.709 100-nit SDR broadcast display ODT"),
    ]
    for odt_name, odt_desc in odt_specs:
        lines.extend(
            [
                "",
                "  - !<ColorSpace>",
                f"    name: {odt_name}",
                "    family: Output/Display",
                "    equalitygroup: \"\"",
                "    bitdepth: 16f",
                f'    description: "{odt_desc}"',
                "    isdata: false",
                "    from_scene_reference: !<MatrixTransform> {matrix: [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]}",
            ]
        )

    if scene_notes:
        lines.append("")
        lines.append("# Scene IDT Bindings:")
        for note in scene_notes:
            lines.append(f"# - {note}")
    lines.append("")
    return "\n".join(lines)


def compile_camera_spectral_metamerism_csv(
    manifest_or_bible: Union[MasterOcioAcesManifest, MasterProductionBible],
    manifest: Optional[MasterOcioAcesManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles formula-neutralized CSV matrix for IDT conditioning, spectral metamerism & AP1 quantization."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        [
            "Scene",
            "Scene Title",
            "Mode",
            "Camera IDT Space",
            "Working Space",
            "IDT Det",
            "IDT Cond Number",
            "WP Neutrality Err",
            "Key CCT (K)",
            "Fill CCT (K)",
            "Mixed Vendors",
            "Matched IDT LUT",
            "SSI Base",
            "SSI Effective",
            "TLCI Base",
            "TLCI Effective",
            "AP1 Excursion",
            "Neg AP1 Channel",
            "RGC Enabled",
            "Raw Locked",
            "Codec Bit Depth",
            "Half-Float EXR",
            "DR (Stops)",
            "CV/Stop",
            "ODT Target",
            "Non-Healable Holds",
            "Clearance Status",
        ]
    )
    for sc in m.scenes:
        cam_val = sc.idt.camera_space.value if hasattr(sc.idt.camera_space, "value") else str(sc.idt.camera_space)
        odt_val = (
            sc.gamut.odt_display_target.value
            if hasattr(sc.gamut.odt_display_target, "value")
            else str(sc.gamut.odt_display_target)
        )
        st_val = sc.clearance_status.value if hasattr(sc.clearance_status, "value") else str(sc.clearance_status)
        holds_str = ";".join(sc.non_healable_holds) if sc.non_healable_holds else "NONE"
        writer.writerow(
            [
                sc.scene_number,
                neutralize_csv_cell(sc.scene_title),
                neutralize_csv_cell(sc.storytelling_mode),
                neutralize_csv_cell(cam_val),
                neutralize_csv_cell(sc.idt.working_space),
                f"{sc.idt.determinant:.6f}",
                f"{sc.idt.condition_number:.4f}",
                f"{sc.idt.white_point_neutrality_err:.6f}",
                f"{sc.spectral.key_cct_k:.0f}",
                f"{sc.spectral.fill_cct_k:.0f}",
                neutralize_csv_cell(str(sc.spectral.mixed_camera_vendors)),
                neutralize_csv_cell(str(sc.spectral.matched_idt_lut_applied)),
                f"{sc.spectral.ssi_base:.1f}",
                f"{sc.spectral.ssi_effective:.1f}",
                f"{sc.spectral.tlci_base:.1f}",
                f"{sc.spectral.tlci_effective:.1f}",
                f"{sc.gamut.ap1_gamut_excursion_ratio:.4f}",
                neutralize_csv_cell(str(sc.gamut.has_negative_ap1_channel)),
                neutralize_csv_cell(str(sc.gamut.rgc_enabled)),
                neutralize_csv_cell(str(sc.gamut.raw_passthrough_locked)),
                sc.gamut.codec_bit_depth,
                neutralize_csv_cell(str(sc.gamut.is_half_float_exr)),
                f"{sc.gamut.dynamic_range_stops:.1f}",
                f"{sc.gamut.cv_per_stop:.2f}",
                neutralize_csv_cell(odt_val),
                neutralize_csv_cell(holds_str),
                neutralize_csv_cell(st_val),
            ]
        )
    return output.getvalue()


def compile_ocio_color_pipeline_brief_md(
    manifest_or_bible: Union[MasterOcioAcesManifest, MasterProductionBible],
    manifest: Optional[MasterOcioAcesManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles executive OpenColorIO OCIO v2.4 / ACES 2.0 Color Pipeline Brief Markdown."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    st_val = m.clearance_status.value if hasattr(m.clearance_status, "value") else str(m.clearance_status)
    lines: List[str] = [
        "# OpenColorIO (OCIO v2.4) & ACES 2.0 Color Pipeline Engineering Brief",
        f"**Project**: {m.project_title or 'Commercial Production'}",
        f"**OCIO Token**: `{m.ocio_aces_token}` | **Domain**: `{m.domain_archetype}` | **Mode**: `Mode {m.storytelling_mode}`",
        f"**Color Standard**: `OCIO v{m.ocio_profile_version}` / `ACES {m.aces_version}` | **Working Space**: `{m.working_space}`",
        "",
        "## Executive Colorimetry, Metamerism & Quantization KPIs",
        f"- **Min Effective SSI**: `{m.min_ssi_effective:.1f}` (Mode A >= `{MODE_A_MIN_SSI:.0f}`, Mode B >= `{MODE_B_MIN_SSI:.0f}`, Hold < `{HARD_MIN_SSI_EFFECTIVE:.0f}`)",
        f"- **Min Effective TLCI**: `{m.min_tlci_effective:.1f}` (Mode A >= `{MODE_A_MIN_TLCI:.0f}`, Mode B >= `{MODE_B_MIN_TLCI:.0f}`, Hold < `{HARD_MIN_TLCI_EFFECTIVE:.0f}`)",
        f"- **Max IDT Condition Number**: `{m.max_idt_condition_number:.3f}` (Mode A <= `{MODE_A_MAX_IDT_COND:.1f}`, Mode B <= `{MODE_B_MAX_IDT_COND:.1f}`)",
        f"- **Max AP1 Gamut Excursion**: `{m.max_ap1_gamut_excursion:.4f}` (Mode A <= `{MODE_A_MAX_AP1_EXCURSION:.2f}`, Mode B <= `{MODE_B_MAX_AP1_EXCURSION:.2f}`, Hold > `{HARD_MAX_AP1_EXCURSION:.2f}`)",
        f"- **Min Code Values / Stop**: `{m.min_cv_per_stop:.1f}` (Mode A >= `{MODE_A_MIN_CV_PER_STOP:.0f}`, Mode B >= `{MODE_B_MIN_CV_PER_STOP:.0f}`, Hold < `{HARD_MIN_CV_PER_STOP:.0f}`)",
        f"- **Overall Clearance**: `{m.cleared}` (Status: `{st_val}`, Non-Healable Holds: `{', '.join(m.non_healable_holds) or 'NONE'}`)",
        "",
        "## Scene-by-Scene OCIO v2.4 IDT, Spectral & Gamut Ledger",
        "| Scene | Camera IDT | Det | Cond | WP Err | SSI | TLCI | AP1 Exc | RGC | CV/Stop | ODT | Status |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for sc in m.scenes:
        cam_val = sc.idt.camera_space.value if hasattr(sc.idt.camera_space, "value") else str(sc.idt.camera_space)
        odt_val = (
            sc.gamut.odt_display_target.value
            if hasattr(sc.gamut.odt_display_target, "value")
            else str(sc.gamut.odt_display_target)
        )
        sc_st = sc.clearance_status.value if hasattr(sc.clearance_status, "value") else str(sc.clearance_status)
        lines.append(
            f"| S{sc.scene_number:02d} | `{cam_val}` | `{sc.idt.determinant:.3f}` | `{sc.idt.condition_number:.2f}` | "
            f"`{sc.idt.white_point_neutrality_err:.4f}` | `{sc.spectral.ssi_effective:.1f}` | `{sc.spectral.tlci_effective:.1f}` | "
            f"`{sc.gamut.ap1_gamut_excursion_ratio:.3f}` | `{'ON' if sc.gamut.rgc_enabled else 'OFF'}` | "
            f"`{sc.gamut.cv_per_stop:.1f}` | `{odt_val}` | `{sc_st}` |"
        )
    if m.violations:
        lines.extend(["", "## Color Pipeline Violations & Non-Healable Holds (Fail-Closed)"])
        for v in m.violations:
            lines.append(f"- {v}")
    lines.append("")
    return "\n".join(lines)


def export_ocio_aces_manifest_json(
    manifest: Union[MasterOcioAcesManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "ocio_aces_pipeline_manifest.json")
    path.write_text(compile_ocio_aces_json(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_aces_pipeline_config_ocio(
    manifest: Union[MasterOcioAcesManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "aces_pipeline_config.ocio")
    path.write_text(compile_aces_pipeline_config_ocio(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_camera_spectral_metamerism_csv(
    manifest: Union[MasterOcioAcesManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "camera_spectral_metamerism_matrix.csv")
    path.write_text(compile_camera_spectral_metamerism_csv(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_ocio_color_pipeline_brief_md(
    manifest: Union[MasterOcioAcesManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "ocio_color_pipeline_brief.md")
    path.write_text(compile_ocio_color_pipeline_brief_md(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_all_ocio_aces_artifacts(
    manifest_or_bible: Union[MasterOcioAcesManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    manifest: Optional[MasterOcioAcesManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    """Exports all 4 PM-FEAT-078 OpenColorIO OCIO v2.4 ACES 2.0 artifacts to output_dir."""
    m = _resolve_manifest(manifest_or_bible, manifest=manifest, domain_profile=domain_profile)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    return {
        "ocio_aces_pipeline_manifest_json": str(export_ocio_aces_manifest_json(m, out / "ocio_aces_pipeline_manifest.json")),
        "aces_pipeline_config_ocio": str(export_aces_pipeline_config_ocio(m, out / "aces_pipeline_config.ocio")),
        "camera_spectral_metamerism_matrix_csv": str(
            export_camera_spectral_metamerism_csv(m, out / "camera_spectral_metamerism_matrix.csv")
        ),
        "ocio_color_pipeline_brief_md": str(export_ocio_color_pipeline_brief_md(m, out / "ocio_color_pipeline_brief.md")),
    }


export_ocio_aces_bundle = export_all_ocio_aces_artifacts


__all__ = [
    "OCIO_PROFILE_VERSION",
    "ACES_VERSION",
    "DEFAULT_WORKING_SPACE",
    "ACES_RGC_LIMITS",
    "SINGULAR_IDT_DET_FLOOR",
    "HARD_MIN_SSI_EFFECTIVE",
    "HARD_MIN_TLCI_EFFECTIVE",
    "HARD_MAX_AP1_EXCURSION",
    "HARD_MIN_CODEC_BIT_DEPTH",
    "HARD_MIN_CV_PER_STOP",
    "MODE_A_MAX_IDT_COND",
    "MODE_B_MAX_IDT_COND",
    "MODE_A_MAX_WP_ERR",
    "MODE_B_MAX_WP_ERR",
    "MODE_A_MIN_SSI",
    "MODE_B_MIN_SSI",
    "MODE_A_MIN_TLCI",
    "MODE_B_MIN_TLCI",
    "MODE_A_MAX_AP1_EXCURSION",
    "MODE_B_MAX_AP1_EXCURSION",
    "MODE_A_MIN_CV_PER_STOP",
    "MODE_B_MIN_CV_PER_STOP",
    "CAMERA_IDT_MATRICES",
    "NON_HEALABLE_HOLD_CODES",
    "CameraIdtSpaceEnum",
    "OdtDisplayTargetEnum",
    "OcioClearanceStatusEnum",
    "IdtMatrixSpec",
    "SpectralMetamerismSpec",
    "GamutQuantizationSpec",
    "SceneOcioAcesSpec",
    "MasterOcioAcesManifest",
    "normalize_storytelling_mode",
    "sanitize_ocio_yaml_string",
    "compute_idt_matrix_metrics",
    "compute_spectral_metamerism_scores",
    "compute_ap1_gamut_excursion",
    "compute_cv_per_stop",
    "build_ocio_aces_prompt_token",
    "render_ocio_aces_prompt_token",
    "get_domain_ocio_aces_profile",
    "evaluate_scene_ocio_aces",
    "validate_ocio_aces_manifest",
    "heal_ocio_aces_manifest",
    "compile_ocio_aces_manifest",
    "synthesize_ocio_aces_manifest",
    "get_ocio_aces_telemetry_metrics",
    "compile_ocio_aces_json",
    "compile_aces_pipeline_config_ocio",
    "compile_camera_spectral_metamerism_csv",
    "compile_ocio_color_pipeline_brief_md",
    "export_ocio_aces_manifest_json",
    "export_aces_pipeline_config_ocio",
    "export_camera_spectral_metamerism_csv",
    "export_ocio_color_pipeline_brief_md",
    "export_all_ocio_aces_artifacts",
    "export_ocio_aces_bundle",
]
