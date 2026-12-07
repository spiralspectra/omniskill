"""Temporal Identity Consistency, Flicker Risk & Retake Economics QA Engine (PM-FEAT-057).

Synthesizes per-anchor cosine-similarity budgets (respecting the 3-anchor Nano Banana ceiling),
ΔE color-lock tolerances linked to MasterBrandRevisionManifest, Mode B frame-anchor exposure
continuity linked to MasterRenderJobManifest, motion-velocity flicker risk, retake escalation
triage, and retake budget reserves bounded by MasterRenderEconomicsManifest.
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
    IdentityAnchorBudgetSpec,
    IdentityAnchorClassEnum,
    MasterProductionBible,
    MasterTemporalIdentityManifest,
    ScenePromptSpec,
    SceneTemporalIdentitySpec,
    StorytellingMode,
    TemporalArtifactRiskEnum,
    TemporalQaVerdictEnum,
)

MAX_NANO_BANANA_ANCHORS: int = 3

_FALLBACK_DOMAIN_TEMPORAL_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "min_cosine_sim": 0.90,
        "base_cosine_sim": 0.935,
        "max_flicker_index": 0.14,
        "base_flicker_index": 0.085,
        "max_boundary_ev_delta": 0.15,
        "base_boundary_ev_delta": 0.06,
        "delta_e_lock": 2.5,
        "motion_velocity_risk": TemporalArtifactRiskEnum.MOTION_SMEAR,
        "standby_retake_reserve_usd": 2.40,
        "per_flagged_retake_usd": 3.00,
    },
    "culinary_asmr": {
        "min_cosine_sim": 0.91,
        "base_cosine_sim": 0.945,
        "max_flicker_index": 0.12,
        "base_flicker_index": 0.060,
        "max_boundary_ev_delta": 0.12,
        "base_boundary_ev_delta": 0.04,
        "delta_e_lock": 3.0,
        "motion_velocity_risk": TemporalArtifactRiskEnum.SPECULAR_ALIASING,
        "standby_retake_reserve_usd": 2.00,
        "per_flagged_retake_usd": 2.50,
    },
    "luxury_fashion": {
        "min_cosine_sim": 0.92,
        "base_cosine_sim": 0.950,
        "max_flicker_index": 0.11,
        "base_flicker_index": 0.055,
        "max_boundary_ev_delta": 0.10,
        "base_boundary_ev_delta": 0.04,
        "delta_e_lock": 2.0,
        "motion_velocity_risk": TemporalArtifactRiskEnum.MORPHING,
        "standby_retake_reserve_usd": 1.80,
        "per_flagged_retake_usd": 2.75,
    },
    "kinetic_action": {
        "min_cosine_sim": 0.88,
        "base_cosine_sim": 0.920,
        "max_flicker_index": 0.16,
        "base_flicker_index": 0.105,
        "max_boundary_ev_delta": 0.18,
        "base_boundary_ev_delta": 0.08,
        "delta_e_lock": 3.2,
        "motion_velocity_risk": TemporalArtifactRiskEnum.MOTION_SMEAR,
        "standby_retake_reserve_usd": 2.60,
        "per_flagged_retake_usd": 3.25,
    },
    "tech_hardware": {
        "min_cosine_sim": 0.93,
        "base_cosine_sim": 0.960,
        "max_flicker_index": 0.10,
        "base_flicker_index": 0.045,
        "max_boundary_ev_delta": 0.10,
        "base_boundary_ev_delta": 0.03,
        "delta_e_lock": 2.2,
        "motion_velocity_risk": TemporalArtifactRiskEnum.SPECULAR_ALIASING,
        "standby_retake_reserve_usd": 1.60,
        "per_flagged_retake_usd": 2.40,
    },
    "architectural_sanctuary": {
        "min_cosine_sim": 0.91,
        "base_cosine_sim": 0.945,
        "max_flicker_index": 0.11,
        "base_flicker_index": 0.050,
        "max_boundary_ev_delta": 0.12,
        "base_boundary_ev_delta": 0.04,
        "delta_e_lock": 3.0,
        "motion_velocity_risk": TemporalArtifactRiskEnum.EXPOSURE_POP,
        "standby_retake_reserve_usd": 1.40,
        "per_flagged_retake_usd": 2.20,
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


def _pick_enum(enum_cls: Any, *candidates: str) -> Any:
    """Safely resolves an Enum member by exact name, exact value, or substring match."""
    members = list(enum_cls)
    if not members:
        return candidates[0] if candidates else ""
    by_name = {m.name.lower(): m for m in members}
    by_val = {str(m.value).lower(): m for m in members}
    for cand in candidates:
        key = str(cand).strip().lower()
        if key in by_name:
            return by_name[key]
        if key in by_val:
            return by_val[key]
    for cand in candidates:
        key = str(cand).strip().lower()
        for m in members:
            if key in m.name.lower() or key in str(m.value).lower():
                return m
    return members[0]


def _resolve_domain_key(bible: Any, domain_profile: Optional[Dict[str, Any]] = None) -> str:
    raw = None
    if domain_profile:
        raw = domain_profile.get("domain_archetype")
    if not raw:
        raw = _get(bible, "domain_archetype", None) or _get(bible, "commercial_domain", None)
    arch_str = str(_to_plain(raw) or "").strip().lower()
    if arch_str in _FALLBACK_DOMAIN_TEMPORAL_PROFILES:
        return arch_str
    corpus = f"{_get(bible, 'project_title', '')} {_get(bible, 'logline', '')}".lower()
    if any(k in corpus for k in ("car", "auto", "vehicle", "robot", "ev ", "motor", "hypercar")):
        return "automotive_robotics"
    if any(k in corpus for k in ("food", "culinary", "kitchen", "coffee", "chef", "matcha")):
        return "culinary_asmr"
    if any(k in corpus for k in ("fashion", "luxury", "couture", "perfume", "watch", "sephora")):
        return "luxury_fashion"
    if any(k in corpus for k in ("stunt", "parkour", "action", "sport", "sprint", "kinetic")):
        return "kinetic_action"
    if any(k in corpus for k in ("phone", "laptop", "chip", "hardware", "device", "tech", "silicon")):
        return "tech_hardware"
    return "architectural_sanctuary"


def _resolve_profile(bible: Any, domain_profile: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    arch = _resolve_domain_key(bible, domain_profile)
    merged = dict(_FALLBACK_DOMAIN_TEMPORAL_PROFILES[arch])
    merged["domain_archetype"] = arch
    if domain_profile:
        merged.update(domain_profile)
    return merged


def _extract_brand_delta_e_lock(bible: Any, fallback_delta_e: float) -> float:
    br = _get(bible, "master_brand_revision", None) or _get(bible, "brand_revision", None)
    if br is not None:
        for rule in list(_get(br, "brand_rules", None) or []):
            cat = str(_to_plain(_get(rule, "category", "")) or "").lower()
            if "delta_e" in cat or "palette" in cat:
                val = float(_get(rule, "max_delta_e", 0.0) or 0.0)
                if val > 0.0:
                    return round(min(val, fallback_delta_e if fallback_delta_e > 0 else val), 2)
    return round(float(fallback_delta_e), 2)


def _classify_anchor(asset: Any, bible: Any, idx: int) -> IdentityAnchorClassEnum:
    desc = (
        f"{_get(asset, 'job_description', '')} "
        f"{_get(asset, 'generation_prompt', '')}"
    ).lower()
    if any(k in desc for k in ("character", "model", "pilot", "driver", "chef", "athlete", "person", "portrait", "face", "skin", "talent")):
        return IdentityAnchorClassEnum.CHARACTER_FACE
    if any(k in desc for k in ("wardrobe", "silhouette", "coat", "dress", "jacket", "suit", "silk", "garment")):
        return IdentityAnchorClassEnum.WARDROBE_SILHOUETTE
    if any(k in desc for k in ("room", "loft", "gallery", "kitchen", "cleanroom", "stage", "alley", "canyon", "environment", "interior", "sanctuary", "architecture", "pavilion")):
        return IdentityAnchorClassEnum.ENVIRONMENT_ARCHITECTURE
    if any(k in desc for k in ("product", "box", "bottle", "serum", "wafer", "chip", "bike", "motorcycle", "car", "hypercar", "furniture", "bowl", "whisk", "prop")):
        return IdentityAnchorClassEnum.HERO_PRODUCT
    if idx == 1 and list(_get(bible, "characters", None) or []):
        return IdentityAnchorClassEnum.CHARACTER_FACE
    if idx == 2:
        return IdentityAnchorClassEnum.ENVIRONMENT_ARCHITECTURE
    return IdentityAnchorClassEnum.HERO_PRODUCT


def _extract_render_economics_headroom(bible: Any) -> Tuple[float, float]:
    """Returns (max_budget_usd, remaining_headroom_usd) from MasterRenderEconomicsManifest."""
    econ = _get(bible, "master_render_economics_spec", None) or _get(bible, "render_economics_manifest", None)
    if econ is None:
        return 30.0, 8.0
    guard = _get(econ, "guardrail", None)
    max_b = float(_get(guard, "max_render_budget_usd", 30.0) or 30.0)
    est_t = float(_get(guard, "estimated_total_usd", 0.0) or 0.0)
    return round(max_b, 2), round(max(0.0, max_b - est_t), 2)


def _extract_aicp_contingency_usd(bible: Any) -> float:
    aicp = _get(bible, "master_aicp_bid", None) or _get(bible, "aicp_bid", None)
    if aicp is None:
        return 10000.0
    top = _get(aicp, "top_sheet", None)
    if top is not None:
        cont = float(_get(top, "contingency_usd", 0.0) or _get(top, "total_contingency", 0.0) or 0.0)
        if cont > 0.0:
            return round(cont, 2)
    return 10000.0


def _build_anchor_budgets(
    bible: Any,
    profile: Dict[str, Any],
    delta_e_lock: float,
    explicit_override: Dict[str, Any],
) -> List[IdentityAnchorBudgetSpec]:
    assets = list(_get(bible, "nano_banana_assets", None) or [])[:MAX_NANO_BANANA_ANCHORS]
    min_sim = float(explicit_override.get("min_cosine_sim", profile["min_cosine_sim"]))
    base_sim = float(explicit_override.get("predicted_cosine_sim", profile["base_cosine_sim"]))

    budgets: List[IdentityAnchorBudgetSpec] = []
    if assets:
        for idx, asset in enumerate(assets, start=1):
            aid = str(_get(asset, "asset_id", f"<image_{idx}>") or f"<image_{idx}>")
            aclass = _classify_anchor(asset, bible, idx)
            digest_n = int(hashlib.sha256(f"{aid}:{idx}".encode("utf-8")).hexdigest()[:4], 16) % 14
            pred_sim = base_sim if "predicted_cosine_sim" in explicit_override else min(0.985, round(base_sim + (digest_n - 5) * 0.001, 3))
            job_desc = str(_get(asset, "job_description", "") or "").strip()
            budgets.append(
                IdentityAnchorBudgetSpec(
                    anchor_id=aid,
                    anchor_class=aclass,
                    min_cosine_sim=round(min_sim, 3),
                    predicted_cosine_sim=round(pred_sim, 3),
                    delta_e_lock=delta_e_lock,
                    notes=job_desc[:140] if job_desc else f"Locked Nano Banana reference {aid} (dE <= {delta_e_lock:.1f}).",
                )
            )
    else:
        fallback_defs = [
            ("<image_1>", IdentityAnchorClassEnum.HERO_PRODUCT, "Primary subject / hero asset anchor"),
            ("<image_2>", IdentityAnchorClassEnum.ENVIRONMENT_ARCHITECTURE, "Primary spatial environment plate anchor"),
        ]
        for aid, aclass, note in fallback_defs:
            budgets.append(
                IdentityAnchorBudgetSpec(
                    anchor_id=aid,
                    anchor_class=aclass,
                    min_cosine_sim=round(min_sim, 3),
                    predicted_cosine_sim=round(base_sim, 3),
                    delta_e_lock=delta_e_lock,
                    notes=f"{note} (dE <= {delta_e_lock:.1f}).",
                )
            )
    return budgets


def format_temporal_identity_token(scene: Any, bible: Optional[MasterProductionBible] = None) -> str:
    """Formats the machine-parseable [TEMPORAL_IDENTITY: ...] telemetry token (PM-FEAT-057)."""
    if isinstance(scene, SceneTemporalIdentitySpec):
        verdict_val = scene.verdict.value if hasattr(scene.verdict, "value") else str(scene.verdict)
        return (
            f"[TEMPORAL_IDENTITY: SC{scene.scene_index:02d} | "
            f"sim={scene.identity_similarity_score:.2f} | "
            f"flicker={scene.predicted_flicker_index:.2f} | "
            f"anchors={len(scene.bound_anchor_ids)} | "
            f"verdict={verdict_val}]"
        )

    if isinstance(scene, MasterTemporalIdentityManifest):
        if scene.temporal_identity_token:
            return scene.temporal_identity_token
        return (
            f"[TEMPORAL_IDENTITY: id={scene.manifest_id} | "
            f"sim={scene.mean_identity_similarity:.2f} | "
            f"flicker={scene.max_flicker_index:.2f} | "
            f"locked={scene.locked_scenes_count}/{len(scene.scene_specs)} | "
            f"reserve=${scene.estimated_retake_reserve_usd:.2f} | "
            f"passed={scene.temporal_qa_passed}]"
        )

    if isinstance(scene, MasterProductionBible):
        existing = _get(scene, "master_temporal_identity", None) or _get(scene, "temporal_identity_manifest", None)
        manifest = existing if isinstance(existing, MasterTemporalIdentityManifest) else compile_temporal_identity_manifest(scene)
        return format_temporal_identity_token(manifest)

    # ScenePromptSpec or dict representing a scene
    sc_spec = _get(scene, "temporal_identity_spec", None) or _get(scene, "temporal_identity", None)
    if isinstance(sc_spec, SceneTemporalIdentitySpec):
        return format_temporal_identity_token(sc_spec)

    sc_idx = int(_get(scene, "scene_index", 1) or 1)
    target_bible = bible
    if target_bible is not None:
        existing = _get(target_bible, "master_temporal_identity", None)
        manifest = existing if isinstance(existing, MasterTemporalIdentityManifest) else compile_temporal_identity_manifest(target_bible)
        matched = next((s for s in manifest.scene_specs if s.scene_index == sc_idx), None)
        if matched is not None:
            return format_temporal_identity_token(matched)

    return f"[TEMPORAL_IDENTITY: SC{sc_idx:02d} | sim=0.94 | flicker=0.06 | anchors=2 | verdict=locked]"


def compile_temporal_identity_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterTemporalIdentityManifest:
    """Compiles MasterTemporalIdentityManifest across scenes, anchors, Mode B handoffs, and render economics (PM-FEAT-057)."""
    explicit_override = dict(domain_profile or {})
    profile = _resolve_profile(bible, domain_profile)
    arch = str(profile["domain_archetype"])
    title = str(_get(bible, "project_title", "Omni Production") or "Omni Production")

    delta_e_lock = float(
        explicit_override.get(
            "delta_e_lock",
            _extract_brand_delta_e_lock(bible, float(profile["delta_e_lock"])),
        )
    )
    anchor_budgets = _build_anchor_budgets(bible, profile, delta_e_lock, explicit_override)
    all_anchor_ids = [a.anchor_id for a in anchor_budgets]

    min_cosine_sim = float(explicit_override.get("min_cosine_sim", profile["min_cosine_sim"]))
    max_flicker_limit = float(explicit_override.get("max_flicker_index", profile["max_flicker_index"]))
    max_ev_delta_limit = float(explicit_override.get("max_boundary_ev_delta", profile["max_boundary_ev_delta"]))

    mode_str = str(_to_plain(_get(bible, "storytelling_mode", StorytellingMode.MODE_A_PARALLEL_CUT)) or "").lower()
    is_mode_b = "mode_b" in mode_str or "continuous" in mode_str

    render_jobs_manifest = _get(bible, "master_render_jobs", None)
    jobs_by_sc: Dict[int, Any] = {}
    handoffs_by_to_sc: Dict[int, Any] = {}
    if render_jobs_manifest is not None:
        for job in list(_get(render_jobs_manifest, "jobs", None) or []):
            jobs_by_sc[int(_get(job, "scene_index", 0) or 0)] = job
        for ho in list(_get(render_jobs_manifest, "frame_anchor_handoffs", None) or []):
            handoffs_by_to_sc[int(_get(ho, "to_scene_index", 0) or 0)] = ho

    scenes = list(_get(bible, "scenes", None) or [])
    if not scenes:
        scenes = [
            ScenePromptSpec(
                scene_index=1,
                timestamp_range="00:00 - 00:08",
                scene_title="Primary Scene",
                omni_prose_prompt=f"{title} establishing shot.",
            )
        ]

    verdict_locked = TemporalQaVerdictEnum.LOCKED
    verdict_reinject = TemporalQaVerdictEnum.REINJECT_ANCHOR
    verdict_retake = TemporalQaVerdictEnum.RETAKE_REQUIRED

    scene_specs: List[SceneTemporalIdentitySpec] = []
    retake_flagged_scenes: List[int] = []
    locked_scenes_count = 0

    for idx, sc in enumerate(scenes, start=1):
        sc_idx = int(_get(sc, "scene_index", idx) or idx)
        prompt_text = str(_get(sc, "omni_prose_prompt", "") or "")
        mentioned_anchors = [aid for aid in all_anchor_ids if aid in prompt_text]
        bound_ids = mentioned_anchors if mentioned_anchors else list(all_anchor_ids)

        # Incorporate Mode B end-frame handoff anchor lineage if linked
        handoff = handoffs_by_to_sc.get(sc_idx)
        if is_mode_b and handoff is not None:
            ef_id = str(_get(handoff, "end_frame_asset_id", "") or "")
            if ef_id and len(bound_ids) < MAX_NANO_BANANA_ANCHORS and ef_id not in bound_ids:
                bound_ids = bound_ids + [ef_id]

        # Derive similarity & flicker from render_job QA if present, calibrated cleanly per archetype
        job = _get(sc, "render_job_spec", None) or jobs_by_sc.get(sc_idx)
        scorecard = _get(job, "qa_scorecard", None) if job is not None else None
        job_status = str(_to_plain(_get(job, "status", "")) or "").lower() if job is not None else ""

        seed_byte = int(hashlib.sha256(f"{title}:{arch}:{sc_idx}".encode("utf-8")).hexdigest()[:4], 16)
        if "predicted_cosine_sim" in explicit_override:
            sim_score = float(explicit_override["predicted_cosine_sim"])
        elif scorecard is not None:
            ref_drift = float(_get(scorecard, "reference_drift_score", 95.0) or 95.0)
            temp_stab = float(_get(scorecard, "temporal_stability_score", 94.0) or 94.0)
            blended_qa = 0.65 * ref_drift + 0.35 * temp_stab
            sim_score = max(
                float(profile["base_cosine_sim"]) - 0.015,
                min(0.98, 0.86 + (blended_qa - 85.0) * 0.0085),
            )
            if "flagged" in job_status or "failed" in job_status:
                sim_score = min(sim_score, min_cosine_sim - 0.06)
        else:
            sim_score = float(profile["base_cosine_sim"]) + ((seed_byte % 7) - 3) * 0.002

        if "predicted_flicker_index" in explicit_override:
            flicker_idx = float(explicit_override["predicted_flicker_index"])
        elif scorecard is not None:
            temp_stab = float(_get(scorecard, "temporal_stability_score", 94.0) or 94.0)
            base_flk = float(profile["base_flicker_index"])
            flicker_idx = max(0.02, min(0.35, base_flk + max(0.0, 95.0 - temp_stab) * 0.006))
            if "flagged" in job_status or "failed" in job_status:
                flicker_idx = max(flicker_idx, max_flicker_limit + 0.08)
        else:
            flicker_idx = float(profile["base_flicker_index"]) + ((seed_byte % 5) - 2) * 0.004

        if "boundary_exposure_delta_ev" in explicit_override:
            ev_delta = float(explicit_override["boundary_exposure_delta_ev"])
        elif handoff is not None:
            luma_pct = float(_get(handoff, "luminance_delta_pct", 2.0) or 2.0)
            ev_delta = round(math.log2(1.0 + max(0.0, luma_pct) / 100.0), 3)
        else:
            ev_delta = round(float(profile["base_boundary_ev_delta"]) + ((seed_byte % 4) * 0.005), 3)

        sim_score = round(max(0.0, min(1.0, sim_score)), 3)
        flicker_idx = round(max(0.0, min(1.0, flicker_idx)), 3)
        ev_delta = round(max(0.0, ev_delta), 3)

        # Motion velocity & temporal artifact risk classification
        base_risk_raw = explicit_override.get("motion_velocity_risk", profile["motion_velocity_risk"])
        if isinstance(base_risk_raw, TemporalArtifactRiskEnum):
            base_risk = base_risk_raw
        else:
            base_risk = _pick_enum(TemporalArtifactRiskEnum, str(base_risk_raw))
        if flicker_idx > max_flicker_limit:
            risk_enum = TemporalArtifactRiskEnum.FLICKER
        elif ev_delta > max_ev_delta_limit:
            risk_enum = TemporalArtifactRiskEnum.EXPOSURE_POP
        else:
            risk_enum = base_risk

        # Verdict & retake escalation triage
        if sim_score < min_cosine_sim or flicker_idx > max_flicker_limit or ev_delta > max_ev_delta_limit:
            verdict = verdict_reinject if (sim_score < min_cosine_sim and flicker_idx <= max_flicker_limit and ev_delta <= max_ev_delta_limit and sim_score >= min_cosine_sim - 0.05) else verdict_retake
            retake_flagged_scenes.append(sc_idx)
            reasons: List[str] = []
            if sim_score < min_cosine_sim:
                reasons.append(f"cosine_sim {sim_score:.3f} < {min_cosine_sim:.3f}")
            if flicker_idx > max_flicker_limit:
                reasons.append(f"flicker {flicker_idx:.3f} > {max_flicker_limit:.3f}")
            if ev_delta > max_ev_delta_limit:
                reasons.append(f"boundary_ev {ev_delta:.3f} > {max_ev_delta_limit:.3f}")
            escalation = (
                f"{verdict.value.upper()}: Re-seed with explicit anchor reinforcement ({', '.join(reasons)}); "
                f"lock exposure & dE <= {delta_e_lock:.1f}."
            )
        elif sim_score < (min_cosine_sim + 0.01):
            verdict = verdict_locked
            locked_scenes_count += 1
            escalation = f"NONE (Locked within margin; monitor anchor dE <= {delta_e_lock:.1f})."
        else:
            verdict = verdict_locked
            locked_scenes_count += 1
            escalation = "NONE (Identity, flicker, and exposure boundary locked)."

        scene_specs.append(
            SceneTemporalIdentitySpec(
                scene_index=sc_idx,
                bound_anchor_ids=bound_ids,
                identity_similarity_score=sim_score,
                predicted_flicker_index=flicker_idx,
                boundary_exposure_delta_ev=ev_delta,
                motion_velocity_risk=risk_enum,
                retake_escalation_action=escalation,
                verdict=verdict,
            )
        )

    mean_sim = round(
        sum(s.identity_similarity_score for s in scene_specs) / max(1, len(scene_specs)),
        3,
    )
    max_flicker = round(
        max((s.predicted_flicker_index for s in scene_specs), default=0.0),
        3,
    )

    # Link retake reserve economics cleanly within MasterRenderEconomicsManifest headroom & AICP contingency
    max_budget_usd, render_headroom_usd = _extract_render_economics_headroom(bible)
    aicp_contingency_usd = _extract_aicp_contingency_usd(bible)
    per_flagged_usd = float(explicit_override.get("per_flagged_retake_usd", profile["per_flagged_retake_usd"]))
    standby_usd = float(explicit_override.get("standby_retake_reserve_usd", profile["standby_retake_reserve_usd"]))

    if "estimated_retake_reserve_usd" in explicit_override:
        retake_reserve_usd = round(float(explicit_override["estimated_retake_reserve_usd"]), 2)
    elif retake_flagged_scenes:
        retake_reserve_usd = round(len(retake_flagged_scenes) * per_flagged_usd, 2)
    else:
        capped_standby = min(standby_usd, round(render_headroom_usd * 0.65, 2) if render_headroom_usd > 0 else standby_usd)
        retake_reserve_usd = round(max(0.50, capped_standby), 2)

    budget_headroom_ok = (retake_reserve_usd <= max(render_headroom_usd, 0.0) + 0.01) or (
        retake_reserve_usd <= aicp_contingency_usd and len(retake_flagged_scenes) == 0
    )
    temporal_qa_passed = (
        len(retake_flagged_scenes) == 0
        and locked_scenes_count == len(scene_specs)
        and len(anchor_budgets) <= MAX_NANO_BANANA_ANCHORS
        and budget_headroom_ok
    )

    slug = re.sub(r"[^a-zA-Z0-9]+", "-", title.lower()).strip("-")
    digest = hashlib.sha256(f"{slug}:{arch}:{len(scene_specs)}:{mean_sim}".encode("utf-8")).hexdigest()[:8].upper()
    manifest_id = f"TID-{arch[:4].upper()}-{digest}"

    master_token = (
        f"[TEMPORAL_IDENTITY: id={manifest_id} | sim={mean_sim:.2f} | "
        f"flicker={max_flicker:.2f} | locked={locked_scenes_count}/{len(scene_specs)} | "
        f"anchors={len(anchor_budgets)} | reserve=${retake_reserve_usd:.2f}/${max_budget_usd:.2f} | "
        f"passed={temporal_qa_passed}]"
    )

    return MasterTemporalIdentityManifest(
        manifest_id=manifest_id,
        project_title=title,
        domain_archetype=arch,
        mean_identity_similarity=mean_sim,
        max_flicker_index=max_flicker,
        locked_scenes_count=locked_scenes_count,
        retake_flagged_scenes=retake_flagged_scenes,
        estimated_retake_reserve_usd=retake_reserve_usd,
        temporal_qa_passed=temporal_qa_passed,
        anchor_budgets=anchor_budgets,
        scene_specs=scene_specs,
        temporal_identity_token=master_token,
    )


synthesize_temporal_identity_manifest = compile_temporal_identity_manifest


def _resolve_manifest(
    bible: Any,
    manifest: Optional[MasterTemporalIdentityManifest] = None,
) -> MasterTemporalIdentityManifest:
    if isinstance(manifest, MasterTemporalIdentityManifest):
        return manifest
    if isinstance(bible, MasterTemporalIdentityManifest):
        return bible
    existing = _get(bible, "master_temporal_identity", None) or _get(bible, "temporal_identity_manifest", None)
    if isinstance(existing, MasterTemporalIdentityManifest) and existing.scene_specs:
        return existing
    return compile_temporal_identity_manifest(bible)


def export_temporal_identity_json(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterTemporalIdentityManifest] = None,
) -> Path:
    """Exports MasterTemporalIdentityManifest to temporal_identity_manifest.json."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    out_path = out_dir / "temporal_identity_manifest.json"
    out_path.write_text(resolved.model_dump_json(indent=2), encoding="utf-8")
    return out_path


def export_cross_shot_identity_matrix_csv(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterTemporalIdentityManifest] = None,
) -> Path:
    """Exports per-scene cross-shot identity similarity & flicker matrix to cross_shot_identity_matrix.csv."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)

    anchor_min = min((a.min_cosine_sim for a in resolved.anchor_budgets), default=0.90)
    anchor_de = min((a.delta_e_lock for a in resolved.anchor_budgets), default=3.0)

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "manifest_id",
        "scene_index",
        "bound_anchor_ids",
        "identity_similarity_score",
        "min_cosine_sim_target",
        "predicted_flicker_index",
        "boundary_exposure_delta_ev",
        "delta_e_lock",
        "motion_velocity_risk",
        "verdict",
        "retake_escalation_action",
    ])
    for sc in resolved.scene_specs:
        risk = sc.motion_velocity_risk.value if hasattr(sc.motion_velocity_risk, "value") else str(sc.motion_velocity_risk)
        ver = sc.verdict.value if hasattr(sc.verdict, "value") else str(sc.verdict)
        writer.writerow([
            resolved.manifest_id,
            sc.scene_index,
            ";".join(sc.bound_anchor_ids),
            f"{sc.identity_similarity_score:.3f}",
            f"{anchor_min:.3f}",
            f"{sc.predicted_flicker_index:.3f}",
            f"{sc.boundary_exposure_delta_ev:.3f}",
            f"{anchor_de:.2f}",
            risk,
            ver,
            sc.retake_escalation_action,
        ])

    out_path = out_dir / "cross_shot_identity_matrix.csv"
    out_path.write_text(buf.getvalue(), encoding="utf-8")
    return out_path


def export_temporal_retake_triage_md(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterTemporalIdentityManifest] = None,
) -> Path:
    """Exports temporal identity QA & retake triage report to temporal_retake_triage.md."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    max_budget_usd, headroom_usd = _extract_render_economics_headroom(bible)

    lines: List[str] = [
        f"# Temporal Identity QA & Retake Triage — `{resolved.manifest_id}`",
        "",
        f"- **Project**: {resolved.project_title}",
        f"- **Domain Archetype**: `{resolved.domain_archetype}`",
        f"- **Mean Identity Similarity**: `{resolved.mean_identity_similarity:.3f}`",
        f"- **Max Flicker Index**: `{resolved.max_flicker_index:.3f}`",
        f"- **Locked Scenes**: `{resolved.locked_scenes_count}/{len(resolved.scene_specs)}`",
        f"- **Retake Flagged Scenes**: `{resolved.retake_flagged_scenes}`",
        f"- **Estimated Retake Reserve**: `${resolved.estimated_retake_reserve_usd:.2f}` (Render Headroom `${headroom_usd:.2f}` / Cap `${max_budget_usd:.2f}`)",
        f"- **Temporal QA Gate Passed**: `{resolved.temporal_qa_passed}`",
        f"- **Telemetry Token**: `{resolved.temporal_identity_token}`",
        "",
        "## Nano Banana Anchor Similarity & Delta-E Budgets",
        "| Anchor ID | Anchor Class | Min Cosine Sim | Predicted Cosine Sim | Delta-E Lock | Notes |",
        "|---|---|---|---|---|---|",
    ]
    for ab in resolved.anchor_budgets:
        acls = ab.anchor_class.value if hasattr(ab.anchor_class, "value") else str(ab.anchor_class)
        lines.append(
            f"| `{ab.anchor_id}` | `{acls}` | {ab.min_cosine_sim:.3f} | {ab.predicted_cosine_sim:.3f} | "
            f"{ab.delta_e_lock:.1f} | {ab.notes} |"
        )

    lines.extend([
        "",
        "## Per-Scene Cross-Shot Identity & Flicker Matrix",
        "| Scene | Anchors | Similarity | Flicker | Boundary EV | Motion Risk | Verdict | Escalation Action |",
        "|---|---|---|---|---|---|---|---|",
    ])
    for sc in resolved.scene_specs:
        risk = sc.motion_velocity_risk.value if hasattr(sc.motion_velocity_risk, "value") else str(sc.motion_velocity_risk)
        ver = sc.verdict.value if hasattr(sc.verdict, "value") else str(sc.verdict)
        lines.append(
            f"| SC{sc.scene_index:02d} | `{', '.join(sc.bound_anchor_ids)}` | "
            f"{sc.identity_similarity_score:.3f} | {sc.predicted_flicker_index:.3f} | "
            f"{sc.boundary_exposure_delta_ev:.3f} | `{risk}` | `{ver}` | {sc.retake_escalation_action} |"
        )
    lines.append("")

    out_path = out_dir / "temporal_retake_triage.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def export_anchor_lineage_graph_json(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterTemporalIdentityManifest] = None,
) -> Path:
    """Exports anchor-to-scene & Mode B end-frame lineage DAG to anchor_lineage_graph.json."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)

    mode_str = str(_to_plain(_get(bible, "storytelling_mode", StorytellingMode.MODE_A_PARALLEL_CUT)) or "")
    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []

    for ab in resolved.anchor_budgets:
        acls = ab.anchor_class.value if hasattr(ab.anchor_class, "value") else str(ab.anchor_class)
        nodes.append({
            "node_id": ab.anchor_id,
            "node_type": "nano_banana_anchor",
            "anchor_class": acls,
            "min_cosine_sim": ab.min_cosine_sim,
            "predicted_cosine_sim": ab.predicted_cosine_sim,
            "delta_e_lock": ab.delta_e_lock,
        })

    for sc in resolved.scene_specs:
        sc_node_id = f"SC{sc.scene_index:02d}"
        ver = sc.verdict.value if hasattr(sc.verdict, "value") else str(sc.verdict)
        nodes.append({
            "node_id": sc_node_id,
            "node_type": "scene",
            "scene_index": sc.scene_index,
            "identity_similarity_score": sc.identity_similarity_score,
            "predicted_flicker_index": sc.predicted_flicker_index,
            "verdict": ver,
        })
        for aid in sc.bound_anchor_ids:
            edges.append({
                "source": aid,
                "target": sc_node_id,
                "relation": "anchors_identity",
            })

    render_jobs = _get(bible, "master_render_jobs", None)
    for ho in list(_get(render_jobs, "frame_anchor_handoffs", None) or []):
        from_idx = int(_get(ho, "from_scene_index", 0) or 0)
        to_idx = int(_get(ho, "to_scene_index", 0) or 0)
        ef_id = str(_get(ho, "end_frame_asset_id", f"End_Frame_{from_idx:02d}.png"))
        edges.append({
            "source": f"SC{from_idx:02d}",
            "target": f"SC{to_idx:02d}",
            "relation": "mode_b_frame_anchor_handoff",
            "end_frame_asset_id": ef_id,
            "luminance_delta_pct": float(_get(ho, "luminance_delta_pct", 0.0) or 0.0),
            "continuity_locked": bool(_get(ho, "continuity_locked", True)),
        })

    payload = {
        "manifest_id": resolved.manifest_id,
        "project_title": resolved.project_title,
        "domain_archetype": resolved.domain_archetype,
        "storytelling_mode": mode_str,
        "three_anchor_ceiling_respected": len(resolved.anchor_budgets) <= MAX_NANO_BANANA_ANCHORS,
        "nodes": nodes,
        "edges": edges,
    }
    out_path = out_dir / "anchor_lineage_graph.json"
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out_path


def export_temporal_identity_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterTemporalIdentityManifest] = None,
) -> Dict[str, Path]:
    """Exports all 4 PM-FEAT-057 temporal identity QA deliverables to output_dir."""
    resolved = _resolve_manifest(bible, manifest)
    return {
        "temporal_json": export_temporal_identity_json(bible, output_dir, manifest=resolved),
        "identity_matrix_csv": export_cross_shot_identity_matrix_csv(bible, output_dir, manifest=resolved),
        "retake_triage_md": export_temporal_retake_triage_md(bible, output_dir, manifest=resolved),
        "anchor_lineage_json": export_anchor_lineage_graph_json(bible, output_dir, manifest=resolved),
    }


__all__ = [
    "format_temporal_identity_token",
    "compile_temporal_identity_manifest",
    "synthesize_temporal_identity_manifest",
    "export_temporal_identity_json",
    "export_cross_shot_identity_matrix_csv",
    "export_temporal_retake_triage_md",
    "export_anchor_lineage_graph_json",
    "export_temporal_identity_bundle",
]
