"""Brand Safety Guardrails, Delta-E Color Lock & Client Revision Patch Engine (PM-FEAT-052).

Enforces automated brand compliance guardrails (CIEDE2000 Delta-E palette lock,
forbidden/regulatory terms, hero screen-time floor, and end-card hold duration),
parses client review notes into structured reversible revision patches, applies
patches with full downstream rehydration and cost/runtime/OTIO blast-radius
calculation, formats [BRAND_GUARD: ...] telemetry tokens, and exports
JSON/CSV/Markdown/Patch bundle artifacts.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple, Union

from omni_director.schemas import (
    BrandGuidelineRuleSpec,
    BrandRuleCategoryEnum,
    BrandSafetySeverityEnum,
    BrandSafetyViolationSpec,
    MasterBrandRevisionManifest,
    MasterProductionBible,
    PatchBlastRadiusSpec,
    PatchStatusEnum,
    RevisionPatchOperationSpec,
    RevisionPatchTargetEnum,
    StorytellingMode,
    __version__,
)

MIN_SCENE_DURATION_SEC: int = 4
MAX_SCENE_DURATION_SEC: int = 20

DEFAULT_FORBIDDEN_TERMS: Tuple[str, ...] = (
    "unbreakable",
    "reckless",
    "clearance sale",
    "guaranteed miracle",
    "100% cure",
    "risk-free returns",
    "illegal street race",
    "zero side effects",
)

DEFAULT_REGULATORY_TERMS: Tuple[str, ...] = (
    "guaranteed cure",
    "miracle results",
    "scientifically proven to cure",
    "fdapproved miracle",
)

_HEX_COLOR_RE = re.compile(r"^#?(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
_TIME_RANGE_RE = re.compile(r"(\d{2}):(\d{2})\s*-\s*(\d{2}):(\d{2})")
_EXT_SEC_RE = re.compile(r"\+\s*(\d+(?:\.\d+)?)\s*s", re.IGNORECASE)


def _to_plain(obj: Any) -> Any:
    """Recursively converts Pydantic models and enums into plain Python objects."""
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


def _get(obj: Any, key: str, default: Any = None) -> Any:
    """Safely extracts a field from a dict or object attribute."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _normalize_hex(hex_str: str) -> str:
    """Normalizes a 3/6/8-digit sRGB hex string to uppercase #RRGGBB."""
    raw = str(hex_str or "").strip().lstrip("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    elif len(raw) == 8:
        raw = raw[:6]
    if len(raw) != 6 or not re.fullmatch(r"[0-9a-fA-F]{6}", raw):
        raise ValueError(f"Invalid sRGB hex color: '{hex_str}'")
    return f"#{raw.upper()}"


def _hex_to_rgb(hex_str: str) -> Tuple[float, float, float]:
    norm = _normalize_hex(hex_str).lstrip("#")
    r = int(norm[0:2], 16) / 255.0
    g = int(norm[2:4], 16) / 255.0
    b = int(norm[4:6], 16) / 255.0
    return r, g, b


def _srgb_to_lab(hex_str: str) -> Tuple[float, float, float]:
    """Converts sRGB hex color to CIE L*a*b* (D65 illuminant, 2-deg observer)."""
    r, g, b = _hex_to_rgb(hex_str)

    def _linearize(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    rl = _linearize(r)
    gl = _linearize(g)
    bl = _linearize(b)

    x = (rl * 0.4124564 + gl * 0.3575761 + bl * 0.1804375) * 100.0
    y = (rl * 0.2126729 + gl * 0.7151522 + bl * 0.0721750) * 100.0
    z = (rl * 0.0193339 + gl * 0.1191920 + bl * 0.9503041) * 100.0

    # D65 white point
    xn, yn, zn = 95.047, 100.000, 108.883
    epsilon = (6.0 / 29.0) ** 3
    kappa = (29.0 / 3.0) ** 3

    def _f(t: float) -> float:
        return t ** (1.0 / 3.0) if t > epsilon else (kappa * t + 16.0) / 116.0

    fx = _f(x / xn)
    fy = _f(y / yn)
    fz = _f(z / zn)

    l_star = 116.0 * fy - 16.0
    a_star = 500.0 * (fx - fy)
    b_star = 200.0 * (fy - fz)
    return l_star, a_star, b_star


def compute_hex_delta_e(hex_a: str, hex_b: str) -> float:
    """Computes pure-Python CIEDE2000 perceptual Delta-E between two sRGB hex colors."""
    l1, a1, b1 = _srgb_to_lab(hex_a)
    l2, a2, b2 = _srgb_to_lab(hex_b)

    if abs(l1 - l2) < 1e-12 and abs(a1 - a2) < 1e-12 and abs(b1 - b2) < 1e-12:
        return 0.0

    c1 = math.hypot(a1, b1)
    c2 = math.hypot(a2, b2)
    c_bar = 0.5 * (c1 + c2)
    c_bar7 = c_bar ** 7
    pow25_7 = 25.0 ** 7
    g_factor = 0.5 * (1.0 - math.sqrt(c_bar7 / (c_bar7 + pow25_7)))

    a1_prime = (1.0 + g_factor) * a1
    a2_prime = (1.0 + g_factor) * a2
    c1_prime = math.hypot(a1_prime, b1)
    c2_prime = math.hypot(a2_prime, b2)

    def _hue_deg(ap: float, bp: float) -> float:
        if abs(ap) < 1e-12 and abs(bp) < 1e-12:
            return 0.0
        deg = math.degrees(math.atan2(bp, ap))
        return deg + 360.0 if deg < 0.0 else deg

    h1_prime = _hue_deg(a1_prime, b1)
    h2_prime = _hue_deg(a2_prime, b2)

    d_l_prime = l2 - l1
    d_c_prime = c2_prime - c1_prime

    c_prod = c1_prime * c2_prime
    if c_prod < 1e-12:
        d_h_prime = 0.0
    else:
        dh = h2_prime - h1_prime
        if abs(dh) <= 180.0:
            d_h_prime = dh
        elif dh > 180.0:
            d_h_prime = dh - 360.0
        else:
            d_h_prime = dh + 360.0

    d_big_h_prime = 2.0 * math.sqrt(c_prod) * math.sin(math.radians(d_h_prime / 2.0))

    l_bar_prime = 0.5 * (l1 + l2)
    c_bar_prime = 0.5 * (c1_prime + c2_prime)

    if c_prod < 1e-12:
        h_bar_prime = h1_prime + h2_prime
    elif abs(h1_prime - h2_prime) <= 180.0:
        h_bar_prime = 0.5 * (h1_prime + h2_prime)
    elif (h1_prime + h2_prime) < 360.0:
        h_bar_prime = 0.5 * (h1_prime + h2_prime + 360.0)
    else:
        h_bar_prime = 0.5 * (h1_prime + h2_prime - 360.0)

    t_factor = (
        1.0
        - 0.17 * math.cos(math.radians(h_bar_prime - 30.0))
        + 0.24 * math.cos(math.radians(2.0 * h_bar_prime))
        + 0.32 * math.cos(math.radians(3.0 * h_bar_prime + 6.0))
        - 0.20 * math.cos(math.radians(4.0 * h_bar_prime - 63.0))
    )

    d_theta = 30.0 * math.exp(-(((h_bar_prime - 275.0) / 25.0) ** 2))
    c_bar_prime7 = c_bar_prime ** 7
    r_c = 2.0 * math.sqrt(c_bar_prime7 / (c_bar_prime7 + pow25_7))
    l_minus_50_sq = (l_bar_prime - 50.0) ** 2
    s_l = 1.0 + (0.015 * l_minus_50_sq) / math.sqrt(20.0 + l_minus_50_sq)
    s_c = 1.0 + 0.045 * c_bar_prime
    s_h = 1.0 + 0.015 * c_bar_prime * t_factor
    r_t = -math.sin(math.radians(2.0 * d_theta)) * r_c

    term_l = d_l_prime / s_l
    term_c = d_c_prime / s_c
    term_h = d_big_h_prime / s_h

    delta_e = math.sqrt(
        term_l * term_l
        + term_c * term_c
        + term_h * term_h
        + r_t * term_c * term_h
    )
    return round(delta_e, 4)


def _resolve_domain_key(bible: Any) -> str:
    raw_arch = _get(bible, "domain_archetype", None) or _get(bible, "commercial_domain", None)
    arch_str = str(_to_plain(raw_arch) or "").strip().lower()
    if arch_str:
        return arch_str
    return "general"


def _extract_valid_palette_hexes(bible: Any) -> List[str]:
    raw_palette = list(_get(bible, "color_palette", None) or [])
    valid: List[str] = []
    for item in raw_palette:
        s = str(item or "").strip()
        if _HEX_COLOR_RE.match(s):
            try:
                valid.append(_normalize_hex(s))
            except ValueError:
                pass
    return valid


def _estimate_scene_duration_sec(scene: Any, bible: Any) -> float:
    ts = str(_get(scene, "timestamp_range", "") or "").strip()
    m = _TIME_RANGE_RE.search(ts)
    if m:
        start_s = int(m.group(1)) * 60 + int(m.group(2))
        end_s = int(m.group(3)) * 60 + int(m.group(4))
        if end_s > start_s:
            return float(end_s - start_s)
    m_ext = _EXT_SEC_RE.search(ts)
    if m_ext:
        return float(m_ext.group(1))
    scenes = list(_get(bible, "scenes", None) or [])
    total_rt = float(_get(bible, "total_runtime_seconds", 32) or 32)
    return round(total_rt / max(1, len(scenes)), 2)


def _match_forbidden_term(text: str, term: str) -> bool:
    clean_term = str(term or "").strip()
    if not clean_term or not text:
        return False
    if re.fullmatch(r"[A-Za-z0-9 _-]+", clean_term):
        return bool(re.search(rf"\b{re.escape(clean_term)}\b", text, re.IGNORECASE))
    return clean_term.lower() in text.lower()


def _default_brand_rules(bible: Any) -> List[BrandGuidelineRuleSpec]:
    palette = _extract_valid_palette_hexes(bible)
    primary_hex = palette[0] if palette else "#D4AF37"
    return [
        BrandGuidelineRuleSpec(
            rule_id="BR-001",
            category=BrandRuleCategoryEnum.PALETTE_DELTA_E,
            max_delta_e=3.5,
            primary_brand_hex=primary_hex,
        ),
        BrandGuidelineRuleSpec(
            rule_id="BR-002",
            category=BrandRuleCategoryEnum.FORBIDDEN_TERM,
            forbidden_terms=list(DEFAULT_FORBIDDEN_TERMS),
            primary_brand_hex=primary_hex,
        ),
        BrandGuidelineRuleSpec(
            rule_id="BR-003",
            category=BrandRuleCategoryEnum.HERO_SCREEN_TIME,
            min_hero_sec=1.5,
            primary_brand_hex=primary_hex,
        ),
        BrandGuidelineRuleSpec(
            rule_id="BR-004",
            category=BrandRuleCategoryEnum.ENDCARD_HOLD,
            min_endcard_hold_sec=1.5,
            primary_brand_hex=primary_hex,
        ),
        BrandGuidelineRuleSpec(
            rule_id="BR-005",
            category=BrandRuleCategoryEnum.CLAIMS_REGULATORY,
            forbidden_terms=list(DEFAULT_REGULATORY_TERMS),
            primary_brand_hex=primary_hex,
        ),
    ]


def evaluate_brand_safety_guardrails(
    bible: Any,
    brand_rules: Optional[List[Union[BrandGuidelineRuleSpec, Dict[str, Any]]]] = None,
) -> Tuple[float, int, List[BrandGuidelineRuleSpec], List[BrandSafetyViolationSpec]]:
    """Evaluates brand safety rules (Delta-E palette, forbidden copy, hero time, end-card hold).

    Returns (brand_safety_score, blocking_violations_count, rules, violations).
    """
    if brand_rules is None:
        rules = _default_brand_rules(bible)
    else:
        rules = [
            r if isinstance(r, BrandGuidelineRuleSpec) else BrandGuidelineRuleSpec.model_validate(r)
            for r in brand_rules
        ]

    scenes = list(_get(bible, "scenes", None) or [])
    palette_hexes = _extract_valid_palette_hexes(bible)
    violations: List[BrandSafetyViolationSpec] = []
    viol_idx = 0

    def _next_id() -> str:
        nonlocal viol_idx
        viol_idx += 1
        return f"BRV-{viol_idx:03d}"

    for rule in rules:
        cat = rule.category
        if cat == BrandRuleCategoryEnum.PALETTE_DELTA_E:
            if palette_hexes:
                try:
                    target_hex = _normalize_hex(rule.primary_brand_hex)
                    deltas = [compute_hex_delta_e(target_hex, p_hex) for p_hex in palette_hexes]
                    min_de = min(deltas)
                    if min_de > float(rule.max_delta_e):
                        first_sc = int(_get(scenes[0], "scene_index", 1) or 1) if scenes else 1
                        violations.append(
                            BrandSafetyViolationSpec(
                                violation_id=_next_id(),
                                scene_number=first_sc,
                                rule_category=BrandRuleCategoryEnum.PALETTE_DELTA_E,
                                severity=BrandSafetySeverityEnum.VIOLATION_BLOCK,
                                measured_value=f"min_delta_e={min_de:.2f} (palette={palette_hexes[0]})",
                                expected_bound=f"delta_e<={rule.max_delta_e:.2f} vs {target_hex}",
                                remediation_patch_hint=(
                                    f"Update bible.color_palette primary swatch to {target_hex} "
                                    f"to restore perceptual delta-E <= {rule.max_delta_e:.1f}."
                                ),
                            )
                        )
                except ValueError:
                    pass

        elif cat in (BrandRuleCategoryEnum.FORBIDDEN_TERM, BrandRuleCategoryEnum.CLAIMS_REGULATORY):
            terms = list(rule.forbidden_terms or [])
            if not terms and cat == BrandRuleCategoryEnum.FORBIDDEN_TERM:
                terms = list(DEFAULT_FORBIDDEN_TERMS)
            elif not terms and cat == BrandRuleCategoryEnum.CLAIMS_REGULATORY:
                terms = list(DEFAULT_REGULATORY_TERMS)

            for sc in scenes:
                sc_num = int(_get(sc, "scene_index", 1) or 1)
                corpus_parts = [
                    str(_get(sc, "scene_title", "") or ""),
                    str(_get(sc, "omni_prose_prompt", "") or ""),
                    " ".join(str(b) for b in list(_get(sc, "action_beats", None) or [])),
                    " ".join(str(d) for d in list(_get(sc, "conversational_edit_deltas", None) or [])),
                ]
                corpus = " ".join(corpus_parts)
                for term in terms:
                    if _match_forbidden_term(corpus, term):
                        violations.append(
                            BrandSafetyViolationSpec(
                                violation_id=_next_id(),
                                scene_number=sc_num,
                                rule_category=cat,
                                severity=BrandSafetySeverityEnum.VIOLATION_BLOCK,
                                measured_value=f"term='{term}'",
                                expected_bound="0 prohibited brand/regulatory terms",
                                remediation_patch_hint=(
                                    f"Strip or replace prohibited term '{term}' in Scene {sc_num} prompt copy."
                                ),
                            )
                        )

        elif cat == BrandRuleCategoryEnum.HERO_SCREEN_TIME:
            if scenes:
                durations = [
                    (int(_get(sc, "scene_index", i + 1) or (i + 1)), _estimate_scene_duration_sec(sc, bible))
                    for i, sc in enumerate(scenes)
                ]
                for sc_num, dur in durations:
                    if dur < float(rule.min_hero_sec):
                        sev = (
                            BrandSafetySeverityEnum.VIOLATION_BLOCK
                            if dur < 0.75
                            else BrandSafetySeverityEnum.ADVISORY
                        )
                        violations.append(
                            BrandSafetyViolationSpec(
                                violation_id=_next_id(),
                                scene_number=sc_num,
                                rule_category=BrandRuleCategoryEnum.HERO_SCREEN_TIME,
                                severity=sev,
                                measured_value=f"{dur:.2f}s",
                                expected_bound=f">={rule.min_hero_sec:.2f}s",
                                remediation_patch_hint=(
                                    f"Extend Scene {sc_num} duration to >= {rule.min_hero_sec:.1f}s."
                                ),
                            )
                        )

        elif cat == BrandRuleCategoryEnum.ENDCARD_HOLD:
            gfx = _get(bible, "master_motion_graphics", None)
            endcard = _get(gfx, "endcard", None) if gfx is not None else None
            if endcard is not None:
                hold_sec = float(_get(endcard, "duration_sec", rule.min_endcard_hold_sec) or 0.0)
                tail_sc = int(
                    _get(endcard, "reserved_tail_scene_index", len(scenes) or 1) or (len(scenes) or 1)
                )
            elif scenes:
                tail_sc = int(_get(scenes[-1], "scene_index", len(scenes)) or len(scenes))
                hold_sec = _estimate_scene_duration_sec(scenes[-1], bible)
            else:
                tail_sc = 1
                hold_sec = float(rule.min_endcard_hold_sec)

            if hold_sec < float(rule.min_endcard_hold_sec):
                sev = (
                    BrandSafetySeverityEnum.VIOLATION_BLOCK
                    if hold_sec < 1.0
                    else BrandSafetySeverityEnum.ADVISORY
                )
                violations.append(
                    BrandSafetyViolationSpec(
                        violation_id=_next_id(),
                        scene_number=tail_sc,
                        rule_category=BrandRuleCategoryEnum.ENDCARD_HOLD,
                        severity=sev,
                        measured_value=f"{hold_sec:.2f}s",
                        expected_bound=f">={rule.min_endcard_hold_sec:.2f}s",
                        remediation_patch_hint=(
                            f"Hold tail end-card in Scene {tail_sc} for >= {rule.min_endcard_hold_sec:.1f}s."
                        ),
                    )
                )

    blocking_count = sum(
        1 for v in violations if v.severity == BrandSafetySeverityEnum.VIOLATION_BLOCK
    )
    advisory_count = sum(
        1 for v in violations if v.severity == BrandSafetySeverityEnum.ADVISORY
    )
    score = max(0.0, round(100.0 - (blocking_count * 18.0) - (advisory_count * 5.0), 2))
    return score, blocking_count, rules, violations


def _infer_patch_target(target_param: str, comment: str, edit_delta: str) -> RevisionPatchTargetEnum:
    corpus = f"{target_param} {comment} {edit_delta}".lower()
    if any(k in corpus for k in ("duration", "runtime", "pacing", "hold", "extend", "trim")):
        return RevisionPatchTargetEnum.SCENE_DURATION
    if any(k in corpus for k in ("lens", "focal", "mm", "aperture", "t-stop", "t_stop", "optical")):
        return RevisionPatchTargetEnum.OPTICAL_LENS
    if any(k in corpus for k in ("kelvin", "lighting", "color_temp", "warm", "cool", "tungsten", "daylight")):
        return RevisionPatchTargetEnum.LIGHTING_KELVIN
    if any(k in corpus for k in ("lufs", "audio", "loudness", "mix", "db", "volume")):
        return RevisionPatchTargetEnum.AUDIO_LUFS
    if any(k in corpus for k in ("palette", "hex", "swatch", "delta_e", "brand_color", "#")):
        return RevisionPatchTargetEnum.BRAND_PALETTE
    return RevisionPatchTargetEnum.PROMPT_COPY


def _read_fixture_kelvin(fix: Any, default: int = 5600) -> int:
    """Reads correlated color temperature from a StudioLightFixtureSpec (cct_kelvin) or dict."""
    if isinstance(fix, dict):
        val = fix.get("cct_kelvin", fix.get("color_temp_kelvin", default))
    elif hasattr(fix, "cct_kelvin"):
        val = getattr(fix, "cct_kelvin", default)
    elif hasattr(fix, "color_temp_kelvin"):
        val = getattr(fix, "color_temp_kelvin", default)
    else:
        val = default
    return int(val or default)


def _write_fixture_kelvin(fix: Any, new_k: int) -> None:
    """Updates correlated color temperature on a StudioLightFixtureSpec (cct_kelvin) or dict."""
    if isinstance(fix, dict):
        if "cct_kelvin" in fix or "color_temp_kelvin" not in fix:
            fix["cct_kelvin"] = new_k
        else:
            fix["color_temp_kelvin"] = new_k
    elif hasattr(fix, "cct_kelvin"):
        fix.cct_kelvin = new_k
    elif hasattr(fix, "color_temp_kelvin"):
        fix.color_temp_kelvin = new_k


def _extract_scene_old_new_values(
    bible: Any,
    scene: Any,
    target_field: RevisionPatchTargetEnum,
    comment: str,
    edit_delta: str,
) -> Tuple[str, str]:
    corpus = f"{edit_delta} {comment}".strip()
    if target_field == RevisionPatchTargetEnum.SCENE_DURATION:
        cur_dur = int(round(_estimate_scene_duration_sec(scene, bible)))
        m_sec = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:s|sec|seconds?)\b", corpus, re.IGNORECASE)
        if m_sec:
            new_dur = max(
                MIN_SCENE_DURATION_SEC,
                min(MAX_SCENE_DURATION_SEC, int(round(float(m_sec.group(1))))),
            )
        else:
            new_dur = min(MAX_SCENE_DURATION_SEC, cur_dur + 2) if cur_dur < 10 else cur_dur
        return f"{cur_dur}s", f"{new_dur}s"

    if target_field == RevisionPatchTargetEnum.OPTICAL_LENS:
        cam = _get(scene, "craft_camera", None)
        opt = _get(scene, "optical_lens", None)
        cur_mm = int(_get(opt, "focal_length_mm", _get(cam, "focal_length_mm", 35)) or 35)
        m_mm = re.search(r"\b(\d{2,3})\s*mm\b", corpus, re.IGNORECASE)
        if m_mm:
            new_mm = max(12, min(200, int(m_mm.group(1))))
        else:
            new_mm = 50 if cur_mm != 50 else 85
        return f"{cur_mm}mm", f"{new_mm}mm"

    if target_field == RevisionPatchTargetEnum.LIGHTING_KELVIN:
        rig = _get(scene, "lighting_rig", None) or _get(bible, "master_lighting_rig", None)
        fixtures = list(_get(rig, "fixtures", None) or [])
        cur_k = _read_fixture_kelvin(fixtures[0], 5600) if fixtures else 5600
        m_k = re.search(r"\b(2\d{3}|3\d{3}|4\d{3}|5\d{3}|6\d{3}|7\d{3})\s*k?\b", corpus, re.IGNORECASE)
        if m_k:
            new_k = int(m_k.group(1))
        elif "warm" in corpus.lower():
            new_k = max(2700, cur_k - 600)
        elif "cool" in corpus.lower():
            new_k = min(6500, cur_k + 600)
        else:
            new_k = 4800 if cur_k != 4800 else 5600
        return f"{cur_k}K", f"{new_k}K"

    if target_field == RevisionPatchTargetEnum.AUDIO_LUFS:
        mixer = _get(bible, "master_audio_mixer", None)
        cur_lufs = float(_get(mixer, "master_lufs_target", -23.0) or -23.0)
        m_lufs = re.search(r"(-\d{2}(?:\.\d+)?)\s*lufs", corpus, re.IGNORECASE)
        new_lufs = float(m_lufs.group(1)) if m_lufs else -24.0
        return f"{cur_lufs:.1f} LUFS", f"{new_lufs:.1f} LUFS"

    if target_field == RevisionPatchTargetEnum.BRAND_PALETTE:
        palette = _extract_valid_palette_hexes(bible)
        cur_hex = palette[0] if palette else "#2C3E50"
        m_hex = re.search(r"#[0-9a-fA-F]{6}\b", corpus)
        new_hex = _normalize_hex(m_hex.group(0)) if m_hex else cur_hex
        return cur_hex, new_hex

    # PROMPT_COPY
    prompt = str(_get(scene, "omni_prose_prompt", "") or "")
    snippet = prompt[:64].strip() if prompt else "Base scene prompt copy"
    delta_text = edit_delta.strip() or comment.strip() or "Sharpened brand focal clarity and tactile micro-contrast."
    return snippet, delta_text


def parse_review_notes_to_patches(bible: Any) -> List[RevisionPatchOperationSpec]:
    """Extracts actionable client review notes into structured revision patches.

    Falls back to clean proposed optimization/hold cues when no unresolved client
    review annotations exist.
    """
    scenes = list(_get(bible, "scenes", None) or [])
    scene_by_idx = {int(_get(sc, "scene_index", i + 1) or (i + 1)): sc for i, sc in enumerate(scenes)}
    default_scene = scenes[0] if scenes else None

    review_manifest = _get(bible, "master_client_review", None) or _get(bible, "client_review", None)
    patches: List[RevisionPatchOperationSpec] = []

    if review_manifest is not None:
        scene_reviews = list(_get(review_manifest, "scene_reviews", None) or [])
        actionable_notes: List[Tuple[int, Any]] = []
        fallback_notes: List[Tuple[int, Any]] = []

        for sr in scene_reviews:
            sc_num = int(_get(sr, "scene_index", 1) or 1)
            for note in list(_get(sr, "annotations", None) or []):
                is_resolved = bool(_get(note, "resolved", True))
                is_blocking = bool(_get(note, "blocking_gate", False))
                has_delta = bool(str(_get(note, "compiled_edit_delta", "") or "").strip())
                if not is_resolved or is_blocking or has_delta:
                    actionable_notes.append((sc_num, note))
                else:
                    fallback_notes.append((sc_num, note))

        chosen_notes = actionable_notes if actionable_notes else fallback_notes[:2]
        for idx, (sc_num, note) in enumerate(chosen_notes, start=1):
            sc = scene_by_idx.get(sc_num, default_scene)
            target_param = str(_get(note, "target_parameter", "") or "")
            comment = str(_get(note, "comment", "") or "")
            edit_delta = str(_get(note, "compiled_edit_delta", "") or "")
            target_field = _infer_patch_target(target_param, comment, edit_delta)
            old_val, new_val = _extract_scene_old_new_values(
                bible, sc, target_field, comment, edit_delta
            )
            patches.append(
                RevisionPatchOperationSpec(
                    patch_id=f"PATCH-{idx:03d}",
                    source_review_note_id=str(_get(note, "note_id", f"REV-{idx:03d}")),
                    scene_number=max(1, sc_num),
                    target_field=target_field,
                    old_value=old_val,
                    new_value=new_val,
                    rationale=comment or "Client review alignment cue",
                    status=PatchStatusEnum.PROPOSED,
                )
            )

    if not patches:
        sc1 = scenes[0] if scenes else None
        sc1_num = int(_get(sc1, "scene_index", 1) or 1) if sc1 is not None else 1
        old_lufs, new_lufs = _extract_scene_old_new_values(
            bible, sc1, RevisionPatchTargetEnum.AUDIO_LUFS, "Broadcast ATSC A/85 loudness alignment", ""
        )
        patches.append(
            RevisionPatchOperationSpec(
                patch_id="PATCH-001",
                source_review_note_id=None,
                scene_number=sc1_num,
                target_field=RevisionPatchTargetEnum.AUDIO_LUFS,
                old_value=old_lufs,
                new_value=new_lufs,
                rationale="Ensure ATSC A/85 (-24.0 LUFS) commercial loudness alignment across final mix.",
                status=PatchStatusEnum.PROPOSED,
            )
        )
        if len(scenes) >= 2:
            tail_sc = scenes[-1]
            tail_num = int(_get(tail_sc, "scene_index", len(scenes)) or len(scenes))
            old_k, new_k = _extract_scene_old_new_values(
                bible, tail_sc, RevisionPatchTargetEnum.LIGHTING_KELVIN, "Brand end-card key polish", ""
            )
            patches.append(
                RevisionPatchOperationSpec(
                    patch_id="PATCH-002",
                    source_review_note_id=None,
                    scene_number=tail_num,
                    target_field=RevisionPatchTargetEnum.LIGHTING_KELVIN,
                    old_value=old_k,
                    new_value=new_k,
                    rationale="Proposed tail-scene lighting key optimization for hero end-card legibility.",
                    status=PatchStatusEnum.PROPOSED,
                )
            )

    return patches


def _compute_bible_sha256(bible: Any) -> str:
    if hasattr(bible, "model_dump_json"):
        payload = bible.model_dump_json()
    else:
        payload = json.dumps(_to_plain(bible), sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _recalculate_sequential_timestamps(bible: MasterProductionBible, patched_scene_idx: int, new_dur_sec: int) -> None:
    """Updates scene timestamp_range sequentially while enforcing Mode B 40s ceiling and preserving extension labels."""
    scenes = list(bible.scenes or [])
    if not scenes:
        return

    durations: List[int] = []
    for sc in scenes:
        cur_dur = int(round(_estimate_scene_duration_sec(sc, bible)))
        dur = (
            max(MIN_SCENE_DURATION_SEC, min(MAX_SCENE_DURATION_SEC, new_dur_sec))
            if sc.scene_index == patched_scene_idx
            else max(MIN_SCENE_DURATION_SEC, cur_dur)
        )
        durations.append(dur)

    is_mode_b = getattr(bible, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
    if is_mode_b and sum(durations) > 40:
        max_cap = 40
        n_scenes = len(scenes)
        if n_scenes == 1:
            durations[0] = min(max_cap, durations[0])
        else:
            patched_pos = next((i for i, sc in enumerate(scenes) if sc.scene_index == patched_scene_idx), None)
            if patched_pos is not None:
                max_patched = max(MIN_SCENE_DURATION_SEC, max_cap - MIN_SCENE_DURATION_SEC * (n_scenes - 1))
                patched_dur = min(durations[patched_pos], max_patched)
                remaining_budget = max_cap - patched_dur
                other_indices = [i for i in range(n_scenes) if i != patched_pos]
                other_sum = max(1, sum(durations[i] for i in other_indices))
                scaled: Dict[int, int] = {patched_pos: patched_dur}
                for i in other_indices:
                    prop = int(math.floor(remaining_budget * (durations[i] / other_sum)))
                    scaled[i] = max(MIN_SCENE_DURATION_SEC, prop)
                while sum(scaled.values()) > max_cap:
                    reducible = [i for i in other_indices if scaled[i] > MIN_SCENE_DURATION_SEC]
                    if not reducible:
                        if scaled[patched_pos] > MIN_SCENE_DURATION_SEC:
                            scaled[patched_pos] -= 1
                        else:
                            break
                    else:
                        tallest = max(reducible, key=lambda idx: scaled[idx])
                        scaled[tallest] -= 1
                while sum(scaled.values()) < max_cap:
                    add_target = max(other_indices, key=lambda idx: durations[idx] - scaled[idx])
                    scaled[add_target] += 1
                durations = [scaled[i] for i in range(n_scenes)]
            else:
                total_cur = max(1, sum(durations))
                durations = [max(MIN_SCENE_DURATION_SEC, int(math.floor(max_cap * (d / total_cur)))) for d in durations]
                while sum(durations) > max_cap:
                    tallest = max(range(n_scenes), key=lambda idx: durations[idx])
                    if durations[tallest] <= MIN_SCENE_DURATION_SEC:
                        break
                    durations[tallest] -= 1

    cursor = 0
    for sc, dur in zip(scenes, durations):
        start_m, start_s = divmod(cursor, 60)
        end_cursor = cursor + dur
        end_m, end_s = divmod(end_cursor, 60)
        new_span = f"{start_m:02d}:{start_s:02d} - {end_m:02d}:{end_s:02d}"
        cur_ts = str(sc.timestamp_range or "").strip()
        if _TIME_RANGE_RE.search(cur_ts):
            sc.timestamp_range = _TIME_RANGE_RE.sub(new_span, cur_ts, count=1)
        elif re.search(r"\+\s*\d*s|extension", cur_ts, re.IGNORECASE):
            sc.timestamp_range = f"+{dur}s extension ({new_span})"
        else:
            sc.timestamp_range = new_span
        cursor = end_cursor

    ceiling = 40 if is_mode_b else 60
    bible.total_runtime_seconds = max(8, min(ceiling, cursor))


def _rehydrate_downstream_specs(bible: MasterProductionBible) -> None:
    """Safely recalculates downstream budget, compute, VFX, wrap, and OTIO manifests."""
    # Clear derived manifests so _backfill_production_specs recalculates them cleanly
    for attr in (
        "master_aicp_bid",
        "aicp_bid",
        "master_aicp_budget",
        "aicp_budget",
        "master_render_economics_spec",
        "master_vfx_turnover",
        "master_insurance_wrap",
        "master_editorial_conform",
        "master_dco_matrix",
        "master_audio_turnover",
        "master_otio_coherence",
    ):
        if hasattr(bible, attr):
            try:
                object.__setattr__(bible, attr, None)
            except Exception:
                pass

    for sc in bible.scenes:
        for sc_attr in (
            "compute_estimate_spec",
            "vfx_turnover_spec",
            "scene_wrap_exposure_usd",
            "conform_lock_spec",
            "dco_participation_spec",
            "audio_turnover_spec",
            "otio_sync_token",
        ):
            if hasattr(sc, sc_attr):
                try:
                    setattr(sc, sc_attr, None)
                except Exception:
                    pass

    arch = _resolve_domain_key(bible)
    try:
        from omni_director.agents.agent import _backfill_production_specs

        _backfill_production_specs(bible, arch)
        return
    except Exception:
        pass

    # Safe standalone fallback if agent orchestrator cannot be imported in isolation
    try:
        from omni_director.tools.vfx_turnover import synthesize_vfx_turnover_manifest

        bible.master_vfx_turnover = synthesize_vfx_turnover_manifest(bible)
    except Exception:
        pass
    try:
        from omni_director.tools.insurance_wrap_actuals import synthesize_insurance_wrap_manifest

        bible.master_insurance_wrap = synthesize_insurance_wrap_manifest(bible)
    except Exception:
        pass
    try:
        from omni_director.tools.editorial_conform import synthesize_editorial_conform_manifest

        bible.master_editorial_conform = synthesize_editorial_conform_manifest(bible)
    except Exception:
        pass
    try:
        from omni_director.tools.dco_campaign_matrix import compile_dco_campaign_matrix

        bible.master_dco_matrix = compile_dco_campaign_matrix(bible)
    except Exception:
        pass
    try:
        from omni_director.tools.audio_aaf_turnover import compile_audio_turnover_manifest

        bible.master_audio_turnover = compile_audio_turnover_manifest(bible)
    except Exception:
        pass
    try:
        from omni_director.tools.otio_coherence import compile_otio_coherence_manifest

        bible.master_otio_coherence = compile_otio_coherence_manifest(bible, auto_reconcile=True)
    except Exception:
        pass


def _safe_float_metric(obj: Any, path: Tuple[str, ...], default: float = 0.0) -> float:
    cur = obj
    for key in path:
        cur = _get(cur, key, None)
        if cur is None:
            return default
    try:
        return float(cur)
    except (TypeError, ValueError):
        return default


def apply_revision_patches(
    bible: MasterProductionBible,
    operations: Iterable[Union[RevisionPatchOperationSpec, Dict[str, Any]]],
    rehydrate: bool = True,
) -> Tuple[MasterProductionBible, MasterBrandRevisionManifest]:
    """Applies structured revision patches to a deep-copied MasterProductionBible.

    Recomputes downstream production specs when rehydrate=True and calculates
    the exact cross-department cost, runtime, and OTIO blast radius.
    """
    updated = bible.model_copy(deep=True)
    rollback_sha256 = _compute_bible_sha256(bible)

    old_runtime = float(updated.total_runtime_seconds)
    old_aicp = _safe_float_metric(updated, ("master_aicp_bid", "top_sheet", "grand_total"), 0.0)
    old_compute = _safe_float_metric(updated, ("master_render_economics_spec", "dry_run_billable_usd"), 0.0)
    old_vfx = _safe_float_metric(updated, ("master_vfx_turnover", "total_vendor_bid_usd"), 0.0)
    old_wrap = _safe_float_metric(updated, ("master_insurance_wrap", "net_variance_usd"), 0.0)

    ops_list = [
        op if isinstance(op, RevisionPatchOperationSpec) else RevisionPatchOperationSpec.model_validate(op)
        for op in operations
    ]

    scene_by_idx = {sc.scene_index: sc for sc in updated.scenes}
    applied_ops: List[RevisionPatchOperationSpec] = []
    impacted_checks: List[str] = []
    requires_re_render = False

    def _add_check(chk_id: str) -> None:
        if chk_id not in impacted_checks:
            impacted_checks.append(chk_id)

    for op in ops_list:
        if op.status == PatchStatusEnum.REVERTED:
            applied_ops.append(op.model_copy(deep=True))
            continue

        sc = scene_by_idx.get(op.scene_number) or (updated.scenes[0] if updated.scenes else None)
        if sc is None:
            applied_ops.append(op.model_copy(deep=True))
            continue

        tf = op.target_field
        if tf == RevisionPatchTargetEnum.SCENE_DURATION:
            m_num = re.search(r"(\d+(?:\.\d+)?)", str(op.new_value or ""))
            if m_num:
                new_dur = max(
                    MIN_SCENE_DURATION_SEC,
                    min(MAX_SCENE_DURATION_SEC, int(round(float(m_num.group(1))))),
                )
                _recalculate_sequential_timestamps(updated, sc.scene_index, new_dur)
                requires_re_render = True
                _add_check("CHK-05")
                _add_check("CHK-10")

        elif tf == RevisionPatchTargetEnum.OPTICAL_LENS:
            m_mm = re.search(r"(\d{2,3})", str(op.new_value or ""))
            if m_mm:
                new_mm = max(10, min(500, int(m_mm.group(1))))
                if sc.craft_camera is not None:
                    sc.craft_camera.focal_length_mm = new_mm
                    if getattr(sc.craft_camera, "optical_lens", None) is not None:
                        sc.craft_camera.optical_lens.focal_length_mm = new_mm
                if sc.optical_lens is not None:
                    sc.optical_lens.focal_length_mm = new_mm
                requires_re_render = True
                _add_check("CHK-01")

        elif tf == RevisionPatchTargetEnum.LIGHTING_KELVIN:
            m_k = re.search(r"(\d{4})", str(op.new_value or ""))
            if m_k:
                new_k = max(2000, min(10000, int(m_k.group(1))))
                if sc.lighting_rig is not None and sc.lighting_rig.fixtures:
                    for fix in sc.lighting_rig.fixtures:
                        _write_fixture_kelvin(fix, new_k)
                elif updated.master_lighting_rig is not None and updated.master_lighting_rig.fixtures:
                    for fix in updated.master_lighting_rig.fixtures:
                        _write_fixture_kelvin(fix, new_k)
                if sc.blocking_spec is not None and hasattr(sc.blocking_spec, "color_temp_kelvin"):
                    sc.blocking_spec.color_temp_kelvin = new_k
                requires_re_render = True
                _add_check("CHK-02")

        elif tf == RevisionPatchTargetEnum.PROMPT_COPY:
            cur_prompt = sc.omni_prose_prompt or ""
            old_v = str(op.old_value or "")
            new_v = str(op.new_value or "")
            if old_v and old_v in cur_prompt:
                sc.omni_prose_prompt = re.sub(r"\s{2,}", " ", cur_prompt.replace(old_v, new_v)).strip()
            elif old_v and re.search(re.escape(old_v), cur_prompt, re.IGNORECASE):
                sc.omni_prose_prompt = re.sub(
                    r"\s{2,}", " ", re.sub(re.escape(old_v), new_v, cur_prompt, flags=re.IGNORECASE)
                ).strip()
            elif new_v:
                sc.omni_prose_prompt = (cur_prompt.rstrip() + f" {new_v}").strip()
            requires_re_render = True
            _add_check("CHK-11")

        elif tf == RevisionPatchTargetEnum.AUDIO_LUFS:
            m_lufs = re.search(r"(-?\d+(?:\.\d+)?)", str(op.new_value or ""))
            if m_lufs:
                new_lufs = float(m_lufs.group(1))
                if updated.master_audio_mixer is not None:
                    updated.master_audio_mixer.master_lufs_target = new_lufs
                if sc.foley_me_spec is not None:
                    sc.foley_me_spec.me_lufs_integrated = new_lufs
                qc_obj = getattr(updated, "master_broadcast_qc", None)
                if qc_obj is not None and getattr(qc_obj, "loudness_compliance", None) is not None:
                    qc_obj.loudness_compliance.target_integrated_lufs = new_lufs
                    qc_obj.loudness_compliance.measured_integrated_lufs = new_lufs
                _add_check("CHK-03")

        elif tf == RevisionPatchTargetEnum.BRAND_PALETTE:
            m_hex = re.search(r"#?[0-9a-fA-F]{6}", str(op.new_value or ""))
            if m_hex:
                new_hex = _normalize_hex(m_hex.group(0))
                old_hex_norm: Optional[str] = None
                if op.old_value:
                    try:
                        old_hex_norm = _normalize_hex(op.old_value)
                    except ValueError:
                        old_hex_norm = None
                palette = list(updated.color_palette or [])
                replaced = False
                if old_hex_norm:
                    for idx_p, p_val in enumerate(palette):
                        try:
                            if _normalize_hex(p_val) == old_hex_norm:
                                palette[idx_p] = new_hex
                                replaced = True
                                break
                        except ValueError:
                            pass
                if not replaced:
                    if palette:
                        palette[0] = new_hex
                    else:
                        palette = [new_hex]
                updated.color_palette = palette
                requires_re_render = True
                _add_check("CHK-11")

        applied_ops.append(op.model_copy(update={"status": PatchStatusEnum.APPLIED}))

    def _apply_patch_effect(target_bible: MasterProductionBible, patch_op: RevisionPatchOperationSpec) -> None:
        sc_map = {s.scene_index: s for s in target_bible.scenes}
        target_sc = sc_map.get(patch_op.scene_number) or (
            target_bible.scenes[0] if target_bible.scenes else None
        )
        if target_sc is None:
            return
        p_tf = patch_op.target_field
        if p_tf == RevisionPatchTargetEnum.OPTICAL_LENS:
            m_mm = re.search(r"(\d{2,3})", str(patch_op.new_value or ""))
            if m_mm:
                new_mm = max(10, min(500, int(m_mm.group(1))))
                if target_sc.craft_camera is not None:
                    target_sc.craft_camera.focal_length_mm = new_mm
                    if getattr(target_sc.craft_camera, "optical_lens", None) is not None:
                        target_sc.craft_camera.optical_lens.focal_length_mm = new_mm
                if target_sc.optical_lens is not None:
                    target_sc.optical_lens.focal_length_mm = new_mm
        elif p_tf == RevisionPatchTargetEnum.LIGHTING_KELVIN:
            m_k = re.search(r"(\d{4})", str(patch_op.new_value or ""))
            if m_k:
                new_k = max(2000, min(10000, int(m_k.group(1))))
                if target_sc.lighting_rig is not None and target_sc.lighting_rig.fixtures:
                    for fix in target_sc.lighting_rig.fixtures:
                        _write_fixture_kelvin(fix, new_k)
                elif target_bible.master_lighting_rig is not None and target_bible.master_lighting_rig.fixtures:
                    for fix in target_bible.master_lighting_rig.fixtures:
                        _write_fixture_kelvin(fix, new_k)
                if target_sc.blocking_spec is not None and hasattr(target_sc.blocking_spec, "color_temp_kelvin"):
                    target_sc.blocking_spec.color_temp_kelvin = new_k
        elif p_tf == RevisionPatchTargetEnum.AUDIO_LUFS:
            m_lufs = re.search(r"(-?\d+(?:\.\d+)?)", str(patch_op.new_value or ""))
            if m_lufs:
                new_lufs = float(m_lufs.group(1))
                if target_bible.master_audio_mixer is not None:
                    target_bible.master_audio_mixer.master_lufs_target = new_lufs
                if target_sc.foley_me_spec is not None:
                    target_sc.foley_me_spec.me_lufs_integrated = new_lufs
                qc_obj = getattr(target_bible, "master_broadcast_qc", None)
                if qc_obj is not None and getattr(qc_obj, "loudness_compliance", None) is not None:
                    qc_obj.loudness_compliance.target_integrated_lufs = new_lufs
                    qc_obj.loudness_compliance.measured_integrated_lufs = new_lufs
                at_obj = getattr(target_bible, "master_audio_turnover", None)
                if at_obj is not None and getattr(at_obj, "bus_mappings", None):
                    for bus in at_obj.bus_mappings:
                        bus.lufs_target = new_lufs

    if rehydrate:
        _rehydrate_downstream_specs(updated)
        # Re-apply targeted spec overrides in case backfill populated missing containers
        for op in applied_ops:
            if op.status == PatchStatusEnum.APPLIED and op.target_field in (
                RevisionPatchTargetEnum.OPTICAL_LENS,
                RevisionPatchTargetEnum.LIGHTING_KELVIN,
                RevisionPatchTargetEnum.AUDIO_LUFS,
            ):
                _apply_patch_effect(updated, op)
        # Re-sync OTIO coherence after any re-applied overrides
        try:
            from omni_director.tools.otio_coherence import compile_otio_coherence_manifest

            updated.master_otio_coherence = compile_otio_coherence_manifest(updated, auto_reconcile=True)
        except Exception:
            pass

    new_runtime = float(updated.total_runtime_seconds)
    new_aicp = _safe_float_metric(updated, ("master_aicp_bid", "top_sheet", "grand_total"), old_aicp)
    new_compute = _safe_float_metric(updated, ("master_render_economics_spec", "dry_run_billable_usd"), old_compute)
    new_vfx = _safe_float_metric(updated, ("master_vfx_turnover", "total_vendor_bid_usd"), old_vfx)
    new_wrap = _safe_float_metric(updated, ("master_insurance_wrap", "net_variance_usd"), old_wrap)

    blast_radius = PatchBlastRadiusSpec(
        delta_runtime_sec=round(new_runtime - old_runtime, 2),
        delta_aicp_usd=round(new_aicp - old_aicp, 2),
        delta_compute_usd=round(new_compute - old_compute, 2),
        delta_vfx_bid_usd=round(new_vfx - old_vfx, 2),
        delta_wrap_variance_usd=round(new_wrap - old_wrap, 2),
        otio_checks_impacted=impacted_checks,
        requires_re_render=requires_re_render,
    )

    prev_manifest = getattr(bible, "master_brand_revision", None)
    existing_rules = list(getattr(prev_manifest, "brand_rules", None) or []) or None
    prev_tag = str(getattr(prev_manifest, "revision_tag", "rev-01") or "rev-01")
    m_rev = re.search(r"(\d+)$", prev_tag)
    next_tag = f"rev-{int(m_rev.group(1)) + 1:02d}" if (m_rev and applied_ops) else prev_tag

    score, blocking_count, rules, violations = evaluate_brand_safety_guardrails(
        updated, brand_rules=existing_rules
    )

    manifest = MasterBrandRevisionManifest(
        manifest_version=__version__,
        revision_tag=next_tag,
        domain_key=_resolve_domain_key(updated),
        brand_safety_score=score,
        blocking_violations_count=blocking_count,
        brand_rules=rules,
        violations=violations,
        patch_operations=applied_ops,
        blast_radius=blast_radius,
        rollback_snapshot_sha256=rollback_sha256,
    )
    updated.master_brand_revision = manifest

    # Attach per-scene worst violation if present; clear otherwise
    viol_by_scene: Dict[int, BrandSafetyViolationSpec] = {}
    for v in violations:
        cur = viol_by_scene.get(v.scene_number)
        if cur is None or (
            v.severity == BrandSafetySeverityEnum.VIOLATION_BLOCK
            and cur.severity != BrandSafetySeverityEnum.VIOLATION_BLOCK
        ):
            viol_by_scene[v.scene_number] = v
    for sc in updated.scenes:
        sc.brand_safety_spec = viol_by_scene.get(sc.scene_index)

    return updated, manifest


def synthesize_brand_revision_manifest(
    bible: Any,
    operations: Optional[Iterable[Union[RevisionPatchOperationSpec, Dict[str, Any]]]] = None,
    brand_rules: Optional[List[Union[BrandGuidelineRuleSpec, Dict[str, Any]]]] = None,
) -> MasterBrandRevisionManifest:
    """Synthesizes a MasterBrandRevisionManifest for a MasterProductionBible (PM-FEAT-052)."""
    score, blocking_count, rules, violations = evaluate_brand_safety_guardrails(
        bible, brand_rules=brand_rules
    )
    if operations is None:
        patch_ops = parse_review_notes_to_patches(bible)
    else:
        patch_ops = [
            op if isinstance(op, RevisionPatchOperationSpec) else RevisionPatchOperationSpec.model_validate(op)
            for op in operations
        ]

    rollback_sha256 = _compute_bible_sha256(bible)

    return MasterBrandRevisionManifest(
        manifest_version=__version__,
        revision_tag="rev-01",
        domain_key=_resolve_domain_key(bible),
        brand_safety_score=score,
        blocking_violations_count=blocking_count,
        brand_rules=rules,
        violations=violations,
        patch_operations=patch_ops,
        blast_radius=PatchBlastRadiusSpec(
            delta_runtime_sec=0.0,
            delta_aicp_usd=0.0,
            delta_compute_usd=0.0,
            delta_vfx_bid_usd=0.0,
            delta_wrap_variance_usd=0.0,
            otio_checks_impacted=[],
            requires_re_render=False,
        ),
        rollback_snapshot_sha256=rollback_sha256,
    )


compile_brand_revision_manifest = synthesize_brand_revision_manifest


def format_brand_revision_token(
    bible: Any,
    scene: Optional[Any] = None,
) -> str:
    """Formats the machine-parseable [BRAND_GUARD: ...] telemetry token (PM-FEAT-052)."""
    if isinstance(bible, MasterBrandRevisionManifest):
        manifest = bible
    else:
        manifest = _get(bible, "master_brand_revision", None) or _get(bible, "brand_revision", None)

    if manifest is not None:
        rev_tag = str(_get(manifest, "revision_tag", "rev-01") or "rev-01")
        score = float(_get(manifest, "brand_safety_score", 100.0) or 100.0)
        blocks = int(_get(manifest, "blocking_violations_count", 0) or 0)
        ops = list(_get(manifest, "patch_operations", None) or [])
        applied_n = sum(
            1
            for op in ops
            if str(_to_plain(_get(op, "status", ""))).lower() == PatchStatusEnum.APPLIED.value
        )
        rules = list(_get(manifest, "brand_rules", None) or [])
        de_rule = next(
            (r for r in rules if _get(r, "category", None) == BrandRuleCategoryEnum.PALETTE_DELTA_E),
            None,
        )
        max_de = float(_get(de_rule, "max_delta_e", 3.5) or 3.5)
    else:
        rev_tag = "rev-01"
        score = 100.0
        blocks = 0
        ops = []
        applied_n = 0
        max_de = 3.5

    if scene is not None:
        sc_num = int(_get(scene, "scene_index", 1) or 1)
        sc_viol = _get(scene, "brand_safety_spec", None)
        if sc_viol is not None and _get(sc_viol, "severity", None) == BrandSafetySeverityEnum.VIOLATION_BLOCK:
            blocks = max(blocks, 1)
        sc_prefix = f"SC{sc_num:02d} | "
    else:
        sc_prefix = ""

    status_label = "VIOLATION_BLOCK" if blocks > 0 else "PASS"
    return (
        f"[BRAND_GUARD: {sc_prefix}rev={rev_tag} | score={score:.1f} | "
        f"blocks={blocks} | patches={applied_n}/{len(ops)} | "
        f"max_dE={max_de:.1f} | status={status_label}]"
    )


def _resolve_manifest(
    bible: Any,
    manifest: Optional[MasterBrandRevisionManifest],
) -> MasterBrandRevisionManifest:
    if isinstance(manifest, MasterBrandRevisionManifest):
        return manifest
    existing = _get(bible, "master_brand_revision", None) or _get(bible, "brand_revision", None)
    if isinstance(existing, MasterBrandRevisionManifest):
        return existing
    return synthesize_brand_revision_manifest(bible)


def export_brand_revision_json(manifest: MasterBrandRevisionManifest) -> str:
    """Serializes MasterBrandRevisionManifest to formatted JSON string."""
    return manifest.model_dump_json(indent=2)


def export_brand_safety_scorecard_csv(manifest: MasterBrandRevisionManifest) -> str:
    """Exports brand safety rules & violation findings scorecard CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "record_type",
        "id",
        "scene_number",
        "category",
        "severity",
        "measured_value",
        "expected_bound",
        "remediation_patch_hint",
    ])
    for v in manifest.violations:
        cat_val = v.rule_category.value if hasattr(v.rule_category, "value") else str(v.rule_category)
        sev_val = v.severity.value if hasattr(v.severity, "value") else str(v.severity)
        writer.writerow([
            "VIOLATION",
            v.violation_id,
            v.scene_number,
            cat_val,
            sev_val,
            v.measured_value,
            v.expected_bound,
            v.remediation_patch_hint,
        ])
    for r in manifest.brand_rules:
        cat_val = r.category.value if hasattr(r.category, "value") else str(r.category)
        bound = (
            f"delta_e<={r.max_delta_e:.2f}"
            if r.category == BrandRuleCategoryEnum.PALETTE_DELTA_E
            else f"min_sec>={r.min_hero_sec:.2f}"
            if r.category == BrandRuleCategoryEnum.HERO_SCREEN_TIME
            else f"min_hold>={r.min_endcard_hold_sec:.2f}"
            if r.category == BrandRuleCategoryEnum.ENDCARD_HOLD
            else f"forbidden_terms={len(r.forbidden_terms)}"
        )
        writer.writerow([
            "RULE",
            r.rule_id,
            0,
            cat_val,
            BrandSafetySeverityEnum.PASS.value,
            r.primary_brand_hex,
            bound,
            "-",
        ])
    return buf.getvalue()


def export_revision_patch_audit_md(manifest: MasterBrandRevisionManifest) -> str:
    """Exports Markdown brand safety & revision patch blast-radius report."""
    lines: List[str] = [
        f"# Brand Safety Guardrails & Client Revision Patch Audit — `{manifest.revision_tag}`",
        "",
        f"- **Manifest Version**: `{manifest.manifest_version}`",
        f"- **Domain Archetype**: `{manifest.domain_key}`",
        f"- **Brand Safety Score**: `{manifest.brand_safety_score:.1f} / 100.0`",
        f"- **Blocking Violations**: `{manifest.blocking_violations_count}`",
        f"- **Rollback Snapshot SHA-256**: `{manifest.rollback_snapshot_sha256}`",
        "",
        "## Brand Guardrail Rules",
        "| Rule ID | Category | Primary Brand Hex | Max Delta-E | Min Hero (s) | Min End-Card (s) | Forbidden Terms |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in manifest.brand_rules:
        cat_val = r.category.value if hasattr(r.category, "value") else str(r.category)
        lines.append(
            f"| `{r.rule_id}` | `{cat_val}` | `{r.primary_brand_hex}` | `{r.max_delta_e:.2f}` | "
            f"`{r.min_hero_sec:.2f}` | `{r.min_endcard_hold_sec:.2f}` | `{len(r.forbidden_terms)}` |"
        )

    lines.extend([
        "",
        "## Guardrail Violations & Advisories",
        "| Violation ID | Scene | Category | Severity | Measured | Expected Bound | Remediation Hint |",
        "|---|---|---|---|---|---|---|",
    ])
    if manifest.violations:
        for v in manifest.violations:
            cat_val = v.rule_category.value if hasattr(v.rule_category, "value") else str(v.rule_category)
            sev_val = v.severity.value if hasattr(v.severity, "value") else str(v.severity)
            lines.append(
                f"| `{v.violation_id}` | {v.scene_number} | `{cat_val}` | `{sev_val}` | "
                f"`{v.measured_value}` | `{v.expected_bound}` | {v.remediation_patch_hint or '-'} |"
            )
    else:
        lines.append("| `-` | `-` | `ALL` | `pass` | `0 violations` | `0 blocking` | All guardrails cleared |")

    lines.extend([
        "",
        "## Client Revision Patch Operations",
        "| Patch ID | Review Note | Scene | Target Field | Old Value | New Value | Status | Rationale |",
        "|---|---|---|---|---|---|---|---|",
    ])
    for op in manifest.patch_operations:
        tf_val = op.target_field.value if hasattr(op.target_field, "value") else str(op.target_field)
        st_val = op.status.value if hasattr(op.status, "value") else str(op.status)
        lines.append(
            f"| `{op.patch_id}` | `{op.source_review_note_id or '-'}` | {op.scene_number} | `{tf_val}` | "
            f"`{op.old_value}` | `{op.new_value}` | `{st_val}` | {op.rationale or '-'} |"
        )

    br = manifest.blast_radius
    lines.extend([
        "",
        "## Cross-Department Patch Blast Radius",
        "| Metric | Delta |",
        "|---|---|",
        f"| Runtime (sec) | `{br.delta_runtime_sec:+.2f}s` |",
        f"| AICP Bid (USD) | `${br.delta_aicp_usd:+,.2f}` |",
        f"| Render Compute (USD) | `${br.delta_compute_usd:+,.2f}` |",
        f"| VFX Vendor Bid (USD) | `${br.delta_vfx_bid_usd:+,.2f}` |",
        f"| Insurance Wrap Variance (USD) | `${br.delta_wrap_variance_usd:+,.2f}` |",
        f"| OTIO Checks Impacted | `{', '.join(br.otio_checks_impacted) if br.otio_checks_impacted else 'none'}` |",
        f"| Requires Re-Render | `{br.requires_re_render}` |",
        "",
    ])
    return "\n".join(lines)


def export_revision_patch_bundle_json(manifest: MasterBrandRevisionManifest) -> str:
    """Exports a standalone reversible patch bundle JSON document."""
    payload = {
        "manifest_version": manifest.manifest_version,
        "revision_tag": manifest.revision_tag,
        "domain_key": manifest.domain_key,
        "rollback_snapshot_sha256": manifest.rollback_snapshot_sha256,
        "brand_safety_score": manifest.brand_safety_score,
        "blocking_violations_count": manifest.blocking_violations_count,
        "patch_operations": _to_plain(manifest.patch_operations),
        "blast_radius": _to_plain(manifest.blast_radius),
    }
    return json.dumps(payload, indent=2)


def export_brand_revision_bundle(
    bible: Any,
    output_dir: Union[str, Path],
    manifest: Optional[MasterBrandRevisionManifest] = None,
) -> Dict[str, Path]:
    """Exports all 4 PM-FEAT-052 brand safety and revision patch deliverables."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)

    manifest_path = out_path / "brand_revision_manifest.json"
    scorecard_path = out_path / "brand_safety_scorecard.csv"
    audit_md_path = out_path / "revision_patch_audit.md"
    patch_bundle_path = out_path / "revision_patch_bundle.patch.json"

    manifest_path.write_text(export_brand_revision_json(resolved), encoding="utf-8")
    scorecard_path.write_text(export_brand_safety_scorecard_csv(resolved), encoding="utf-8")
    audit_md_path.write_text(export_revision_patch_audit_md(resolved), encoding="utf-8")
    patch_bundle_path.write_text(export_revision_patch_bundle_json(resolved), encoding="utf-8")

    return {
        "brand_revision_json": manifest_path,
        "brand_safety_csv": scorecard_path,
        "revision_patch_md": audit_md_path,
        "revision_patch_bundle_json": patch_bundle_path,
    }


__all__ = [
    "DEFAULT_FORBIDDEN_TERMS",
    "DEFAULT_REGULATORY_TERMS",
    "format_brand_revision_token",
    "compute_hex_delta_e",
    "evaluate_brand_safety_guardrails",
    "parse_review_notes_to_patches",
    "apply_revision_patches",
    "synthesize_brand_revision_manifest",
    "compile_brand_revision_manifest",
    "export_brand_revision_json",
    "export_brand_safety_scorecard_csv",
    "export_revision_patch_audit_md",
    "export_revision_patch_bundle_json",
    "export_brand_revision_bundle",
]
