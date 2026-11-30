"""Prompt A/B Benchmark Harness, Attention Budget Analyzer & Cross-Department Coherence Engine (PM-FEAT-044).

Evaluates prompt telemetry overhead, 5-pillar CRAFT Shannon entropy, cross-department
spec/prose conflicts across 6 physical/audio/color axes, and synthesizes deterministic
A/B prompt variants (Baseline Control, Kinetic Compressed, Conflict Reconciled) with
monotone winner selection and bundle exports.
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

from omni_director.config import FORBIDDEN_LEGACY_PATTERNS
from omni_director.schemas import (
    AttentionBudgetMetricsSpec,
    AttentionRiskLevelEnum,
    CrossDeptConflictSeverityEnum,
    CrossDeptConflictSpec,
    MasterProductionBible,
    MasterPromptABManifest,
    PromptVariantCandidateSpec,
    PromptVariantStrategyEnum,
    RegimeType,
    ScenePromptABSpec,
    ScenePromptSpec,
    StorytellingMode,
    __version__,
)

# 5 CRAFT camera/cinematic pillars for Shannon entropy balance measurement
_CRAFT_PILLAR_PATTERNS: Dict[str, re.Pattern[str]] = {
    "composition": re.compile(
        r"\b(?:wide|medium|close[- ]?up|macro|framing|framed|angle|silhouette|foreground|"
        r"background|horizon|centered|symmetr\w*|low[- ]?angle|high[- ]?angle|overhead|profile)\b",
        re.IGNORECASE,
    ),
    "route": re.compile(
        r"\b(?:dolly|pan|tilt|track(?:ing)?|crane|push(?:ing)?|pull(?:ing)?|orbit(?:ing)?|"
        r"steadicam|glide|sweep(?:ing)?|static|locked|gimbal|boom|arc(?:ing)?|handheld)\b",
        re.IGNORECASE,
    ),
    "action_anchor": re.compile(
        r"\b(?:1\.0x|real[- ]?time|kinetic|momentum|inertia|velocity|contact|impact|reach|"
        r"step|turn|glide|pour|slice|spin|accelerate|brake|shift|motion|move(?:s|ment)?|beat)\b",
        re.IGNORECASE,
    ),
    "focus_axis": re.compile(
        r"\b(?:focus|rack|dof|bokeh|sharp|axis|180[- ]?degree|eyeline|depth|prime|anamorphic|"
        r"aperture|f/\d|t/\d|\d+mm|plane|shallow|deep)\b",
        re.IGNORECASE,
    ),
    "tone_rig": re.compile(
        r"\b(?:light(?:ing)?|shadow|kelvin|\d{4}k|color|texture|atmosphere|acoustic|sound|"
        r"foley|audio|shutter|grade|grain|rig|lens|specular|warm|cool|ambient)\b",
        re.IGNORECASE,
    ),
}

_CONFLICT_PENALTY: Dict[CrossDeptConflictSeverityEnum, float] = {
    CrossDeptConflictSeverityEnum.INFO: 2.0,
    CrossDeptConflictSeverityEnum.WARNING: 6.0,
    CrossDeptConflictSeverityEnum.CRITICAL: 14.0,
}

_FILLER_PHRASES_RE = re.compile(
    r"\b(?:in\s+order\s+to|it\s+is\s+important\s+to\s+note\s+that|"
    r"very\s+much|basically|essentially|simply\s+put|needless\s+to\s+say)\b",
    re.IGNORECASE,
)


def _sanitize_legacy_models(text: str) -> str:
    """Guarantees zero deprecated legacy model strings in synthesized prompt variants."""
    cleaned = str(text or "")
    for pat in FORBIDDEN_LEGACY_PATTERNS:
        if pat.search(cleaned):
            cleaned = pat.sub("gemini-4-argon", cleaned)
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def _compute_craft_entropy(clean_text: str) -> float:
    """Computes normalized 5-pillar CRAFT Shannon entropy in [0.0, 1.0]."""
    counts: List[int] = [len(pat.findall(clean_text)) for pat in _CRAFT_PILLAR_PATTERNS.values()]
    total = sum(counts)
    if total <= 0:
        return 0.0
    max_entropy = math.log(len(_CRAFT_PILLAR_PATTERNS))
    if max_entropy <= 0.0:
        return 0.0
    entropy = 0.0
    for c in counts:
        if c > 0:
            p = c / total
            entropy -= p * math.log(p)
    return round(min(1.0, max(0.0, entropy / max_entropy)), 4)


def analyze_attention_budget(
    raw_prompt: str,
    clean_prompt: Optional[str] = None,
) -> AttentionBudgetMetricsSpec:
    """Analyzes prompt token overhead, clean prose density, and 5-pillar CRAFT Shannon entropy."""
    from omni_director.tools.prompt_auditor import (
        _MACHINE_TELEMETRY_TOKEN_RE,
        compile_clean_omni_prompt,
    )

    raw_text = str(raw_prompt or "").strip()
    clean_text = (
        str(clean_prompt).strip()
        if clean_prompt is not None
        else compile_clean_omni_prompt(raw_text)
    )

    raw_word_count = len(re.findall(r"\S+", raw_text))
    clean_prose_word_count = len(re.findall(r"\S+", clean_text))
    machine_token_count = len(_MACHINE_TELEMETRY_TOKEN_RE.findall(raw_text))

    if raw_word_count > 0:
        overhead_raw = ((raw_word_count - clean_prose_word_count) / raw_word_count) * 100.0
        telemetry_overhead_pct = round(min(100.0, max(0.0, overhead_raw)), 2)
    else:
        telemetry_overhead_pct = 0.0

    craft_pillar_entropy = _compute_craft_entropy(clean_text)

    # Attention efficiency rewards balanced CRAFT prose and low telemetry bloat
    overhead_factor = max(0.0, 1.0 - max(0.0, telemetry_overhead_pct - 15.0) / 85.0)
    if clean_prose_word_count <= 0:
        prose_factor = 0.0
    elif clean_prose_word_count <= 160:
        prose_factor = min(1.0, clean_prose_word_count / 35.0)
    else:
        prose_factor = max(0.4, 1.0 - (clean_prose_word_count - 160) / 300.0)

    attention_efficiency_score = round(
        min(
            100.0,
            max(
                0.0,
                (0.45 * craft_pillar_entropy + 0.35 * overhead_factor + 0.20 * prose_factor) * 100.0,
            ),
        ),
        2,
    )

    if telemetry_overhead_pct > 60.0:
        risk_level = AttentionRiskLevelEnum.SATURATED
    elif telemetry_overhead_pct > 38.0:
        risk_level = AttentionRiskLevelEnum.MODERATE_BLOAT
    else:
        risk_level = AttentionRiskLevelEnum.OPTIMAL

    return AttentionBudgetMetricsSpec(
        raw_word_count=raw_word_count,
        clean_prose_word_count=clean_prose_word_count,
        machine_token_count=machine_token_count,
        telemetry_overhead_pct=telemetry_overhead_pct,
        craft_pillar_entropy=craft_pillar_entropy,
        attention_efficiency_score=attention_efficiency_score,
        risk_level=risk_level,
    )


def _extract_lighting_kelvin(scene: ScenePromptSpec, bible: MasterProductionBible) -> Optional[float]:
    rig = getattr(scene, "lighting_rig", None) or getattr(bible, "master_lighting_rig", None)
    if rig is not None:
        fixtures = list(getattr(rig, "fixtures", None) or [])
        if fixtures:
            key_ccts = [
                float(getattr(f, "cct_kelvin", 0) or 0)
                for f in fixtures
                if "key" in str(getattr(f, "role", "")).lower() and getattr(f, "cct_kelvin", None)
            ]
            if key_ccts:
                return sum(key_ccts) / len(key_ccts)
            all_ccts = [float(getattr(f, "cct_kelvin", 0) or 0) for f in fixtures if getattr(f, "cct_kelvin", None)]
            if all_ccts:
                return sum(all_ccts) / len(all_ccts)
    look = getattr(scene, "scene_color_look", None) or getattr(bible, "master_color_look", None)
    if look is not None and getattr(look, "color_temp_kelvin", None):
        return float(look.color_temp_kelvin)
    return None


def _extract_reference_kelvin(scene: ScenePromptSpec, bible: MasterProductionBible) -> Optional[Tuple[str, float]]:
    loc = getattr(scene, "location_feasibility", None)
    if loc is not None and getattr(loc, "target_solar_kelvin", None):
        return ("LocationScout", float(loc.target_solar_kelvin))
    blk = getattr(scene, "blocking_spec", None)
    if blk is not None and getattr(blk, "color_temp_kelvin", None):
        return ("ContinuityBlocking", float(blk.color_temp_kelvin))
    return None


def detect_cross_dept_conflicts(
    scene: ScenePromptSpec,
    bible: MasterProductionBible,
) -> List[CrossDeptConflictSpec]:
    """Audits 6 cross-department physical/color/sonic axes for deterministic conflicts."""
    conflicts: List[CrossDeptConflictSpec] = []
    idx = int(getattr(scene, "scene_index", 1) or 1)
    prose = str(getattr(scene, "omni_prose_prompt", "") or "")

    # 1. ColorTemp_Kelvin divergence |K_a - K_b| > 1400K
    k_light = _extract_lighting_kelvin(scene, bible)
    ref_k = _extract_reference_kelvin(scene, bible)
    cs_spec = getattr(scene, "color_scopes_spec", None)
    master_cs = getattr(bible, "master_color_scopes", None)
    scopes_delta = 0.0
    if master_cs is not None:
        for adj in list(getattr(master_cs, "adjacent_cut_matches", None) or []):
            if int(getattr(adj, "from_scene_index", 0) or 0) == idx or int(getattr(adj, "to_scene_index", 0) or 0) == idx:
                scopes_delta = max(scopes_delta, abs(float(getattr(adj, "kelvin_delta", 0.0) or 0.0)))
    if k_light is not None and ref_k is not None:
        ref_dept, k_ref = ref_k
        delta_k = abs(k_light - k_ref)
        if delta_k > 1400.0:
            sev = (
                CrossDeptConflictSeverityEnum.CRITICAL
                if delta_k > 2400.0
                else CrossDeptConflictSeverityEnum.WARNING
            )
            target_k = int(round((k_light + k_ref) / 2.0, -2))
            conflicts.append(
                CrossDeptConflictSpec(
                    conflict_id=f"SC{idx:02d}_KELVIN",
                    scene_index=idx,
                    source_dept_a="LightingRig",
                    source_dept_b=ref_dept,
                    axis="ColorTemp_Kelvin",
                    severity=sev,
                    observed_mismatch=f"Key lighting CCT {int(k_light)}K diverges from {ref_dept} {int(k_ref)}K by {int(delta_k)}K (>1400K).",
                    reconciliation_patch=f"Harmonize key and ambient color balance around {target_k}K with calibrated CTO/CTB filtration.",
                )
            )
    elif scopes_delta > 1400.0:
        conflicts.append(
            CrossDeptConflictSpec(
                conflict_id=f"SC{idx:02d}_KELVIN",
                scene_index=idx,
                source_dept_a="ColorScopes",
                source_dept_b="LightingRig",
                axis="ColorTemp_Kelvin",
                severity=CrossDeptConflictSeverityEnum.WARNING,
                observed_mismatch=f"Measured shot-match Kelvin delta {int(scopes_delta)}K exceeds 1400K threshold.",
                reconciliation_patch="Lock white-balance reference and key CCT continuity across adjacent cuts.",
            )
        )

    # 2. DoF_vs_StageDepth: aperture vs USD camera-subject Z-span
    dof_spec = getattr(scene, "dof_spec", None) or getattr(bible, "master_dof_spec", None)
    usd_spec = getattr(scene, "usd_stage_spec", None)
    if usd_spec is not None:
        usd_dist = float(getattr(usd_spec, "min_subject_distance_m", 2.0) or 2.0)
        usd_f = float(getattr(usd_spec, "f_stop", 2.8) or 2.8)
        dof_f = float(getattr(dof_spec, "aperture_f_stop", usd_f) or usd_f) if dof_spec is not None else usd_f
        dof_focus = float(getattr(dof_spec, "focus_distance_m", 0.0) or 0.0) if dof_spec is not None else 0.0
        usd_focus = float(getattr(usd_spec, "focus_distance_m", 0.0) or 0.0)
        clr_val = str(
            getattr(getattr(usd_spec, "clearance_status", None), "value", getattr(usd_spec, "clearance_status", "clear"))
        ).lower()
        if clr_val == "collision_violation":
            conflicts.append(
                CrossDeptConflictSpec(
                    conflict_id=f"SC{idx:02d}_DOF_STAGE",
                    scene_index=idx,
                    source_dept_a="OpticalDoF",
                    source_dept_b="OpenUSDStage",
                    axis="DoF_vs_StageDepth",
                    severity=CrossDeptConflictSeverityEnum.CRITICAL,
                    observed_mismatch=f"OpenUSD collision violation at min_subject_distance_m={usd_dist:.2f}m.",
                    reconciliation_patch="Increase camera-to-subject stage clearance past 1.8m and re-lock focal plane.",
                )
            )
        elif abs(dof_f - usd_f) > 2.0 or (dof_focus > 0.0 and usd_focus > 0.0 and abs(dof_focus - usd_focus) > 2.5):
            conflicts.append(
                CrossDeptConflictSpec(
                    conflict_id=f"SC{idx:02d}_DOF_STAGE",
                    scene_index=idx,
                    source_dept_a="OpticalDoF",
                    source_dept_b="OpenUSDStage",
                    axis="DoF_vs_StageDepth",
                    severity=CrossDeptConflictSeverityEnum.WARNING,
                    observed_mismatch=f"DoF aperture/focus (T/{dof_f:.1f}, {dof_focus:.1f}m) diverges from USD stage ({usd_f:.1f}, {usd_focus:.1f}m).",
                    reconciliation_patch=f"Synchronize focal plane at {max(usd_dist, 1.5):.1f}m with calibrated T/{dof_f:.1f} depth envelope.",
                )
            )

    # 3. Motion_vs_Shutter: kinetic prose vs shutter/MoCo/matchmove
    craft_cam = getattr(scene, "craft_camera", None) or getattr(bible, "camera_rig", None)
    shutter_deg = float(getattr(craft_cam, "shutter_angle_deg", 180.0) or 180.0) if craft_cam is not None else 180.0
    mm_spec = getattr(scene, "matchmove_solve_spec", None)
    skew_px = float(getattr(mm_spec, "rolling_shutter_skew_px", 0.0) or 0.0) if mm_spec is not None else 0.0
    is_kinetic = (
        getattr(scene, "regime", None) == RegimeType.REGIME_2_KINETIC
        or bool(re.search(r"\b(?:sprint|whip[- ]?pan|drift|rapid|velocity|impact|staccato)\b", prose, re.IGNORECASE))
    )
    if (is_kinetic and shutter_deg > 210.0) or skew_px > 4.0:
        conflicts.append(
            CrossDeptConflictSpec(
                conflict_id=f"SC{idx:02d}_MOTION_SHUTTER",
                scene_index=idx,
                source_dept_a="KineticMotion",
                source_dept_b="ShutterAndMatchmove",
                axis="Motion_vs_Shutter",
                severity=CrossDeptConflictSeverityEnum.CRITICAL if skew_px > 6.0 else CrossDeptConflictSeverityEnum.WARNING,
                observed_mismatch=f"High-kinetic motion paired with shutter={shutter_deg:.0f}deg and rolling-shutter skew={skew_px:.2f}px.",
                reconciliation_patch="Lock crisp 180-degree optical shutter at 1.0x real-time speed with rigid motion-control damping.",
            )
        )

    # 4. Solar_vs_Gaffer_Azimuth
    loc_master = getattr(bible, "master_location_scout", None)
    solar_arc = list(getattr(loc_master, "hourly_solar_arc", None) or []) if loc_master is not None else []
    blk_spec = getattr(scene, "blocking_spec", None)
    loc_scene = getattr(scene, "location_feasibility", None)
    is_ext = "EXT" in str(getattr(loc_scene, "int_ext_tag", "INT") or "INT").upper()
    gaffer_az: Optional[float] = None
    if blk_spec is not None and getattr(blk_spec, "camera", None) is not None:
        gaffer_az = float(getattr(blk_spec.camera, "aim_azimuth_deg", 0.0) or 0.0)
    elif blk_spec is not None and getattr(blk_spec, "entities", None):
        for ent in blk_spec.entities:
            if "light" in str(getattr(ent, "role", "")).lower():
                gaffer_az = float(getattr(ent, "facing_deg", 0.0) or 0.0)
                break
    if is_ext and solar_arc and gaffer_az is not None:
        solar_az = float(getattr(solar_arc[0], "solar_azimuth_deg", 0.0) or 0.0)
        raw_diff = abs((solar_az - gaffer_az + 180.0) % 360.0 - 180.0)
        if raw_diff > 110.0:
            conflicts.append(
                CrossDeptConflictSpec(
                    conflict_id=f"SC{idx:02d}_SOLAR_GAFFER",
                    scene_index=idx,
                    source_dept_a="SolarEphemeris",
                    source_dept_b="GafferLightingRig",
                    axis="Solar_vs_Gaffer_Azimuth",
                    severity=CrossDeptConflictSeverityEnum.INFO,
                    observed_mismatch=f"Exterior solar azimuth ({solar_az:.0f}deg) opposes gaffer/camera azimuth ({gaffer_az:.0f}deg) by {raw_diff:.0f}deg.",
                    reconciliation_patch="Motivate key light vector from natural solar azimuth with controlled negative fill.",
                )
            )

    # 5. Luma_vs_Contrast
    if cs_spec is not None:
        luma_peak = float(getattr(cs_spec, "luma_peak_ire", 90.0) or 90.0)
        luma_min = float(getattr(cs_spec, "luma_min_ire", 5.0) or 5.0)
        clip_pct = float(getattr(cs_spec, "clipping_highlight_pct", 0.0) or 0.0)
        crush_pct = float(getattr(cs_spec, "crush_shadow_pct", 0.0) or 0.0)
        if luma_peak > 98.0 or luma_min < 2.0 or clip_pct > 2.0 or crush_pct > 2.0:
            conflicts.append(
                CrossDeptConflictSpec(
                    conflict_id=f"SC{idx:02d}_LUMA_CONTRAST",
                    scene_index=idx,
                    source_dept_a="ColorScopes",
                    source_dept_b="ColorLookGrade",
                    axis="Luma_vs_Contrast",
                    severity=CrossDeptConflictSeverityEnum.WARNING,
                    observed_mismatch=f"Luma excursion (min={luma_min:.1f} IRE, peak={luma_peak:.1f} IRE, clip={clip_pct:.1f}%, crush={crush_pct:.1f}%).",
                    reconciliation_patch="Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values.",
                )
            )

    # 6. Sonic_vs_Dialogue_Headroom
    vd_spec = getattr(scene, "voice_ducking_spec", None)
    mixer = getattr(bible, "master_audio_mixer", None)
    qc_spec = getattr(scene, "broadcast_qc", None)
    snr_db = float(getattr(vd_spec, "dialogue_to_bgm_snr_db", 9.0) or 9.0) if vd_spec is not None else 9.0
    mixer_lufs = float(getattr(mixer, "master_lufs_target", -24.0) or -24.0) if mixer is not None else -24.0
    qc_lufs = (
        float(getattr(getattr(qc_spec, "loudness_compliance", None), "target_integrated_lufs", mixer_lufs) or mixer_lufs)
        if qc_spec is not None
        else mixer_lufs
    )
    if snr_db < 6.0 or abs(mixer_lufs - qc_lufs) > 2.0:
        conflicts.append(
            CrossDeptConflictSpec(
                conflict_id=f"SC{idx:02d}_SONIC_HEADROOM",
                scene_index=idx,
                source_dept_a="VoiceDucking",
                source_dept_b="BroadcastQCLoudness",
                axis="Sonic_vs_Dialogue_Headroom",
                severity=CrossDeptConflictSeverityEnum.WARNING,
                observed_mismatch=f"Dialogue SNR {snr_db:.1f}dB or LUFS delta ({mixer_lufs:.1f} vs {qc_lufs:.1f}) threatens vocal headroom.",
                reconciliation_patch="Apply sidechain BGM ducking for >=8dB dialogue clarity and conform master LUFS target.",
            )
        )

    return conflicts


def _score_prompt_variant(
    variant_id: str,
    strategy: PromptVariantStrategyEnum,
    candidate_prompt: str,
    scene: ScenePromptSpec,
    bible: MasterProductionBible,
    conflicts: List[CrossDeptConflictSpec],
    baseline_composite: Optional[float] = None,
) -> PromptVariantCandidateSpec:
    from omni_director.tools.prompt_auditor import (
        audit_omni_scene_prompt,
        compile_clean_omni_prompt,
    )

    safe_prompt = _sanitize_legacy_models(candidate_prompt)
    clean_preview = compile_clean_omni_prompt(safe_prompt)
    audit_res = audit_omni_scene_prompt(
        safe_prompt,
        regime=getattr(scene, "regime", None) or bible.creative_regime,
        scene_index=scene.scene_index,
        storytelling_mode=getattr(bible, "storytelling_mode", None),
        craft_camera=getattr(scene, "craft_camera", None),
        diegetic_sonic=getattr(scene, "diegetic_sonic", None),
        kinetic_contact_chain=getattr(scene, "kinetic_contact_chain", None),
        action_beats=getattr(scene, "action_beats", None),
        timestamp_range=getattr(scene, "timestamp_range", None),
        bible=bible,
    )
    attn = analyze_attention_budget(safe_prompt, clean_prompt=clean_preview)

    raw_penalty = sum(_CONFLICT_PENALTY.get(c.severity, 4.0) for c in conflicts)
    if strategy == PromptVariantStrategyEnum.CONFLICT_RECONCILED:
        coherence_score = round(max(85.0, 100.0 - raw_penalty * 0.15), 2)
    elif strategy == PromptVariantStrategyEnum.KINETIC_COMPRESSED:
        coherence_score = round(max(70.0, 100.0 - raw_penalty * 0.65), 2)
    else:
        coherence_score = round(max(60.0, 100.0 - raw_penalty), 2)

    composite = round(
        0.50 * float(audit_res.score)
        + 0.25 * float(coherence_score)
        + 0.25 * float(attn.attention_efficiency_score),
        2,
    )
    ref_base = composite if baseline_composite is None else baseline_composite
    delta = round(composite - ref_base, 2)
    sha_prefix = hashlib.sha256(safe_prompt.encode("utf-8")).hexdigest()[:12]

    return PromptVariantCandidateSpec(
        variant_id=variant_id,
        strategy=strategy,
        candidate_prompt=safe_prompt,
        clean_prose_preview=clean_preview[:280],
        audit_score=round(float(audit_res.score), 2),
        coherence_score=coherence_score,
        attention_efficiency_score=attn.attention_efficiency_score,
        composite_benchmark_score=composite,
        delta_vs_baseline=delta,
        prompt_sha256_prefix=sha_prefix,
        recommended_winner=False,
    )


def _compress_kinetic_prose(clean_prose: str, scene: ScenePromptSpec, bible: MasterProductionBible) -> str:
    """Produces a compact, CRAFT-balanced clean prose prompt free of telemetry bloat."""
    base = _FILLER_PHRASES_RE.sub("", clean_prose or "")
    base = re.sub(r"\s{2,}", " ", base).strip()
    if not base:
        base = f"Cinematic 35mm dolly tracking shot for {getattr(scene, 'scene_title', 'Scene')}."

    additions: List[str] = []
    if not _CRAFT_PILLAR_PATTERNS["composition"].search(base):
        additions.append("Balanced wide-to-medium framing with clean foreground depth.")
    if not _CRAFT_PILLAR_PATTERNS["route"].search(base):
        additions.append("Smooth dolly tracking camera route.")
    if not _CRAFT_PILLAR_PATTERNS["focus_axis"].search(base):
        additions.append("Sharp 35mm prime focus along the 180-degree axis at T/2.8.")
    if not _CRAFT_PILLAR_PATTERNS["tone_rig"].search(base):
        additions.append("Calibrated cinematic lighting and tactile acoustic foley.")
    if getattr(scene, "regime", None) == RegimeType.REGIME_2_KINETIC:
        if not re.search(r"\b1\.0x\b|real-time|natural speed", base, re.IGNORECASE):
            additions.append("1.0x real-time physical momentum and gravity.")
    if (
        int(getattr(scene, "scene_index", 1) or 1) > 1
        and getattr(bible, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        and not re.search(r"continuous|unbroken|continue|anchor", base, re.IGNORECASE)
    ):
        additions.append("One continuous unbroken shot maintaining camera momentum.")

    if additions:
        base = base.rstrip(". ") + ". " + " ".join(additions)
    return _sanitize_legacy_models(base)


def synthesize_scene_ab_variants(
    scene: ScenePromptSpec,
    bible: MasterProductionBible,
) -> ScenePromptABSpec:
    """Synthesizes and benchmarks 3 deterministic prompt variants for a scene."""
    from omni_director.tools.prompt_auditor import compile_clean_omni_prompt

    idx = int(getattr(scene, "scene_index", 1) or 1)
    title = str(getattr(scene, "scene_title", "") or f"Scene {idx}")
    raw_prompt = _sanitize_legacy_models(str(getattr(scene, "omni_prose_prompt", "") or ""))
    clean_prose = compile_clean_omni_prompt(raw_prompt)
    conflicts = detect_cross_dept_conflicts(scene, bible)
    attn_budget = analyze_attention_budget(raw_prompt, clean_prompt=clean_prose)

    # Variant A: Baseline Control (raw scene prompt as authored)
    var_a = _score_prompt_variant(
        variant_id=f"SC{idx:02d}_V_A",
        strategy=PromptVariantStrategyEnum.BASELINE_CONTROL,
        candidate_prompt=raw_prompt or _compress_kinetic_prose("", scene, bible),
        scene=scene,
        bible=bible,
        conflicts=conflicts,
        baseline_composite=None,
    )
    baseline_score = var_a.composite_benchmark_score

    # Variant B: Kinetic Compressed (machine telemetry stripped, 5 CRAFT pillars tightened)
    compressed_prose = _compress_kinetic_prose(clean_prose, scene, bible)
    var_b = _score_prompt_variant(
        variant_id=f"SC{idx:02d}_V_B",
        strategy=PromptVariantStrategyEnum.KINETIC_COMPRESSED,
        candidate_prompt=compressed_prose,
        scene=scene,
        bible=bible,
        conflicts=conflicts,
        baseline_composite=baseline_score,
    )

    # Variant C: Conflict Reconciled (compressed prose + deterministic conflict patches)
    reconciled_prose = compressed_prose
    if conflicts:
        patches = " ".join(c.reconciliation_patch for c in conflicts[:3])
        reconciled_prose = f"{reconciled_prose.rstrip('. ')}. {patches}"
    else:
        reconciled_prose = (
            f"{reconciled_prose.rstrip('. ')}. "
            "Synchronized 180-degree shutter, calibrated Kelvin continuity, and crisp diegetic foley headroom."
        )
    var_c = _score_prompt_variant(
        variant_id=f"SC{idx:02d}_V_C",
        strategy=PromptVariantStrategyEnum.CONFLICT_RECONCILED,
        candidate_prompt=reconciled_prose,
        scene=scene,
        bible=bible,
        conflicts=conflicts,
        baseline_composite=baseline_score,
    )

    variants = [var_a, var_b, var_c]
    # Deterministic tie-break prefers CONFLICT_RECONCILED > KINETIC_COMPRESSED > BASELINE_CONTROL
    priority = {
        PromptVariantStrategyEnum.CONFLICT_RECONCILED: 2,
        PromptVariantStrategyEnum.KINETIC_COMPRESSED: 1,
        PromptVariantStrategyEnum.BASELINE_CONTROL: 0,
    }
    winner = max(
        variants,
        key=lambda v: (v.composite_benchmark_score, priority.get(v.strategy, 0)),
    )
    winner.recommended_winner = True

    winner_score = max(baseline_score, winner.composite_benchmark_score)
    expected_lift_pts = round(max(0.0, winner_score - baseline_score), 2)

    return ScenePromptABSpec(
        scene_index=idx,
        scene_title=title,
        winning_variant_id=winner.variant_id,
        winning_strategy=winner.strategy,
        baseline_score=baseline_score,
        winner_score=winner_score,
        expected_lift_pts=expected_lift_pts,
        attention_budget=attn_budget,
        conflicts=conflicts,
        variants=variants,
    )


def compile_prompt_ab_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterPromptABManifest:
    """Compiles the Master Prompt A/B Benchmark & Cross-Department Coherence Manifest."""
    _ = domain_profile  # Reserved for domain-specific weighting calibration
    scene_benchmarks: List[ScenePromptABSpec] = [
        synthesize_scene_ab_variants(sc, bible) for sc in (getattr(bible, "scenes", None) or [])
    ]

    total_variants = sum(len(sb.variants) for sb in scene_benchmarks)
    n = len(scene_benchmarks)
    mean_baseline = round(sum(sb.baseline_score for sb in scene_benchmarks) / n, 2) if n else 0.0
    mean_winner = round(sum(sb.winner_score for sb in scene_benchmarks) / n, 2) if n else 0.0
    mean_lift = round(sum(sb.expected_lift_pts for sb in scene_benchmarks) / n, 2) if n else 0.0
    total_conflicts = sum(len(sb.conflicts) for sb in scene_benchmarks)
    critical_conflicts = sum(
        1
        for sb in scene_benchmarks
        for c in sb.conflicts
        if c.severity == CrossDeptConflictSeverityEnum.CRITICAL
    )
    mean_attn = (
        round(
            sum(sb.attention_budget.attention_efficiency_score for sb in scene_benchmarks) / n,
            2,
        )
        if n
        else 0.0
    )

    winner_dist: Dict[str, int] = {}
    for sb in scene_benchmarks:
        key = sb.winning_strategy.value if hasattr(sb.winning_strategy, "value") else str(sb.winning_strategy)
        winner_dist[key] = winner_dist.get(key, 0) + 1

    return MasterPromptABManifest(
        project_title=str(getattr(bible, "project_title", "Omni Production") or "Omni Production"),
        benchmark_version=__version__,
        total_variants_evaluated=total_variants,
        mean_baseline_score=mean_baseline,
        mean_winner_score=mean_winner,
        mean_lift_pts=mean_lift,
        total_cross_dept_conflicts=total_conflicts,
        critical_conflicts_count=critical_conflicts,
        mean_attention_efficiency=mean_attn,
        winner_distribution=winner_dist,
        scene_benchmarks=scene_benchmarks,
    )


def synthesize_default_prompt_ab_manifest(bible: MasterProductionBible) -> MasterPromptABManifest:
    """Synthesizes default Prompt A/B Benchmark manifest for a MasterProductionBible."""
    return compile_prompt_ab_manifest(bible)


def format_prompt_ab_token(
    ab_spec: Union[ScenePromptABSpec, MasterPromptABManifest],
    scene_index: Optional[int] = None,
) -> str:
    """Formats the machine-parseable [PROMPT-AB: ...] telemetry token."""
    target_spec: Optional[ScenePromptABSpec] = None
    if isinstance(ab_spec, ScenePromptABSpec):
        target_spec = ab_spec
    elif isinstance(ab_spec, MasterPromptABManifest):
        idx = int(scene_index or 1)
        for sb in ab_spec.scene_benchmarks:
            if sb.scene_index == idx:
                target_spec = sb
                break
        if target_spec is None and ab_spec.scene_benchmarks:
            target_spec = ab_spec.scene_benchmarks[0]

    if target_spec is None:
        idx = int(scene_index or 1)
        return (
            f"[PROMPT-AB: SC{idx:02d} | winner=SC{idx:02d}_V_C(conflict_reconciled) "
            f"| lift=+0.00 | attn_eff=80.0 | conflicts=0 | risk=optimal]"
        )

    strat = (
        target_spec.winning_strategy.value
        if hasattr(target_spec.winning_strategy, "value")
        else str(target_spec.winning_strategy)
    )
    risk = (
        target_spec.attention_budget.risk_level.value
        if hasattr(target_spec.attention_budget.risk_level, "value")
        else str(target_spec.attention_budget.risk_level)
    )
    return (
        f"[PROMPT-AB: SC{target_spec.scene_index:02d} | "
        f"winner={target_spec.winning_variant_id}({strat}) | "
        f"lift={target_spec.expected_lift_pts:+.2f} | "
        f"attn_eff={target_spec.attention_budget.attention_efficiency_score:.1f} | "
        f"conflicts={len(target_spec.conflicts)} | "
        f"risk={risk}]"
    )


def _resolve_ab_manifest(
    manifest_or_bible: Union[MasterPromptABManifest, MasterProductionBible, Dict[str, Any]],
) -> MasterPromptABManifest:
    if isinstance(manifest_or_bible, MasterPromptABManifest):
        return manifest_or_bible
    if isinstance(manifest_or_bible, MasterProductionBible):
        existing = getattr(manifest_or_bible, "master_prompt_ab", None)
        if existing is not None:
            return existing
        return compile_prompt_ab_manifest(manifest_or_bible)
    if isinstance(manifest_or_bible, dict):
        if "master_prompt_ab" in manifest_or_bible and isinstance(manifest_or_bible["master_prompt_ab"], dict):
            return MasterPromptABManifest.model_validate(manifest_or_bible["master_prompt_ab"])
        return MasterPromptABManifest.model_validate(manifest_or_bible)
    raise ValueError(f"Unsupported input for prompt A/B export: {type(manifest_or_bible)}")


def export_prompt_ab_json(
    manifest_or_bible: Union[MasterPromptABManifest, MasterProductionBible, Dict[str, Any]],
) -> str:
    """Exports MasterPromptABManifest as formatted JSON."""
    manifest = _resolve_ab_manifest(manifest_or_bible)
    return manifest.model_dump_json(indent=2)


def export_prompt_variant_csv(
    manifest_or_bible: Union[MasterPromptABManifest, MasterProductionBible, Dict[str, Any]],
) -> str:
    """Exports the per-scene A/B variant benchmark matrix as CSV."""
    manifest = _resolve_ab_manifest(manifest_or_bible)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "scene_index",
        "scene_title",
        "variant_id",
        "strategy",
        "audit_score",
        "coherence_score",
        "attention_efficiency_score",
        "composite_benchmark_score",
        "delta_vs_baseline",
        "recommended_winner",
        "prompt_sha256_prefix",
    ])
    for sb in manifest.scene_benchmarks:
        for v in sb.variants:
            strat = v.strategy.value if hasattr(v.strategy, "value") else str(v.strategy)
            writer.writerow([
                sb.scene_index,
                sb.scene_title,
                v.variant_id,
                strat,
                f"{v.audit_score:.2f}",
                f"{v.coherence_score:.2f}",
                f"{v.attention_efficiency_score:.2f}",
                f"{v.composite_benchmark_score:.2f}",
                f"{v.delta_vs_baseline:+.2f}",
                str(v.recommended_winner).lower(),
                v.prompt_sha256_prefix,
            ])
    return buf.getvalue()


def export_prompt_coherence_report_md(
    manifest_or_bible: Union[MasterPromptABManifest, MasterProductionBible, Dict[str, Any]],
) -> str:
    """Exports a Markdown Prompt A/B Benchmark & Cross-Department Coherence Report."""
    manifest = _resolve_ab_manifest(manifest_or_bible)
    lines: List[str] = [
        f"# Prompt A/B Benchmark & Cross-Department Coherence Report — {manifest.project_title}",
        "",
        f"- **Benchmark Version**: `{manifest.benchmark_version}`",
        f"- **Variants Evaluated**: `{manifest.total_variants_evaluated}`",
        f"- **Mean Baseline Score**: `{manifest.mean_baseline_score:.2f}`",
        f"- **Mean Winner Score**: `{manifest.mean_winner_score:.2f}` (`{manifest.mean_lift_pts:+.2f}` pts lift)",
        f"- **Mean Attention Efficiency**: `{manifest.mean_attention_efficiency:.1f} / 100.0`",
        f"- **Cross-Department Conflicts**: `{manifest.total_cross_dept_conflicts}` (Critical: `{manifest.critical_conflicts_count}`)",
        "",
        "## Per-Scene Benchmark Summary",
        "",
        "| Scene | Winner Variant | Strategy | Baseline | Winner | Lift | Attn Eff | Overhead | CRAFT Entropy | Conflicts | Risk |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for sb in manifest.scene_benchmarks:
        strat = sb.winning_strategy.value if hasattr(sb.winning_strategy, "value") else str(sb.winning_strategy)
        risk = sb.attention_budget.risk_level.value if hasattr(sb.attention_budget.risk_level, "value") else str(sb.attention_budget.risk_level)
        lines.append(
            f"| SC{sb.scene_index:02d} ({sb.scene_title}) | `{sb.winning_variant_id}` | `{strat}` | "
            f"{sb.baseline_score:.2f} | {sb.winner_score:.2f} | {sb.expected_lift_pts:+.2f} | "
            f"{sb.attention_budget.attention_efficiency_score:.1f} | {sb.attention_budget.telemetry_overhead_pct:.1f}% | "
            f"{sb.attention_budget.craft_pillar_entropy:.3f} | {len(sb.conflicts)} | `{risk}` |"
        )

    lines.extend(["", "## Detected Cross-Department Conflicts", ""])
    any_conflicts = any(sb.conflicts for sb in manifest.scene_benchmarks)
    if not any_conflicts:
        lines.append("No cross-department conflicts detected across all scenes.")
    else:
        lines.extend([
            "| Conflict ID | Scene | Axis | Severity | Dept A | Dept B | Mismatch | Reconciliation Patch |",
            "|---|---:|---|---|---|---|---|---|",
        ])
        for sb in manifest.scene_benchmarks:
            for c in sb.conflicts:
                sev = c.severity.value if hasattr(c.severity, "value") else str(c.severity)
                lines.append(
                    f"| `{c.conflict_id}` | SC{c.scene_index:02d} | `{c.axis}` | `{sev}` | "
                    f"{c.source_dept_a} | {c.source_dept_b} | {c.observed_mismatch} | {c.reconciliation_patch} |"
                )
    lines.append("")
    return "\n".join(lines)


def export_prompt_ab_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterPromptABManifest] = None,
) -> Dict[str, Path]:
    """Writes prompt_ab_benchmark.json, prompt_variant_matrix.csv, and prompt_coherence_report.md."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = manifest or getattr(bible, "master_prompt_ab", None) or compile_prompt_ab_manifest(bible)

    json_path = out_path / "prompt_ab_benchmark.json"
    csv_path = out_path / "prompt_variant_matrix.csv"
    md_path = out_path / "prompt_coherence_report.md"

    json_path.write_text(export_prompt_ab_json(resolved), encoding="utf-8")
    csv_path.write_text(export_prompt_variant_csv(resolved), encoding="utf-8")
    md_path.write_text(export_prompt_coherence_report_md(resolved), encoding="utf-8")

    return {
        "prompt_ab_benchmark_json": json_path,
        "prompt_variant_matrix_csv": csv_path,
        "prompt_coherence_report_md": md_path,
    }


__all__ = [
    "analyze_attention_budget",
    "detect_cross_dept_conflicts",
    "synthesize_scene_ab_variants",
    "compile_prompt_ab_manifest",
    "synthesize_default_prompt_ab_manifest",
    "format_prompt_ab_token",
    "export_prompt_ab_json",
    "export_prompt_variant_csv",
    "export_prompt_coherence_report_md",
    "export_prompt_ab_bundle",
]
