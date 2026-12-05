"""Multi-Variant DCO Creative Matrix, Compute Deduplication & Trafficking Engine (PM-FEAT-053).

Decomposes a MasterProductionBible into reusable modular creative pools
(Hook, Body, Offer, CTA End-Card), generates deduplicated multi-platform
DCO variant permutations across Meta Advantage+, YouTube ABCD, TikTok Smart
Creative, and CTV Innovid, quantifies compute savings via SHA-256 module
cache keys, derives Ad-ID trafficking suffixes from MasterEditorialConformManifest,
and exports JSON, CSV, FCPXML, and Markdown campaign briefs.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    DcoCellStatusEnum,
    DcoCreativeModuleSpec,
    DcoModuleRoleEnum,
    DcoPlatformTargetEnum,
    DcoVariantCellSpec,
    DeliverableAspectRatio,
    MasterDcoCampaignMatrixManifest,
    MasterProductionBible,
    SceneDcoParticipationSpec,
    ScenePromptSpec,
    StorytellingMode,
)

_DEFAULT_DOMAIN_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "ad_id_prefix": "AUTO",
        "unit_render_cost_usd": 3.50,
        "requires_legal_super": True,
        "legal_hold_sec": 2.0,
        "min_legal_hold_sec": 1.5,
        "locales": ["en-US", "de-DE"],
        "headlines": [
            "Precision Torque. Zero Compromise.",
            "Autonomous Telemetry in Motion.",
            "Engineered for Wet Asphalt Grip.",
        ],
        "body_labels": ["Aero Chassis Proof (15s)", "Sensor Telemetry Cut (24s)"],
        "offer_labels": ["0.9% APR Launch Lease", "Reserve Founder Edition"],
        "cta_copies": ["Configure Yours", "Book Track Drive"],
        "platforms": [
            (DcoPlatformTargetEnum.YOUTUBE_ABCD, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.TIKTOK_SMART_CREATIVE, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.CTV_INNOVID, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_4_5),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_1_1),
        ],
    },
    "culinary_asmr": {
        "ad_id_prefix": "CULN",
        "unit_render_cost_usd": 2.25,
        "requires_legal_super": False,
        "legal_hold_sec": 0.0,
        "min_legal_hold_sec": 1.5,
        "locales": ["en-US", "fr-FR"],
        "headlines": [
            "Hear Every Crisp Caramel Snap.",
            "Hand-Roasted Craft in 96kHz ASMR.",
            "Pure Texture. Zero Shortcuts.",
        ],
        "body_labels": ["Macro Pour & Glaze (15s)", "Chef Mise-en-Place Cut (22s)"],
        "offer_labels": ["Complimentary Tasting Box", "First Order 15% Off"],
        "cta_copies": ["Order Fresh Now", "Explore Tasting Menu"],
        "platforms": [
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.TIKTOK_SMART_CREATIVE, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.YOUTUBE_ABCD, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_4_5),
            (DcoPlatformTargetEnum.CTV_INNOVID, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_1_1),
        ],
    },
    "luxury_fashion": {
        "ad_id_prefix": "LUXF",
        "unit_render_cost_usd": 3.20,
        "requires_legal_super": False,
        "legal_hold_sec": 0.0,
        "min_legal_hold_sec": 1.5,
        "locales": ["en-GB", "fr-FR"],
        "headlines": [
            "Midnight Soho. Unbroken Form.",
            "Haute Couture in Liquid Light.",
            "Crafted for the Flagship Hour.",
        ],
        "body_labels": ["Runway Steadicam Cut (15s)", "Atelier Texture Proof (24s)"],
        "offer_labels": ["Private Salon Preview", "Limited Capsule Drop"],
        "cta_copies": ["Shop the Capsule", "Book Private Styling"],
        "platforms": [
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.TIKTOK_SMART_CREATIVE, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.YOUTUBE_ABCD, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.CTV_INNOVID, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_4_5),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_1_1),
        ],
    },
    "kinetic_action": {
        "ad_id_prefix": "KINA",
        "unit_render_cost_usd": 3.40,
        "requires_legal_super": True,
        "legal_hold_sec": 2.0,
        "min_legal_hold_sec": 1.5,
        "locales": ["en-US", "es-MX"],
        "headlines": [
            "Break Inertia at Full Velocity.",
            "Zero Drag. Pure Kinetic Return.",
            "Built for High-G Recovery.",
        ],
        "body_labels": ["Impact Momentum Cut (15s)", "Full Stunt Sequence (22s)"],
        "offer_labels": ["Pro Kit Launch Bundle", "Free Express Shipping"],
        "cta_copies": ["Gear Up Now", "Claim Athlete Drop"],
        "platforms": [
            (DcoPlatformTargetEnum.TIKTOK_SMART_CREATIVE, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.YOUTUBE_ABCD, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.CTV_INNOVID, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_4_5),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_1_1),
        ],
    },
    "tech_hardware": {
        "ad_id_prefix": "TECH",
        "unit_render_cost_usd": 2.90,
        "requires_legal_super": False,
        "legal_hold_sec": 0.0,
        "min_legal_hold_sec": 1.5,
        "locales": ["en-US", "ja-JP"],
        "headlines": [
            "Sub-Millimeter Silicon Craft.",
            "All-Day Compute. Whisper Quiet.",
            "Designed at Atomic Tolerance.",
        ],
        "body_labels": ["Anodized Chassis Cut (15s)", "Keynote Spec Proof (24s)"],
        "offer_labels": ["Trade-In Credit Up to $400", "Pre-Order Priority Ship"],
        "cta_copies": ["Pre-Order Now", "Compare Configurations"],
        "platforms": [
            (DcoPlatformTargetEnum.YOUTUBE_ABCD, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.CTV_INNOVID, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.TIKTOK_SMART_CREATIVE, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_4_5),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_1_1),
        ],
    },
    "architectural_sanctuary": {
        "ad_id_prefix": "ARCH",
        "unit_render_cost_usd": 2.40,
        "requires_legal_super": False,
        "legal_hold_sec": 0.0,
        "min_legal_hold_sec": 1.5,
        "locales": ["en-US", "sv-SE"],
        "headlines": [
            "A Room That Unfolds Around You.",
            "Nordic Light. Tactile Calm.",
            "Designed for Quiet Living.",
        ],
        "body_labels": ["Modular Unfold Cut (15s)", "Sanctuary Acoustic Cut (24s)"],
        "offer_labels": ["Free Room Planner Session", "10-Year Structural Warranty"],
        "cta_copies": ["Design Your Space", "Shop Living Collection"],
        "platforms": [
            (DcoPlatformTargetEnum.YOUTUBE_ABCD, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.CTV_INNOVID, DeliverableAspectRatio.RATIO_16_9),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_4_5),
            (DcoPlatformTargetEnum.TIKTOK_SMART_CREATIVE, DeliverableAspectRatio.RATIO_9_16),
            (DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_1_1),
        ],
    },
}


def _to_plain(obj: Any) -> Any:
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
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _sha256_hex(seed: str) -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def _resolve_domain_profile(bible: Any, domain_profile: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    raw_arch = _get(bible, "domain_archetype", None) or _get(bible, "commercial_domain", None)
    arch_str = str(_to_plain(raw_arch) or "").strip().lower()
    if arch_str not in _DEFAULT_DOMAIN_PROFILES:
        corpus = f"{_get(bible, 'project_title', '')} {_get(bible, 'logline', '')}".lower()
        if any(k in corpus for k in ("car", "auto", "vehicle", "robot", "ev ", "motor")):
            arch_str = "automotive_robotics"
        elif any(k in corpus for k in ("food", "culinary", "kitchen", "coffee", "chef", "asmr")):
            arch_str = "culinary_asmr"
        elif any(k in corpus for k in ("fashion", "luxury", "couture", "perfume", "watch", "sephora")):
            arch_str = "luxury_fashion"
        elif any(k in corpus for k in ("stunt", "parkour", "action", "sport", "sprint", "kinetic")):
            arch_str = "kinetic_action"
        elif any(k in corpus for k in ("phone", "laptop", "chip", "hardware", "device", "tech")):
            arch_str = "tech_hardware"
        else:
            arch_str = "architectural_sanctuary"
    merged = dict(_DEFAULT_DOMAIN_PROFILES[arch_str])
    merged["domain_key"] = arch_str
    if domain_profile:
        merged.update(domain_profile)
    return merged


def _parse_scene_duration_sec(scene: Any, fallback_sec: float = 8.0) -> float:
    explicit = float(_get(scene, "duration_seconds", 0.0) or 0.0)
    if explicit > 0.0:
        return max(2.0, min(20.0, explicit))
    ts = str(_get(scene, "timestamp_range", "") or "")
    m = re.search(r"(?<![:\d])(\d+):(\d+)\s*[-–—]\s*(\d+):(\d+)(?![:\d])", ts)
    if m:
        m1, s1, m2, s2 = map(int, m.groups())
        dur = float((m2 * 60 + s2) - (m1 * 60 + s1))
        if dur > 0.0:
            return max(2.0, min(20.0, dur))
    m_ext = re.search(r"\+\s*(\d+(?:\.\d+)?)\s*s\b", ts, re.IGNORECASE)
    if m_ext:
        return max(2.0, min(20.0, float(m_ext.group(1))))
    return max(2.0, min(20.0, fallback_sec))


def _resolve_ad_id_root(bible: Any, profile: Dict[str, Any]) -> str:
    ec = _get(bible, "master_editorial_conform", None) or _get(bible, "editorial_conform", None)
    ec_root = str(_get(ec, "ad_id_root", "") or "").strip()
    if ec_root:
        return ec_root
    ad_prefix = str(profile.get("ad_id_prefix", "OMNI") or "OMNI")[:4].upper()
    domain_key = str(profile.get("domain_key", "architectural_sanctuary"))
    project_title = str(_get(bible, "project_title", "Omni Production") or "Omni Production")
    seed_digest = _sha256_hex(f"{ad_prefix}:{domain_key}:{project_title}")
    ad_digits = str(int(seed_digest[:8], 16) % 10_000_000).zfill(7)
    return f"{ad_prefix}{ad_digits}H"


def _resolve_aspect_ratio_enum(raw: Any) -> DeliverableAspectRatio:
    if isinstance(raw, DeliverableAspectRatio):
        return raw
    val = str(_to_plain(raw) or "").strip()
    for member in DeliverableAspectRatio:
        if member.value == val or member.name.lower() == val.lower():
            return member
    return DeliverableAspectRatio.RATIO_16_9


def _resolve_platform_enum(raw: Any) -> DcoPlatformTargetEnum:
    if isinstance(raw, DcoPlatformTargetEnum):
        return raw
    val = str(_to_plain(raw) or "").strip().lower()
    for member in DcoPlatformTargetEnum:
        if member.value == val or member.name.lower() == val:
            return member
    return DcoPlatformTargetEnum.META_ADVANTAGE_PLUS


def _is_mode_b(bible: Any) -> bool:
    mode = _get(bible, "storytelling_mode", None)
    if mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
        return True
    return str(_to_plain(mode) or "").lower() == StorytellingMode.MODE_B_CONTINUOUS_CHAIN.value


def _normalize_scenes(bible: Any) -> List[Any]:
    scenes = list(_get(bible, "scenes", None) or [])
    if scenes:
        return scenes
    return [
        ScenePromptSpec(
            scene_index=1,
            timestamp_range="00:00 - 00:08",
            scene_title="Hero Establishing Plate",
        )
    ]


def decompose_dco_module_pools(
    bible: Any,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Dict[str, List[DcoCreativeModuleSpec]]:
    """Decomposes a MasterProductionBible into reusable Hook, Body, Offer & CTA pools (PM-FEAT-053)."""
    profile = _resolve_domain_profile(bible, domain_profile)
    domain_key = str(profile["domain_key"])
    project_title = str(_get(bible, "project_title", "Omni Production") or "Omni Production")
    scenes = _normalize_scenes(bible)
    scene_indices = [int(_get(sc, "scene_index", i + 1) or (i + 1)) for i, sc in enumerate(scenes)]
    total_runtime = float(_get(bible, "total_runtime_seconds", len(scenes) * 8.0) or (len(scenes) * 8.0))
    fallback_per_scene = max(4.0, total_runtime / max(1, len(scenes)))
    scene_durs = {
        int(_get(sc, "scene_index", i + 1) or (i + 1)): _parse_scene_duration_sec(sc, fallback_per_scene)
        for i, sc in enumerate(scenes)
    }

    first_sc = scene_indices[0]
    last_sc = scene_indices[-1]
    if len(scene_indices) >= 3:
        body_scenes = scene_indices[1:-1]
    elif len(scene_indices) == 2:
        body_scenes = [scene_indices[1]]
    else:
        body_scenes = [first_sc]

    hook_scenes_alt = [first_sc] if len(scene_indices) == 1 else [scene_indices[0], scene_indices[1]]
    offer_scenes = [last_sc] if len(scene_indices) <= 2 else [scene_indices[-2]]

    all_aspects = [
        DeliverableAspectRatio.RATIO_16_9,
        DeliverableAspectRatio.RATIO_9_16,
        DeliverableAspectRatio.RATIO_4_5,
        DeliverableAspectRatio.RATIO_1_1,
    ]
    locales = list(profile.get("locales") or ["en-US", "en-GB"])
    headlines = list(profile.get("headlines") or ["Precision Craft", "Designed to Perform", "Hero Standard"])
    body_labels = list(profile.get("body_labels") or ["Core Story Cut (15s)", "Extended Proof Cut (24s)"])
    offer_labels = list(profile.get("offer_labels") or ["Launch Offer", "Member Exclusive"])
    cta_copies = list(profile.get("cta_copies") or ["Explore Now", "Shop Collection"])

    req_legal = bool(profile.get("requires_legal_super", False))
    legal_hold = float(profile.get("legal_hold_sec", 0.0) or 0.0)
    is_mode_b = _is_mode_b(bible)

    hook_dur_base = round(min(6.0, max(3.0, scene_durs[first_sc] * 0.6)), 2)
    raw_body_dur = sum(scene_durs[idx] for idx in body_scenes)
    body_dur_1 = round(min(14.0 if is_mode_b else 16.0, max(6.0, raw_body_dur * 0.75)), 2)
    body_dur_2 = round(min(18.0 if is_mode_b else 22.0, max(8.0, raw_body_dur)), 2)
    offer_dur = round(min(5.0, max(2.5, scene_durs[offer_scenes[0]] * 0.45)), 2)
    cta_dur = round(min(4.0, max(2.0, scene_durs[last_sc] * 0.35)), 2)

    hooks = [
        DcoCreativeModuleSpec(
            module_id="HOOK-01",
            role=DcoModuleRoleEnum.HOOK,
            variant_label="Kinetic Cold Open",
            source_scene_indices=[first_sc],
            duration_sec=hook_dur_base,
            aspect_ratios=all_aspects,
            locale_tag=locales[0],
            headline_copy=headlines[0],
            cta_copy="",
            requires_legal_super=req_legal,
            legal_hold_sec=legal_hold,
            sha256_cache_key=_sha256_hex(f"{project_title}:{domain_key}:HOOK-01:{first_sc}"),
        ),
        DcoCreativeModuleSpec(
            module_id="HOOK-02",
            role=DcoModuleRoleEnum.HOOK,
            variant_label="ASMR Macro Reveal",
            source_scene_indices=[first_sc],
            duration_sec=round(max(2.5, hook_dur_base - 0.5), 2),
            aspect_ratios=all_aspects,
            locale_tag=locales[0],
            headline_copy=headlines[min(1, len(headlines) - 1)],
            cta_copy="",
            requires_legal_super=req_legal,
            legal_hold_sec=legal_hold,
            sha256_cache_key=_sha256_hex(f"{project_title}:{domain_key}:HOOK-02:{first_sc}"),
        ),
        DcoCreativeModuleSpec(
            module_id="HOOK-03",
            role=DcoModuleRoleEnum.HOOK,
            variant_label="Editorial Cut-In Hook",
            source_scene_indices=hook_scenes_alt,
            duration_sec=round(min(6.5, hook_dur_base + 0.5), 2),
            aspect_ratios=all_aspects,
            locale_tag=locales[-1],
            headline_copy=headlines[-1],
            cta_copy="",
            requires_legal_super=req_legal,
            legal_hold_sec=legal_hold,
            sha256_cache_key=_sha256_hex(f"{project_title}:{domain_key}:HOOK-03:{hook_scenes_alt}"),
        ),
    ]

    bodies = [
        DcoCreativeModuleSpec(
            module_id="BODY-01",
            role=DcoModuleRoleEnum.BODY,
            variant_label=body_labels[0],
            source_scene_indices=body_scenes,
            duration_sec=body_dur_1,
            aspect_ratios=all_aspects,
            locale_tag=locales[0],
            headline_copy=body_labels[0],
            cta_copy="",
            requires_legal_super=False,
            legal_hold_sec=legal_hold,
            sha256_cache_key=_sha256_hex(f"{project_title}:{domain_key}:BODY-01:{body_scenes}"),
        ),
        DcoCreativeModuleSpec(
            module_id="BODY-02",
            role=DcoModuleRoleEnum.BODY,
            variant_label=body_labels[-1],
            source_scene_indices=body_scenes,
            duration_sec=body_dur_2,
            aspect_ratios=all_aspects,
            locale_tag=locales[-1],
            headline_copy=body_labels[-1],
            cta_copy="",
            requires_legal_super=False,
            legal_hold_sec=legal_hold,
            sha256_cache_key=_sha256_hex(f"{project_title}:{domain_key}:BODY-02:{body_scenes}"),
        ),
    ]

    offers = [
        DcoCreativeModuleSpec(
            module_id="OFFR-01",
            role=DcoModuleRoleEnum.OFFER,
            variant_label=offer_labels[0],
            source_scene_indices=offer_scenes,
            duration_sec=offer_dur,
            aspect_ratios=all_aspects,
            locale_tag=locales[0],
            headline_copy=offer_labels[0],
            cta_copy="",
            requires_legal_super=req_legal,
            legal_hold_sec=legal_hold,
            sha256_cache_key=_sha256_hex(f"{project_title}:{domain_key}:OFFR-01:{offer_scenes}"),
        ),
        DcoCreativeModuleSpec(
            module_id="OFFR-02",
            role=DcoModuleRoleEnum.OFFER,
            variant_label=offer_labels[-1],
            source_scene_indices=offer_scenes,
            duration_sec=round(max(2.0, offer_dur - 0.5), 2),
            aspect_ratios=all_aspects,
            locale_tag=locales[-1],
            headline_copy=offer_labels[-1],
            cta_copy="",
            requires_legal_super=req_legal,
            legal_hold_sec=legal_hold,
            sha256_cache_key=_sha256_hex(f"{project_title}:{domain_key}:OFFR-02:{offer_scenes}"),
        ),
    ]

    ctas = [
        DcoCreativeModuleSpec(
            module_id="CTA-01",
            role=DcoModuleRoleEnum.CTA_ENDCARD,
            variant_label=f"End-Card: {cta_copies[0]}",
            source_scene_indices=[last_sc],
            duration_sec=cta_dur,
            aspect_ratios=all_aspects,
            locale_tag=locales[0],
            headline_copy="",
            cta_copy=cta_copies[0],
            requires_legal_super=req_legal,
            legal_hold_sec=max(legal_hold, 1.5 if req_legal else 0.0),
            sha256_cache_key=_sha256_hex(f"{project_title}:{domain_key}:CTA-01:{last_sc}"),
        ),
        DcoCreativeModuleSpec(
            module_id="CTA-02",
            role=DcoModuleRoleEnum.CTA_ENDCARD,
            variant_label=f"End-Card: {cta_copies[-1]}",
            source_scene_indices=[last_sc],
            duration_sec=round(max(2.0, cta_dur - 0.25), 2),
            aspect_ratios=all_aspects,
            locale_tag=locales[-1],
            headline_copy="",
            cta_copy=cta_copies[-1],
            requires_legal_super=req_legal,
            legal_hold_sec=max(legal_hold, 1.5 if req_legal else 0.0),
            sha256_cache_key=_sha256_hex(f"{project_title}:{domain_key}:CTA-02:{last_sc}"),
        ),
    ]

    return {
        DcoModuleRoleEnum.HOOK.value: hooks,
        DcoModuleRoleEnum.BODY.value: bodies,
        DcoModuleRoleEnum.OFFER.value: offers,
        DcoModuleRoleEnum.CTA_ENDCARD.value: ctas,
    }


def compile_dco_campaign_matrix(
    bible: Any,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterDcoCampaignMatrixManifest:
    """Compiles a deduplicated multi-variant DCO Campaign Matrix manifest (PM-FEAT-053)."""
    profile = _resolve_domain_profile(bible, domain_profile)
    domain_key = str(profile["domain_key"])
    project_title = str(_get(bible, "project_title", "Omni Production") or "Omni Production")
    project_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", project_title.lower()).strip("_") or "omni_production"

    ad_id_root = _resolve_ad_id_root(bible, profile)
    pools = decompose_dco_module_pools(bible, domain_profile=profile)
    hooks = pools[DcoModuleRoleEnum.HOOK.value]
    bodies = pools[DcoModuleRoleEnum.BODY.value]
    offers = pools[DcoModuleRoleEnum.OFFER.value]
    ctas = pools[DcoModuleRoleEnum.CTA_ENDCARD.value]
    all_modules: List[DcoCreativeModuleSpec] = [*hooks, *bodies, *offers, *ctas]
    modules_by_id: Dict[str, DcoCreativeModuleSpec] = {m.module_id: m for m in all_modules}

    platform_slots: List[Tuple[DcoPlatformTargetEnum, DeliverableAspectRatio]] = [
        (_resolve_platform_enum(p), _resolve_aspect_ratio_enum(ar))
        for p, ar in list(profile.get("platforms") or _DEFAULT_DOMAIN_PROFILES["architectural_sanctuary"]["platforms"])
    ]
    if not platform_slots:
        platform_slots = [(DcoPlatformTargetEnum.META_ADVANTAGE_PLUS, DeliverableAspectRatio.RATIO_9_16)]

    unit_cost_usd = float(profile.get("unit_render_cost_usd", 2.50) or 2.50)
    econ = _get(bible, "master_render_economics_spec", None)
    if econ is not None:
        est_list = list(_get(econ, "scene_estimates", None) or [])
        if est_list:
            avg_scene_cost = sum(float(_get(e, "estimated_cost_usd", 0.0) or 0.0) for e in est_list) / len(est_list)
            if avg_scene_cost > 0.0:
                unit_cost_usd = round(max(1.25, min(8.0, avg_scene_cost * 0.5)), 2)

    min_legal_hold = float(profile.get("min_legal_hold_sec", 1.5) or 1.5)
    force_legal_hold_block = bool(profile.get("force_legal_hold_block", False))
    runtime_ceiling = 40.0 if _is_mode_b(bible) else 60.0

    variants: List[DcoVariantCellSpec] = []
    seen_module_ids: set[str] = set()
    used_module_ids: set[str] = set()

    v_idx = 0
    for h_i, h_mod in enumerate(hooks):
        for b_i, b_mod in enumerate(bodies):
            for c_i, c_mod in enumerate(ctas):
                v_idx += 1
                o_mod = offers[(h_i + b_i + c_i) % len(offers)]
                slot_mods = (h_mod, b_mod, o_mod, c_mod)
                plat, ar = platform_slots[(v_idx - 1) % len(platform_slots)]

                reused_scenes_set: set[int] = set()
                novel_scenes_set: set[int] = set()
                reused_mods_count = 0
                for mod in slot_mods:
                    used_module_ids.add(mod.module_id)
                    if mod.module_id in seen_module_ids:
                        reused_mods_count += 1
                        reused_scenes_set.update(mod.source_scene_indices)
                    else:
                        novel_scenes_set.update(mod.source_scene_indices)
                        seen_module_ids.add(mod.module_id)

                raw_dur = h_mod.duration_sec + b_mod.duration_sec + o_mod.duration_sec + c_mod.duration_sec
                target_dur = round(min(runtime_ceiling, max(6.0, raw_dur)), 2)
                saved_usd = round(reused_mods_count * unit_cost_usd, 2)

                mod_requires_legal = any(m.requires_legal_super for m in slot_mods)
                effective_hold = max((m.legal_hold_sec for m in slot_mods), default=0.0)
                if force_legal_hold_block or (mod_requires_legal and effective_hold < min_legal_hold):
                    cell_status = DcoCellStatusEnum.REQUIRES_LEGAL_HOLD
                else:
                    cell_status = DcoCellStatusEnum.TRAFFIC_READY

                variants.append(
                    DcoVariantCellSpec(
                        variant_id=f"DCO-H{h_i + 1}B{b_i + 1}O{((h_i + b_i + c_i) % len(offers)) + 1}C{c_i + 1}",
                        ad_id_suffix=f"{ad_id_root}-V{v_idx:02d}",
                        platform=plat,
                        aspect_ratio=ar,
                        hook_module_id=h_mod.module_id,
                        body_module_id=b_mod.module_id,
                        offer_module_id=o_mod.module_id,
                        cta_module_id=c_mod.module_id,
                        target_duration_sec=target_dur,
                        reused_scene_indices=sorted(reused_scenes_set),
                        unique_render_scenes_count=len(novel_scenes_set),
                        dedup_compute_saved_usd=saved_usd,
                        legal_hold_sec=round(effective_hold, 2),
                        status=cell_status,
                    )
                )

    total_variants = len(variants)
    unique_render_units = max(1, len(used_module_ids))
    naive_render_units = max(unique_render_units, total_variants * 4)
    savings_pct = round(max(0.0, (1.0 - (unique_render_units / float(naive_render_units))) * 100.0), 2)
    total_saved_usd = round(sum(v.dedup_compute_saved_usd for v in variants), 2)
    blocked_count = sum(1 for v in variants if v.status != DcoCellStatusEnum.TRAFFIC_READY)
    all_cleared = blocked_count == 0

    campaign_matrix_id = f"DCO-{ad_id_root}-{_sha256_hex(f'{project_slug}:{domain_key}:{total_variants}')[:6].upper()}"

    scenes = _normalize_scenes(bible)
    scene_participations: List[SceneDcoParticipationSpec] = []
    total_sc = len(scenes)
    for pos, sc in enumerate(scenes):
        sc_idx = int(_get(sc, "scene_index", pos + 1) or (pos + 1))
        if pos == 0:
            role = DcoModuleRoleEnum.HOOK
        elif pos == total_sc - 1 and total_sc > 1:
            role = DcoModuleRoleEnum.CTA_ENDCARD
        elif total_sc >= 4 and pos == total_sc - 2:
            role = DcoModuleRoleEnum.OFFER
        else:
            role = DcoModuleRoleEnum.BODY

        usage_count = 0
        for v in variants:
            v_scenes: set[int] = set()
            for mid in (v.hook_module_id, v.body_module_id, v.offer_module_id, v.cta_module_id):
                m_obj = modules_by_id.get(mid)
                if m_obj is not None:
                    v_scenes.update(m_obj.source_scene_indices)
            if sc_idx in v_scenes:
                usage_count += 1

        is_shared = usage_count >= max(2, total_variants // 2)
        sc_status = "CLEARED" if all_cleared else "LEGAL_HOLD"
        sc_token = (
            f"[DCO_MATRIX: SC{sc_idx:02d} | campaign={campaign_matrix_id} | role={role.value} | "
            f"shared={is_shared} | variants={usage_count} | savings={savings_pct:.1f}% | status={sc_status}]"
        )
        scene_participations.append(
            SceneDcoParticipationSpec(
                scene_index=sc_idx,
                module_role=role,
                variant_usage_count=max(1, usage_count),
                is_shared_backbone=is_shared,
                dco_token=sc_token,
            )
        )

    master_token = (
        f"[DCO_MATRIX: campaign={campaign_matrix_id} | ad_id_root={ad_id_root} | "
        f"modules={len(all_modules)} | variants={total_variants} | unique={unique_render_units} | "
        f"naive={naive_render_units} | savings={savings_pct:.1f}% | "
        f"saved_usd=${total_saved_usd:.2f} | blocked={blocked_count}]"
    )

    return MasterDcoCampaignMatrixManifest(
        project_title=project_title,
        domain_archetype=domain_key,
        campaign_matrix_id=campaign_matrix_id,
        modules=all_modules,
        variants=variants,
        scene_participations=scene_participations,
        total_variants_count=total_variants,
        unique_render_units=unique_render_units,
        naive_render_units=naive_render_units,
        deduplicated_compute_savings_pct=savings_pct,
        total_compute_saved_usd=total_saved_usd,
        all_variants_cleared=all_cleared,
        blocked_variants_count=blocked_count,
        dco_master_token=master_token,
    )


def synthesize_dco_campaign_manifest(
    bible: Any,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterDcoCampaignMatrixManifest:
    """Alias wrapper for compile_dco_campaign_matrix (PM-FEAT-053)."""
    return compile_dco_campaign_matrix(bible, domain_profile=domain_profile)


def synthesize_default_dco_matrix(
    bible: Any,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterDcoCampaignMatrixManifest:
    """Default synthesizer wrapper for compile_dco_campaign_matrix (PM-FEAT-053)."""
    return compile_dco_campaign_matrix(bible, domain_profile=domain_profile)


def _resolve_manifest(
    bible_or_manifest: Any,
    manifest: Optional[MasterDcoCampaignMatrixManifest] = None,
) -> MasterDcoCampaignMatrixManifest:
    if isinstance(manifest, MasterDcoCampaignMatrixManifest):
        return manifest
    if isinstance(bible_or_manifest, MasterDcoCampaignMatrixManifest):
        return bible_or_manifest
    existing = _get(bible_or_manifest, "master_dco_matrix", None) or _get(bible_or_manifest, "dco_matrix", None)
    if isinstance(existing, MasterDcoCampaignMatrixManifest) and existing.variants:
        return existing
    return compile_dco_campaign_matrix(bible_or_manifest)


def format_dco_matrix_token(
    bible_or_manifest: Any,
    scene_index: Optional[Union[int, Any]] = None,
) -> str:
    """Formats the machine-parseable [DCO_MATRIX: ...] telemetry token (PM-FEAT-053)."""
    manifest = _resolve_manifest(bible_or_manifest)
    if scene_index is not None:
        if isinstance(scene_index, int):
            sc_idx = scene_index
        else:
            sc_idx = int(_get(scene_index, "scene_index", _get(scene_index, "scene_number", 1)) or 1)
        for sp in manifest.scene_participations:
            if sp.scene_index == sc_idx and sp.dco_token:
                return sp.dco_token
        sc_status = "CLEARED" if manifest.all_variants_cleared else "LEGAL_HOLD"
        return (
            f"[DCO_MATRIX: SC{sc_idx:02d} | campaign={manifest.campaign_matrix_id} | role=body | "
            f"shared=True | variants={manifest.total_variants_count} | "
            f"savings={manifest.deduplicated_compute_savings_pct:.1f}% | status={sc_status}]"
        )
    if manifest.dco_master_token:
        return manifest.dco_master_token
    return (
        f"[DCO_MATRIX: campaign={manifest.campaign_matrix_id} | "
        f"modules={len(manifest.modules)} | variants={manifest.total_variants_count} | "
        f"unique={manifest.unique_render_units} | naive={manifest.naive_render_units} | "
        f"savings={manifest.deduplicated_compute_savings_pct:.1f}% | "
        f"saved_usd=${manifest.total_compute_saved_usd:.2f} | blocked={manifest.blocked_variants_count}]"
    )


def export_dco_matrix_json(
    bible_or_manifest: Any,
    output_path: Optional[Union[str, Path]] = None,
) -> str:
    """Serializes MasterDcoCampaignMatrixManifest to formatted JSON, optionally writing to output_path."""
    manifest = _resolve_manifest(bible_or_manifest)
    json_text = manifest.model_dump_json(indent=2)
    if output_path is not None:
        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json_text, encoding="utf-8")
    return json_text


def export_dco_trafficking_csv(manifest_or_bible: Any) -> str:
    """Exports the multi-SKU DCO variant trafficking & deduplication feed as CSV."""
    manifest = _resolve_manifest(manifest_or_bible)
    mods_by_id = {m.module_id: m for m in manifest.modules}

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "variant_id",
        "ad_id_suffix",
        "platform",
        "aspect_ratio",
        "target_duration_sec",
        "hook_module_id",
        "body_module_id",
        "offer_module_id",
        "cta_module_id",
        "headline_copy",
        "cta_copy",
        "locale_tag",
        "reused_scene_indices",
        "unique_render_scenes_count",
        "dedup_compute_saved_usd",
        "legal_hold_sec",
        "status",
    ])
    for v in manifest.variants:
        h_mod = mods_by_id.get(v.hook_module_id)
        c_mod = mods_by_id.get(v.cta_module_id)
        plat_val = v.platform.value if hasattr(v.platform, "value") else str(v.platform)
        ar_val = v.aspect_ratio.value if hasattr(v.aspect_ratio, "value") else str(v.aspect_ratio)
        st_val = v.status.value if hasattr(v.status, "value") else str(v.status)
        writer.writerow([
            v.variant_id,
            v.ad_id_suffix,
            plat_val,
            ar_val,
            f"{v.target_duration_sec:.2f}",
            v.hook_module_id,
            v.body_module_id,
            v.offer_module_id,
            v.cta_module_id,
            h_mod.headline_copy if h_mod else "",
            c_mod.cta_copy if c_mod else "",
            h_mod.locale_tag if h_mod else "en-US",
            ";".join(str(i) for i in v.reused_scene_indices),
            v.unique_render_scenes_count,
            f"{v.dedup_compute_saved_usd:.2f}",
            f"{v.legal_hold_sec:.2f}",
            st_val,
        ])
    return buf.getvalue()


def _aspect_to_dimensions(ar: DeliverableAspectRatio) -> Tuple[str, str, str]:
    if ar == DeliverableAspectRatio.RATIO_9_16:
        return "1080", "1920", "FFVideoFormat1080x1920p24"
    if ar == DeliverableAspectRatio.RATIO_4_5:
        return "1080", "1350", "FFVideoFormat1080x1350p24"
    if ar == DeliverableAspectRatio.RATIO_1_1:
        return "1080", "1080", "FFVideoFormat1080x1080p24"
    if ar == DeliverableAspectRatio.RATIO_2_39_1:
        return "2048", "858", "FFVideoFormat2048x858p24"
    return "1920", "1080", "FFVideoFormat1080p24"


def export_dco_variant_fcpxml(
    bible: Any,
    manifest: Optional[MasterDcoCampaignMatrixManifest] = None,
    fps: int = 24,
) -> str:
    """Exports a valid FCPXML 1.10 multi-variant DCO assembly bundle parseable by xml.etree.ElementTree."""
    resolved = _resolve_manifest(bible, manifest=manifest)
    fps_int = max(1, int(round(fps or 24)))
    mods_by_id = {m.module_id: m for m in resolved.modules}
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", resolved.project_title.lower()).strip("_") or "omni_dco"

    root = ET.Element("fcpxml", attrib={"version": "1.10"})
    resources = ET.SubElement(root, "resources")

    format_ids: Dict[str, str] = {}
    for idx, ar in enumerate(
        (
            DeliverableAspectRatio.RATIO_16_9,
            DeliverableAspectRatio.RATIO_9_16,
            DeliverableAspectRatio.RATIO_4_5,
            DeliverableAspectRatio.RATIO_1_1,
        ),
        start=1,
    ):
        w, h, fmt_name = _aspect_to_dimensions(ar)
        fid = f"r_fmt_{idx}"
        format_ids[ar.value] = fid
        ET.SubElement(
            resources,
            "format",
            attrib={
                "id": fid,
                "name": fmt_name,
                "frameDuration": f"100/{fps_int * 100}s",
                "width": w,
                "height": h,
            },
        )

    asset_ids: Dict[str, str] = {}
    for idx, mod in enumerate(resolved.modules, start=1):
        aid = f"r_mod_{idx}"
        asset_ids[mod.module_id] = aid
        dur_frames = max(fps_int, int(round(mod.duration_sec * fps_int)))
        ET.SubElement(
            resources,
            "asset",
            attrib={
                "id": aid,
                "name": f"{mod.module_id}_{mod.variant_label}",
                "uid": mod.sha256_cache_key[:16] if mod.sha256_cache_key else mod.module_id,
                "start": "0s",
                "duration": f"{dur_frames}/{fps_int}s",
                "hasVideo": "1",
                "hasAudio": "1",
            },
        )

    library = ET.SubElement(root, "library", attrib={"location": f"file:///omni_dco/{slug}.fcpbundle"})
    for v in resolved.variants:
        ar_val = v.aspect_ratio.value if hasattr(v.aspect_ratio, "value") else str(v.aspect_ratio)
        plat_val = v.platform.value if hasattr(v.platform, "value") else str(v.platform)
        fmt_id = format_ids.get(ar_val, "r_fmt_1")
        ev = ET.SubElement(library, "event", attrib={"name": f"{v.variant_id} ({plat_val} {ar_val})"})
        proj = ET.SubElement(ev, "project", attrib={"name": f"{v.variant_id}_{v.ad_id_suffix}"})
        total_f = max(fps_int, int(round(v.target_duration_sec * fps_int)))
        seq = ET.SubElement(
            proj,
            "sequence",
            attrib={
                "format": fmt_id,
                "duration": f"{total_f}/{fps_int}s",
                "tcStart": "3600s",
                "tcFormat": "NDF",
            },
        )
        spine = ET.SubElement(seq, "spine")
        offset_f = 0
        for mid in (v.hook_module_id, v.body_module_id, v.offer_module_id, v.cta_module_id):
            mod = mods_by_id.get(mid)
            dur_s = mod.duration_sec if mod else 4.0
            clip_f = max(fps_int, int(round(dur_s * fps_int)))
            ET.SubElement(
                spine,
                "asset-clip",
                attrib={
                    "ref": asset_ids.get(mid, "r_mod_1"),
                    "name": f"{mid}_{v.ad_id_suffix}",
                    "offset": f"{offset_f}/{fps_int}s",
                    "duration": f"{clip_f}/{fps_int}s",
                },
            )
            offset_f += clip_f

    try:
        ET.indent(root, space="  ")
    except AttributeError:
        pass
    xml_body = ET.tostring(root, encoding="unicode")
    return f'<?xml version="1.0" encoding="UTF-8"?>\n{xml_body}\n'


def export_dco_campaign_brief_md(manifest_or_bible: Any) -> str:
    """Exports an executive Markdown DCO Campaign Matrix & Compute Deduplication Brief."""
    manifest = _resolve_manifest(manifest_or_bible)
    clearance_label = "ALL VARIANTS CLEARED" if manifest.all_variants_cleared else f"{manifest.blocked_variants_count} BLOCKED"
    lines: List[str] = [
        f"# DCO Creative Matrix & Compute Deduplication Brief — `{manifest.campaign_matrix_id}`",
        "",
        f"- **Project**: `{manifest.project_title}`",
        f"- **Domain Archetype**: `{manifest.domain_archetype}`",
        f"- **Total Variants**: `{manifest.total_variants_count}`",
        f"- **Render Deduplication**: `{manifest.unique_render_units}` unique units vs `{manifest.naive_render_units}` naive (`{manifest.deduplicated_compute_savings_pct:.1f}%` compute saved)",
        f"- **Total Compute Saved**: `${manifest.total_compute_saved_usd:,.2f}`",
        f"- **Trafficking Status**: `{clearance_label}`",
        f"- **Telemetry Token**: `{manifest.dco_master_token}`",
        "",
        "## Modular Creative Pool",
        "| Module ID | Role | Variant Label | Scenes | Duration | Legal Super | Cache Key (SHA-256) |",
        "|---|---|---|---|---|---|---|",
    ]
    for m in manifest.modules:
        role_val = m.role.value if hasattr(m.role, "value") else str(m.role)
        sc_str = ",".join(f"SC{s:02d}" for s in m.source_scene_indices)
        lines.append(
            f"| `{m.module_id}` | `{role_val}` | {m.variant_label} | `{sc_str}` | "
            f"`{m.duration_sec:.2f}s` | `{m.requires_legal_super}` ({m.legal_hold_sec:.1f}s) | `{m.sha256_cache_key[:12]}` |"
        )

    lines.extend([
        "",
        "## Variant Trafficking Matrix",
        "| Variant ID | Ad-ID Suffix | Platform | Aspect | Target Dur | Modules (H/B/O/C) | Reused Scenes | Saved USD | Status |",
        "|---|---|---|---|---|---|---|---|---|",
    ])
    for v in manifest.variants:
        plat_val = v.platform.value if hasattr(v.platform, "value") else str(v.platform)
        ar_val = v.aspect_ratio.value if hasattr(v.aspect_ratio, "value") else str(v.aspect_ratio)
        st_val = v.status.value if hasattr(v.status, "value") else str(v.status)
        mods_str = f"{v.hook_module_id}/{v.body_module_id}/{v.offer_module_id}/{v.cta_module_id}"
        reused_str = ",".join(f"SC{s:02d}" for s in v.reused_scene_indices) or "-"
        lines.append(
            f"| `{v.variant_id}` | `{v.ad_id_suffix}` | `{plat_val}` | `{ar_val}` | "
            f"`{v.target_duration_sec:.1f}s` | `{mods_str}` | `{reused_str}` | "
            f"`${v.dedup_compute_saved_usd:.2f}` | `{st_val}` |"
        )

    lines.extend([
        "",
        "## Scene Shared-Backbone Participation",
        "| Scene | Module Role | Variant Usage | Shared Backbone | Token |",
        "|---|---|---|---|---|",
    ])
    for sp in manifest.scene_participations:
        role_val = sp.module_role.value if hasattr(sp.module_role, "value") else str(sp.module_role)
        lines.append(
            f"| SC{sp.scene_index:02d} | `{role_val}` | `{sp.variant_usage_count}` | `{sp.is_shared_backbone}` | `{sp.dco_token}` |"
        )
    lines.append("")
    return "\n".join(lines)


def export_dco_campaign_bundle(
    bible: Any,
    output_dir: Union[str, Path],
    fps: int = 24,
    manifest: Optional[MasterDcoCampaignMatrixManifest] = None,
) -> Dict[str, Path]:
    """Exports all 4 PM-FEAT-053 DCO campaign matrix deliverables to output_dir."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest=manifest)

    json_path = out_path / "dco_campaign_matrix.json"
    csv_path = out_path / "dco_trafficking_feed.csv"
    fcpxml_path = out_path / "dco_variant_assembly.fcpxml"
    md_path = out_path / "dco_campaign_brief.md"

    json_path.write_text(export_dco_matrix_json(resolved), encoding="utf-8")
    csv_path.write_text(export_dco_trafficking_csv(resolved), encoding="utf-8")
    fcpxml_path.write_text(export_dco_variant_fcpxml(bible, manifest=resolved, fps=fps), encoding="utf-8")
    md_path.write_text(export_dco_campaign_brief_md(resolved), encoding="utf-8")

    return {
        "dco_campaign_matrix": json_path,
        "dco_trafficking_feed": csv_path,
        "dco_variant_assembly": fcpxml_path,
        "dco_campaign_brief": md_path,
    }


__all__ = [
    "decompose_dco_module_pools",
    "compile_dco_campaign_matrix",
    "synthesize_dco_campaign_manifest",
    "synthesize_default_dco_matrix",
    "format_dco_matrix_token",
    "export_dco_matrix_json",
    "export_dco_trafficking_csv",
    "export_dco_variant_fcpxml",
    "export_dco_campaign_brief_md",
    "export_dco_campaign_bundle",
]
