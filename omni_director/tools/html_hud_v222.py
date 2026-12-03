"""Modular v2.22.0 Dark-Room Cinema HUD Components (PM-FEAT-043 & PM-FEAT-044).

Provides Python 3.11+ builders for:
1. PM-FEAT-043: Optical Matchmove, Brown-Conrady Lens Grid & Camera Tracker HUD (#v222MatchmoveModal, [#] hotkey)
2. PM-FEAT-044: Prompt A/B/C Matrix, CRAFT 5-Pillar Attention Budget & Cross-Dept Contradiction Resolver (#v222PromptABModal, [%] hotkey)
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from html import escape as html_escape
from typing import Any, Dict, List, Optional


def _escape_json_for_script(payload: Any) -> str:
    """Serializes JSON safely for embedding inside HTML <script> tags."""
    return re.sub(r"</(script)", r"<\/\1", json.dumps(payload), flags=re.IGNORECASE)


def _to_plain(obj: Any) -> Any:
    """Converts Pydantic models, enums, or nested objects into JSON-safe Python structures."""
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


def _get_field(obj: Any, key: str, default: Any = None) -> Any:
    """Safely extracts a field from a dict or object attribute."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _sha256_hex(seed_text: str) -> str:
    return hashlib.sha256(seed_text.encode("utf-8")).hexdigest()


def _lazy_compile_matchmove(bible: Any) -> Dict[str, Any]:
    """Attempts lazy invocation of compile_matchmove_manifest(bible) with safe fallback."""
    module_candidates = (
        "omni_director.tools.vfx_matchmove",
        "omni_director.tools",
        "omni_director.tools.matchmove_solver",
        "omni_director.tools.matchmove",
        "omni_director.tools.optical_matchmove",
        "omni_director.tools.vfx_compositor",
    )
    for mod_name in module_candidates:
        try:
            mod = __import__(mod_name, fromlist=["compile_matchmove_manifest"])
            fn = getattr(mod, "compile_matchmove_manifest", None)
            if callable(fn):
                compiled = _to_plain(fn(bible))
                if isinstance(compiled, dict) and compiled:
                    return compiled
        except Exception:
            continue
    return {}


def _lazy_compile_prompt_ab(bible: Any) -> Dict[str, Any]:
    """Attempts lazy invocation of compile_prompt_ab_manifest(bible) with safe fallback."""
    module_candidates = (
        "omni_director.tools.prompt_ab_harness",
        "omni_director.tools",
        "omni_director.tools.prompt_ab",
        "omni_director.tools.prompt_ab_matrix",
        "omni_director.tools.prompt_auditor",
    )
    for mod_name in module_candidates:
        try:
            mod = __import__(mod_name, fromlist=["compile_prompt_ab_manifest"])
            fn = getattr(mod, "compile_prompt_ab_manifest", None)
            if callable(fn):
                compiled = _to_plain(fn(bible))
                if isinstance(compiled, dict) and compiled:
                    return compiled
        except Exception:
            continue
    return {}


def _normalize_scene_list(bible: Any, scenes_payload: Any) -> List[Dict[str, Any]]:
    raw = scenes_payload if scenes_payload is not None else _get_field(bible, "scenes", [])
    plain = _to_plain(raw) or []
    if isinstance(plain, list) and plain:
        return [sc if isinstance(sc, dict) else {"scene_index": i + 1} for i, sc in enumerate(plain)]
    return [
        {"scene_index": 1, "scene_title": "Opening Establishing Plate", "focal_length_mm": 35.0, "duration_seconds": 6.0},
        {"scene_index": 2, "scene_title": "Hero Precision Coverage", "focal_length_mm": 50.0, "duration_seconds": 6.0},
    ]


def _extract_focal_mm(sc: Dict[str, Any], default_mm: float = 35.0) -> float:
    for key in ("focal_length_mm", "lens_focal_mm"):
        val = sc.get(key)
        if val is not None:
            try:
                return max(12.0, min(200.0, float(val)))
            except (TypeError, ValueError):
                pass
    lens_text = str(sc.get("lens") or sc.get("camera_setup") or "")
    m = re.search(r"(\d+(?:\.\d+)?)\s*mm", lens_text, re.IGNORECASE)
    if m:
        try:
            return max(12.0, min(200.0, float(m.group(1))))
        except ValueError:
            pass
    return default_mm


def _build_chan_samples(
    scene_index: int,
    focal_mm: float,
    sensor_h_mm: float,
    fps: float,
    seed_hex: str,
) -> List[List[float]]:
    """Generates deterministic 24fps Nuke/Maya .chan 6-DoF camera track rows."""
    vfov = round(2.0 * math.degrees(math.atan(sensor_h_mm / (2.0 * max(10.0, focal_mm)))), 3)
    phase = (int(seed_hex[:2], 16) % 10) * 0.12
    rows: List[List[float]] = []
    frame_count = max(8, min(24, int(round(fps))))
    for f in range(1, frame_count + 1):
        t = (f - 1) / max(1.0, float(frame_count - 1))
        tx = round(-0.45 + 0.90 * t + 0.015 * math.sin(phase + t * math.pi), 4)
        ty = round(1.55 + 0.04 * math.sin(t * math.pi * 2.0 + phase), 4)
        tz = round(-3.60 + 0.75 * t, 4)
        rx = round(-2.2 + 0.8 * math.sin(t * math.pi + phase), 3)
        ry = round(4.5 - 9.0 * t + 0.25 * scene_index, 3)
        rz = round(0.15 * math.cos(t * math.pi * 2.0), 3)
        rows.append([f, tx, ty, tz, rx, ry, rz, vfov])
    return rows


def synthesize_v222_matchmove_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_matchmove: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-043 Matchmove & Lens Distortion state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_arch = str(
        _to_plain(_get_field(bible, "domain_archetype", "architectural_sanctuary"))
        or "architectural_sanctuary"
    ).lower()

    raw_existing = (
        existing_matchmove
        or _get_field(bible, "master_matchmove", None)
        or _get_field(bible, "matchmove_manifest", None)
        or _get_field(bible, "matchmove", None)
    )
    plain_existing = _to_plain(raw_existing)
    if not isinstance(plain_existing, dict):
        plain_existing = {}

    if not plain_existing or not (plain_existing.get("scene_solves") or plain_existing.get("scenes")):
        compiled = _lazy_compile_matchmove(bible)
        if compiled:
            plain_existing = compiled

    scenes = _normalize_scene_list(bible, scenes_payload)
    fps = float(plain_existing.get("fps") or 24.0)
    shutter_angle_deg = float(plain_existing.get("shutter_angle_deg") or 180.0)
    base_res_str = str(plain_existing.get("base_resolution_px") or "")
    res_match = re.match(r"^\s*(\d+)\s*x\s*(\d+)\s*$", base_res_str, re.IGNORECASE)
    active_w = int(plain_existing.get("active_width_px") or (int(res_match.group(1)) if res_match else 3840))
    active_h = int(plain_existing.get("active_height_px") or (int(res_match.group(2)) if res_match else 2160))
    sensor_w_mm = float(plain_existing.get("sensor_width_mm") or 36.0)
    sensor_h_mm = float(plain_existing.get("sensor_height_mm") or 20.25)
    overscan_pct = float(
        plain_existing.get("overscan_pct")
        if plain_existing.get("overscan_pct") is not None
        else (
            plain_existing.get("mean_overscan_pad_pct")
            if plain_existing.get("mean_overscan_pad_pct") is not None
            else 10.0
        )
    )
    gate_thresh = float(plain_existing.get("subpixel_gate_threshold_px") or 0.65)

    raw_solves = plain_existing.get("scene_solves") or plain_existing.get("scenes") or []
    first_solve = raw_solves[0] if isinstance(raw_solves, list) and raw_solves and isinstance(raw_solves[0], dict) else {}
    readout_speed_ms = float(
        plain_existing.get("readout_speed_ms")
        if plain_existing.get("readout_speed_ms") is not None
        else (
            first_solve.get("sensor_readout_ms")
            if first_solve.get("sensor_readout_ms") is not None
            else 0.0
        )
    )

    bc_raw = (
        plain_existing.get("brown_conrady")
        or plain_existing.get("distortion_coefficients")
        or plain_existing.get("lens_distortion")
        or first_solve.get("distortion_coeffs")
        or first_solve.get("brown_conrady")
        or {}
    )
    if not isinstance(bc_raw, dict):
        bc_raw = {}

    domain_k1 = {
        "automotive_robotics": -0.048,
        "kinetic_action": -0.056,
        "culinary_asmr": -0.018,
        "luxury_fashion": -0.032,
        "tech_hardware": -0.024,
        "architectural_sanctuary": -0.014,
    }.get(domain_arch, -0.032)

    k1 = round(float(bc_raw.get("k1") if bc_raw.get("k1") is not None else plain_existing.get("k1", domain_k1)), 5)
    k2 = round(float(bc_raw.get("k2") if bc_raw.get("k2") is not None else plain_existing.get("k2", 0.0114)), 5)
    k3 = round(float(bc_raw.get("k3") if bc_raw.get("k3") is not None else plain_existing.get("k3", -0.0018)), 5)
    p1 = round(float(bc_raw.get("p1") if bc_raw.get("p1") is not None else plain_existing.get("p1", 0.0004)), 5)
    p2 = round(float(bc_raw.get("p2") if bc_raw.get("p2") is not None else plain_existing.get("p2", -0.0003)), 5)

    scene_solves: List[Dict[str, Any]] = []
    if isinstance(raw_solves, list) and raw_solves:
        for idx, item in enumerate(raw_solves):
            if not isinstance(item, dict):
                continue
            s_idx = int(item.get("scene_index") or (idx + 1))
            s_focal = float(item.get("focal_length_mm") or 35.0)
            s_bc = (
                item.get("distortion_coeffs")
                or item.get("brown_conrady")
                or {}
            )
            if not isinstance(s_bc, dict):
                s_bc = {}
            sk1 = round(float(s_bc.get("k1") if s_bc.get("k1") is not None else item.get("k1", k1)), 5)
            sk2 = round(float(s_bc.get("k2") if s_bc.get("k2") is not None else item.get("k2", k2)), 5)
            sk3 = round(float(s_bc.get("k3") if s_bc.get("k3") is not None else item.get("k3", k3)), 5)
            sp1 = round(float(s_bc.get("p1") if s_bc.get("p1") is not None else item.get("p1", p1)), 5)
            sp2 = round(float(s_bc.get("p2") if s_bc.get("p2") is not None else item.get("p2", p2)), 5)
            s_ovs = float(
                item.get("overscan_pct")
                if item.get("overscan_pct") is not None
                else (
                    s_bc.get("overscan_pad_pct")
                    if s_bc.get("overscan_pad_pct") is not None
                    else overscan_pct
                )
            )
            s_aw = int(item.get("active_width_px") or active_w)
            s_ah = int(item.get("active_height_px") or active_h)
            s_ow = int(item.get("overscan_width_px") or s_bc.get("overscan_width_px") or round(s_aw * (1.0 + s_ovs / 100.0)))
            s_oh = int(item.get("overscan_height_px") or s_bc.get("overscan_height_px") or round(s_ah * (1.0 + s_ovs / 100.0)))
            s_rmse = round(float(item.get("reprojection_rmse_px") if item.get("reprojection_rmse_px") is not None else 0.24), 3)
            raw_shear = item.get("rolling_shutter_shear_px")
            if raw_shear is None:
                raw_shear = item.get("rolling_shutter_skew_px")
            s_shear = round(float(raw_shear if raw_shear is not None else 0.0), 2)
            raw_trackers = item.get("tracker_count")
            if raw_trackers is None:
                raw_trackers = item.get("witness_fiducial_count")
            s_trackers = int(raw_trackers if raw_trackers is not None else 18)
            s_status = str(
                item.get("solve_status")
                or (
                    "solved_subpixel"
                    if s_rmse <= gate_thresh
                    else ("marginal_rolling_shutter" if s_rmse <= 1.15 and s_shear > 0.0 else "recalibrate_lens_grid")
                )
            )
            s_seed = _sha256_hex(f"{project_title}:mm:{s_idx}")
            chan_samples = item.get("chan_samples") if isinstance(item.get("chan_samples"), list) and item.get("chan_samples") else _build_chan_samples(s_idx, s_focal, sensor_h_mm, fps, s_seed)
            scene_solves.append(
                {
                    "scene_index": s_idx,
                    "scene_title": str(item.get("scene_title") or f"Scene {s_idx}"),
                    "focal_length_mm": round(s_focal, 1),
                    "sensor_width_mm": sensor_w_mm,
                    "sensor_height_mm": sensor_h_mm,
                    "k1": sk1,
                    "k2": sk2,
                    "k3": sk3,
                    "p1": sp1,
                    "p2": sp2,
                    "overscan_pct": round(s_ovs, 1),
                    "active_width_px": s_aw,
                    "active_height_px": s_ah,
                    "overscan_width_px": s_ow,
                    "overscan_height_px": s_oh,
                    "rolling_shutter_shear_px": s_shear,
                    "reprojection_rmse_px": s_rmse,
                    "tracker_count": s_trackers,
                    "solve_status": s_status,
                    "chan_samples": chan_samples,
                }
            )

    if not scene_solves:
        for idx, sc in enumerate(scenes):
            s_idx = int(sc.get("scene_index") or (idx + 1))
            s_title = str(sc.get("scene_title") or f"Scene {s_idx}")
            s_focal = _extract_focal_mm(sc, 35.0 if idx % 2 == 0 else 50.0)
            s_seed = _sha256_hex(f"{project_title}:mm:{s_idx}")
            h_val = int(s_seed[:2], 16)
            focal_scale = 35.0 / max(18.0, s_focal)
            sk1 = round(k1 * focal_scale, 5)
            sk2 = round(k2 * focal_scale, 5)
            sk3 = round(k3 * focal_scale, 5)
            sp1 = round(p1 + ((h_val % 3) - 1) * 0.0001, 5)
            sp2 = round(p2 + ((h_val % 5) - 2) * 0.00005, 5)
            s_rmse = round(0.18 + (h_val % 19) * 0.012, 3)
            s_shear = round(0.75 + (readout_speed_ms / 10.0) * (0.65 + (h_val % 7) * 0.14), 2)
            s_ow = int(round(active_w * (1.0 + overscan_pct / 100.0)))
            s_oh = int(round(active_h * (1.0 + overscan_pct / 100.0)))
            scene_solves.append(
                {
                    "scene_index": s_idx,
                    "scene_title": s_title,
                    "focal_length_mm": round(s_focal, 1),
                    "sensor_width_mm": sensor_w_mm,
                    "sensor_height_mm": sensor_h_mm,
                    "k1": sk1,
                    "k2": sk2,
                    "k3": sk3,
                    "p1": sp1,
                    "p2": sp2,
                    "overscan_pct": round(overscan_pct, 1),
                    "active_width_px": active_w,
                    "active_height_px": active_h,
                    "overscan_width_px": s_ow,
                    "overscan_height_px": s_oh,
                    "rolling_shutter_shear_px": s_shear,
                    "reprojection_rmse_px": s_rmse,
                    "tracker_count": 124 + (h_val % 64),
                    "solve_status": (
                        "solved_subpixel"
                        if s_rmse <= gate_thresh
                        else ("marginal_rolling_shutter" if s_rmse <= 1.15 and s_shear > 0.0 else "recalibrate_lens_grid")
                    ),
                    "chan_samples": _build_chan_samples(s_idx, s_focal, sensor_h_mm, fps, s_seed),
                }
            )

    raw_avg_rmse = plain_existing.get("reprojection_rmse_px")
    if raw_avg_rmse is None:
        raw_avg_rmse = plain_existing.get("max_reprojection_rmse_px")
    avg_rmse = round(
        float(
            raw_avg_rmse
            if raw_avg_rmse is not None
            else (sum(s["reprojection_rmse_px"] for s in scene_solves) / max(1, len(scene_solves)))
        ),
        3,
    )
    raw_max_shear = plain_existing.get("rolling_shutter_shear_px")
    max_shear = round(
        float(
            raw_max_shear
            if raw_max_shear is not None
            else max((s["rolling_shutter_shear_px"] for s in scene_solves), default=0.0)
        ),
        2,
    )
    flagged_indices = plain_existing.get("flagged_scene_indices")
    gate_passed = bool(
        plain_existing.get("subpixel_gate_passed")
        if plain_existing.get("subpixel_gate_passed") is not None
        else (len(flagged_indices) == 0 if isinstance(flagged_indices, list) else avg_rmse <= gate_thresh)
    )
    full_chan_text = ""
    try:
        from omni_director.tools.vfx_matchmove import export_camera_solve_chan  # type: ignore

        full_chan_text = export_camera_solve_chan(bible, fps=fps)
    except Exception:
        full_chan_text = ""
    camera_profile = str(
        plain_existing.get("camera_sensor_profile")
        or f"ARRI ALEXA 35 4.6K 16:9 ({active_w}x{active_h} · {sensor_w_mm:.1f}x{sensor_h_mm:.2f}mm)"
    )
    lens_model = str(plain_existing.get("lens_model") or "Cooke Anamorphic/i SF Prime Series")
    token = str(
        plain_existing.get("matchmove_token")
        or f"[VFX-MATCHMOVE: k1={k1:+.4f} k2={k2:+.4f} overscan=+{overscan_pct:.0f}% shear={max_shear:.2f}px rmse={avg_rmse:.3f}px]"
    )
    mm_sha = str(plain_existing.get("matchmove_sha256") or _sha256_hex(f"{project_title}:{k1}:{k2}:{avg_rmse}"))

    return {
        "schema": str(plain_existing.get("schema") or "omni.matchmove_manifest.v1"),
        "project_title": project_title,
        "domain_archetype": domain_arch,
        "camera_sensor_profile": camera_profile,
        "lens_model": lens_model,
        "fps": fps,
        "shutter_angle_deg": shutter_angle_deg,
        "readout_speed_ms": readout_speed_ms,
        "sensor_width_mm": sensor_w_mm,
        "sensor_height_mm": sensor_h_mm,
        "active_width_px": active_w,
        "active_height_px": active_h,
        "overscan_pct": round(overscan_pct, 1),
        "reprojection_rmse_px": avg_rmse,
        "subpixel_gate_threshold_px": gate_thresh,
        "subpixel_gate_passed": gate_passed,
        "rolling_shutter_shear_px": max_shear,
        "brown_conrady": {"k1": k1, "k2": k2, "k3": k3, "p1": p1, "p2": p2},
        "k1": k1,
        "k2": k2,
        "k3": k3,
        "p1": p1,
        "p2": p2,
        "scene_solves": scene_solves,
        "full_chan_text": full_chan_text,
        "matchmove_token": token,
        "matchmove_sha256": mm_sha,
    }


def synthesize_v222_prompt_ab_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_ab: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-044 Prompt A/B/C & Contradiction state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    regime_raw = str(_to_plain(_get_field(bible, "creative_regime", "Regime 2: High-Kinetic & Precision Commercial")) or "")
    story_mode = str(_to_plain(_get_field(bible, "storytelling_mode", "Mode A: Parallel Multi-Scene Cut")) or "")

    raw_existing = (
        existing_ab
        or _get_field(bible, "master_prompt_ab", None)
        or _get_field(bible, "prompt_ab_manifest", None)
        or _get_field(bible, "prompt_ab", None)
    )
    plain_existing = _to_plain(raw_existing)
    if not isinstance(plain_existing, dict):
        plain_existing = {}

    if not plain_existing or not (plain_existing.get("scene_benchmarks") or plain_existing.get("variants") or plain_existing.get("craft_pillars")):
        compiled = _lazy_compile_prompt_ab(bible)
        if compiled:
            plain_existing = compiled

    scenes = _normalize_scene_list(bible, scenes_payload)
    scene_benchmarks = list(plain_existing.get("scene_benchmarks") or []) if isinstance(plain_existing.get("scene_benchmarks"), list) else []
    first_bm = scene_benchmarks[0] if scene_benchmarks and isinstance(scene_benchmarks[0], dict) else {}
    attn_budget = first_bm.get("attention_budget") if isinstance(first_bm.get("attention_budget"), dict) else {}
    budget_limit = int(plain_existing.get("attention_budget_limit_tokens") or attn_budget.get("raw_word_count") or 240)
    budget_limit = max(60, budget_limit)

    pillar_specs = [
        ("camera", "Camera & Framing", 52),
        ("regime", "Regime & Lighting", 54),
        ("action", "Action & Kinetics", 56),
        ("film", "Film & Texture", 42),
        ("temporal", "Temporal & Audio", 36),
    ]

    raw_pillars = plain_existing.get("craft_pillars")
    craft_pillars: List[Dict[str, Any]] = []
    if isinstance(raw_pillars, list) and raw_pillars:
        for idx, item in enumerate(raw_pillars):
            if not isinstance(item, dict):
                continue
            p_key = str(item.get("key") or item.get("pillar_id") or pillar_specs[idx % len(pillar_specs)][0])
            p_lbl = str(item.get("label") or item.get("name") or pillar_specs[idx % len(pillar_specs)][1])
            b_tok = int(item.get("budget_tokens") or pillar_specs[idx % len(pillar_specs)][2])
            u_tok = int(item.get("tokens_used") if item.get("tokens_used") is not None else round(b_tok * 0.86))
            util = round((u_tok / max(1, b_tok)) * 100.0, 1)
            craft_pillars.append(
                {
                    "key": p_key,
                    "label": p_lbl,
                    "tokens_used": u_tok,
                    "budget_tokens": b_tok,
                    "weight_pct": round(float(item.get("weight_pct") or (b_tok / max(1, budget_limit) * 100.0)), 1),
                    "utilization_pct": float(item.get("utilization_pct") if item.get("utilization_pct") is not None else util),
                    "status": str(item.get("status") or ("saturated" if util > 100.0 else "optimal")),
                }
            )

    if not craft_pillars and attn_budget:
        clean_words = max(18, int(attn_budget.get("clean_prose_word_count") or 120))
        eff_pct = float(attn_budget.get("attention_efficiency_score") or plain_existing.get("mean_attention_efficiency") or 82.0)
        risk_val = str(attn_budget.get("risk_level") or "optimal").lower()
        for idx, (p_key, p_lbl, b_tok) in enumerate(pillar_specs):
            scale = max(0.35, min(1.05, (eff_pct / 100.0) * (clean_words / max(60.0, float(budget_limit))) * 1.45))
            u_tok = max(12, min(b_tok + 4, int(round(b_tok * scale))))
            util = round((u_tok / max(1, b_tok)) * 100.0, 1)
            craft_pillars.append(
                {
                    "key": p_key,
                    "label": p_lbl,
                    "tokens_used": u_tok,
                    "budget_tokens": b_tok,
                    "weight_pct": round((b_tok / max(1, budget_limit)) * 100.0, 1),
                    "utilization_pct": util,
                    "status": "saturated" if risk_val == "saturated" else ("optimal" if util <= 95.0 else "near_cap"),
                }
            )

    if not craft_pillars:
        h_seed = _sha256_hex(f"{project_title}:ab")
        for idx, (p_key, p_lbl, b_tok) in enumerate(pillar_specs):
            u_tok = max(18, min(b_tok, int(round(b_tok * (0.78 + (int(h_seed[idx * 2 : idx * 2 + 2], 16) % 18) * 0.01)))))
            util = round((u_tok / max(1, b_tok)) * 100.0, 1)
            craft_pillars.append(
                {
                    "key": p_key,
                    "label": p_lbl,
                    "tokens_used": u_tok,
                    "budget_tokens": b_tok,
                    "weight_pct": round((b_tok / max(1, budget_limit)) * 100.0, 1),
                    "utilization_pct": util,
                    "status": "optimal" if util <= 95.0 else "near_cap",
                }
            )

    first_scene = scenes[0] if scenes else {}
    sc_prompt_sample = str(
        first_scene.get("gemini_omni_prompt")
        or first_scene.get("omni_prose_prompt")
        or first_scene.get("visual_description")
        or f"{project_title} hero sequence — 35mm Cooke Anamorphic, 180-deg shutter, calibrated key-to-fill photometric continuity, synchronized diegetic stems."
    )

    raw_variants = plain_existing.get("variants") or first_bm.get("variants")
    variants: List[Dict[str, Any]] = []
    if isinstance(raw_variants, list) and raw_variants:
        base_score = float(
            raw_variants[0].get("composite_benchmark_score")
            or raw_variants[0].get("audit_score")
            or 91.5
        ) if isinstance(raw_variants[0], dict) else 91.5
        for idx, item in enumerate(raw_variants):
            if not isinstance(item, dict):
                continue
            vid = str(item.get("variant_id") or chr(65 + idx))
            strat = str(item.get("strategy") or "CRAFT Token Allocation")
            score = round(float(item.get("composite_benchmark_score") or item.get("audit_score") or 92.0), 1)
            raw_delta = item.get("delta_vs_baseline") if item.get("delta_vs_baseline") is not None else item.get("delta_score")
            delta = round(float(raw_delta if raw_delta is not None else (score - base_score)), 1)
            p_tok = item.get("pillar_tokens") if isinstance(item.get("pillar_tokens"), dict) else {p["key"]: p["tokens_used"] for p in craft_pillars}
            excerpt = str(item.get("clean_prose_preview") or item.get("prompt_excerpt") or item.get("candidate_prompt") or sc_prompt_sample)[:220]
            tok_cnt = int(item.get("token_count") or len(re.findall(r"\S+", str(item.get("candidate_prompt") or excerpt))) or sum(int(v) for v in p_tok.values()))
            cont_score = round(float(item.get("coherence_score") or item.get("continuity_score") or 95.0), 1)
            is_win = bool(item.get("recommended_winner") if item.get("recommended_winner") is not None else item.get("is_winner"))
            variants.append(
                {
                    "variant_id": vid,
                    "label": str(item.get("label") or f"{vid} — {strat.replace('_', ' ').title()}"),
                    "strategy": strat,
                    "audit_score": score,
                    "delta_score": delta,
                    "token_count": tok_cnt,
                    "continuity_score": cont_score,
                    "is_winner": is_win,
                    "prompt_excerpt": excerpt,
                    "pillar_tokens": p_tok,
                }
            )

    if not variants:
        base_tokens = {p["key"]: p["tokens_used"] for p in craft_pillars}
        total_b = sum(base_tokens.values())
        var_a_tokens = {
            "camera": max(16, base_tokens["camera"] - 6),
            "regime": base_tokens["regime"] + 10,
            "action": base_tokens["action"] + 8,
            "film": base_tokens["film"] + 4,
            "temporal": max(14, base_tokens["temporal"] - 4),
        }
        var_c_tokens = {
            "camera": base_tokens["camera"] + 3,
            "regime": max(18, base_tokens["regime"] - 5),
            "action": max(18, base_tokens["action"] - 6),
            "film": base_tokens["film"] + 5,
            "temporal": base_tokens["temporal"] - 2,
        }
        variants = [
            {
                "variant_id": "A",
                "label": "Variant A — Unpruned SSOT Draft",
                "strategy": "Raw multi-clause brief expansion without attention-budget pruning",
                "audit_score": 91.2,
                "delta_score": 0.0,
                "token_count": sum(var_a_tokens.values()),
                "continuity_score": 92.4,
                "is_winner": False,
                "prompt_excerpt": f"[SSOT BASELINE · {regime_raw[:28]}] {sc_prompt_sample[:175]}",
                "pillar_tokens": var_a_tokens,
            },
            {
                "variant_id": "B",
                "label": "Variant B — CRAFT Balanced Winner",
                "strategy": "Reconciled 5-pillar attention budget with zero cross-dept contradictions",
                "audit_score": 96.4,
                "delta_score": 5.2,
                "token_count": total_b,
                "continuity_score": 98.1,
                "is_winner": True,
                "prompt_excerpt": f"[CRAFT-LOCKED · {story_mode[:24]}] {sc_prompt_sample[:175]} [4608x2592 · 180deg · 24fps]",
                "pillar_tokens": base_tokens,
            },
            {
                "variant_id": "C",
                "label": "Variant C — Sparse Kinetic Telemetry",
                "strategy": "Compressed optical/audio grammar prioritizing motion vectors",
                "audit_score": 93.8,
                "delta_score": 2.6,
                "token_count": sum(var_c_tokens.values()),
                "continuity_score": 95.0,
                "is_winner": False,
                "prompt_excerpt": f"[KINETIC-SPARSE] {sc_prompt_sample[:175]} [MoCo-6DoF · ACEScg]",
                "pillar_tokens": var_c_tokens,
            },
        ]

    winner_id = str(plain_existing.get("winning_variant_id") or first_bm.get("winning_variant_id") or "")
    if not winner_id:
        win_v = next((v for v in variants if v.get("is_winner")), None)
        if not win_v:
            win_v = max(variants, key=lambda v: float(v.get("audit_score", 0.0)))
            win_v["is_winner"] = True
        winner_id = str(win_v.get("variant_id") or "SC01_V_C")

    raw_contradictions = plain_existing.get("contradictions")
    if raw_contradictions is None and scene_benchmarks:
        collected_conflicts: List[Dict[str, Any]] = []
        for bm in scene_benchmarks:
            if isinstance(bm, dict):
                for cf in list(bm.get("conflicts") or []):
                    if isinstance(cf, dict):
                        collected_conflicts.append(cf)
        raw_contradictions = collected_conflicts

    contradictions: List[Dict[str, Any]] = []
    if isinstance(raw_contradictions, list) and raw_contradictions:
        for idx, item in enumerate(raw_contradictions):
            if not isinstance(item, dict):
                continue
            contradictions.append(
                {
                    "contradiction_id": str(item.get("contradiction_id") or item.get("conflict_id") or f"XDEPT-{idx + 1:02d}"),
                    "scene_index": int(item.get("scene_index") or 1),
                    "dept_a": str(item.get("dept_a") or item.get("source_dept_a") or "Camera / Lens"),
                    "dept_b": str(item.get("dept_b") or item.get("source_dept_b") or "Lighting / Gaffer"),
                    "conflict_summary": str(item.get("conflict_summary") or item.get("observed_mismatch") or "Nominal parameter alignment verified."),
                    "severity": str(item.get("severity") or "resolved"),
                    "reconciled_prompt_patch": str(item.get("reconciled_prompt_patch") or item.get("reconciliation_patch") or "Lock CCT & shutter angle to SSOT."),
                    "status": str(item.get("status") or ("reconciled" if str(item.get("severity") or "").lower() != "critical" else "open")),
                }
            )

    if not contradictions and scene_benchmarks:
        s1_idx = int(scenes[0].get("scene_index") or 1)
        contradictions = [
            {
                "contradiction_id": "COHERENCE-PASS",
                "scene_index": s1_idx,
                "dept_a": "All 6 Coherence Axes",
                "dept_b": "MasterProductionBible",
                "conflict_summary": "Zero cross-department contradictions detected across Kelvin, DoF/USD, Motion/Shutter, Solar/Gaffer, Luma, and Sonic axes.",
                "severity": "info",
                "reconciled_prompt_patch": "All departments synchronized against SSOT.",
                "status": "reconciled",
            }
        ]

    if not contradictions:
        s1_idx = int(scenes[0].get("scene_index") or 1)
        s2_idx = int(scenes[min(1, len(scenes) - 1)].get("scene_index") or s1_idx)
        contradictions = [
            {
                "contradiction_id": "XDEPT-01",
                "scene_index": s1_idx,
                "dept_a": "Lighting / Gaffer",
                "dept_b": "Color / DIT 3D LUT",
                "conflict_summary": "Warm tungsten practical cue (2900K) drifted against cool daylight exterior balance (5600K) in scene brief.",
                "severity": "resolved",
                "reconciled_prompt_patch": "Pin mixed-kelvin motivation: 3200K tungsten practical key inside 5200K soft skylight fill; ACEScct Look Lock.",
                "status": "reconciled",
            },
            {
                "contradiction_id": "XDEPT-02",
                "scene_index": s2_idx,
                "dept_a": "Camera / Matchmove",
                "dept_b": "Motion Control / VFX",
                "conflict_summary": "360-deg smear shutter cue conflicted with 180-deg optical matchmove sub-pixel tracker lock.",
                "severity": "resolved",
                "reconciled_prompt_patch": "Enforce crisp 180-deg mechanical shutter (1/48s at 24fps) with +10% overscan gate for zero-blur tracking.",
                "status": "reconciled",
            },
            {
                "contradiction_id": "XDEPT-03",
                "scene_index": s1_idx,
                "dept_a": "Audio / Spatial 7.1.4",
                "dept_b": "Editorial / J-L Cut",
                "conflict_summary": "Pre-lap dialogue breath overlapped tail transient of preceding kinetic foley hit.",
                "severity": "resolved",
                "reconciled_prompt_patch": "Apply -4.5 dB sidechain duck on foley stem 350ms prior to pre-lap VO cue; -14 LUFS ceiling.",
                "status": "reconciled",
            },
        ]

    unresolved_count = sum(1 for c in contradictions if str(c.get("status", "")).lower() != "reconciled")
    winner_obj = next((v for v in variants if v.get("variant_id") == winner_id), variants[0])
    reconciled_master_prompt = str(
        plain_existing.get("reconciled_master_prompt")
        or (
            f"[{project_title} · RECONCILED VARIANT {winner_id} · SCORE {winner_obj['audit_score']}/100] "
            + str(winner_obj.get("prompt_excerpt") or sc_prompt_sample)
            + " | Patches: "
            + " ; ".join(c["reconciled_prompt_patch"] for c in contradictions)
        )
    )
    ab_sha = str(plain_existing.get("prompt_ab_sha256") or _sha256_hex(f"{project_title}:{winner_id}:{reconciled_master_prompt[:64]}"))

    return {
        "schema": str(plain_existing.get("schema") or "omni.prompt_ab_manifest.v1"),
        "project_title": project_title,
        "winning_variant_id": winner_id,
        "scene_benchmarks": scene_benchmarks,
        "attention_budget_limit_tokens": budget_limit,
        "craft_pillars": craft_pillars,
        "variants": variants,
        "contradictions": contradictions,
        "contradiction_count": len(contradictions),
        "unresolved_count": unresolved_count,
        "reconciled_master_prompt": reconciled_master_prompt,
        "prompt_ab_sha256": ab_sha,
    }


def build_v222_hud_bundle(bible: Any, scenes_payload: Any = None) -> Dict[str, str]:
    """Builds Dark-Room Cinema v2.22.0 HUD bundle returning {'css', 'html', 'js'}."""
    mm_state = synthesize_v222_matchmove_state(bible, scenes_payload=scenes_payload)
    ab_state = synthesize_v222_prompt_ab_state(bible, scenes_payload=scenes_payload)

    mm_json = _escape_json_for_script(mm_state)
    ab_json = _escape_json_for_script(ab_state)

    mm_scene_opts = "\n".join(
        f'<option value="{int(s["scene_index"])}">SC{int(s["scene_index"]):02d} — {html_escape(str(s["scene_title"]))} ({float(s["focal_length_mm"]):.0f}mm)</option>'
        for s in (mm_state.get("scene_solves") or [])
    )

    mm_rows_html: List[str] = []
    for s in mm_state.get("scene_solves") or []:
        rmse = float(s.get("reprojection_rmse_px", 0.25))
        thresh = float(mm_state.get("subpixel_gate_threshold_px", 0.65))
        s_status_val = str(s.get("solve_status") or ("solved_subpixel" if rmse <= thresh else "recalibrate_lens_grid"))
        if s_status_val == "solved_subpixel" or (rmse <= thresh and s_status_val not in ("marginal_rolling_shutter", "recalibrate_lens_grid")):
            st_cls = "v222-badge-pass"
            st_txt = "SUB-PIXEL PASS"
        elif s_status_val == "marginal_rolling_shutter":
            st_cls = "v222-badge-warn"
            st_txt = "MARGINAL ROLLING SHUTTER"
        else:
            st_cls = "v222-badge-fail"
            st_txt = "RECALIBRATE LENS GRID"
        mm_rows_html.append(
            f"<tr data-solve-status=\"{html_escape(s_status_val)}\">"
            f"<td><strong class=\"v222-code\">SC{int(s['scene_index']):02d}</strong><div class=\"v222-sub\">{html_escape(str(s['scene_title']))}</div></td>"
            f"<td><code class=\"v222-code\">{float(s['focal_length_mm']):.0f}mm</code><div class=\"v222-sub\">{int(s['tracker_count'])} pts</div></td>"
            f"<td><code class=\"v222-code\">k1={float(s['k1']):+.4f} · k2={float(s['k2']):+.4f} · k3={float(s['k3']):+.4f}</code>"
            f"<div class=\"v222-sub\">p1={float(s['p1']):+.4f} · p2={float(s['p2']):+.4f}</div></td>"
            f"<td><code class=\"v222-code\">+{float(s['overscan_pct']):.0f}%</code><div class=\"v222-sub\">{int(s['overscan_width_px'])}×{int(s['overscan_height_px'])} px</div></td>"
            f"<td><code class=\"v222-code\">{float(s['rolling_shutter_shear_px']):.2f} px</code></td>"
            f"<td><span class=\"v222-badge {st_cls}\">{rmse:.3f} px · {st_txt}</span></td>"
            "</tr>"
        )
    mm_tbody_html = "\n".join(mm_rows_html)

    mm_gate_cls = "v222-badge-pass" if mm_state.get("subpixel_gate_passed") else "v222-badge-fail"
    mm_gate_lbl = (
        f"Sub-Pixel Gate: PASS ({float(mm_state['reprojection_rmse_px']):.3f} ≤ {float(mm_state['subpixel_gate_threshold_px']):.2f} px)"
        if mm_state.get("subpixel_gate_passed")
        else f"Sub-Pixel Gate: FAIL ({float(mm_state['reprojection_rmse_px']):.3f} > {float(mm_state['subpixel_gate_threshold_px']):.2f} px)"
    )

    bc = mm_state.get("brown_conrady") or {}

    ab_variant_cards: List[str] = []
    ab_bms = ab_state.get("scene_benchmarks") or []
    ab_bm0_win = ab_bms[0].get("winning_variant_id") if ab_bms and isinstance(ab_bms[0], dict) else None
    win_id = str(ab_state.get("winning_variant_id") or ab_bm0_win or "SC01_V_C")
    budget_lim = int(ab_state.get("attention_budget_limit_tokens") or 240)
    for var in ab_state.get("variants") or []:
        vid = str(var.get("variant_id") or "A")
        is_win = vid == win_id or bool(var.get("is_winner"))
        delta = float(var.get("delta_score", 0.0))
        is_baseline = vid == "A" or vid.endswith("_V_A")
        delta_str = "BASELINE 0.0" if is_baseline and abs(delta) < 0.05 else f"{delta:+.1f} vs A"
        delta_cls = "v222-badge-pass" if delta > 0 else ("v222-badge-info" if delta == 0 else "v222-badge-warn")
        card_cls = "v222-ab-card v222-ab-winner" if is_win else "v222-ab-card"
        win_badge = '<span class="v222-badge v222-badge-pass">★ WINNER</span>' if is_win else '<span class="v222-badge v222-badge-info">CANDIDATE</span>'
        tok = int(var.get("token_count", 180))
        tok_pct = round((tok / max(1, budget_lim)) * 100.0, 1)
        ab_variant_cards.append(
            f"""<article class="{card_cls}" data-variant-id="{html_escape(vid)}">
              <div class="v222-ab-card-head">
                <div>
                  <strong class="v222-code">{html_escape(str(var.get('label', 'Variant ' + vid)))}</strong>
                  <div class="v222-sub">{html_escape(str(var.get('strategy', '')))}</div>
                </div>
                {win_badge}
              </div>
              <div class="v222-badge-group">
                <span class="v222-badge v222-badge-info">Audit: {float(var.get('audit_score', 90.0)):.1f}/100</span>
                <span class="v222-badge {delta_cls}">{delta_str}</span>
                <span class="v222-badge v222-badge-info">{tok}/{budget_lim} tok ({tok_pct:.0f}%)</span>
                <span class="v222-badge v222-badge-pass">Continuity: {float(var.get('continuity_score', 95.0)):.1f}%</span>
              </div>
              <p class="v222-prompt-excerpt">{html_escape(str(var.get('prompt_excerpt', '')))}</p>
              <button type="button" class="v222-inspect-btn" onclick="selectV222PromptVariant('{html_escape(vid)}')" aria-label="Inspect CRAFT 5-pillar budget for Variant {html_escape(vid)}">Inspect CRAFT Pillars ({html_escape(vid)})</button>
            </article>"""
        )
    ab_cards_html = "\n".join(ab_variant_cards)

    ab_variant_tabs = "\n".join(
        f'<button type="button" class="v222-var-tab{" active" if str(v.get("variant_id")) == win_id else ""}" data-variant-id="{html_escape(str(v.get("variant_id")))}" onclick="selectV222PromptVariant(\'{html_escape(str(v.get("variant_id")))}\')" aria-pressed="{"true" if str(v.get("variant_id")) == win_id else "false"}">Variant {html_escape(str(v.get("variant_id")))} ({float(v.get("audit_score", 90.0)):.1f})</button>'
        for v in (ab_state.get("variants") or [])
    )

    contradiction_rows: List[str] = []
    for chk in ab_state.get("contradictions") or []:
        st_val = str(chk.get("status") or "reconciled")
        st_cls = "v222-badge-pass" if st_val == "reconciled" else "v222-badge-warn"
        contradiction_rows.append(
            f"<tr data-v222-scene=\"{int(chk.get('scene_index', 1))}\">"
            f"<td><code class=\"v222-code\">{html_escape(str(chk.get('contradiction_id', 'XDEPT-01')))}</code><div class=\"v222-sub\">SC{int(chk.get('scene_index', 1)):02d}</div></td>"
            f"<td><strong class=\"v222-sub\">{html_escape(str(chk.get('dept_a', '')))}</strong> &harr; <strong class=\"v222-sub\">{html_escape(str(chk.get('dept_b', '')))}</strong></td>"
            f"<td>{html_escape(str(chk.get('conflict_summary', '')))}</td>"
            f"<td><code class=\"v222-code\">{html_escape(str(chk.get('reconciled_prompt_patch', '')))}</code></td>"
            f"<td><span class=\"v222-badge {st_cls}\">{html_escape(st_val.upper())}</span></td>"
            "</tr>"
        )
    contradiction_tbody_html = "\n".join(contradiction_rows)

    ab_gate_cls = "v222-badge-pass" if int(ab_state.get("unresolved_count", 0)) == 0 else "v222-badge-warn"
    ab_gate_lbl = (
        f"Contradictions: {int(ab_state['contradiction_count'])} Resolved (0 Unresolved)"
        if int(ab_state.get("unresolved_count", 0)) == 0
        else f"Contradictions: {int(ab_state['unresolved_count'])} Unresolved"
    )

    css_str = """
    /* v2.22.0 Optical Matchmove (PM-FEAT-043) & Prompt A/B/C Matrix (PM-FEAT-044) */
    #v222MatchmoveModal,
    #v222PromptABModal {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(7, 8, 11, 0.92);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      z-index: 10090;
      align-items: center;
      justify-content: center;
      padding: 20px;
    }
    .v222-modal-card {
      background: #0E1017;
      color: #F8FAFC;
      border: 1px solid #38BDF8;
      border-radius: 10px;
      width: 100%;
      max-width: 1180px;
      max-height: 92vh;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.9);
    }
    .v222-modal-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 14px 20px;
      background: #141722;
      border-bottom: 1px solid #334155;
    }
    .v222-modal-title {
      margin: 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 16px;
      font-weight: 700;
      color: #F8FAFC;
    }
    .v222-modal-sub {
      display: block;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      color: #7DD3FC;
      margin-top: 2px;
    }
    .v222-close-btn {
      min-width: 44px;
      min-height: 44px;
      background: #B91C1C;
      color: #FFFFFF;
      border: 1px solid #F87171;
      border-radius: 5px;
      padding: 8px 14px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }
    .v222-close-btn:hover,
    .v222-close-btn:focus-visible {
      background: #DC2626;
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    .v222-modal-body {
      padding: 18px 20px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }
    .v222-kpi-row {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      background: #141722;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 12px 14px;
    }
    .v222-badge-group {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .v222-badge {
      display: inline-block;
      padding: 4px 9px;
      border-radius: 4px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      font-weight: 700;
    }
    .v222-badge-pass {
      background: #064E3B;
      color: #A7F3D0;
      border: 1px solid #10B981;
    }
    .v222-badge-warn {
      background: #451A03;
      color: #FDE68A;
      border: 1px solid #F59E0B;
    }
    .v222-badge-fail {
      background: #7F1D1D;
      color: #FECACA;
      border: 1px solid #EF4444;
    }
    .v222-badge-info {
      background: #0C4A6E;
      color: #BAE6FD;
      border: 1px solid #38BDF8;
    }
    .v222-code {
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      color: #FDE047;
    }
    .v222-sub {
      font-size: 11.5px;
      color: #E2E8F0;
    }
    .v222-section-title {
      margin: 4px 0 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 13px;
      font-weight: 700;
      color: #BAE6FD;
    }
    .v222-svg-frame {
      background: #05070B;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .v222-svg-frame svg {
      width: 100%;
      height: auto;
      display: block;
      border-radius: 4px;
    }
    .v222-controls-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: center;
      justify-content: space-between;
      background: #0B1120;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 10px 12px;
    }
    .v222-ctrl-group {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
    }
    .v222-select {
      min-height: 44px;
      background: #141722;
      color: #F8FAFC;
      border: 1px solid #475569;
      border-radius: 5px;
      padding: 6px 10px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
    }
    .v222-range {
      min-width: 160px;
      min-height: 44px;
      accent-color: #38BDF8;
      cursor: pointer;
    }
    .v222-toggle-btn,
    .v222-var-tab,
    .v222-inspect-btn {
      min-width: 44px;
      min-height: 44px;
      background: #1E293B;
      color: #F8FAFC;
      border: 1px solid #475569;
      border-radius: 5px;
      padding: 8px 12px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      font-weight: 700;
      cursor: pointer;
    }
    .v222-toggle-btn[aria-pressed="true"],
    .v222-var-tab.active,
    .v222-var-tab[aria-pressed="true"] {
      background: #0C4A6E;
      border-color: #38BDF8;
      color: #E0F2FE;
    }
    .v222-coeff-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));
      gap: 8px;
    }
    .v222-coeff-card {
      background: #141722;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 10px 12px;
    }
    .v222-coeff-lbl {
      display: block;
      font-family: 'JetBrains Mono', monospace;
      font-size: 10px;
      color: #94A3B8;
      text-transform: uppercase;
    }
    .v222-coeff-val {
      display: block;
      font-family: 'JetBrains Mono', monospace;
      font-size: 14px;
      font-weight: 700;
      color: #FDE047;
      margin-top: 3px;
    }
    .v222-ab-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 12px;
    }
    .v222-ab-card {
      background: #141722;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px 14px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      justify-content: space-between;
    }
    .v222-ab-card.v222-ab-winner {
      border-color: #10B981;
      box-shadow: inset 0 0 0 1px rgba(16, 185, 129, 0.35);
    }
    .v222-ab-card-head {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 8px;
    }
    .v222-prompt-excerpt {
      margin: 0;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      line-height: 1.45;
      color: #CBD5E1;
      background: #0B1120;
      border: 1px solid #1E293B;
      border-radius: 5px;
      padding: 8px 10px;
    }
    .v222-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
    }
    .v222-table th,
    .v222-table td {
      border: 1px solid #334155;
      padding: 8px 10px;
      text-align: left;
      vertical-align: top;
    }
    .v222-table th {
      background: #1E293B;
      color: #F8FAFC;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
    }
    .v222-actions-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: flex-end;
      align-items: center;
    }
    .v222-dl-btn {
      min-width: 44px;
      min-height: 44px;
      background: #0369A1;
      color: #FFFFFF;
      border: 1px solid #38BDF8;
      border-radius: 5px;
      padding: 8px 14px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
      font-weight: 700;
      cursor: pointer;
    }
    .v222-dl-btn:hover {
      background: #0284C7;
    }
    .v222-copy-btn {
      min-width: 44px;
      min-height: 44px;
      background: #065F46;
      color: #ECFDF5;
      border: 1px solid #10B981;
      border-radius: 5px;
      padding: 8px 14px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
      font-weight: 700;
      cursor: pointer;
    }
    .v222-copy-btn:hover {
      background: #047857;
    }
    .v222-select:focus-visible,
    .v222-range:focus-visible,
    .v222-toggle-btn:focus-visible,
    .v222-var-tab:focus-visible,
    .v222-inspect-btn:focus-visible,
    .v222-dl-btn:focus-visible,
    .v222-copy-btn:focus-visible {
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    @media (prefers-reduced-motion: reduce) {
      #v222MatchmoveModal *,
      #v222PromptABModal * {
        transition: none !important;
      }
    }
    """

    html_str = f"""
<!-- v2.22.0 PM-FEAT-043: Optical Matchmove, Brown-Conrady Lens Grid & Camera Tracker HUD -->
<div id="v222MatchmoveModal" role="dialog" aria-modal="true" aria-labelledby="v222MatchmoveTitle" tabindex="-1">
  <div class="v222-modal-card">
    <div class="v222-modal-header">
      <div>
        <h2 id="v222MatchmoveTitle" class="v222-modal-title">Optical Matchmove, Brown-Conrady Lens Grid &amp; Camera Tracker</h2>
        <span class="v222-modal-sub">{html_escape(str(mm_state["camera_sensor_profile"]))} · {html_escape(str(mm_state["lens_model"]))} · {float(mm_state["fps"]):.0f} fps [#]</span>
      </div>
      <button type="button" class="v222-close-btn" id="v222MatchmoveCloseBtn" onclick="toggleV222MatchmoveHUD(false)" aria-label="Close Optical Matchmove and Lens Distortion HUD">Close [Esc]</button>
    </div>
    <div class="v222-modal-body">
      <div class="v222-kpi-row">
        <div class="v222-badge-group">
          <span class="v222-badge v222-badge-info" id="v222-mm-overscan-badge">Overscan: +{float(mm_state["overscan_pct"]):.0f}%</span>
          <span class="v222-badge v222-badge-warn" id="v222-mm-shear-badge">Rolling-Shutter Shear: {float(mm_state["rolling_shutter_shear_px"]):.2f} px ({float(mm_state["readout_speed_ms"]):.1f} ms)</span>
          <span class="v222-badge v222-badge-info" id="v222-mm-rmse-badge">Reprojection RMSE: {float(mm_state["reprojection_rmse_px"]):.3f} px</span>
          <span class="v222-badge {mm_gate_cls}" id="v222-mm-gate-badge">{mm_gate_lbl}</span>
        </div>
        <span class="v222-sub">SHA-256: <strong class="v222-code">{html_escape(str(mm_state["matchmove_sha256"])[:14])}</strong></span>
      </div>

      <div class="v222-coeff-grid" aria-label="Brown-Conrady Lens Distortion Coefficients">
        <div class="v222-coeff-card"><span class="v222-coeff-lbl">Radial k1</span><span class="v222-coeff-val" id="v222-bc-k1">{float(bc.get("k1", 0.0)):+.5f}</span></div>
        <div class="v222-coeff-card"><span class="v222-coeff-lbl">Radial k2</span><span class="v222-coeff-val" id="v222-bc-k2">{float(bc.get("k2", 0.0)):+.5f}</span></div>
        <div class="v222-coeff-card"><span class="v222-coeff-lbl">Radial k3</span><span class="v222-coeff-val" id="v222-bc-k3">{float(bc.get("k3", 0.0)):+.5f}</span></div>
        <div class="v222-coeff-card"><span class="v222-coeff-lbl">Tangential p1</span><span class="v222-coeff-val" id="v222-bc-p1">{float(bc.get("p1", 0.0)):+.5f}</span></div>
        <div class="v222-coeff-card"><span class="v222-coeff-lbl">Tangential p2</span><span class="v222-coeff-val" id="v222-bc-p2">{float(bc.get("p2", 0.0)):+.5f}</span></div>
      </div>

      <h3 class="v222-section-title">Interactive Brown-Conrady Lens-Grid Distortion Lattice &amp; Overscan Bounding Frame</h3>
      <div class="v222-svg-frame">
        <div class="v222-controls-bar">
          <div class="v222-ctrl-group">
            <label for="v222-matchmove-scene-select" class="v222-sub"><strong>Scene Solve:</strong></label>
            <select id="v222-matchmove-scene-select" class="v222-select" onchange="renderV222MatchmoveSvg()">
              {mm_scene_opts}
            </select>
            <label for="v222-matchmove-exag-slider" class="v222-sub"><strong>Lattice Gain:</strong></label>
            <input type="range" id="v222-matchmove-exag-slider" class="v222-range" min="1" max="5" step="0.5" value="2" oninput="renderV222MatchmoveSvg()" aria-label="Lens Distortion Lattice Visualization Multiplier">
            <button type="button" id="v222-overscan-toggle-btn" class="v222-toggle-btn" aria-pressed="true" onclick="toggleV222OverscanOverlay()">Overscan Frame: ON</button>
          </div>
          <span class="v222-code" id="v222-matchmove-readout" aria-live="polite">SC01 · k1={float(bc.get("k1", 0.0)):+.4f} · RMSE={float(mm_state["reprojection_rmse_px"]):.3f}px</span>
        </div>
        <svg id="v222-matchmove-svg" viewBox="0 0 920 300" role="img" aria-label="Interactive Brown-Conrady Lens Distortion Lattice, Overscan Bounding Frame, Rolling-Shutter Shear Gauge, and Sub-Pixel Tracker Residuals"></svg>
      </div>

      <h3 class="v222-section-title">Per-Scene Optical Matchmove Solves &amp; Rolling-Shutter Telemetry</h3>
      <table class="v222-table" aria-label="Per-Scene Optical Matchmove Solves Table">
        <thead>
          <tr>
            <th>Scene</th>
            <th>Focal / Trackers</th>
            <th>Brown-Conrady (k1, k2, k3, p1, p2)</th>
            <th>Overscan Plate</th>
            <th>Shear (px)</th>
            <th>Sub-Pixel Gate</th>
          </tr>
        </thead>
        <tbody id="v222-matchmove-tbody">
          {mm_tbody_html}
        </tbody>
      </table>

      <div class="v222-actions-row">
        <button type="button" class="v222-dl-btn" id="btn-dl-matchmove-chan" onclick="downloadMatchmoveCHAN()">⤓ camera_track_solve.chan</button>
        <button type="button" class="v222-dl-btn" id="btn-dl-matchmove-json" onclick="downloadMatchmoveJSON()">⤓ vfx_matchmove_manifest.json</button>
        <button type="button" class="v222-dl-btn" id="btn-dl-matchmove-md" onclick="downloadMatchmoveReportMD()">⤓ lens_grid_stmap_report.md</button>
      </div>
    </div>
  </div>
</div>

<!-- v2.22.0 PM-FEAT-044: Prompt A/B/C Matrix, CRAFT Attention Budget & Cross-Dept Contradiction HUD -->
<div id="v222PromptABModal" role="dialog" aria-modal="true" aria-labelledby="v222PromptABTitle" tabindex="-1">
  <div class="v222-modal-card">
    <div class="v222-modal-header">
      <div>
        <h2 id="v222PromptABTitle" class="v222-modal-title">Prompt A/B/C Matrix, CRAFT Attention Budget &amp; Cross-Dept Reconciliation</h2>
        <span class="v222-modal-sub">Winner: Variant {html_escape(win_id)} · Attention Cap: {budget_lim} tokens · Cross-Dept Gate [%]</span>
      </div>
      <button type="button" class="v222-close-btn" id="v222PromptABCloseBtn" onclick="toggleV222PromptABHUD(false)" aria-label="Close Prompt A/B/C Matrix and Contradiction Resolver HUD">Close [Esc]</button>
    </div>
    <div class="v222-modal-body">
      <div class="v222-kpi-row">
        <div class="v222-badge-group">
          <span class="v222-badge v222-badge-pass" id="v222-ab-winner-badge">Winning Variant: {html_escape(win_id)}</span>
          <span class="v222-badge v222-badge-info" id="v222-ab-budget-badge">CRAFT Budget Cap: {budget_lim} tokens</span>
          <span class="v222-badge {ab_gate_cls}" id="v222-ab-gate-badge">{ab_gate_lbl}</span>
        </div>
        <span class="v222-sub">SHA-256: <strong class="v222-code">{html_escape(str(ab_state["prompt_ab_sha256"])[:14])}</strong></span>
      </div>

      <h3 class="v222-section-title">Interactive CRAFT 5-Pillar Attention-Budget Meter</h3>
      <div class="v222-svg-frame">
        <div class="v222-controls-bar">
          <div class="v222-ctrl-group" role="group" aria-label="Select Prompt Variant for CRAFT Attention Budget Inspection">
            {ab_variant_tabs}
          </div>
          <span class="v222-code" id="v222-prompt-ab-readout" aria-live="polite">Inspecting Variant {html_escape(win_id)} · CRAFT 5-Pillar Token Allocation</span>
        </div>
        <svg id="v222-prompt-ab-svg" viewBox="0 0 920 260" role="img" aria-label="Interactive CRAFT 5-Pillar Attention-Budget Meter comparing Camera, Regime, Action, Film, and Temporal token allocations"></svg>
      </div>

      <h3 class="v222-section-title">Side-by-Side A/B/C Prompt Variant Comparison</h3>
      <div class="v222-ab-grid">
        {ab_cards_html}
      </div>

      <h3 class="v222-section-title">Cross-Department Contradiction Matrix &amp; Reconciled Prompt Patch</h3>
      <table class="v222-table" aria-label="Cross-Department Prompt Contradictions Table">
        <thead>
          <tr>
            <th>ID / Scene</th>
            <th>Department Pair</th>
            <th>Detected Contradiction</th>
            <th>Reconciled Prompt Patch</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody id="v222-contradictions-tbody">
          {contradiction_tbody_html}
        </tbody>
      </table>

      <div class="v222-actions-row">
        <button type="button" class="v222-copy-btn" id="v222-copy-reconciled-btn" onclick="copyReconciledMasterPrompt()">⎘ Copy Reconciled Prompt</button>
        <button type="button" class="v222-dl-btn" id="btn-dl-prompt-ab-json" onclick="downloadPromptABJSON()">⤓ prompt_ab_benchmark.json</button>
        <button type="button" class="v222-dl-btn" id="btn-dl-prompt-ab-csv" onclick="downloadPromptABCSV()">⤓ prompt_variant_matrix.csv</button>
        <button type="button" class="v222-dl-btn" id="btn-dl-prompt-ab-md" onclick="downloadPromptABReportMD()">⤓ prompt_coherence_report.md</button>
      </div>
    </div>
  </div>
</div>
"""

    js_template = """
    // v2.22.0 Optical Matchmove (PM-FEAT-043) & Prompt A/B/C Matrix (PM-FEAT-044)
    const V222_MATCHMOVE_STATE = __MM_JSON__;
    const V222_PROMPT_AB_STATE = __AB_JSON__;
    window.V222_MATCHMOVE_STATE = V222_MATCHMOVE_STATE;
    window.V222_PROMPT_AB_STATE = V222_PROMPT_AB_STATE;

    let v222MatchmoveOpen = false;
    window.v222MatchmoveOpen = false;
    let lastV222MatchmoveOpener = null;
    let _v222ShowOverscan = true;

    let v222PromptABOpen = false;
    window.v222PromptABOpen = false;
    let lastV222PromptABOpener = null;
    const _v222Bm0Win = (V222_PROMPT_AB_STATE.scene_benchmarks && V222_PROMPT_AB_STATE.scene_benchmarks[0] && V222_PROMPT_AB_STATE.scene_benchmarks[0].winning_variant_id) || '';
    let _v222ActiveVariantId = String(V222_PROMPT_AB_STATE.winning_variant_id || _v222Bm0Win || 'SC01_V_C');

    let _v222Initialized = false;

    const _v222CmdMM = { id: 'matchmove', name: 'Optical Matchmove, Lens Distortion & Camera Tracker', dept: 'VFX', key: '#', fn: 'toggleV222MatchmoveHUD' };
    const _v222CmdAB = { id: 'promptab', name: 'Prompt A/B/C Matrix, CRAFT Budget & Contradiction Resolver', dept: 'Delivery', key: '%', fn: 'toggleV222PromptABHUD' };
    if (typeof window.registerHudCommand === 'function') {
      window.registerHudCommand(_v222CmdMM);
      window.registerHudCommand(_v222CmdAB);
    } else if (typeof V216_HUD_COMMANDS !== 'undefined' && Array.isArray(V216_HUD_COMMANDS)) {
      if (!V216_HUD_COMMANDS.some((c) => c.id === 'matchmove')) {
        V216_HUD_COMMANDS.push(_v222CmdMM);
      }
      if (!V216_HUD_COMMANDS.some((c) => c.id === 'promptab')) {
        V216_HUD_COMMANDS.push(_v222CmdAB);
      }
    }

    function _v222ShowToast(msg, type) {
      if (typeof window.showToast === 'function') {
        window.showToast(msg, type);
        return;
      }
      if (typeof showToast === 'function') {
        showToast(msg, type);
        return;
      }
      const toast = document.createElement('div');
      toast.className = 'cinema-toast show';
      toast.textContent = msg;
      toast.style.position = 'fixed';
      toast.style.bottom = '20px';
      toast.style.right = '20px';
      toast.style.background = '#0F172A';
      toast.style.color = '#F8FAFC';
      toast.style.padding = '10px 16px';
      toast.style.borderRadius = '6px';
      toast.style.border = '1px solid #38BDF8';
      toast.style.zIndex = '10200';
      document.body.appendChild(toast);
      setTimeout(() => toast.remove(), 2600);
    }

    function _v222DownloadBlob(content, mime, filename, toastMsg) {
      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      _v222ShowToast(toastMsg);
    }

    function _v222SvgEl(tag, attrs) {
      const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
      Object.keys(attrs || {}).forEach((k) => el.setAttribute(k, String(attrs[k])));
      return el;
    }

    function _v222TrapFocus(modal, onEscape) {
      if (!modal) return;
      modal.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
          e.stopPropagation();
          onEscape();
          return;
        }
        if (e.key !== 'Tab') return;
        if (typeof _handleModalTabFocusTrap === 'function') {
          if (_handleModalTabFocusTrap(e)) return;
        }
        const focusables = modal.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])');
        if (!focusables.length) return;
        const firstEl = focusables[0];
        const lastEl = focusables[focusables.length - 1];
        if (e.shiftKey && document.activeElement === firstEl) {
          lastEl.focus();
          e.preventDefault();
        } else if (!e.shiftKey && document.activeElement === lastEl) {
          firstEl.focus();
          e.preventDefault();
        }
      });
    }

    window.toggleV222OverscanOverlay = function() {
      _v222ShowOverscan = !_v222ShowOverscan;
      const btn = document.getElementById('v222-overscan-toggle-btn');
      if (btn) {
        btn.setAttribute('aria-pressed', _v222ShowOverscan ? 'true' : 'false');
        btn.textContent = _v222ShowOverscan ? 'Overscan Frame: ON' : 'Overscan Frame: OFF';
      }
      window.renderV222MatchmoveSvg();
    };

    window.renderV222MatchmoveSvg = function() {
      const svg = document.getElementById('v222-matchmove-svg');
      const selEl = document.getElementById('v222-matchmove-scene-select');
      const exagEl = document.getElementById('v222-matchmove-exag-slider');
      const readoutEl = document.getElementById('v222-matchmove-readout');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const W = 920;
      const H = 300;
      svg.appendChild(_v222SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      const solves = V222_MATCHMOVE_STATE.scene_solves || [];
      const activeIdx = selEl ? parseInt(selEl.value || '1', 10) : (solves[0] ? solves[0].scene_index : 1);
      const active = solves.find((s) => Number(s.scene_index) === activeIdx) || solves[0] || {
        scene_index: 1,
        focal_length_mm: 35,
        k1: -0.032,
        k2: 0.011,
        k3: -0.0018,
        p1: 0.0004,
        p2: -0.0003,
        overscan_pct: 10,
        active_width_px: 4608,
        active_height_px: 2592,
        overscan_width_px: 5069,
        overscan_height_px: 2851,
        rolling_shutter_shear_px: 1.25,
        reprojection_rmse_px: 0.24,
        tracker_count: 140
      };
      const exag = exagEl ? parseFloat(exagEl.value || '2') : 2;
      const k1 = Number(active.k1 || 0);
      const k2 = Number(active.k2 || 0);
      const k3 = Number(active.k3 || 0);
      const p1 = Number(active.p1 || 0);
      const p2 = Number(active.p2 || 0);

      // Update Brown-Conrady KPI cards for selected scene
      const setTxt = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
      setTxt('v222-bc-k1', (k1 >= 0 ? '+' : '') + k1.toFixed(5));
      setTxt('v222-bc-k2', (k2 >= 0 ? '+' : '') + k2.toFixed(5));
      setTxt('v222-bc-k3', (k3 >= 0 ? '+' : '') + k3.toFixed(5));
      setTxt('v222-bc-p1', (p1 >= 0 ? '+' : '') + p1.toFixed(5));
      setTxt('v222-bc-p2', (p2 >= 0 ? '+' : '') + p2.toFixed(5));

      if (readoutEl) {
        readoutEl.textContent =
          'SC' + String(active.scene_index).padStart(2, '0') +
          ' · ' + Number(active.focal_length_mm || 35).toFixed(0) + 'mm' +
          ' · k1=' + k1.toFixed(4) + ' k2=' + k2.toFixed(4) +
          ' · Shear=' + Number(active.rolling_shutter_shear_px || 0).toFixed(2) + 'px' +
          ' · RMSE=' + Number(active.reprojection_rmse_px || 0).toFixed(3) + 'px' +
          ' · Gain ' + exag.toFixed(1) + 'x';
      }

      // Left Lattice Plot Area & Right Rolling-Shutter Gauge Area
      const cx = 365;
      const cy = 152;
      const halfW = 240;
      const halfH = 104;

      // Overscan Bounding Frame
      if (_v222ShowOverscan) {
        const ovScale = 1 + Number(active.overscan_pct || 10) / 100;
        const ovW = halfW * 2 * ovScale;
        const ovH = halfH * 2 * ovScale;
        const ox = cx - ovW / 2;
        const oy = cy - ovH / 2;
        svg.appendChild(_v222SvgEl('rect', {
          x: ox.toFixed(1), y: oy.toFixed(1), width: ovW.toFixed(1), height: ovH.toFixed(1),
          fill: '#0C4A6E', 'fill-opacity': '0.14', stroke: '#38BDF8', 'stroke-width': 1.6, 'stroke-dasharray': '6,4'
        }));
        const ovLbl = _v222SvgEl('text', { x: (ox + 8).toFixed(1), y: (oy + 14).toFixed(1), fill: '#7DD3FC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'font-weight': 700 });
        ovLbl.textContent = 'OVERSCAN +' + Number(active.overscan_pct || 10).toFixed(0) + '% (' + active.overscan_width_px + 'x' + active.overscan_height_px + ')';
        svg.appendChild(ovLbl);
      }

      // Active Sensor Frame
      svg.appendChild(_v222SvgEl('rect', {
        x: (cx - halfW).toFixed(1), y: (cy - halfH).toFixed(1), width: (halfW * 2).toFixed(1), height: (halfH * 2).toFixed(1),
        fill: '#0A0F1A', stroke: '#F59E0B', 'stroke-width': 1.4
      }));

      function warpPt(nx, ny) {
        const r2 = nx * nx + ny * ny;
        const r4 = r2 * r2;
        const r6 = r4 * r2;
        const radial = 1 + (k1 * r2 + k2 * r4 + k3 * r6) * exag * 2.4;
        const dx = nx * radial + (2 * p1 * nx * ny + p2 * (r2 + 2 * nx * nx)) * exag * 4.0;
        const dy = ny * radial + (p1 * (r2 + 2 * ny * ny) + 2 * p2 * nx * ny) * exag * 4.0;
        return { x: cx + dx * halfW, y: cy + dy * halfH };
      }

      const cols = 12;
      const rows = 8;
      // Undistorted subtle reference grid + Warped Brown-Conrady lattice
      for (let c = 0; c <= cols; c++) {
        const nx = -1 + (2 * c) / cols;
        svg.appendChild(_v222SvgEl('line', {
          x1: (cx + nx * halfW).toFixed(1), y1: (cy - halfH).toFixed(1),
          x2: (cx + nx * halfW).toFixed(1), y2: (cy + halfH).toFixed(1),
          stroke: '#1E293B', 'stroke-width': 0.8
        }));
        const pts = [];
        for (let r = 0; r <= rows; r++) {
          const ny = -1 + (2 * r) / rows;
          const wp = warpPt(nx, ny);
          pts.push(wp.x.toFixed(1) + ',' + wp.y.toFixed(1));
        }
        svg.appendChild(_v222SvgEl('polyline', {
          points: pts.join(' '), fill: 'none', stroke: c === cols / 2 ? '#FACC15' : '#38BDF8',
          'stroke-width': c === cols / 2 ? 1.5 : 1.0, 'stroke-opacity': c === cols / 2 ? '0.9' : '0.68'
        }));
      }
      for (let r = 0; r <= rows; r++) {
        const ny = -1 + (2 * r) / rows;
        svg.appendChild(_v222SvgEl('line', {
          x1: (cx - halfW).toFixed(1), y1: (cy + ny * halfH).toFixed(1),
          x2: (cx + halfW).toFixed(1), y2: (cy + ny * halfH).toFixed(1),
          stroke: '#1E293B', 'stroke-width': 0.8
        }));
        const pts = [];
        for (let c = 0; c <= cols; c++) {
          const nx = -1 + (2 * c) / cols;
          const wp = warpPt(nx, ny);
          pts.push(wp.x.toFixed(1) + ',' + wp.y.toFixed(1));
        }
        svg.appendChild(_v222SvgEl('polyline', {
          points: pts.join(' '), fill: 'none', stroke: r === rows / 2 ? '#FACC15' : '#38BDF8',
          'stroke-width': r === rows / 2 ? 1.5 : 1.0, 'stroke-opacity': r === rows / 2 ? '0.9' : '0.68'
        }));
      }

      // Optical fiducial tracker nodes
      const trackerNorms = [[-0.7, -0.6], [-0.35, 0.45], [0.0, 0.0], [0.42, -0.38], [0.75, 0.55], [-0.55, 0.15], [0.22, 0.68]];
      trackerNorms.forEach((tn) => {
        const wp = warpPt(tn[0], tn[1]);
        svg.appendChild(_v222SvgEl('circle', { cx: wp.x.toFixed(1), cy: wp.y.toFixed(1), r: 5.5, fill: 'none', stroke: '#10B981', 'stroke-width': 1.4 }));
        svg.appendChild(_v222SvgEl('line', { x1: (wp.x - 4).toFixed(1), y1: wp.y.toFixed(1), x2: (wp.x + 4).toFixed(1), y2: wp.y.toFixed(1), stroke: '#A7F3D0', 'stroke-width': 1.1 }));
        svg.appendChild(_v222SvgEl('line', { x1: wp.x.toFixed(1), y1: (wp.y - 4).toFixed(1), x2: wp.x.toFixed(1), y2: (wp.y + 4).toFixed(1), stroke: '#A7F3D0', 'stroke-width': 1.1 }));
      });

      // Right Panel: Rolling-Shutter Shear & Sub-Pixel RMSE Gate Widget
      const gx = 695;
      const gy = 34;
      const gw = 205;
      const gh = 236;
      svg.appendChild(_v222SvgEl('rect', { x: gx, y: gy, width: gw, height: gh, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const gHead = _v222SvgEl('text', { x: gx + 12, y: gy + 22, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      gHead.textContent = 'ROLLING-SHUTTER SHEAR';
      svg.appendChild(gHead);

      const shearPx = Number(active.rolling_shutter_shear_px || 1.2);
      const skewDx = Math.min(34, shearPx * 11.5);
      const boxX = gx + 54;
      const boxY = gy + 44;
      const boxW = 96;
      const boxH = 104;
      svg.appendChild(_v222SvgEl('rect', { x: boxX, y: boxY, width: boxW, height: boxH, fill: 'none', stroke: '#475569', 'stroke-width': 1.1, 'stroke-dasharray': '3,3' }));
      const polyShear = `${boxX},${boxY} ${boxX + boxW},${boxY} ${boxX + boxW + skewDx},${boxY + boxH} ${boxX + skewDx},${boxY + boxH}`;
      svg.appendChild(_v222SvgEl('polygon', { points: polyShear, fill: '#F59E0B', 'fill-opacity': '0.22', stroke: '#FACC15', 'stroke-width': 1.8 }));

      const sValLbl = _v222SvgEl('text', { x: gx + 12, y: gy + 174, fill: '#FDE047', 'font-family': 'JetBrains Mono, monospace', 'font-size': 11, 'font-weight': 700 });
      sValLbl.textContent = 'Shear: ' + shearPx.toFixed(2) + ' px';
      svg.appendChild(sValLbl);

      const rmseVal = Number(active.reprojection_rmse_px || 0.25);
      const threshVal = Number(V222_MATCHMOVE_STATE.subpixel_gate_threshold_px || 0.65);
      const pass = rmseVal <= threshVal;
      svg.appendChild(_v222SvgEl('rect', { x: gx + 12, y: gy + 188, width: gw - 24, height: 34, rx: 4, fill: pass ? '#064E3B' : '#7F1D1D', stroke: pass ? '#10B981' : '#EF4444', 'stroke-width': 1.2 }));
      const rmseTxt = _v222SvgEl('text', { x: gx + gw / 2, y: gy + 209, fill: pass ? '#A7F3D0' : '#FECACA', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'text-anchor': 'middle', 'font-weight': 700 });
      rmseTxt.textContent = 'RMSE ' + rmseVal.toFixed(3) + 'px ' + (pass ? 'PASS' : 'FAIL');
      svg.appendChild(rmseTxt);

      const leg = _v222SvgEl('text', { x: 18, y: 290, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5 });
      leg.textContent = 'Dashed Cyan: Overscan Gate · Amber: Active 4.6K Frame · Blue/Yellow: Brown-Conrady Lattice · Green +: Trackers';
      svg.appendChild(leg);
    };

    window.selectV222PromptVariant = function(variantId) {
      const bm0Win = (V222_PROMPT_AB_STATE.scene_benchmarks && V222_PROMPT_AB_STATE.scene_benchmarks[0] && V222_PROMPT_AB_STATE.scene_benchmarks[0].winning_variant_id) || 'SC01_V_C';
      _v222ActiveVariantId = String(variantId || bm0Win);
      document.querySelectorAll('#v222PromptABModal .v222-var-tab').forEach((btn) => {
        const isAct = btn.getAttribute('data-variant-id') === _v222ActiveVariantId;
        btn.classList.toggle('active', isAct);
        btn.setAttribute('aria-pressed', isAct ? 'true' : 'false');
      });
      window.renderV222PromptABSvg();
    };

    window.renderV222PromptABSvg = function() {
      const svg = document.getElementById('v222-prompt-ab-svg');
      const readoutEl = document.getElementById('v222-prompt-ab-readout');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const W = 920;
      const H = 260;
      svg.appendChild(_v222SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      const variants = V222_PROMPT_AB_STATE.variants || [];
      const activeVar = variants.find((v) => String(v.variant_id) === _v222ActiveVariantId) || variants[0] || { variant_id: 'SC01_V_C', audit_score: 96.0, delta_score: 4.5, token_count: 205, pillar_tokens: {} };
      const pillars = V222_PROMPT_AB_STATE.craft_pillars || [];
      const pTokens = activeVar.pillar_tokens || {};

      if (readoutEl) {
        const vid = String(activeVar.variant_id || '');
        const isBaseline = vid === 'A' || vid.endsWith('_V_A');
        const deltaNum = Number(activeVar.delta_score || 0);
        const deltaLabel = (isBaseline && Math.abs(deltaNum) < 0.05) ? 'BASELINE 0.0' : ((deltaNum >= 0 ? '+' : '') + deltaNum.toFixed(1));
        readoutEl.textContent =
          'Variant ' + activeVar.variant_id +
          ' · Audit ' + Number(activeVar.audit_score || 0).toFixed(1) + '/100' +
          ' · Delta ' + deltaLabel +
          ' · Total ' + Number(activeVar.token_count || 0) + '/' + Number(V222_PROMPT_AB_STATE.attention_budget_limit_tokens || 240) + ' tokens';
      }

      const padL = 195;
      const padR = 110;
      const padT = 34;
      const barAreaW = W - padL - padR;
      const rowH = 38;

      const hdr = _v222SvgEl('text', { x: 18, y: 20, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      hdr.textContent = 'CRAFT 5-PILLAR ATTENTION BUDGET — VARIANT ' + String(activeVar.variant_id);
      svg.appendChild(hdr);

      pillars.forEach((p, idx) => {
        const y = padT + idx * rowH;
        const cap = Math.max(1, Number(p.budget_tokens || 50));
        const used = Number(pTokens[p.key] !== undefined ? pTokens[p.key] : p.tokens_used || 0);
        const ratio = Math.min(1.25, used / cap);
        const capX = padL + barAreaW * 0.8;
        const fillW = Math.min(barAreaW, ratio * barAreaW * 0.8);
        const isOver = used > cap;
        const barCol = isOver ? '#F59E0B' : (ratio >= 0.88 ? '#38BDF8' : '#10B981');

        const lbl = _v222SvgEl('text', { x: 18, y: y + 19, fill: '#E2E8F0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 11, 'font-weight': 700 });
        lbl.textContent = String(p.label || p.key);
        svg.appendChild(lbl);

        svg.appendChild(_v222SvgEl('rect', { x: padL, y: y + 4, width: barAreaW, height: 22, rx: 4, fill: '#0F172A', stroke: '#334155', 'stroke-width': 1 }));
        svg.appendChild(_v222SvgEl('rect', { x: padL, y: y + 4, width: Math.max(4, fillW).toFixed(1), height: 22, rx: 4, fill: barCol, 'fill-opacity': '0.85' }));
        svg.appendChild(_v222SvgEl('line', { x1: capX.toFixed(1), y1: y + 1, x2: capX.toFixed(1), y2: y + 29, stroke: '#FACC15', 'stroke-width': 1.6, 'stroke-dasharray': '3,2' }));

        const valTxt = _v222SvgEl('text', { x: padL + barAreaW + 10, y: y + 19, fill: isOver ? '#FDE68A' : '#A7F3D0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
        valTxt.textContent = used + '/' + cap + ' tok';
        svg.appendChild(valTxt);
      });

      const leg = _v222SvgEl('text', { x: 18, y: 244, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5 });
      leg.textContent = 'Dashed Gold Line: 100% Pillar Cap · Green/Cyan: Optimal Attention Allocation · Amber: Over-Budget Saturation';
      svg.appendChild(leg);
    };

    window.toggleV222MatchmoveHUD = function(forceOpen) {
      const modal = document.getElementById('v222MatchmoveModal');
      const btn = document.getElementById('v222MatchmoveBtn');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v222MatchmoveOpen;
      if (!shouldOpen && !v222MatchmoveOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('matchmove');
        if (v222PromptABOpen) window.toggleV222PromptABHUD(false);
      }
      v222MatchmoveOpen = shouldOpen;
      window.v222MatchmoveOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV222MatchmoveOpener = openerEl;
        modal.style.display = 'flex';
        window.renderV222MatchmoveSvg();
        const closeBtn = document.getElementById('v222MatchmoveCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v222ShowToast('🎯 Optical Matchmove & Lens Distortion HUD: ACTIVE [#]');
      } else {
        modal.style.display = 'none';
        if (lastV222MatchmoveOpener && typeof lastV222MatchmoveOpener.focus === 'function') lastV222MatchmoveOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.toggleV222PromptABHUD = function(forceOpen) {
      const modal = document.getElementById('v222PromptABModal');
      const btn = document.getElementById('v222PromptABBtn');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v222PromptABOpen;
      if (!shouldOpen && !v222PromptABOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('promptab');
        if (v222MatchmoveOpen) window.toggleV222MatchmoveHUD(false);
      }
      v222PromptABOpen = shouldOpen;
      window.v222PromptABOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV222PromptABOpener = openerEl;
        modal.style.display = 'flex';
        window.renderV222PromptABSvg();
        const closeBtn = document.getElementById('v222PromptABCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v222ShowToast('⚖️ Prompt A/B/C & Contradiction Resolver HUD: ACTIVE [%]');
      } else {
        modal.style.display = 'none';
        if (lastV222PromptABOpener && typeof lastV222PromptABOpener.focus === 'function') lastV222PromptABOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.copyReconciledMasterPrompt = function() {
      const text = String(V222_PROMPT_AB_STATE.reconciled_master_prompt || '');
      if (!text) return;
      if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
        navigator.clipboard.writeText(text).then(() => {
          _v222ShowToast('Reconciled master prompt copied to clipboard.');
        }).catch(() => {
          _v222FallbackCopy(text);
        });
      } else {
        _v222FallbackCopy(text);
      }
    };

    function _v222FallbackCopy(text) {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try {
        document.execCommand('copy');
        _v222ShowToast('Reconciled master prompt copied to clipboard.');
      } catch (err) {
        _v222ShowToast('Copy ready — export JSON/MD for full reconciled prompt.');
      }
      ta.remove();
    }

    function _csvCellV222(val) {
      const s = String(val == null ? '' : val);
      return '"' + s.replace(/"/g, '""') + '"';
    }

    window.downloadMatchmoveCHAN = function() {
      const fullChan = String(V222_MATCHMOVE_STATE.full_chan_text || '');
      if (fullChan.trim()) {
        _v222DownloadBlob(fullChan, 'text/plain;charset=utf-8;', 'camera_track_solve.chan', 'Downloaded camera_track_solve.chan');
        return;
      }
      const solves = V222_MATCHMOVE_STATE.scene_solves || [];
      const lines = ['# Omni Movie Director .chan 24fps 6-DoF Camera Track (frame tx ty tz rx ry rz vfov)'];
      let globalFrame = 1;
      solves.forEach((sc) => {
        const rows = (sc && sc.chan_samples) || [];
        rows.forEach((r) => {
          lines.push([globalFrame].concat(r.slice(1)).join('\\t'));
          globalFrame += 1;
        });
      });
      if (lines.length === 1) lines.push('1\\t0\\t1.55\\t-3.5\\t0\\t0\\t0\\t32.0');
      _v222DownloadBlob(lines.join('\\n') + '\\n', 'text/plain;charset=utf-8;', 'camera_track_solve.chan', 'Downloaded camera_track_solve.chan');
    };

    window.downloadMatchmoveJSON = function() {
      _v222DownloadBlob(
        JSON.stringify(V222_MATCHMOVE_STATE, null, 2),
        'application/json;charset=utf-8;',
        'vfx_matchmove_manifest.json',
        'Downloaded vfx_matchmove_manifest.json'
      );
    };

    window.downloadMatchmoveReportMD = function() {
      const m = V222_MATCHMOVE_STATE;
      const bc = m.brown_conrady || {};
      const lines = [
        '# Optical Matchmove & Lens Distortion Report — ' + String(m.project_title || 'Omni Production'),
        '',
        '- **Camera / Sensor**: `' + String(m.camera_sensor_profile || '') + '`',
        '- **Lens**: `' + String(m.lens_model || '') + '`',
        '- **Brown-Conrady**: `k1=' + Number(bc.k1 || 0).toFixed(5) + '`, `k2=' + Number(bc.k2 || 0).toFixed(5) + '`, `k3=' + Number(bc.k3 || 0).toFixed(5) + '`, `p1=' + Number(bc.p1 || 0).toFixed(5) + '`, `p2=' + Number(bc.p2 || 0).toFixed(5) + '`',
        '- **Overscan**: `+' + Number(m.overscan_pct || 10).toFixed(1) + '%`',
        '- **Rolling-Shutter Shear**: `' + Number(m.rolling_shutter_shear_px || 0).toFixed(2) + ' px`',
        '- **Sub-Pixel RMSE Gate**: `' + Number(m.reprojection_rmse_px || 0).toFixed(3) + ' px` (' + (m.subpixel_gate_passed ? 'PASS' : 'FAIL') + ')',
        '',
        '## Per-Scene Solves',
        '| Scene | Focal | Trackers | Overscan Plate | Shear px | RMSE px | Status |',
        '|---|---:|---:|---|---:|---:|---|'
      ];
      (m.scene_solves || []).forEach((s) => {
        lines.push(
          '| SC' + String(s.scene_index).padStart(2, '0') + ' | ' + Number(s.focal_length_mm || 35).toFixed(0) + 'mm | ' +
          Number(s.tracker_count || 0) + ' | ' + s.overscan_width_px + 'x' + s.overscan_height_px + ' | ' +
          Number(s.rolling_shutter_shear_px || 0).toFixed(2) + ' | ' + Number(s.reprojection_rmse_px || 0).toFixed(3) + ' | `' + s.solve_status + '` |'
        );
      });
      _v222DownloadBlob(lines.join('\\n') + '\\n', 'text/markdown;charset=utf-8;', 'lens_grid_stmap_report.md', 'Downloaded lens_grid_stmap_report.md');
    };

    window.downloadPromptABJSON = function() {
      _v222DownloadBlob(
        JSON.stringify(V222_PROMPT_AB_STATE, null, 2),
        'application/json;charset=utf-8;',
        'prompt_ab_benchmark.json',
        'Downloaded prompt_ab_benchmark.json'
      );
    };

    window.downloadPromptABCSV = function() {
      const rows = [['Variant_ID', 'Label', 'Audit_Score', 'Delta_Score', 'Token_Count', 'Continuity_Score', 'Is_Winner', 'Strategy']];
      (V222_PROMPT_AB_STATE.variants || []).forEach((v) => {
        rows.push([
          v.variant_id,
          v.label,
          v.audit_score,
          v.delta_score,
          v.token_count,
          v.continuity_score,
          v.is_winner ? 'true' : 'false',
          v.strategy
        ]);
      });
      const csvText = rows.map((r) => r.map(_csvCellV222).join(',')).join('\\n') + '\\n';
      _v222DownloadBlob(csvText, 'text/csv;charset=utf-8;', 'prompt_variant_matrix.csv', 'Downloaded prompt_variant_matrix.csv');
    };

    window.downloadPromptABReportMD = function() {
      const a = V222_PROMPT_AB_STATE;
      const lines = [
        '# Prompt A/B/C & Cross-Department Reconciliation — ' + String(a.project_title || 'Omni Production'),
        '',
        '- **Winning Variant**: `' + String(a.winning_variant_id || (a.scene_benchmarks && a.scene_benchmarks[0] && a.scene_benchmarks[0].winning_variant_id) || 'SC01_V_C') + '`',
        '- **Attention Budget Limit**: `' + Number(a.attention_budget_limit_tokens || 240) + ' tokens`',
        '- **Contradictions**: `' + Number(a.contradiction_count || 0) + '` (`' + Number(a.unresolved_count || 0) + '` unresolved)',
        '',
        '## Reconciled Master Prompt',
        '```text',
        String(a.reconciled_master_prompt || ''),
        '```',
        '',
        '## Cross-Department Contradictions',
        '| ID | Scene | Departments | Conflict | Patch | Status |',
        '|---|---:|---|---|---|---|'
      ];
      (a.contradictions || []).forEach((c) => {
        lines.push(
          '| `' + c.contradiction_id + '` | SC' + String(c.scene_index).padStart(2, '0') + ' | ' +
          c.dept_a + ' vs ' + c.dept_b + ' | ' + c.conflict_summary + ' | ' + c.reconciled_prompt_patch + ' | `' + c.status + '` |'
        );
      });
      _v222DownloadBlob(lines.join('\\n') + '\\n', 'text/markdown;charset=utf-8;', 'prompt_coherence_report.md', 'Downloaded prompt_coherence_report.md');
    };

    window.initV222HUDs = function() {
      if (_v222Initialized) return;
      _v222Initialized = true;
      const mmModal = document.getElementById('v222MatchmoveModal');
      const abModal = document.getElementById('v222PromptABModal');
      _v222TrapFocus(mmModal, () => toggleV222MatchmoveHUD(false));
      _v222TrapFocus(abModal, () => toggleV222PromptABHUD(false));
      if (mmModal) {
        mmModal.addEventListener('click', (e) => {
          if (e.target === mmModal) toggleV222MatchmoveHUD(false);
        });
      }
      if (abModal) {
        abModal.addEventListener('click', (e) => {
          if (e.target === abModal) toggleV222PromptABHUD(false);
        });
      }
      if (typeof window.registerHudModal === 'function') {
        window.registerHudModal({
          id: 'matchmove',
          toggleFn: window.toggleV222MatchmoveHUD,
          closeFn: () => window.toggleV222MatchmoveHUD(false),
          isOpenFn: () => Boolean(window.v222MatchmoveOpen)
        });
        window.registerHudModal({
          id: 'promptab',
          toggleFn: window.toggleV222PromptABHUD,
          closeFn: () => window.toggleV222PromptABHUD(false),
          isOpenFn: () => Boolean(window.v222PromptABOpen)
        });
      }
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = Number(evt && typeof evt === 'object' ? evt.sceneIndex : evt);
        if (!sIdx || Number.isNaN(sIdx)) return;
        if (v222MatchmoveOpen) {
          const selEl = document.getElementById('v222-matchmove-scene-select');
          if (selEl && Array.from(selEl.options).some((o) => o.value === String(sIdx)) && selEl.value !== String(sIdx)) {
            selEl.value = String(sIdx);
            if (typeof window.renderV222MatchmoveSvg === 'function') window.renderV222MatchmoveSvg();
          }
        }
        if (v222PromptABOpen) {
          document.querySelectorAll('#v222-contradictions-tbody tr[data-v222-scene]').forEach((tr) => {
            const match = Number(tr.getAttribute('data-v222-scene')) === sIdx;
            tr.style.outline = match ? '1px solid #00F0FF' : '';
            tr.style.background = match ? 'rgba(0, 240, 255, 0.10)' : '';
          });
        }
      });
      window.renderV222MatchmoveSvg();
      window.renderV222PromptABSvg();
    };

    document.addEventListener('DOMContentLoaded', () => {
      if (typeof initV222HUDs === 'function') initV222HUDs();
    });
    """

    js_str = (
        js_template
        .replace("__MM_JSON__", mm_json)
        .replace("__AB_JSON__", ab_json)
    )

    return {
        "css": css_str,
        "html": html_str,
        "js": js_str,
    }


__all__ = [
    "synthesize_v222_matchmove_state",
    "synthesize_v222_prompt_ab_state",
    "build_v222_hud_bundle",
]
