"""Modular v2.23.0 Dark-Room Cinema HUD Components (PM-FEAT-045 & PM-FEAT-046).

Provides Python 3.11+ builders for:
1. PM-FEAT-045: Script Supervisor, Lined Script & Camera-to-Cloud (C2C) Dailies Ledger (#v223ScriptSupervisorModal, [^] hotkey)
2. PM-FEAT-046: Foley Contact-Frame Sync & International M&E Stem QC (#v223FoleyMeModal, [&] hotkey)
"""

from __future__ import annotations

import hashlib
import json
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


def _sec_to_smpte(sec: float, fps: int = 24) -> str:
    total_frames = max(0, int(round(float(sec) * fps)))
    ff = total_frames % fps
    total_sec = total_frames // fps
    ss = total_sec % 60
    mm = (total_sec // 60) % 60
    hh = 1 + (total_sec // 3600)
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def _normalize_scene_list(bible: Any, scenes_payload: Any = None) -> List[Dict[str, Any]]:
    raw = scenes_payload if scenes_payload is not None else _get_field(bible, "scenes", [])
    plain = _to_plain(raw) or []
    if isinstance(plain, list) and plain:
        return [sc if isinstance(sc, dict) else {"scene_index": i + 1} for i, sc in enumerate(plain)]
    return [
        {"scene_index": 1, "scene_title": "Opening Establishing Plate", "duration_seconds": 6.0},
        {"scene_index": 2, "scene_title": "Hero Precision Coverage", "duration_seconds": 6.0},
    ]


def _lazy_compile_script_supervisor(bible: Any) -> Dict[str, Any]:
    """Attempts lazy invocation of backend Script Supervisor / Dailies compiler if present."""
    module_candidates = (
        "omni_director.tools.script_supervisor_dailies",
        "omni_director.tools.dailies_ledger",
        "omni_director.tools.script_supervisor",
        "omni_director.tools",
    )
    fn_candidates = (
        "compile_script_supervisor_manifest",
        "compile_dailies_c2c_manifest",
        "compile_dailies_manifest",
    )
    for mod_name in module_candidates:
        try:
            mod = __import__(mod_name, fromlist=list(fn_candidates))
            for fn_name in fn_candidates:
                fn = getattr(mod, fn_name, None)
                if callable(fn):
                    compiled = _to_plain(fn(bible))
                    if isinstance(compiled, dict) and compiled:
                        return compiled
        except Exception:
            continue
    return {}


def _lazy_compile_foley_me(bible: Any) -> Dict[str, Any]:
    """Attempts lazy invocation of backend Foley & M&E QC compiler if present."""
    module_candidates = (
        "omni_director.tools.foley_me_delivery",
        "omni_director.tools.foley_me_qc",
        "omni_director.tools.foley_contact_qc",
        "omni_director.tools.foley_me",
        "omni_director.tools",
    )
    fn_candidates = (
        "compile_foley_me_manifest",
        "compile_foley_qc_manifest",
        "compile_foley_manifest",
    )
    for mod_name in module_candidates:
        try:
            mod = __import__(mod_name, fromlist=list(fn_candidates))
            for fn_name in fn_candidates:
                fn = getattr(mod, fn_name, None)
                if callable(fn):
                    compiled = _to_plain(fn(bible))
                    if isinstance(compiled, dict) and compiled:
                        return compiled
        except Exception:
            continue
    return {}


def _parse_take_number(take_entry: Any, fallback_num: int) -> int:
    """Extracts integer take number from either an int/str or CameraTakeLogSpec dict."""
    if isinstance(take_entry, dict):
        if take_entry.get("take_number") is not None:
            return int(take_entry["take_number"])
        tid = str(take_entry.get("take_id") or "")
        m = re.search(r"_T(\d+)$", tid)
        return int(m.group(1)) if m else fallback_num
    return int(take_entry)


def _parse_circled_take_num(item: Dict[str, Any], raw_takes: List[Any], take_nums: List[int]) -> int:
    """Resolves integer circled take number from circled_take, circled_take_id, or takes dicts."""
    if item.get("circled_take") is not None:
        return int(item["circled_take"])
    for t in raw_takes:
        if isinstance(t, dict) and t.get("is_circled_print") and t.get("take_number") is not None:
            return int(t["take_number"])
    cid = str(item.get("circled_take_id") or "")
    m = re.search(r"_T(\d+)$", cid)
    if m:
        return int(m.group(1))
    return take_nums[-1] if take_nums else 1


def synthesize_v223_script_supervisor_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_dailies: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-045 Script Supervisor & Dailies Ledger state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_arch = str(
        _to_plain(_get_field(bible, "domain_archetype", "architectural_sanctuary"))
        or "architectural_sanctuary"
    ).lower()
    aspect_ratio = str(_to_plain(_get_field(bible, "aspect_ratio", "16:9")) or "16:9")

    raw_existing = (
        existing_dailies
        or _get_field(bible, "master_script_supervisor", None)
        or _get_field(bible, "master_dailies_ledger", None)
        or _get_field(bible, "script_supervisor_manifest", None)
        or _get_field(bible, "dailies_c2c_manifest", None)
        or _get_field(bible, "script_supervisor", None)
    )
    plain_existing = _to_plain(raw_existing)
    if not isinstance(plain_existing, dict):
        plain_existing = {}

    if not plain_existing or not (plain_existing.get("scene_logs") or plain_existing.get("dailies_entries") or plain_existing.get("camera_mags") or plain_existing.get("magazines")):
        compiled = _lazy_compile_script_supervisor(bible)
        if compiled:
            plain_existing = compiled

    scenes = _normalize_scene_list(bible, scenes_payload)
    fps = int(round(float(plain_existing.get("fps") or 24)))
    characters = _to_plain(_get_field(bible, "characters", []) or [])
    lead_char = (
        str(characters[0].get("name") or "Hero Subject")
        if isinstance(characters, list) and characters and isinstance(characters[0], dict)
        else "Hero Subject"
    )

    raw_logs = (
        plain_existing.get("scene_logs")
        or plain_existing.get("dailies_entries")
        or plain_existing.get("lined_scenes")
        or []
    )
    scene_logs: List[Dict[str, Any]] = []
    running_sec = 0.0

    if isinstance(raw_logs, list) and raw_logs:
        for idx, item in enumerate(raw_logs):
            if not isinstance(item, dict):
                continue
            s_idx = int(item.get("scene_index") or (idx + 1))
            raw_takes = item.get("takes") if isinstance(item.get("takes"), list) and item.get("takes") else [1, 2, 3]
            takes = [_parse_take_number(t, i + 1) for i, t in enumerate(raw_takes)]
            # Deduplicate take numbers in order so dropdown stays clean when multiple setups exist
            seen_t: set[int] = set()
            dedup_takes: List[int] = []
            for t_num in takes:
                if t_num not in seen_t:
                    seen_t.add(t_num)
                    dedup_takes.append(t_num)
            takes = dedup_takes or [1, 2, 3]
            first_take_dict = raw_takes[0] if isinstance(raw_takes[0], dict) else {}
            dur = float(
                item.get("duration_seconds")
                or first_take_dict.get("duration_sec")
                or (scenes[idx].get("duration_seconds") if idx < len(scenes) else None)
                or 6.0
            )
            tc_in = str(item.get("smpte_in") or _sec_to_smpte(running_sec, fps))
            running_sec += dur
            tc_out = str(item.get("smpte_out") or _sec_to_smpte(running_sec, fps))
            circled = _parse_circled_take_num(item, raw_takes, takes)
            cov_pct = round(float(item.get("lined_coverage_pct") if item.get("lined_coverage_pct") is not None else 100.0), 1)
            setups = item.get("coverage_setups") if isinstance(item.get("coverage_setups"), list) and item.get("coverage_setups") else []
            if not setups:
                setup_letters = []
                for t in raw_takes:
                    if isinstance(t, dict) and t.get("setup_letter") and t["setup_letter"] not in setup_letters:
                        setup_letters.append(str(t["setup_letter"]))
                if setup_letters:
                    setups = [f"Setup {ltr}" for ltr in setup_letters]
                else:
                    setups_cnt = int(item.get("setups_count") or 3)
                    setups = ["WS", "MS", "CU"][:max(1, min(3, setups_cnt))]
            c2c_status = str(item.get("c2c_proxy_status") or ("C2C_SYNCED" if str(item.get("coverage_status") or "") != "pickup_required" else "PICKUP_REQ"))
            flags_list = item.get("continuity_flags") if isinstance(item.get("continuity_flags"), list) else []
            cont_note = str(item.get("continuity_note") or ("; ".join(str(f) for f in flags_list) if flags_list else f"{lead_char} wardrobe polarity & prop hand-state locked; eyeline clean."))
            eighths_val = item.get("script_eighths") or (2 + (idx % 3))
            page_lbl = str(item.get("page_range_label") or f"{eighths_val}/8")
            scene_logs.append(
                {
                    "scene_index": s_idx,
                    "scene_title": str(item.get("scene_title") or f"Scene {s_idx}"),
                    "slate_id": str(item.get("slate_id") or f"SC{s_idx:02d}A"),
                    "camera_roll": str(item.get("camera_roll") or first_take_dict.get("camera_roll") or f"A00{(idx // 3) + 1}_C{s_idx:03d}"),
                    "sound_roll": str(item.get("sound_roll") or first_take_dict.get("sound_roll") or f"S00{(idx // 4) + 1}"),
                    "smpte_in": tc_in,
                    "smpte_out": tc_out,
                    "duration_seconds": round(dur, 2),
                    "takes": takes,
                    "circled_take": circled,
                    "take_count": len(raw_takes),
                    "coverage_setups": [str(x) for x in setups],
                    "lined_coverage_pct": cov_pct,
                    "screen_direction": str(item.get("screen_direction") or ("L->R" if s_idx % 2 else "R->L")),
                    "continuity_note": cont_note,
                    "facing_page_lines": str(item.get("facing_page_lines") or f"1/8ths: {page_lbl} pg · Master + Tight Coverage lined continuous."),
                    "c2c_proxy_status": c2c_status,
                }
            )

    if not scene_logs:
        for idx, sc in enumerate(scenes):
            s_idx = int(sc.get("scene_index") or (idx + 1))
            s_title = str(sc.get("scene_title") or f"Scene {s_idx}")
            dur = float(sc.get("duration_seconds") or 6.0)
            tc_in = _sec_to_smpte(running_sec, fps)
            running_sec += dur
            tc_out = _sec_to_smpte(running_sec, fps)
            seed = _sha256_hex(f"{project_title}:ss:{s_idx}")
            h_val = int(seed[:2], 16)
            circled = 2 if h_val % 2 == 0 else 3
            setups = ["WS", "MS", "CU"] if idx % 2 == 0 else ["MS", "OTS", "INSERT"]
            cov_pct = 100.0 if h_val % 7 != 0 else 87.5
            cam_roll = f"A00{(idx // 3) + 1}_C{s_idx:03d}"
            snd_roll = f"S00{(idx // 4) + 1}"
            prop_hint = str(sc.get("visual_description") or sc.get("action_description") or "Hero subject framing & key light ratio")[:72]
            scene_logs.append(
                {
                    "scene_index": s_idx,
                    "scene_title": s_title,
                    "slate_id": f"SC{s_idx:02d}A",
                    "camera_roll": cam_roll,
                    "sound_roll": snd_roll,
                    "smpte_in": tc_in,
                    "smpte_out": tc_out,
                    "duration_seconds": round(dur, 2),
                    "takes": [1, 2, 3],
                    "circled_take": circled,
                    "take_count": 3,
                    "coverage_setups": setups,
                    "lined_coverage_pct": cov_pct,
                    "screen_direction": "L->R" if s_idx % 2 == 1 else "R->L",
                    "continuity_note": f"{lead_char} eyeline & prop parity locked ({prop_hint}).",
                    "facing_page_lines": f"Lined {', '.join(setups)} · {2 + (idx % 3)}/8 pg · {aspect_ratio} gate clean.",
                    "c2c_proxy_status": "C2C_SYNCED",
                }
            )

    raw_mags = plain_existing.get("camera_mags") or plain_existing.get("magazines")
    camera_mags: List[Dict[str, Any]] = []
    if isinstance(raw_mags, list) and raw_mags:
        for idx, m in enumerate(raw_mags):
            if not isinstance(m, dict):
                continue
            cap = float(m.get("capacity_gb") or 2000.0)
            used = float(m.get("used_gb") or round(cap * (0.42 + 0.12 * idx), 1))
            fill = round(min(100.0, (used / max(1.0, cap)) * 100.0), 1)
            camera_mags.append(
                {
                    "mag_id": str(m.get("mag_id") or f"A00{idx + 1}"),
                    "camera_unit": str(m.get("camera_unit") or f"{chr(65 + idx)}-CAM"),
                    "media_type": str(m.get("media_type") or m.get("codec_profile") or "Codex Compact Drive 2TB"),
                    "capacity_gb": cap,
                    "used_gb": used,
                    "fill_pct": float(m.get("fill_pct") if m.get("fill_pct") is not None else fill),
                    "clip_count": int(m.get("clip_count") or max(2, len(scene_logs) * 2)),
                    "c2c_sync_status": str(m.get("c2c_sync_status") or m.get("offload_status") or "C2C_VERIFIED"),
                    "checksum_xxhash": str(m.get("checksum_xxhash") or _sha256_hex(f"{project_title}:mag:{idx}")[:12].upper()),
                }
            )

    if not camera_mags:
        n_sc = max(1, len(scene_logs))
        a_used = round(min(1820.0, 420.0 + n_sc * 145.0), 1)
        b_used = round(min(1760.0, 310.0 + n_sc * 115.0), 1)
        s_used = round(min(230.0, 28.0 + n_sc * 14.5), 1)
        camera_mags = [
            {
                "mag_id": "A001",
                "camera_unit": "A-CAM",
                "media_type": "Codex Compact Drive 2TB",
                "capacity_gb": 2000.0,
                "used_gb": a_used,
                "fill_pct": round((a_used / 2000.0) * 100.0, 1),
                "clip_count": n_sc * 3,
                "c2c_sync_status": "C2C_VERIFIED",
                "checksum_xxhash": _sha256_hex(f"{project_title}:A001")[:12].upper(),
            },
            {
                "mag_id": "B001",
                "camera_unit": "B-CAM",
                "media_type": "Codex Compact Drive 2TB",
                "capacity_gb": 2000.0,
                "used_gb": b_used,
                "fill_pct": round((b_used / 2000.0) * 100.0, 1),
                "clip_count": n_sc * 2,
                "c2c_sync_status": "C2C_VERIFIED",
                "checksum_xxhash": _sha256_hex(f"{project_title}:B001")[:12].upper(),
            },
            {
                "mag_id": "S001",
                "camera_unit": "SOUND",
                "media_type": "CFast 2.0 256GB PolyWAV",
                "capacity_gb": 256.0,
                "used_gb": s_used,
                "fill_pct": round((s_used / 256.0) * 100.0, 1),
                "clip_count": n_sc * 3,
                "c2c_sync_status": "C2C_VERIFIED",
                "checksum_xxhash": _sha256_hex(f"{project_title}:S001")[:12].upper(),
            },
        ]

    dpr_raw = plain_existing.get("dpr") or plain_existing.get("daily_progress_report") or {}
    if not isinstance(dpr_raw, dict):
        dpr_raw = {}
    meal_thresh = int(dpr_raw.get("meal_penalty_threshold_min") or plain_existing.get("meal_penalty_threshold_min") or 360)
    elapsed_min = int(
        dpr_raw.get("elapsed_since_meal_min")
        if dpr_raw.get("elapsed_since_meal_min") is not None
        else (
            round(float(dpr_raw["hours_since_meal"]) * 60.0)
            if dpr_raw.get("hours_since_meal") is not None
            else (
                plain_existing.get("elapsed_since_meal_min")
                if plain_existing.get("elapsed_since_meal_min") is not None
                else min(345, 255 + len(scene_logs) * 12)
            )
        )
    )
    meal_triggered = bool(dpr_raw.get("meal_penalty_triggered") if dpr_raw.get("meal_penalty_triggered") is not None else (elapsed_min > meal_thresh))
    mean_cov = round(float(plain_existing.get("mean_coverage_pct") if plain_existing.get("mean_coverage_pct") is not None else (sum(float(s["lined_coverage_pct"]) for s in scene_logs) / max(1, len(scene_logs)))), 1)
    total_takes = sum(int(s["take_count"]) for s in scene_logs)
    circled_count = int(plain_existing.get("circled_prints_count") if plain_existing.get("circled_prints_count") is not None else len(scene_logs))
    comp_eighths = int(dpr_raw.get("completed_eighths") if dpr_raw.get("completed_eighths") is not None else (plain_existing.get("total_script_eighths") or len(scene_logs) * 3))
    pages_shot = str(dpr_raw.get("pages_shot") or (f"{comp_eighths // 8} {comp_eighths % 8}/8" if comp_eighths >= 8 else f"{comp_eighths}/8"))

    dpr = {
        "shoot_day": int(dpr_raw.get("shoot_day") or 1),
        "call_time": str(dpr_raw.get("call_time") or dpr_raw.get("call_time_hhmm") or "07:00"),
        "first_shot_time": str(dpr_raw.get("first_shot_time") or "08:05"),
        "last_meal_time": str(dpr_raw.get("last_meal_time") or dpr_raw.get("call_time_hhmm") or "07:00"),
        "elapsed_since_meal_min": elapsed_min,
        "meal_penalty_threshold_min": meal_thresh,
        "meal_penalty_triggered": meal_triggered,
        "meal_status": "PENALTY_TRIGGERED" if meal_triggered else "SAFE_UNDER_360_MIN",
        "meal_buffer_min": meal_thresh - elapsed_min,
        "setups_completed": int(dpr_raw.get("setups_completed") or dpr_raw.get("total_setups") or sum(len(s["coverage_setups"]) for s in scene_logs)),
        "total_takes_logged": total_takes,
        "circled_takes_count": circled_count,
        "pages_shot": pages_shot,
        "mean_lined_coverage_pct": mean_cov,
    }

    ss_sha = str(plain_existing.get("dailies_sha256") or _sha256_hex(f"{project_title}:ss:{len(scene_logs)}:{elapsed_min}"))

    return {
        "schema": str(plain_existing.get("schema") or "omni.script_supervisor_dailies.v1"),
        "project_title": project_title,
        "domain_archetype": domain_arch,
        "fps": fps,
        "aspect_ratio": aspect_ratio,
        "camera_mags": camera_mags,
        "scene_logs": scene_logs,
        "dpr": dpr,
        "dailies_sha256": ss_sha,
    }


def synthesize_v223_foley_me_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_foley: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-046 Foley Contact-Frame & International M&E QC state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_arch = str(
        _to_plain(_get_field(bible, "domain_archetype", "architectural_sanctuary"))
        or "architectural_sanctuary"
    ).lower()

    raw_existing = (
        existing_foley
        or _get_field(bible, "master_foley_me", None)
        or _get_field(bible, "master_foley_me_qc", None)
        or _get_field(bible, "foley_me_manifest", None)
        or _get_field(bible, "foley_qc_manifest", None)
        or _get_field(bible, "foley_me", None)
    )
    plain_existing = _to_plain(raw_existing)
    if not isinstance(plain_existing, dict):
        plain_existing = {}

    if not plain_existing or not (plain_existing.get("foley_cues") or plain_existing.get("daw_track_buses") or plain_existing.get("scene_specs") or plain_existing.get("tracks")):
        compiled = _lazy_compile_foley_me(bible)
        if compiled:
            plain_existing = compiled

    scenes = _normalize_scene_list(bible, scenes_payload)
    fps = int(round(float(plain_existing.get("fps") or 24)))
    bleed_threshold_dbfs = float(plain_existing.get("me_bleed_threshold_dbfs") or -60.0)

    domain_foley_verbs = {
        "automotive_robotics": ("Servo Latch Impact", "Carbon Fiber Chassis Click", "Pneumatic Actuator Hiss"),
        "culinary_asmr": ("Ceramic Knife Chop", "Cast-Iron Sizzle Burst", "Glass Pour Resonance"),
        "luxury_fashion": ("Silk Fabric Rustle", "Heel Marble Footstep", "Clasp Metallic Snap"),
        "kinetic_action": ("Boot Concrete Impact", "Jacket Fabric Whip", "Gear Buckle Clink"),
        "tech_hardware": ("Precision Hinge Click", "Anodized Chassis Tap", "Capacitive Thump"),
        "architectural_sanctuary": ("Timber Footstep Soft", "Linen Drape Brush", "Stone Threshold Tap"),
    }.get(domain_arch, ("Hero Footstep Contact", "Prop Handling Transient", "Room Tone Swell"))

    raw_cues = plain_existing.get("foley_cues") or plain_existing.get("cues") or []
    scene_bleed_map: Dict[int, float] = {}
    scene_sync_map: Dict[int, int] = {}
    if not raw_cues and isinstance(plain_existing.get("scene_specs"), list):
        extracted_cues: List[Dict[str, Any]] = []
        for s_spec in plain_existing["scene_specs"]:
            if not isinstance(s_spec, dict):
                continue
            s_i = int(s_spec.get("scene_index") or 1)
            s_bleed = float(s_spec.get("dialogue_bleed_floor_dbfs") if s_spec.get("dialogue_bleed_floor_dbfs") is not None else -72.0)
            s_sync = int(s_spec.get("sync_frame_tolerance_frames") if s_spec.get("sync_frame_tolerance_frames") is not None else 1)
            scene_bleed_map[s_i] = s_bleed
            scene_sync_map[s_i] = s_sync
            for c in s_spec.get("foley_cues") or []:
                if isinstance(c, dict):
                    c_copy = dict(c)
                    c_copy.setdefault("me_bleed_dbfs", s_bleed)
                    c_copy.setdefault("sync_offset_frames", s_sync)
                    extracted_cues.append(c_copy)
        raw_cues = extracted_cues

    foley_cues: List[Dict[str, Any]] = []
    running_sec = 0.0

    if isinstance(raw_cues, list) and raw_cues:
        for idx, item in enumerate(raw_cues):
            if not isinstance(item, dict):
                continue
            s_idx = int(item.get("scene_index") or ((idx % max(1, len(scenes))) + 1))
            c_frame = int(item.get("contact_frame") if item.get("contact_frame") is not None else (idx * 36 + 12))
            c_sec = float(item.get("contact_sec") if item.get("contact_sec") is not None else round(c_frame / max(1, fps), 3))
            bleed = float(item.get("me_bleed_dbfs") if item.get("me_bleed_dbfs") is not None else scene_bleed_map.get(s_idx, -68.5))
            peak_val = item.get("peak_dbfs") if item.get("peak_dbfs") is not None else item.get("peak_level_dbfs")
            foley_cues.append(
                {
                    "cue_id": str(item.get("cue_id") or f"FOL_{idx + 1:03d}"),
                    "scene_index": s_idx,
                    "bus": str(item.get("bus") or ("FX" if "FX" in str(item.get("daw_track_name") or "").upper() else "FOLEY")),
                    "lane": str(item.get("lane") or item.get("surface_material") or ("FOOTSTEPS" if idx % 3 == 0 else ("PROPS" if idx % 3 == 1 else "BG"))),
                    "cue_name": str(item.get("cue_name") or item.get("action_description") or domain_foley_verbs[idx % len(domain_foley_verbs)]),
                    "contact_frame": c_frame,
                    "smpte_tc": str(item.get("smpte_tc") or item.get("smpte_in") or _sec_to_smpte(c_sec, fps)),
                    "sync_offset_frames": int(item.get("sync_offset_frames") if item.get("sync_offset_frames") is not None else scene_sync_map.get(s_idx, 0)),
                    "peak_dbfs": round(float(peak_val if peak_val is not None else -9.4), 1),
                    "me_bleed_dbfs": round(bleed, 1),
                    "me_filled": bool(item.get("me_filled") if item.get("me_filled") is not None else True),
                    "qc_pass": bool(bleed <= bleed_threshold_dbfs),
                }
            )

    if not foley_cues:
        cue_counter = 1
        for idx, sc in enumerate(scenes):
            s_idx = int(sc.get("scene_index") or (idx + 1))
            dur = float(sc.get("duration_seconds") or 6.0)
            start_frame = int(round(running_sec * fps))
            dur_frames = max(24, int(round(dur * fps)))
            running_sec += dur
            seed = _sha256_hex(f"{project_title}:fol:{s_idx}")
            h_val = int(seed[:2], 16)

            offsets = [
                (0.18, "FOLEY", "FOOTSTEPS", domain_foley_verbs[0], -11.2),
                (0.52, "FOLEY", "PROPS", domain_foley_verbs[1], -7.8),
                (0.78, "FX", "PROPS", domain_foley_verbs[2], -13.5),
            ]
            for j, (frac, bus, lane, label, peak) in enumerate(offsets):
                c_frame = start_frame + int(round(dur_frames * frac))
                bleed = round(-69.5 + ((h_val + j * 3) % 7) * 1.1, 1)
                foley_cues.append(
                    {
                        "cue_id": f"FOL_{cue_counter:03d}",
                        "scene_index": s_idx,
                        "bus": bus,
                        "lane": lane,
                        "cue_name": f"SC{s_idx:02d} {label}",
                        "contact_frame": c_frame,
                        "smpte_tc": _sec_to_smpte(c_frame / max(1, fps), fps),
                        "sync_offset_frames": 0 if (h_val + j) % 5 != 0 else 1,
                        "peak_dbfs": round(peak + (j * 0.4), 1),
                        "me_bleed_dbfs": bleed,
                        "me_filled": True,
                        "qc_pass": bleed <= bleed_threshold_dbfs,
                    }
                )
                cue_counter += 1

    total_frames = max(
        int(round(sum(float(sc.get("duration_seconds") or 6.0) for sc in scenes) * fps)),
        max((int(c["contact_frame"]) + 12 for c in foley_cues), default=144),
    )

    worst_bleed = round(max((float(c["me_bleed_dbfs"]) for c in foley_cues), default=-68.0), 1)
    max_sync_offset = max((abs(int(c["sync_offset_frames"])) for c in foley_cues), default=0)

    raw_buses = plain_existing.get("daw_track_buses") or plain_existing.get("track_buses") or plain_existing.get("tracks") or []
    daw_track_buses: List[Dict[str, Any]] = []
    if isinstance(raw_buses, list) and raw_buses:
        for b in raw_buses:
            if not isinstance(b, dict):
                continue
            bus_id = str(b.get("bus_id") or b.get("stem_group") or "FOLEY")
            included = b.get("included_in_me")
            default_routing = "MUTED_IN_ME_PRINT" if (included is False or bus_id == "DIA") else "ROUTED_TO_ME_PRINT"
            daw_track_buses.append(
                {
                    "bus_id": bus_id,
                    "track_role": str(b.get("track_role") or b.get("track_name") or "Sync Foley Stem"),
                    "channel_layout": str(b.get("channel_layout") or b.get("channel_format") or "5.1.4 Atmos"),
                    "integrated_lufs": round(float(b.get("integrated_lufs") if b.get("integrated_lufs") is not None else (-24.0 + float(b.get("bus_trim_db") or 0.0))), 1),
                    "true_peak_dbtp": round(float(b.get("true_peak_dbtp") if b.get("true_peak_dbtp") is not None else -1.8), 1),
                    "me_routing": str(b.get("me_routing") or default_routing),
                    "dia_bleed_dbfs": round(float(b.get("dia_bleed_dbfs") if b.get("dia_bleed_dbfs") is not None else (0.0 if bus_id == "DIA" else worst_bleed)), 1),
                    "qc_status": str(b.get("qc_status") or ("ISOLATED" if bus_id == "DIA" else ("PASS" if worst_bleed <= bleed_threshold_dbfs else "BLEED_FAIL"))),
                }
            )

    if not daw_track_buses:
        daw_track_buses = [
            {
                "bus_id": "DIA",
                "track_role": "Production Dialogue & Narration (Muted in M&E)",
                "channel_layout": "Mono / LCR",
                "integrated_lufs": -24.0,
                "true_peak_dbtp": -2.4,
                "me_routing": "MUTED_IN_ME_PRINT",
                "dia_bleed_dbfs": 0.0,
                "qc_status": "ISOLATED",
            },
            {
                "bus_id": "FOLEY",
                "track_role": "Contact-Frame Feet, Cloth & Prop Foley",
                "channel_layout": "5.1 Bed + Sync Mono",
                "integrated_lufs": -27.2,
                "true_peak_dbtp": -3.1,
                "me_routing": "FILLED_IN_ME_PRINT",
                "dia_bleed_dbfs": -74.0,
                "qc_status": "PASS",
            },
            {
                "bus_id": "FX",
                "track_role": "Hard Effects & Kinetic Design Stems",
                "channel_layout": "5.1.4 Atmos",
                "integrated_lufs": -23.5,
                "true_peak_dbtp": -1.6,
                "me_routing": "ROUTED_TO_ME_PRINT",
                "dia_bleed_dbfs": -72.5,
                "qc_status": "PASS",
            },
            {
                "bus_id": "BG",
                "track_role": "Continuous Room Tone & Atmosphere Beds",
                "channel_layout": "5.1.4 Ambience",
                "integrated_lufs": -36.8,
                "true_peak_dbtp": -14.2,
                "me_routing": "ROUTED_TO_ME_PRINT",
                "dia_bleed_dbfs": -71.0,
                "qc_status": "PASS",
            },
            {
                "bus_id": "MUS",
                "track_role": "Lyria Stereo/Surround Score Stems",
                "channel_layout": "5.1 Music",
                "integrated_lufs": -22.8,
                "true_peak_dbtp": -2.0,
                "me_routing": "ROUTED_TO_ME_PRINT",
                "dia_bleed_dbfs": -80.0,
                "qc_status": "PASS",
            },
            {
                "bus_id": "M&E_PRINT",
                "track_role": "International Fully-Filled M&E Delivery Print",
                "channel_layout": "5.1.4 + 2.0 LoRo",
                "integrated_lufs": -24.0,
                "true_peak_dbtp": -1.2,
                "me_routing": "MASTER_ME_OUTPUT",
                "dia_bleed_dbfs": worst_bleed,
                "qc_status": "PASS" if worst_bleed <= bleed_threshold_dbfs else "BLEED_FAIL",
            },
        ]

    me_qc_passed = bool(
        plain_existing.get("me_qc_passed")
        if plain_existing.get("me_qc_passed") is not None
        else (
            plain_existing.get("me_gate_passed")
            if plain_existing.get("me_gate_passed") is not None
            else (worst_bleed <= bleed_threshold_dbfs)
        )
    )
    foley_sha = str(plain_existing.get("foley_me_sha256") or _sha256_hex(f"{project_title}:fm:{len(foley_cues)}:{worst_bleed}"))

    return {
        "schema": str(plain_existing.get("schema") or "omni.foley_me_qc.v1"),
        "project_title": project_title,
        "domain_archetype": domain_arch,
        "fps": fps,
        "total_frames": total_frames,
        "me_bleed_threshold_dbfs": bleed_threshold_dbfs,
        "worst_me_bleed_dbfs": worst_bleed,
        "max_sync_offset_frames": max_sync_offset,
        "me_qc_passed": me_qc_passed,
        "foley_cues": foley_cues,
        "daw_track_buses": daw_track_buses,
        "foley_me_sha256": foley_sha,
    }


def build_v223_hud_css() -> str:
    """Returns Dark-Room Cinema WCAG 2.2 AA CSS for v2.23.0 HUDs."""
    return """
    /* v2.23.0 Script Supervisor & Dailies Ledger (PM-FEAT-045) + Foley & M&E QC (PM-FEAT-046) */
    #v223ScriptSupervisorModal,
    #v223FoleyMeModal {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(7, 8, 11, 0.92);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      z-index: 10095;
      align-items: center;
      justify-content: center;
      padding: 20px;
    }
    .v223-modal-card {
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
    .v223-modal-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 14px 20px;
      background: #141722;
      border-bottom: 1px solid #334155;
    }
    .v223-modal-title {
      margin: 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 16px;
      font-weight: 700;
      color: #F8FAFC;
    }
    .v223-modal-sub {
      display: block;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      color: #7DD3FC;
      margin-top: 2px;
    }
    .v223-close-btn {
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
    .v223-close-btn:hover,
    .v223-close-btn:focus-visible {
      background: #DC2626;
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    .v223-modal-body {
      padding: 18px 20px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }
    .v223-kpi-row {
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
    .v223-badge-group {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .v223-badge {
      display: inline-block;
      padding: 4px 9px;
      border-radius: 4px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      font-weight: 700;
    }
    .v223-badge-pass {
      background: #064E3B;
      color: #A7F3D0;
      border: 1px solid #10B981;
    }
    .v223-badge-warn {
      background: #451A03;
      color: #FDE68A;
      border: 1px solid #F59E0B;
    }
    .v223-badge-fail {
      background: #7F1D1D;
      color: #FECACA;
      border: 1px solid #EF4444;
    }
    .v223-badge-info {
      background: #0C4A6E;
      color: #BAE6FD;
      border: 1px solid #38BDF8;
    }
    .v223-code {
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      color: #FDE047;
    }
    .v223-sub {
      font-size: 11.5px;
      color: #E2E8F0;
    }
    .v223-section-title {
      margin: 4px 0 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 13px;
      font-weight: 700;
      color: #BAE6FD;
    }
    .v223-svg-frame {
      background: #05070B;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .v223-svg-frame svg {
      width: 100%;
      height: auto;
      display: block;
      border-radius: 4px;
    }
    .v223-controls-bar {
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
    .v223-ctrl-group {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
    }
    .v223-select {
      min-height: 44px;
      background: #141722;
      color: #F8FAFC;
      border: 1px solid #475569;
      border-radius: 5px;
      padding: 6px 10px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
    }
    .v223-toggle-btn,
    .v223-take-btn {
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
    .v223-toggle-btn[aria-pressed="true"] {
      background: #0C4A6E;
      border-color: #38BDF8;
      color: #E0F2FE;
    }
    .v223-take-btn[aria-pressed="true"],
    .v223-take-btn.circled {
      background: #064E3B;
      border-color: #10B981;
      color: #A7F3D0;
    }
    .v223-ss-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
      gap: 12px;
    }
    .v223-ss-card {
      background: #141722;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px 14px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .v223-ss-card-head {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 8px;
    }
    .v223-take-row {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      align-items: center;
    }
    .v223-note-box {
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
    .v223-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
    }
    .v223-table th,
    .v223-table td {
      border: 1px solid #334155;
      padding: 8px 10px;
      text-align: left;
      vertical-align: top;
    }
    .v223-table th {
      background: #1E293B;
      color: #F8FAFC;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
    }
    .v223-row-muted {
      opacity: 0.45;
    }
    .v223-actions-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: flex-end;
      align-items: center;
    }
    .v223-dl-btn {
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
    .v223-dl-btn:hover {
      background: #0284C7;
    }
    .v223-select:focus-visible,
    .v223-toggle-btn:focus-visible,
    .v223-take-btn:focus-visible,
    .v223-dl-btn:focus-visible {
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    @media (prefers-reduced-motion: reduce) {
      #v223ScriptSupervisorModal *,
      #v223FoleyMeModal * {
        transition: none !important;
      }
    }
    """


def build_v223_hud_html(
    bible: Any,
    scenes_data: Any = None,
    ss_state: Optional[Dict[str, Any]] = None,
    fm_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds HTML modal markup for #v223ScriptSupervisorModal and #v223FoleyMeModal."""
    if ss_state is None:
        ss_state = synthesize_v223_script_supervisor_state(bible, scenes_payload=scenes_data)
    if fm_state is None:
        fm_state = synthesize_v223_foley_me_state(bible, scenes_payload=scenes_data)

    dpr = ss_state.get("dpr") or {}
    elapsed_min = int(dpr.get("elapsed_since_meal_min", 300))
    meal_thresh = int(dpr.get("meal_penalty_threshold_min", 360))
    meal_trig = bool(dpr.get("meal_penalty_triggered", elapsed_min > meal_thresh))
    meal_cls = "v223-badge-fail" if meal_trig else "v223-badge-pass"
    meal_lbl = (
        f"DPR Meal Penalty: TRIGGERED ({elapsed_min}/{meal_thresh} min)"
        if meal_trig
        else f"DPR Meal Penalty: SAFE ({elapsed_min} <= {meal_thresh} min)"
    )

    ss_scene_opts = '<option value="all">All Scenes (Overview)</option>\n' + "\n".join(
        f'<option value="{int(s["scene_index"])}">SC{int(s["scene_index"]):02d} — {html_escape(str(s["scene_title"]))} ({html_escape(str(s["slate_id"]))})</option>'
        for s in (ss_state.get("scene_logs") or [])
    )

    ss_cards: List[str] = []
    for log in ss_state.get("scene_logs") or []:
        s_idx = int(log.get("scene_index", 1))
        circled = int(log.get("circled_take", 1))
        take_btns = "\n".join(
            f'<button type="button" class="v223-take-btn{" circled" if int(t) == circled else ""}" '
            f'data-scene-index="{s_idx}" data-take="{int(t)}" '
            f'aria-pressed="{"true" if int(t) == circled else "false"}" '
            f'onclick="selectV223CircledTake({s_idx}, {int(t)})">'
            f'{"★ " if int(t) == circled else ""}T{int(t)}</button>'
            for t in (log.get("takes") or [1, 2, 3])
        )
        cov_pct = float(log.get("lined_coverage_pct", 100.0))
        cov_cls = "v223-badge-pass" if cov_pct >= 95.0 else "v223-badge-warn"
        setups_txt = " · ".join(str(x) for x in (log.get("coverage_setups") or ["WS", "MS", "CU"]))
        ss_cards.append(
            f"""<article class="v223-ss-card" data-ss-scene="{s_idx}">
              <div class="v223-ss-card-head">
                <div>
                  <strong class="v223-code">SC{s_idx:02d} · {html_escape(str(log.get("slate_id", "")))}</strong>
                  <div class="v223-sub">{html_escape(str(log.get("scene_title", "")))}</div>
                </div>
                <span class="v223-badge {cov_cls}">Lined {cov_pct:.0f}%</span>
              </div>
              <div class="v223-badge-group">
                <span class="v223-badge v223-badge-info">Cam {html_escape(str(log.get("camera_roll", "")))}</span>
                <span class="v223-badge v223-badge-info">Snd {html_escape(str(log.get("sound_roll", "")))}</span>
                <span class="v223-badge v223-badge-pass">{html_escape(str(log.get("c2c_proxy_status", "C2C_SYNCED")))}</span>
              </div>
              <div class="v223-sub"><code class="v223-code">{html_escape(str(log.get("smpte_in", "")))} &rarr; {html_escape(str(log.get("smpte_out", "")))}</code> · Setups: {html_escape(setups_txt)} · Dir: {html_escape(str(log.get("screen_direction", "L->R")))}</div>
              <div class="v223-take-row" role="group" aria-label="Circled Take Selector for Scene {s_idx}">
                <span class="v223-sub"><strong>Circled Take:</strong></span>
                {take_btns}
              </div>
              <p class="v223-note-box">{html_escape(str(log.get("continuity_note", "")))}<br><span>{html_escape(str(log.get("facing_page_lines", "")))}</span></p>
            </article>"""
        )
    ss_cards_html = "\n".join(ss_cards)

    fm_bleed = float(fm_state.get("worst_me_bleed_dbfs", -68.0))
    fm_thresh = float(fm_state.get("me_bleed_threshold_dbfs", -60.0))
    fm_pass = bool(fm_state.get("me_qc_passed", fm_bleed <= fm_thresh))
    fm_gate_cls = "v223-badge-pass" if fm_pass else "v223-badge-fail"
    fm_gate_lbl = (
        f"M&E Bleed QC: PASS ({fm_bleed:.1f} <= {fm_thresh:.1f} dBFS)"
        if fm_pass
        else f"M&E Bleed QC: FAIL ({fm_bleed:.1f} > {fm_thresh:.1f} dBFS)"
    )

    fm_scene_opts = '<option value="all">All Scenes (Full Timeline)</option>\n' + "\n".join(
        f'<option value="{int(s["scene_index"])}">SC{int(s["scene_index"]):02d} — {html_escape(str(s["scene_title"]))}</option>'
        for s in (ss_state.get("scene_logs") or [])
    )

    bus_rows: List[str] = []
    for b in fm_state.get("daw_track_buses") or []:
        bid = str(b.get("bus_id", "FOLEY"))
        qc_st = str(b.get("qc_status", "PASS"))
        qc_cls = "v223-badge-pass" if qc_st == "PASS" else ("v223-badge-info" if qc_st == "ISOLATED" else "v223-badge-fail")
        row_cls = "v223-row-muted" if bid == "DIA" else ""
        bus_rows.append(
            f'<tr class="{row_cls}" data-bus-id="{html_escape(bid)}">'
            f'<td><strong class="v223-code">{html_escape(bid)}</strong></td>'
            f'<td>{html_escape(str(b.get("track_role", "")))}</td>'
            f'<td><code class="v223-code">{html_escape(str(b.get("channel_layout", "")))}</code></td>'
            f'<td><code class="v223-code">{float(b.get("integrated_lufs", -24.0)):.1f} LUFS</code></td>'
            f'<td><code class="v223-code">{float(b.get("true_peak_dbtp", -1.5)):.1f} dBTP</code></td>'
            f'<td><code class="v223-code">{html_escape(str(b.get("me_routing", "")))} ({float(b.get("dia_bleed_dbfs", -70.0)):.1f} dBFS)</code></td>'
            f'<td><span class="v223-badge {qc_cls}">{html_escape(qc_st)}</span></td>'
            "</tr>"
        )
    daw_tbody_html = "\n".join(bus_rows)

    return f"""
<!-- v2.23.0 PM-FEAT-045: Script Supervisor, Lined Script & C2C Dailies Ledger HUD -->
<div id="v223ScriptSupervisorModal" role="dialog" aria-modal="true" aria-labelledby="v223ScriptSupervisorTitle" tabindex="-1">
  <div class="v223-modal-card">
    <div class="v223-modal-header">
      <div>
        <h2 id="v223ScriptSupervisorTitle" class="v223-modal-title">Script Supervisor, Lined Script &amp; C2C Dailies Ledger</h2>
        <span class="v223-modal-sub">{html_escape(str(ss_state["project_title"]))} · {int(ss_state["fps"])}fps · Call {html_escape(str(dpr.get("call_time", "07:00")))} · Pages {html_escape(str(dpr.get("pages_shot", "1 4/8")))} [^]</span>
      </div>
      <button type="button" class="v223-close-btn" id="v223ScriptSupervisorCloseBtn" onclick="toggleV223ScriptSupervisorHUD(false)" aria-label="Close Script Supervisor and Dailies Ledger HUD">Close [Esc]</button>
    </div>
    <div class="v223-modal-body">
      <div class="v223-kpi-row">
        <div class="v223-badge-group">
          <span class="v223-badge {meal_cls}" id="v223-dpr-meal-badge">{meal_lbl}</span>
          <span class="v223-badge v223-badge-info" id="v223-ss-circled-badge">Circled Takes: {int(dpr.get("circled_takes_count", 0))}/{int(dpr.get("total_takes_logged", 0))}</span>
          <span class="v223-badge v223-badge-pass" id="v223-ss-cov-badge">Lined Coverage: {float(dpr.get("mean_lined_coverage_pct", 100.0)):.1f}%</span>
          <span class="v223-badge v223-badge-info">Setups: {int(dpr.get("setups_completed", 0))} · Pages: {html_escape(str(dpr.get("pages_shot", "1 0/8")))}</span>
        </div>
        <span class="v223-sub">SHA-256: <strong class="v223-code">{html_escape(str(ss_state["dailies_sha256"])[:14])}</strong></span>
      </div>

      <h3 class="v223-section-title">Camera Mag Fill Gauge, C2C Proxy Sync &amp; Lined-Script Coverage</h3>
      <div class="v223-svg-frame">
        <div class="v223-controls-bar">
          <div class="v223-ctrl-group">
            <label for="v223-ss-scene-select" class="v223-sub"><strong>Highlight Scene:</strong></label>
            <select id="v223-ss-scene-select" class="v223-select" onchange="renderV223ScriptSupervisorSvg()">
              {ss_scene_opts}
            </select>
          </div>
          <span class="v223-code" id="v223-ss-readout" aria-live="polite">DPR Day {int(dpr.get("shoot_day", 1))} · {len(ss_state.get("camera_mags") or [])} Mags C2C Verified · Meal Buffer {int(dpr.get("meal_buffer_min", 50))} min</span>
        </div>
        <svg id="v223-script-supervisor-svg" viewBox="0 0 920 290" role="img" aria-label="Camera Mag Fill Gauges and Lined-Script Coverage Bars"></svg>
      </div>

      <h3 class="v223-section-title">Per-Scene Circled-Take Selector &amp; Continuity Log Cards</h3>
      <div class="v223-ss-grid" id="v223-ss-cards-grid">
        {ss_cards_html}
      </div>

      <div class="v223-actions-row">
        <button type="button" class="v223-dl-btn" id="btn-dl-v223-dailies-json" onclick="downloadV223DailiesC2CJSON()">⤓ dailies_c2c_manifest.json</button>
        <button type="button" class="v223-dl-btn" id="btn-dl-v223-cam-sound-csv" onclick="downloadV223CameraSoundCSV()">⤓ camera_sound_report.csv</button>
        <button type="button" class="v223-dl-btn" id="btn-dl-v223-facing-md" onclick="downloadV223FacingPagesMD()">⤓ script_supervisor_facing_pages.md</button>
        <button type="button" class="v223-dl-btn" id="btn-dl-v223-dpr-md" onclick="downloadV223DailyProgressReportMD()">⤓ daily_progress_report.md</button>
      </div>
    </div>
  </div>
</div>

<!-- v2.23.0 PM-FEAT-046: Foley Contact-Frame Sync & International M&E Stem QC HUD -->
<div id="v223FoleyMeModal" role="dialog" aria-modal="true" aria-labelledby="v223FoleyMeTitle" tabindex="-1">
  <div class="v223-modal-card">
    <div class="v223-modal-header">
      <div>
        <h2 id="v223FoleyMeTitle" class="v223-modal-title">Foley Contact-Frame Sync &amp; International M&amp;E Stem QC</h2>
        <span class="v223-modal-sub">{html_escape(str(fm_state["project_title"]))} · {int(fm_state["fps"])}fps · {int(fm_state["total_frames"])} frames · Bleed Gate &le; {fm_thresh:.1f} dBFS [&amp;]</span>
      </div>
      <button type="button" class="v223-close-btn" id="v223FoleyMeCloseBtn" onclick="toggleV223FoleyMeHUD(false)" aria-label="Close Foley Contact-Frame and International M&amp;E QC HUD">Close [Esc]</button>
    </div>
    <div class="v223-modal-body">
      <div class="v223-kpi-row">
        <div class="v223-badge-group">
          <span class="v223-badge {fm_gate_cls}" id="v223-me-qc-badge">{fm_gate_lbl}</span>
          <span class="v223-badge v223-badge-info" id="v223-foley-cue-badge">Sync Cues: {len(fm_state.get("foley_cues") or [])} (Max &Delta; {int(fm_state.get("max_sync_offset_frames", 0))}f)</span>
          <span class="v223-badge v223-badge-pass" id="v223-me-mode-badge">Monitor: M&amp;E SOLO (DIA MUTED)</span>
        </div>
        <span class="v223-sub">SHA-256: <strong class="v223-code">{html_escape(str(fm_state["foley_me_sha256"])[:14])}</strong></span>
      </div>

      <h3 class="v223-section-title">Frame-Accurate Foley Transient Timeline Strip &amp; M&amp;E Bleed-Floor Meter (-60.0 dBFS Gate)</h3>
      <div class="v223-svg-frame">
        <div class="v223-controls-bar">
          <div class="v223-ctrl-group">
            <button type="button" id="v223-me-solo-btn" class="v223-toggle-btn" aria-pressed="true" onclick="toggleV223MeSoloMode()">M&amp;E Solo / DIA-Check: M&amp;E SOLO</button>
            <label for="v223-foley-scene-select" class="v223-sub"><strong>Scene Filter:</strong></label>
            <select id="v223-foley-scene-select" class="v223-select" onchange="renderV223FoleyMeSvg()">
              {fm_scene_opts}
            </select>
          </div>
          <span class="v223-code" id="v223-foley-readout" aria-live="polite">M&amp;E Solo Active · Bleed Floor {fm_bleed:.1f} dBFS vs {fm_thresh:.1f} dBFS Threshold</span>
        </div>
        <svg id="v223-foley-me-svg" viewBox="0 0 920 310" role="img" aria-label="Frame-Accurate Foley Transient Timeline Strip and M&amp;E Bleed-Floor Meter with -60.0 dBFS Threshold"></svg>
      </div>

      <h3 class="v223-section-title">DAW Track Bus Routing &amp; International M&amp;E QC Matrix</h3>
      <table class="v223-table" aria-label="DAW Track Bus Routing and M&E QC Table">
        <thead>
          <tr>
            <th>Bus</th>
            <th>Track Role</th>
            <th>Format</th>
            <th>Integrated</th>
            <th>True Peak</th>
            <th>M&amp;E Routing / Bleed</th>
            <th>QC</th>
          </tr>
        </thead>
        <tbody id="v223-daw-bus-tbody">
          {daw_tbody_html}
        </tbody>
      </table>

      <div class="v223-actions-row">
        <button type="button" class="v223-dl-btn" id="btn-dl-v223-foley-json" onclick="downloadV223FoleyMeJSON()">⤓ foley_me_manifest.json</button>
        <button type="button" class="v223-dl-btn" id="btn-dl-v223-foley-cue-csv" onclick="downloadV223FoleyCueCSV()">⤓ foley_cue_sheet.csv</button>
        <button type="button" class="v223-dl-btn" id="btn-dl-v223-daw-csv" onclick="downloadV223DawTrackCSV()">⤓ daw_track_sheet.csv</button>
        <button type="button" class="v223-dl-btn" id="btn-dl-v223-me-qc-md" onclick="downloadV223MeQcReportMD()">⤓ me_international_qc_report.md</button>
      </div>
    </div>
  </div>
</div>
"""


def build_v223_hud_js(
    bible: Any,
    scenes_data: Any = None,
    ss_state: Optional[Dict[str, Any]] = None,
    fm_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds interactive JS state, SVG renderers, focus trap, and downloads for v2.23.0 HUDs."""
    if ss_state is None:
        ss_state = synthesize_v223_script_supervisor_state(bible, scenes_payload=scenes_data)
    if fm_state is None:
        fm_state = synthesize_v223_foley_me_state(bible, scenes_payload=scenes_data)

    ss_json = _escape_json_for_script(ss_state)
    fm_json = _escape_json_for_script(fm_state)

    js_template = """
    // v2.23.0 Script Supervisor (PM-FEAT-045) & Foley Contact-Frame / M&E QC (PM-FEAT-046)
    const V223_SCRIPT_SUPERVISOR_STATE = __SS_JSON__;
    const V223_FOLEY_ME_STATE = __FM_JSON__;
    window.V223_SCRIPT_SUPERVISOR_STATE = V223_SCRIPT_SUPERVISOR_STATE;
    window.V223_FOLEY_ME_STATE = V223_FOLEY_ME_STATE;

    let v223ScriptSupervisorOpen = false;
    window.v223ScriptSupervisorOpen = false;
    let lastV223SSOpener = null;

    let v223FoleyMeOpen = false;
    window.v223FoleyMeOpen = false;
    let lastV223FMOpener = null;
    let _v223MeSoloMode = true;
    let _v223Initialized = false;

    const _v223CmdSS = { id: 'scriptsupervisor', name: 'Script Supervisor, Lined Script & C2C Dailies Ledger', dept: 'Prep', key: '^', fn: 'toggleV223ScriptSupervisorHUD' };
    const _v223CmdFM = { id: 'foleyme', name: 'Foley Contact-Frame & International M&E QC', dept: 'Audio', key: '&', fn: 'toggleV223FoleyMeHUD' };
    if (typeof window.registerHudCommand === 'function') {
      window.registerHudCommand(_v223CmdSS);
      window.registerHudCommand(_v223CmdFM);
    } else if (typeof V216_HUD_COMMANDS !== 'undefined' && Array.isArray(V216_HUD_COMMANDS)) {
      if (!V216_HUD_COMMANDS.some((c) => c.id === 'scriptsupervisor')) V216_HUD_COMMANDS.push(_v223CmdSS);
      if (!V216_HUD_COMMANDS.some((c) => c.id === 'foleyme')) V216_HUD_COMMANDS.push(_v223CmdFM);
    }

    function _v223ShowToast(msg, type) {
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

    function _v223DownloadBlob(content, mime, filename, toastMsg) {
      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      _v223ShowToast(toastMsg);
    }

    function _v223SvgEl(tag, attrs) {
      const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
      Object.keys(attrs || {}).forEach((k) => el.setAttribute(k, String(attrs[k])));
      return el;
    }

    function _v223TrapFocus(modal, onEscape) {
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

    window.selectV223CircledTake = function(sceneIdx, takeNum) {
      const logs = V223_SCRIPT_SUPERVISOR_STATE.scene_logs || [];
      const row = logs.find((s) => Number(s.scene_index) === Number(sceneIdx));
      if (!row) return;
      row.circled_take = Number(takeNum);
      document.querySelectorAll('#v223-ss-cards-grid .v223-take-btn[data-scene-index="' + Number(sceneIdx) + '"]').forEach((btn) => {
        const t = Number(btn.getAttribute('data-take'));
        const isCirc = t === Number(takeNum);
        btn.classList.toggle('circled', isCirc);
        btn.setAttribute('aria-pressed', isCirc ? 'true' : 'false');
        btn.textContent = (isCirc ? '★ ' : '') + 'T' + String(t);
      });
      const selEl = document.getElementById('v223-ss-scene-select');
      if (selEl) selEl.value = String(sceneIdx);
      window.renderV223ScriptSupervisorSvg();
      _v223ShowToast('SC' + String(sceneIdx).padStart(2, '0') + ' circled take updated to T' + String(takeNum));
    };

    window.renderV223ScriptSupervisorSvg = function() {
      const svg = document.getElementById('v223-script-supervisor-svg');
      const selEl = document.getElementById('v223-ss-scene-select');
      const readoutEl = document.getElementById('v223-ss-readout');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const W = 920;
      const H = 290;
      svg.appendChild(_v223SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      const mags = V223_SCRIPT_SUPERVISOR_STATE.camera_mags || [];
      const logs = V223_SCRIPT_SUPERVISOR_STATE.scene_logs || [];
      const dpr = V223_SCRIPT_SUPERVISOR_STATE.dpr || {};
      const activeScene = selEl && selEl.value !== 'all' ? Number(selEl.value) : null;

      // Left Panel: Camera Mag Fill Gauges
      svg.appendChild(_v223SvgEl('rect', { x: 14, y: 14, width: 390, height: 244, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const leftHdr = _v223SvgEl('text', { x: 26, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      leftHdr.textContent = 'CAMERA & SOUND MAG FILL GAUGE (C2C)';
      svg.appendChild(leftHdr);

      mags.slice(0, 4).forEach((mag, idx) => {
        const y = 50 + idx * 52;
        const pct = Math.max(0, Math.min(100, Number(mag.fill_pct || 0)));
        const barW = 240;
        const fillW = (pct / 100) * barW;
        const barCol = pct >= 85 ? '#F59E0B' : (mag.camera_unit === 'SOUND' ? '#A78BFA' : '#38BDF8');

        const lbl = _v223SvgEl('text', { x: 26, y: y + 14, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
        lbl.textContent = String(mag.camera_unit || 'CAM') + ' · ' + String(mag.mag_id || 'A001');
        svg.appendChild(lbl);

        const sub = _v223SvgEl('text', { x: 26, y: y + 32, fill: '#94A3B8', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9 });
        sub.textContent = Number(mag.used_gb || 0).toFixed(0) + '/' + Number(mag.capacity_gb || 2000).toFixed(0) + ' GB · ' + String(mag.c2c_sync_status || 'C2C_VERIFIED');
        svg.appendChild(sub);

        svg.appendChild(_v223SvgEl('rect', { x: 150, y: y + 4, width: barW, height: 18, rx: 4, fill: '#141722', stroke: '#334155', 'stroke-width': 1 }));
        svg.appendChild(_v223SvgEl('rect', { x: 150, y: y + 4, width: Math.max(4, fillW).toFixed(1), height: 18, rx: 4, fill: barCol, 'fill-opacity': '0.88' }));

        const pctTxt = _v223SvgEl('text', { x: 150 + barW - 6, y: y + 16.5, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'text-anchor': 'end', 'font-weight': 700 });
        pctTxt.textContent = pct.toFixed(1) + '%';
        svg.appendChild(pctTxt);
      });

      // DPR Meal Penalty Meter at bottom of left panel
      const elapsed = Number(dpr.elapsed_since_meal_min || 300);
      const thresh = Number(dpr.meal_penalty_threshold_min || 360);
      const mealSafe = elapsed <= thresh;
      svg.appendChild(_v223SvgEl('rect', { x: 26, y: 212, width: 366, height: 34, rx: 4, fill: mealSafe ? '#064E3B' : '#7F1D1D', stroke: mealSafe ? '#10B981' : '#EF4444', 'stroke-width': 1.2 }));
      const mealTxt = _v223SvgEl('text', { x: 209, y: 233, fill: mealSafe ? '#A7F3D0' : '#FECACA', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'text-anchor': 'middle', 'font-weight': 700 });
      mealTxt.textContent = 'MEAL PENALTY GATE: ' + elapsed + ' / ' + thresh + ' MIN (' + (mealSafe ? 'SAFE' : 'TRIGGERED') + ')';
      svg.appendChild(mealTxt);

      // Right Panel: Lined-Script Coverage Bars
      svg.appendChild(_v223SvgEl('rect', { x: 420, y: 14, width: 486, height: 244, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const rightHdr = _v223SvgEl('text', { x: 434, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      rightHdr.textContent = 'LINED-SCRIPT COVERAGE & CIRCLED TAKES';
      svg.appendChild(rightHdr);

      const visLogs = logs.slice(0, 6);
      const rowH = Math.min(34, Math.floor(200 / Math.max(1, visLogs.length)));
      visLogs.forEach((sc, idx) => {
        const y = 48 + idx * rowH;
        const cov = Math.max(0, Math.min(100, Number(sc.lined_coverage_pct || 100)));
        const isSel = activeScene !== null && Number(sc.scene_index) === activeScene;
        const trackW = 240;
        const fillW = (cov / 100) * trackW;
        const barCol = cov >= 95 ? '#10B981' : '#F59E0B';

        if (isSel) {
          svg.appendChild(_v223SvgEl('rect', { x: 428, y: y - 2, width: 470, height: rowH - 4, rx: 4, fill: '#0C4A6E', 'fill-opacity': '0.35', stroke: '#38BDF8', 'stroke-width': 1 }));
        }
        const sLbl = _v223SvgEl('text', { x: 436, y: y + 16, fill: isSel ? '#FDE047' : '#E2E8F0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
        sLbl.textContent = 'SC' + String(sc.scene_index).padStart(2, '0') + ' (' + String(sc.slate_id || '') + ')';
        svg.appendChild(sLbl);

        svg.appendChild(_v223SvgEl('rect', { x: 560, y: y + 4, width: trackW, height: 16, rx: 4, fill: '#141722', stroke: '#334155', 'stroke-width': 1 }));
        svg.appendChild(_v223SvgEl('rect', { x: 560, y: y + 4, width: Math.max(4, fillW).toFixed(1), height: 16, rx: 4, fill: barCol, 'fill-opacity': '0.88' }));

        const infoTxt = _v223SvgEl('text', { x: 810, y: y + 16, fill: '#A7F3D0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10, 'font-weight': 700 });
        infoTxt.textContent = cov.toFixed(0) + '% · ★T' + String(sc.circled_take || 1);
        svg.appendChild(infoTxt);
      });

      if (readoutEl) {
        const selLog = activeScene !== null ? logs.find((s) => Number(s.scene_index) === activeScene) : null;
        readoutEl.textContent = selLog
          ? ('SC' + String(selLog.scene_index).padStart(2, '0') + ' · Slate ' + selLog.slate_id + ' · Roll ' + selLog.camera_roll + ' · Circled ★T' + selLog.circled_take + ' · Lined ' + Number(selLog.lined_coverage_pct || 100).toFixed(0) + '%')
          : ('DPR Day ' + Number(dpr.shoot_day || 1) + ' · ' + mags.length + ' Mags C2C Verified · Meal ' + elapsed + '/' + thresh + ' min (' + (mealSafe ? 'SAFE' : 'PENALTY') + ')');
      }

      const leg = _v223SvgEl('text', { x: 18, y: 278, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5 });
      leg.textContent = 'Left: Codex/CFast Mag Capacity & 360-Min Meal Penalty Gate · Right: Lined-Script Coverage % & Circled Hero Take';
      svg.appendChild(leg);
    };

    window.toggleV223MeSoloMode = function() {
      _v223MeSoloMode = !_v223MeSoloMode;
      const btn = document.getElementById('v223-me-solo-btn');
      const badge = document.getElementById('v223-me-mode-badge');
      if (btn) {
        btn.setAttribute('aria-pressed', _v223MeSoloMode ? 'true' : 'false');
        btn.textContent = _v223MeSoloMode ? 'M&E Solo / DIA-Check: M&E SOLO' : 'M&E Solo / DIA-Check: DIA-CHECK';
      }
      if (badge) {
        badge.textContent = _v223MeSoloMode ? 'Monitor: M&E SOLO (DIA MUTED)' : 'Monitor: DIA-CHECK (FULL MIX)';
        badge.className = 'v223-badge ' + (_v223MeSoloMode ? 'v223-badge-pass' : 'v223-badge-warn');
      }
      const diaRow = document.querySelector('#v223-daw-bus-tbody tr[data-bus-id="DIA"]');
      if (diaRow) diaRow.classList.toggle('v223-row-muted', _v223MeSoloMode);
      window.renderV223FoleyMeSvg();
      _v223ShowToast(_v223MeSoloMode ? 'M&E Solo Mode: DIA muted, checking <= -60.0 dBFS bleed floor' : 'DIA-Check Mode: Production Dialogue overlay active');
    };

    window.renderV223FoleyMeSvg = function() {
      const svg = document.getElementById('v223-foley-me-svg');
      const selEl = document.getElementById('v223-foley-scene-select');
      const readoutEl = document.getElementById('v223-foley-readout');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const W = 920;
      const H = 310;
      svg.appendChild(_v223SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      const cuesAll = V223_FOLEY_ME_STATE.foley_cues || [];
      const sceneFilter = selEl && selEl.value !== 'all' ? Number(selEl.value) : null;
      const cues = sceneFilter !== null ? cuesAll.filter((c) => Number(c.scene_index) === sceneFilter) : cuesAll;
      const totalFrames = Math.max(24, Number(V223_FOLEY_ME_STATE.total_frames || 144));
      const threshDb = Number(V223_FOLEY_ME_STATE.me_bleed_threshold_dbfs || -60.0);

      // Left Panel: Frame-Accurate Foley Transient Timeline Strip
      const tlX = 14;
      const tlY = 14;
      const tlW = 610;
      const tlH = 264;
      svg.appendChild(_v223SvgEl('rect', { x: tlX, y: tlY, width: tlW, height: tlH, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const tlHdr = _v223SvgEl('text', { x: tlX + 12, y: tlY + 20, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      tlHdr.textContent = 'FOLEY CONTACT-FRAME TRANSIENT TIMELINE (' + (_v223MeSoloMode ? 'M&E SOLO' : 'DIA-CHECK') + ')';
      svg.appendChild(tlHdr);

      const lanes = [
        { key: 'FOOTSTEPS', label: 'FOLEY FEET', color: '#38BDF8' },
        { key: 'PROPS', label: 'PROPS / FX', color: '#10B981' },
        { key: 'BG', label: 'BG / ROOM', color: '#A78BFA' },
        { key: 'DIA', label: 'DIA REF', color: _v223MeSoloMode ? '#475569' : '#F59E0B' }
      ];
      const plotX = tlX + 94;
      const plotW = tlW - 110;
      lanes.forEach((ln, idx) => {
        const y = tlY + 36 + idx * 54;
        svg.appendChild(_v223SvgEl('rect', { x: plotX, y: y, width: plotW, height: 42, rx: 4, fill: '#141722', stroke: '#1E293B', 'stroke-width': 1 }));
        const lTxt = _v223SvgEl('text', { x: tlX + 12, y: y + 25, fill: ln.key === 'DIA' && _v223MeSoloMode ? '#64748B' : '#E2E8F0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10, 'font-weight': 700 });
        lTxt.textContent = ln.label + (ln.key === 'DIA' && _v223MeSoloMode ? ' [M]' : '');
        svg.appendChild(lTxt);
      });

      cues.forEach((cue) => {
        const lnIdx = cue.lane === 'FOOTSTEPS' ? 0 : (cue.lane === 'BG' ? 2 : 1);
        const yBase = tlY + 36 + lnIdx * 54;
        const frac = Math.max(0.02, Math.min(0.98, Number(cue.contact_frame || 0) / totalFrames));
        const cx = plotX + frac * plotW;
        const col = lnIdx === 0 ? '#38BDF8' : (lnIdx === 2 ? '#A78BFA' : '#10B981');
        const ampH = Math.max(12, Math.min(34, 38 + Number(cue.peak_dbfs || -10)));

        svg.appendChild(_v223SvgEl('line', { x1: cx.toFixed(1), y1: yBase + 40, x2: cx.toFixed(1), y2: (yBase + 40 - ampH).toFixed(1), stroke: col, 'stroke-width': 2.5 }));
        svg.appendChild(_v223SvgEl('circle', { cx: cx.toFixed(1), cy: (yBase + 40 - ampH).toFixed(1), r: 4, fill: '#FACC15' }));
        const fTxt = _v223SvgEl('text', { x: Math.min(plotX + plotW - 38, cx + 4).toFixed(1), y: yBase + 13, fill: '#FDE047', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5 });
        fTxt.textContent = 'F' + String(cue.contact_frame);
        svg.appendChild(fTxt);
      });

      if (!_v223MeSoloMode) {
        const diaY = tlY + 36 + 3 * 54;
        [0.12, 0.34, 0.58, 0.82].forEach((fPos, dIdx) => {
          const dx = plotX + fPos * plotW;
          svg.appendChild(_v223SvgEl('rect', { x: dx.toFixed(1), y: diaY + 8, width: 34, height: 24, rx: 3, fill: '#F59E0B', 'fill-opacity': '0.35', stroke: '#FBBF24', 'stroke-width': 1.2 }));
          const dTxt = _v223SvgEl('text', { x: (dx + 4).toFixed(1), y: diaY + 23, fill: '#FDE68A', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5 });
          dTxt.textContent = 'DIA' + (dIdx + 1);
          svg.appendChild(dTxt);
        });
      }

      // Right Panel: M&E Bleed-Floor Meter with -60.0 dBFS QC Threshold Line
      const mx = 638;
      const my = 14;
      const mw = 268;
      const mh = 264;
      svg.appendChild(_v223SvgEl('rect', { x: mx, y: my, width: mw, height: mh, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const mHdr = _v223SvgEl('text', { x: mx + 12, y: my + 20, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      mHdr.textContent = 'M&E DIA BLEED-FLOOR METER';
      svg.appendChild(mHdr);

      const meterX = mx + 24;
      const meterY = my + 42;
      const meterW = mw - 48;
      const meterH = 165;
      svg.appendChild(_v223SvgEl('rect', { x: meterX, y: meterY, width: meterW, height: meterH, rx: 4, fill: '#141722', stroke: '#334155', 'stroke-width': 1 }));

      // Scale: -80 dBFS (bottom) to -30 dBFS (top)
      const dbToY = (db) => {
        const clamped = Math.max(-80, Math.min(-30, Number(db)));
        const norm = (clamped - (-80)) / 50;
        return meterY + meterH - norm * meterH;
      };

      const threshY = dbToY(threshDb);
      svg.appendChild(_v223SvgEl('line', { x1: meterX, y1: threshY.toFixed(1), x2: meterX + meterW, y2: threshY.toFixed(1), stroke: '#EF4444', 'stroke-width': 1.8, 'stroke-dasharray': '5,3' }));
      const tLbl = _v223SvgEl('text', { x: meterX + meterW - 4, y: (threshY - 5).toFixed(1), fill: '#FCA5A5', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'text-anchor': 'end', 'font-weight': 700 });
      tLbl.textContent = threshDb.toFixed(1) + ' dBFS QC THRESHOLD';
      svg.appendChild(tLbl);

      const sampleCues = cues.slice(0, 6);
      const bw = Math.max(18, Math.floor((meterW - 24) / Math.max(1, sampleCues.length)) - 6);
      sampleCues.forEach((cue, idx) => {
        const bx = meterX + 12 + idx * (bw + 6);
        const bleed = Number(cue.me_bleed_dbfs || -68.0);
        const by = dbToY(bleed);
        const bh = Math.max(6, (meterY + meterH) - by);
        const pass = bleed <= threshDb;
        svg.appendChild(_v223SvgEl('rect', { x: bx, y: by.toFixed(1), width: bw, height: bh.toFixed(1), rx: 3, fill: pass ? '#10B981' : '#EF4444', 'fill-opacity': '0.85' }));
        const bTxt = _v223SvgEl('text', { x: bx + bw / 2, y: meterY + meterH - 5, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'text-anchor': 'middle' });
        bTxt.textContent = bleed.toFixed(0);
        svg.appendChild(bTxt);
      });

      const worst = cues.length ? Math.max(...cues.map((c) => Number(c.me_bleed_dbfs || -70))) : Number(V223_FOLEY_ME_STATE.worst_me_bleed_dbfs || -68.0);
      const overallPass = worst <= threshDb;
      svg.appendChild(_v223SvgEl('rect', { x: mx + 24, y: my + 216, width: mw - 48, height: 32, rx: 4, fill: overallPass ? '#064E3B' : '#7F1D1D', stroke: overallPass ? '#10B981' : '#EF4444', 'stroke-width': 1.2 }));
      const mStat = _v223SvgEl('text', { x: mx + mw / 2, y: my + 236, fill: overallPass ? '#A7F3D0' : '#FECACA', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10, 'text-anchor': 'middle', 'font-weight': 700 });
      mStat.textContent = 'WORST BLEED ' + worst.toFixed(1) + ' dBFS · ' + (overallPass ? 'QC PASS' : 'QC FAIL');
      svg.appendChild(mStat);

      if (readoutEl) {
        readoutEl.textContent = (_v223MeSoloMode ? 'M&E Solo' : 'DIA-Check') + ' · ' + cues.length + ' Foley Cues · Worst Bleed ' + worst.toFixed(1) + ' dBFS (Gate ' + threshDb.toFixed(1) + ' dBFS)';
      }

      const leg = _v223SvgEl('text', { x: 18, y: 298, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5 });
      leg.textContent = 'Left: 24fps Contact-Frame Foley Transients · Right: M&E Dialogue Bleed Floor vs -60.0 dBFS International Delivery Gate';
      svg.appendChild(leg);
    };

    window.toggleV223ScriptSupervisorHUD = function(forceOpen) {
      const modal = document.getElementById('v223ScriptSupervisorModal');
      const btn = document.getElementById('btn-v223-script-supervisor');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v223ScriptSupervisorOpen;
      if (!shouldOpen && !v223ScriptSupervisorOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('scriptsupervisor');
        if (v223FoleyMeOpen) window.toggleV223FoleyMeHUD(false);
      }
      v223ScriptSupervisorOpen = shouldOpen;
      window.v223ScriptSupervisorOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV223SSOpener = openerEl;
        modal.style.display = 'flex';
        window.renderV223ScriptSupervisorSvg();
        const closeBtn = document.getElementById('v223ScriptSupervisorCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v223ShowToast('📋 Script Supervisor & C2C Dailies Ledger HUD: ACTIVE [^]');
      } else {
        modal.style.display = 'none';
        if (lastV223SSOpener && typeof lastV223SSOpener.focus === 'function') lastV223SSOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.toggleV223FoleyMeHUD = function(forceOpen) {
      const modal = document.getElementById('v223FoleyMeModal');
      const btn = document.getElementById('btn-v223-foley-me');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v223FoleyMeOpen;
      if (!shouldOpen && !v223FoleyMeOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('foleyme');
        if (v223ScriptSupervisorOpen) window.toggleV223ScriptSupervisorHUD(false);
      }
      v223FoleyMeOpen = shouldOpen;
      window.v223FoleyMeOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV223FMOpener = openerEl;
        modal.style.display = 'flex';
        window.renderV223FoleyMeSvg();
        const closeBtn = document.getElementById('v223FoleyMeCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v223ShowToast('🔊 Foley Contact-Frame & International M&E QC HUD: ACTIVE [&]');
      } else {
        modal.style.display = 'none';
        if (lastV223FMOpener && typeof lastV223FMOpener.focus === 'function') lastV223FMOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    function _csvCellV223(val) {
      const s = String(val == null ? '' : val);
      return '"' + s.replace(/"/g, '""') + '"';
    }

    window.downloadV223DailiesC2CJSON = function() {
      _v223DownloadBlob(
        JSON.stringify(V223_SCRIPT_SUPERVISOR_STATE, null, 2),
        'application/json;charset=utf-8;',
        'dailies_c2c_manifest.json',
        'Downloaded dailies_c2c_manifest.json'
      );
    };

    window.downloadV223CameraSoundCSV = function() {
      const rows = [['Scene', 'Slate_ID', 'Camera_Roll', 'Sound_Roll', 'SMPTE_In', 'SMPTE_Out', 'Circled_Take', 'Take_Count', 'Lined_Coverage_Pct', 'C2C_Status', 'Continuity_Note']];
      (V223_SCRIPT_SUPERVISOR_STATE.scene_logs || []).forEach((s) => {
        rows.push([
          'SC' + String(s.scene_index).padStart(2, '0'),
          s.slate_id,
          s.camera_roll,
          s.sound_roll,
          s.smpte_in,
          s.smpte_out,
          s.circled_take,
          s.take_count,
          s.lined_coverage_pct,
          s.c2c_proxy_status,
          s.continuity_note
        ]);
      });
      const csvText = rows.map((r) => r.map(_csvCellV223).join(',')).join('\\n') + '\\n';
      _v223DownloadBlob(csvText, 'text/csv;charset=utf-8;', 'camera_sound_report.csv', 'Downloaded camera_sound_report.csv');
    };

    window.downloadV223FacingPagesMD = function() {
      const ss = V223_SCRIPT_SUPERVISOR_STATE;
      const lines = [
        '# Script Supervisor Facing Pages — ' + String(ss.project_title || 'Omni Production'),
        '',
        '- **FPS**: `' + Number(ss.fps || 24) + '` · **Aspect**: `' + String(ss.aspect_ratio || '16:9') + '`',
        ''
      ];
      (ss.scene_logs || []).forEach((s) => {
        lines.push('## SC' + String(s.scene_index).padStart(2, '0') + ' · ' + String(s.scene_title || '') + ' (`' + String(s.slate_id || '') + '`)');
        lines.push('- **Rolls**: Cam `' + s.camera_roll + '` / Sound `' + s.sound_roll + '` · **SMPTE**: `' + s.smpte_in + ' -> ' + s.smpte_out + '`');
        lines.push('- **Circled Take**: `T' + s.circled_take + '` · **Lined Coverage**: `' + Number(s.lined_coverage_pct || 100).toFixed(1) + '%` (`' + (s.coverage_setups || []).join(', ') + '`)');
        lines.push('- **Facing Page**: ' + String(s.facing_page_lines || ''));
        lines.push('- **Continuity**: ' + String(s.continuity_note || ''));
        lines.push('');
      });
      _v223DownloadBlob(lines.join('\\n'), 'text/markdown;charset=utf-8;', 'script_supervisor_facing_pages.md', 'Downloaded script_supervisor_facing_pages.md');
    };

    window.downloadV223DailyProgressReportMD = function() {
      const ss = V223_SCRIPT_SUPERVISOR_STATE;
      const dpr = ss.dpr || {};
      const lines = [
        '# Daily Progress Report (DPR) — ' + String(ss.project_title || 'Omni Production'),
        '',
        '- **Shoot Day**: `' + Number(dpr.shoot_day || 1) + '`',
        '- **Call Time / First Shot**: `' + String(dpr.call_time || '07:00') + '` / `' + String(dpr.first_shot_time || '08:05') + '`',
        '- **Meal Penalty Gate**: `' + Number(dpr.elapsed_since_meal_min || 300) + ' / ' + Number(dpr.meal_penalty_threshold_min || 360) + ' min` (`' + String(dpr.meal_status || 'SAFE_UNDER_360_MIN') + '`)',
        '- **Setups Completed**: `' + Number(dpr.setups_completed || 0) + '` · **Pages Shot**: `' + String(dpr.pages_shot || '1 0/8') + '`',
        '- **Circled / Total Takes**: `' + Number(dpr.circled_takes_count || 0) + ' / ' + Number(dpr.total_takes_logged || 0) + '`',
        '',
        '## Camera & Sound Mag Ledger',
        '| Unit | Mag ID | Media | Used / Cap (GB) | Fill % | C2C Status | Checksum |',
        '|---|---|---|---:|---:|---|---|'
      ];
      (ss.camera_mags || []).forEach((m) => {
        lines.push('| ' + m.camera_unit + ' | `' + m.mag_id + '` | ' + m.media_type + ' | ' + Number(m.used_gb || 0).toFixed(1) + '/' + Number(m.capacity_gb || 0).toFixed(0) + ' | ' + Number(m.fill_pct || 0).toFixed(1) + '% | `' + m.c2c_sync_status + '` | `' + m.checksum_xxhash + '` |');
      });
      _v223DownloadBlob(lines.join('\\n') + '\\n', 'text/markdown;charset=utf-8;', 'daily_progress_report.md', 'Downloaded daily_progress_report.md');
    };

    window.downloadV223FoleyMeJSON = function() {
      _v223DownloadBlob(
        JSON.stringify(V223_FOLEY_ME_STATE, null, 2),
        'application/json;charset=utf-8;',
        'foley_me_manifest.json',
        'Downloaded foley_me_manifest.json'
      );
    };

    window.downloadV223FoleyCueCSV = function() {
      const rows = [['Cue_ID', 'Scene', 'Bus', 'Lane', 'Cue_Name', 'Contact_Frame', 'SMPTE_TC', 'Sync_Offset_Frames', 'Peak_dBFS', 'ME_Bleed_dBFS', 'QC_Pass']];
      (V223_FOLEY_ME_STATE.foley_cues || []).forEach((c) => {
        rows.push([
          c.cue_id,
          'SC' + String(c.scene_index).padStart(2, '0'),
          c.bus,
          c.lane,
          c.cue_name,
          c.contact_frame,
          c.smpte_tc,
          c.sync_offset_frames,
          c.peak_dbfs,
          c.me_bleed_dbfs,
          c.qc_pass ? 'true' : 'false'
        ]);
      });
      const csvText = rows.map((r) => r.map(_csvCellV223).join(',')).join('\\n') + '\\n';
      _v223DownloadBlob(csvText, 'text/csv;charset=utf-8;', 'foley_cue_sheet.csv', 'Downloaded foley_cue_sheet.csv');
    };

    window.downloadV223DawTrackCSV = function() {
      const rows = [['Bus_ID', 'Track_Role', 'Channel_Layout', 'Integrated_LUFS', 'True_Peak_dBTP', 'ME_Routing', 'DIA_Bleed_dBFS', 'QC_Status']];
      (V223_FOLEY_ME_STATE.daw_track_buses || []).forEach((b) => {
        rows.push([
          b.bus_id,
          b.track_role,
          b.channel_layout,
          b.integrated_lufs,
          b.true_peak_dbtp,
          b.me_routing,
          b.dia_bleed_dbfs,
          b.qc_status
        ]);
      });
      const csvText = rows.map((r) => r.map(_csvCellV223).join(',')).join('\\n') + '\\n';
      _v223DownloadBlob(csvText, 'text/csv;charset=utf-8;', 'daw_track_sheet.csv', 'Downloaded daw_track_sheet.csv');
    };

    window.downloadV223MeQcReportMD = function() {
      const fm = V223_FOLEY_ME_STATE;
      const lines = [
        '# International M&E Stem QC Report — ' + String(fm.project_title || 'Omni Production'),
        '',
        '- **M&E Bleed Threshold**: `' + Number(fm.me_bleed_threshold_dbfs || -60.0).toFixed(1) + ' dBFS`',
        '- **Worst Measured DIA Bleed**: `' + Number(fm.worst_me_bleed_dbfs || -68.0).toFixed(1) + ' dBFS`',
        '- **Max Foley Sync Offset**: `' + Number(fm.max_sync_offset_frames || 0) + ' frame(s)`',
        '- **QC Verdict**: `' + (fm.me_qc_passed ? 'PASS' : 'FAIL') + '`',
        '',
        '## DAW Track Bus Sheet',
        '| Bus | Role | Layout | Integrated | True Peak | M&E Routing | DIA Bleed | QC |',
        '|---|---|---|---:|---:|---|---:|---|'
      ];
      (fm.daw_track_buses || []).forEach((b) => {
        lines.push('| `' + b.bus_id + '` | ' + b.track_role + ' | ' + b.channel_layout + ' | ' + Number(b.integrated_lufs || -24).toFixed(1) + ' LUFS | ' + Number(b.true_peak_dbtp || -1.5).toFixed(1) + ' dBTP | `' + b.me_routing + '` | ' + Number(b.dia_bleed_dbfs || -70).toFixed(1) + ' dBFS | `' + b.qc_status + '` |');
      });
      _v223DownloadBlob(lines.join('\\n') + '\\n', 'text/markdown;charset=utf-8;', 'me_international_qc_report.md', 'Downloaded me_international_qc_report.md');
    };

    window.initV223HUDs = function() {
      if (_v223Initialized) return;
      _v223Initialized = true;
      const ssModal = document.getElementById('v223ScriptSupervisorModal');
      const fmModal = document.getElementById('v223FoleyMeModal');
      _v223TrapFocus(ssModal, () => toggleV223ScriptSupervisorHUD(false));
      _v223TrapFocus(fmModal, () => toggleV223FoleyMeHUD(false));
      if (ssModal) {
        ssModal.addEventListener('click', (e) => {
          if (e.target === ssModal) toggleV223ScriptSupervisorHUD(false);
        });
      }
      if (fmModal) {
        fmModal.addEventListener('click', (e) => {
          if (e.target === fmModal) toggleV223FoleyMeHUD(false);
        });
      }
      if (typeof window.registerHudModal === 'function') {
        window.registerHudModal({
          id: 'scriptsupervisor',
          toggleFn: window.toggleV223ScriptSupervisorHUD,
          closeFn: () => window.toggleV223ScriptSupervisorHUD(false),
          isOpenFn: () => Boolean(window.v223ScriptSupervisorOpen)
        });
        window.registerHudModal({
          id: 'foleyme',
          toggleFn: window.toggleV223FoleyMeHUD,
          closeFn: () => window.toggleV223FoleyMeHUD(false),
          isOpenFn: () => Boolean(window.v223FoleyMeOpen)
        });
      }
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = Number(evt && typeof evt === 'object' ? evt.sceneIndex : evt);
        if (!sIdx || Number.isNaN(sIdx)) return;
        if (v223ScriptSupervisorOpen) {
          const ssSel = document.getElementById('v223-ss-scene-select');
          if (ssSel && Array.from(ssSel.options).some((o) => o.value === String(sIdx)) && ssSel.value !== String(sIdx)) {
            ssSel.value = String(sIdx);
            window.renderV223ScriptSupervisorSvg();
          }
          document.querySelectorAll('#v223-ss-cards-grid .v223-ss-card[data-ss-scene]').forEach((card) => {
            const match = Number(card.getAttribute('data-ss-scene')) === sIdx;
            card.style.borderColor = match ? '#00F0FF' : '#334155';
          });
        }
        if (v223FoleyMeOpen) {
          const fmSel = document.getElementById('v223-foley-scene-select');
          if (fmSel && Array.from(fmSel.options).some((o) => o.value === String(sIdx)) && fmSel.value !== String(sIdx)) {
            fmSel.value = String(sIdx);
            window.renderV223FoleyMeSvg();
          }
        }
      });
      window.renderV223ScriptSupervisorSvg();
      window.renderV223FoleyMeSvg();
    };

    document.addEventListener('DOMContentLoaded', () => {
      if (typeof initV223HUDs === 'function') initV223HUDs();
    });
    """

    return (
        js_template
        .replace("__SS_JSON__", ss_json)
        .replace("__FM_JSON__", fm_json)
    )


def build_v223_hud_bundle(bible: Any, scenes_payload: Any = None) -> Dict[str, str]:
    """Builds Dark-Room Cinema v2.23.0 HUD bundle returning {'css', 'html', 'js'}."""
    ss_state = synthesize_v223_script_supervisor_state(bible, scenes_payload=scenes_payload)
    fm_state = synthesize_v223_foley_me_state(bible, scenes_payload=scenes_payload)
    return {
        "css": build_v223_hud_css(),
        "html": build_v223_hud_html(bible, scenes_data=scenes_payload, ss_state=ss_state, fm_state=fm_state),
        "js": build_v223_hud_js(bible, scenes_data=scenes_payload, ss_state=ss_state, fm_state=fm_state),
    }


__all__ = [
    "synthesize_v223_script_supervisor_state",
    "synthesize_v223_foley_me_state",
    "build_v223_hud_css",
    "build_v223_hud_html",
    "build_v223_hud_js",
    "build_v223_hud_bundle",
]
