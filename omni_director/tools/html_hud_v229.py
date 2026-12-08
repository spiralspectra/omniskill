"""Modular v2.29.0 Dark-Room Cinema HUD Components (PM-FEAT-057 & PM-FEAT-058).

Provides Python 3.11+ builders for:
1. PM-FEAT-057: Temporal Identity & Drift QA HUD (#modal-temporal-identity, [F8] hotkey)
2. PM-FEAT-058: Below-the-Line Crew Roster, Overtime Waterfall & Walkie/IFB Comms HUD (#modal-crew-payroll-comms, [F9] hotkey)
"""

from __future__ import annotations

import hashlib
import json
import re
from html import escape as html_escape
from typing import Any, Dict, List, Optional

from omni_director.schemas import __version__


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


def _normalize_scene_list(bible: Any, scenes_payload: Any = None) -> List[Dict[str, Any]]:
    raw = scenes_payload if scenes_payload is not None else _get_field(bible, "scenes", [])
    plain = _to_plain(raw) or []
    if isinstance(plain, list) and plain:
        return [sc if isinstance(sc, dict) else {"scene_index": i + 1} for i, sc in enumerate(plain)]
    return [
        {"scene_index": 1, "scene_title": "Opening Hook Plate", "duration_seconds": 6.0},
        {"scene_index": 2, "scene_title": "Core Product Demonstration", "duration_seconds": 8.0},
        {"scene_index": 3, "scene_title": "Hero Closing End-Card", "duration_seconds": 6.0},
    ]


def _verdict_badge(verdict_val: str) -> tuple[str, str]:
    key = str(verdict_val or "locked").strip().lower()
    if key == "locked":
        return ("LOCKED", "v229-badge-pass")
    if key == "reinject_anchor":
        return ("REINJECT ANCHOR", "v229-badge-warn")
    if key == "retake_required":
        return ("RETAKE REQUIRED", "v229-badge-fail")
    return (key.upper().replace("_", " "), "v229-badge-info")


def _crew_dept_label(dept_val: str) -> str:
    mapping = {
        "camera": "Camera",
        "grip_electric": "Grip & Electric",
        "sound": "Sound & IFB",
        "art_hmu": "Art & HMU",
        "production": "Production / AD",
    }
    key = str(dept_val or "production").strip().lower()
    return mapping.get(key, key.replace("_", " ").title())


def synthesize_v229_temporal_identity_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_identity: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-057 Temporal Identity & Drift QA state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_archetype = str(_get_field(bible, "domain_archetype", "general") or "general")
    project_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", project_title.lower()).strip("_") or "omni_production"
    scenes = _normalize_scene_list(bible, scenes_payload)

    raw_existing = (
        existing_identity
        if existing_identity is not None
        else (
            _get_field(bible, "master_temporal_identity", None)
            or _get_field(bible, "temporal_identity", None)
            or _get_field(bible, "temporal_identity_manifest", None)
        )
    )
    plain = _to_plain(raw_existing)

    default_anchors: List[Dict[str, Any]] = [
        {
            "anchor_tag": "<image_1>",
            "role": "Lead Subject Identity & Silhouette",
            "plate_ref": "TIER1-CHAR-A",
            "embedding_hash": _sha256_hex(f"{project_slug}:anchor1")[:10].upper(),
            "lock_strength": 0.96,
            "status": "locked",
        },
        {
            "anchor_tag": "<image_2>",
            "role": "Hero Product / Prop Geometry & Specular",
            "plate_ref": "TIER1-PROD-HERO",
            "embedding_hash": _sha256_hex(f"{project_slug}:anchor2")[:10].upper(),
            "lock_strength": 0.95,
            "status": "locked",
        },
        {
            "anchor_tag": "<image_3>",
            "role": "Master Environment & Key-Light Palette",
            "plate_ref": "TIER1-ENV-KEY",
            "embedding_hash": _sha256_hex(f"{project_slug}:anchor3")[:10].upper(),
            "lock_strength": 0.93,
            "status": "locked",
        },
    ]

    sim_pattern = [0.952, 0.936, 0.914, 0.941, 0.928, 0.947]
    default_scene_verdicts: List[Dict[str, Any]] = []
    for idx, sc in enumerate(scenes):
        s_idx = int(sc.get("scene_index", idx + 1) or (idx + 1))
        s_title = str(sc.get("scene_title") or f"Scene {s_idx}")
        sc_ti = _to_plain(
            sc.get("temporal_identity_spec")
            or sc.get("temporal_identity")
            or sc.get("identity_drift_qa")
        ) or {}
        cos_sim = round(float(sc_ti.get("cosine_similarity", sim_pattern[idx % len(sim_pattern)])), 3)
        flicker_risk = round(float(sc_ti.get("flicker_risk_score", max(0.02, round(1.0 - cos_sim, 3)))), 3)
        delta_e = round(float(sc_ti.get("delta_e_drift", max(0.4, round((1.0 - cos_sim) * 22.0, 2)))), 2)
        verdict = str(sc_ti.get("verdict") or ("locked" if cos_sim >= 0.88 else ("reinject_anchor" if cos_sim >= 0.80 else "retake_required"))).lower()
        anchors = list(sc_ti.get("active_anchors") or ["<image_1>", "<image_2>", "<image_3>"])
        reinject_notes = str(
            sc_ti.get("notes")
            or (
                "Identity & palette locked across shot boundary"
                if verdict == "locked"
                else "Re-inject <image_1>+<image_2> reference anchor on keyframe 0"
            )
        )
        default_scene_verdicts.append(
            {
                "scene_number": s_idx,
                "scene_title": s_title,
                "cosine_similarity": cos_sim,
                "flicker_risk_score": flicker_risk,
                "delta_e_drift": delta_e,
                "active_anchors": anchors,
                "verdict": verdict,
                "notes": reinject_notes,
            }
        )

    scene_title_map = {
        int(sc.get("scene_index", i + 1) or (i + 1)): str(sc.get("scene_title") or f"Scene {i + 1}")
        for i, sc in enumerate(scenes)
    }

    if isinstance(plain, dict) and (
        plain.get("scene_verdicts")
        or plain.get("scene_specs")
        or plain.get("anchors")
        or plain.get("anchor_budgets")
        or plain.get("manifest_id")
    ):
        result = dict(plain)
        result.setdefault("project_title", project_title)
        result.setdefault("domain_archetype", domain_archetype)
        result.setdefault("project_slug", project_slug)
        result.setdefault("manifest_version", __version__)
        result.setdefault("manifest_id", f"TIQA-{project_slug.upper()[:10]}")
        result.setdefault("locked_threshold", 0.88)
        result.setdefault("retake_threshold", 0.80)
        result.setdefault("flicker_ceiling", 0.15)
        if result.get("temporal_identity_token") and not result.get("identity_token"):
            result["identity_token"] = str(result["temporal_identity_token"])

        raw_anchors = result.get("anchors") or result.get("anchor_budgets") or default_anchors
        anchors: List[Dict[str, Any]] = []
        for idx, a in enumerate(raw_anchors):
            if not isinstance(a, dict):
                continue
            item = dict(a)
            if "anchor_id" in item and "anchor_tag" not in item:
                item["anchor_tag"] = f"<image_{idx + 1}>" if idx < 3 else str(item["anchor_id"])
                item.setdefault("plate_ref", str(item["anchor_id"]))
                item.setdefault("role", str(item.get("anchor_class", "visual_anchor")).replace("_", " ").title())
                item.setdefault("embedding_hash", _sha256_hex(f"{project_slug}:{item['anchor_id']}")[:10].upper())
                item.setdefault("lock_strength", round(float(item.get("predicted_cosine_sim", 0.94)), 2))
                item.setdefault("status", "locked" if float(item.get("predicted_cosine_sim", 0.94)) >= float(item.get("min_cosine_sim", 0.88)) else "reinject_anchor")
            anchors.append(item)
        result["anchors"] = anchors or default_anchors

        raw_verdicts = result.get("scene_verdicts") or result.get("scene_specs") or default_scene_verdicts
        verdicts: List[Dict[str, Any]] = []
        for idx, sv_raw in enumerate(raw_verdicts):
            if not isinstance(sv_raw, dict):
                continue
            sv = dict(sv_raw)
            s_num = int(sv.get("scene_number") or sv.get("scene_index") or (idx + 1))
            sv["scene_number"] = s_num
            sv.setdefault("scene_title", scene_title_map.get(s_num, f"Scene {s_num}"))
            cos_v = float(
                sv.get("cosine_similarity")
                if sv.get("cosine_similarity") is not None
                else sv.get("identity_similarity_score", 0.93)
            )
            sv["cosine_similarity"] = round(cos_v, 3)
            fl_v = sv.get("flicker_risk_score") if sv.get("flicker_risk_score") is not None else sv.get("predicted_flicker_index")
            sv["flicker_risk_score"] = round(float(fl_v if fl_v is not None else max(0.02, 1.0 - cos_v)), 3)
            sv.setdefault("delta_e_drift", round(max(0.4, (1.0 - cos_v) * 22.0), 2))
            if not sv.get("active_anchors"):
                bound_ids = sv.get("bound_anchor_ids") or []
                sv["active_anchors"] = [f"<image_{i + 1}>" for i in range(min(3, max(1, len(bound_ids) or 3)))]
            sv["verdict"] = str(sv.get("verdict") or ("locked" if cos_v >= 0.88 else ("reinject_anchor" if cos_v >= 0.80 else "retake_required"))).lower()
            sv.setdefault("notes", str(sv.get("retake_escalation_action") or ""))
            verdicts.append(sv)
        result["scene_verdicts"] = verdicts or default_scene_verdicts
    else:
        result = {
            "project_title": project_title,
            "domain_archetype": domain_archetype,
            "project_slug": project_slug,
            "manifest_version": __version__,
            "manifest_id": f"TIQA-{project_slug.upper()[:10]}",
            "locked_threshold": 0.88,
            "retake_threshold": 0.80,
            "flicker_ceiling": 0.15,
            "anchors": default_anchors,
            "scene_verdicts": default_scene_verdicts,
        }

    verdicts_list = result["scene_verdicts"] or default_scene_verdicts
    sims = [float(v.get("cosine_similarity", 0.93)) for v in verdicts_list]
    flickers = [float(v.get("flicker_risk_score", 0.07)) for v in verdicts_list]
    locked_cnt = sum(1 for v in verdicts_list if v.get("verdict") == "locked")
    reinject_cnt = sum(1 for v in verdicts_list if v.get("verdict") == "reinject_anchor")
    retake_cnt = sum(1 for v in verdicts_list if v.get("verdict") == "retake_required")

    result["mean_cosine_similarity"] = round(sum(sims) / max(1, len(sims)), 3)
    result["min_cosine_similarity"] = round(min(sims) if sims else 0.92, 3)
    result["max_flicker_risk"] = round(max(flickers) if flickers else 0.08, 3)
    result["locked_count"] = locked_cnt
    result["reinject_count"] = reinject_cnt
    result["retake_count"] = retake_cnt
    if retake_cnt > 0:
        result["overall_verdict"] = "retake_required"
    elif reinject_cnt > 0:
        result["overall_verdict"] = "reinject_anchor"
    else:
        result["overall_verdict"] = "locked"
    result.setdefault(
        "identity_token",
        f"TIQA-{_sha256_hex(f'{project_slug}:ti:{len(verdicts_list)}')[:12].upper()}",
    )
    return result


def synthesize_v229_crew_payroll_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_payroll: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-058 Below-the-Line Crew Roster, Overtime Waterfall & Walkie/IFB Comms."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_archetype = str(_get_field(bible, "domain_archetype", "general") or "general")
    project_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", project_title.lower()).strip("_") or "omni_production"
    scenes = _normalize_scene_list(bible, scenes_payload)

    raw_existing = (
        existing_payroll
        if existing_payroll is not None
        else (
            _get_field(bible, "master_crew_payroll_comms", None)
            or _get_field(bible, "crew_payroll_comms", None)
            or _get_field(bible, "crew_comms_manifest", None)
            or _get_field(bible, "master_crew_payroll", None)
            or _get_field(bible, "crew_payroll", None)
            or _get_field(bible, "crew_payroll_manifest", None)
        )
    )
    plain = _to_plain(raw_existing)

    def _calc_waterfall_pay(hourly: float, hours: float) -> Dict[str, float]:
        h_8 = min(8.0, max(0.0, hours))
        h_10 = min(2.0, max(0.0, hours - 8.0))
        h_12 = min(2.0, max(0.0, hours - 10.0))
        h_14 = max(0.0, hours - 12.0)
        p_8 = round(h_8 * hourly, 2)
        p_10 = round(h_10 * hourly * 1.5, 2)
        p_12 = round(h_12 * hourly * 2.0, 2)
        p_14 = round(h_14 * hourly * 2.5, 2)
        return {
            "straight_8h_usd": p_8,
            "ot_10h_usd": p_10,
            "ot_12h_usd": p_12,
            "golden_14h_usd": p_14,
            "total_day_rate_usd": round(p_8 + p_10 + p_12 + p_14, 2),
        }

    seed_crew = [
        ("CRW-01", "Director of Photography (DP)", "camera", "IATSE Local 600", 145.0, 11.0, 12.0, 4),
        ("CRW-02", "1st AC / Focus Puller", "camera", "IATSE Local 600", 88.0, 11.5, 11.5, 4),
        ("CRW-03", "DIT / Media Wrangler", "camera", "IATSE Local 600", 84.0, 12.0, 11.0, 10),
        ("CRW-04", "Key Grip", "grip_electric", "IATSE Local 80", 78.0, 11.5, 11.5, 5),
        ("CRW-05", "Chief Lighting Tech (Gaffer)", "grip_electric", "IATSE Local 728", 80.0, 11.5, 11.5, 6),
        ("CRW-06", "Production Sound Mixer", "sound", "IATSE Local 695", 92.0, 10.5, 12.0, 7),
        ("CRW-07", "1st Assistant Director (1st AD)", "production", "DGA Commercial", 110.0, 12.0, 10.5, 2),
        ("CRW-08", "Key Hair & Makeup Artist", "art_hmu", "IATSE Local 706", 74.0, 10.0, 12.0, 9),
        ("CRW-09", "Set Medic / Safety Officer", "production", "IATSE Local 767", 68.0, 12.0, 12.0, 16),
    ]
    default_roster: List[Dict[str, Any]] = []
    for cid, role, dept, union_l, hrly, hrs, turn_h, ch in seed_crew:
        wf = _calc_waterfall_pay(hrly, hrs)
        default_roster.append(
            {
                "crew_id": cid,
                "role_title": role,
                "department": dept,
                "union_local": union_l,
                "base_hourly_usd": hrly,
                "projected_hours": hrs,
                "turnaround_hours": turn_h,
                "turnaround_ok": turn_h >= 10.0,
                "walkie_channel": ch,
                **wf,
            }
        )

    channel_specs = [
        (1, "Production Office", "464.5000", "production", False, False),
        (2, "1st AD / Set Ops", "464.5500", "production", False, False),
        (3, "Open / Working", "467.7625", "production", False, False),
        (4, "Camera Dept", "467.8125", "camera", False, False),
        (5, "Grip Dept", "467.8500", "grip_electric", False, False),
        (6, "Electric / DMX", "467.8750", "grip_electric", False, False),
        (7, "Sound / Boom IFB", "467.9000", "sound", True, False),
        (8, "Art / Props", "467.9250", "art_hmu", False, False),
        (9, "HMU / Wardrobe", "469.2625", "art_hmu", False, False),
        (10, "VFX / DIT Sync", "469.3125", "camera", False, False),
        (11, "Stunts / Rigging", "469.3625", "grip_electric", False, False),
        (12, "Locations / Traffic", "469.4125", "production", False, False),
        (13, "Transport / Trucks", "469.4625", "production", False, False),
        (14, "Craft / Catering", "469.5000", "production", False, False),
        (15, "Agency / Client IFB", "469.5375", "sound", True, False),
        (16, "EMERGENCY / MEDIC", "469.5625", "production", False, True),
    ]
    scene_nums = [int(sc.get("scene_index", i + 1) or (i + 1)) for i, sc in enumerate(scenes)]
    default_walkie_channels: List[Dict[str, Any]] = []
    for ch_num, lbl, freq, dept, is_ifb, is_emerg in channel_specs:
        default_walkie_channels.append(
            {
                "channel_num": ch_num,
                "label": lbl,
                "freq_mhz": freq,
                "department": dept,
                "is_ifb": is_ifb,
                "is_emergency": is_emerg,
                "active_scenes": list(scene_nums) if ch_num in (1, 2, 4, 5, 6, 7, 15, 16) else scene_nums[:2],
            }
        )

    default_scene_calls: List[Dict[str, Any]] = []
    call_windows = [
        ("06:30", "17:30", 11.0, [1, 2, 4, 5, 6, 7, 9, 15, 16]),
        ("07:00", "18:30", 11.5, [1, 2, 4, 5, 6, 7, 10, 15, 16]),
        ("07:30", "19:30", 12.0, [1, 2, 4, 5, 6, 7, 8, 10, 16]),
    ]
    for idx, sc in enumerate(scenes):
        s_idx = int(sc.get("scene_index", idx + 1) or (idx + 1))
        s_title = str(sc.get("scene_title") or f"Scene {s_idx}")
        sc_cp = _to_plain(sc.get("crew_payroll_spec") or sc.get("crew_call_spec")) or {}
        c_hhmm, w_hhmm, p_hrs, act_chs = call_windows[idx % len(call_windows)]
        default_scene_calls.append(
            {
                "scene_number": s_idx,
                "scene_title": s_title,
                "crew_call_hhmm": str(sc_cp.get("crew_call_hhmm") or c_hhmm),
                "wrap_hhmm": str(sc_cp.get("wrap_hhmm") or w_hhmm),
                "projected_hours": float(sc_cp.get("projected_hours", p_hrs)),
                "active_channels": list(sc_cp.get("active_channels") or act_chs),
                "turnaround_ok": bool(sc_cp.get("turnaround_ok", True)),
            }
        )

    scene_title_map = {
        int(sc.get("scene_index", i + 1) or (i + 1)): str(sc.get("scene_title") or f"Scene {i + 1}")
        for i, sc in enumerate(scenes)
    }

    def _norm_crew_dept(raw_dept: str) -> str:
        d = str(raw_dept or "production").strip().lower()
        if d in ("camera", "aerial"):
            return "camera"
        if d in ("grip", "electric", "grip_electric", "stunt/grip"):
            return "grip_electric"
        if d in ("sound",):
            return "sound"
        if d in ("art/food", "wardrobe", "hmu", "art_hmu"):
            return "art_hmu"
        return "production"

    if isinstance(plain, dict) and (
        plain.get("crew_roster")
        or plain.get("deal_memos")
        or plain.get("walkie_channels")
        or plain.get("scene_calls")
        or plain.get("scene_crew")
        or plain.get("manifest_id")
    ):
        result = dict(plain)
        result.setdefault("project_title", project_title)
        result.setdefault("domain_archetype", domain_archetype)
        result.setdefault("project_slug", project_slug)
        result.setdefault("manifest_version", __version__)
        result.setdefault("manifest_id", f"CREW-{project_slug.upper()[:10]}")
        if result.get("crew_comms_token") and not result.get("crew_payroll_token"):
            result["crew_payroll_token"] = str(result["crew_comms_token"])

        raw_roster = result.get("crew_roster") or result.get("deal_memos") or default_roster
        roster = []
        for r_raw in raw_roster:
            if not isinstance(r_raw, dict):
                continue
            r = dict(r_raw)
            r["department"] = _norm_crew_dept(str(r.get("department") or "production"))
            r["union_local"] = str(r.get("union_local") or "IATSE").replace("_", " ").upper()
            hrly = float(r.get("base_hourly_usd") if r.get("base_hourly_usd") is not None else r.get("hourly_rate_usd", 80.0))
            hrs = float(r.get("projected_hours") if r.get("projected_hours") is not None else r.get("scheduled_hours", 10.0))
            r["base_hourly_usd"] = hrly
            r["projected_hours"] = hrs
            wf = _calc_waterfall_pay(hrly, hrs)
            for k, v in wf.items():
                if k == "total_day_rate_usd" and r.get("total_day_cost_usd") is not None:
                    r.setdefault("total_day_rate_usd", float(r["total_day_cost_usd"]))
                else:
                    r.setdefault(k, v)
            r.setdefault("turnaround_hours", 11.5)
            r.setdefault("turnaround_ok", float(r["turnaround_hours"]) >= 10.0)
            if not r.get("walkie_channel"):
                dept_ch = {"camera": 4, "grip_electric": 5, "sound": 7, "art_hmu": 9, "production": 2}
                r["walkie_channel"] = dept_ch.get(r["department"], 2)
            roster.append(r)
        result["crew_roster"] = roster or default_roster

        # Merge live walkie_channels from MasterCrewPayrollCommsManifest into full 16-ch grid
        raw_chs = [dict(c) for c in (result.get("walkie_channels") or []) if isinstance(c, dict)]
        by_num: Dict[int, Dict[str, Any]] = {int(dc["channel_num"]): dict(dc) for dc in default_walkie_channels}
        for rc in raw_chs:
            ch_n = int(rc.get("channel_number") or rc.get("channel_num") or 1)
            base_ch = dict(by_num.get(ch_n, {
                "channel_num": ch_n,
                "label": f"Channel {ch_n:02d}",
                "freq_mhz": "464.5000",
                "department": "production",
                "is_ifb": False,
                "is_emergency": False,
                "active_scenes": list(scene_nums),
            }))
            base_ch["channel_num"] = ch_n
            if rc.get("label"):
                base_ch["label"] = str(rc["label"])
            if rc.get("scope"):
                base_ch["department"] = _norm_crew_dept(str(rc["scope"]).split("_")[0])
            if "emergency_override" in rc or "is_emergency" in rc:
                base_ch["is_emergency"] = bool(rc.get("is_emergency") or rc.get("emergency_override"))
            if rc.get("ctcss_privacy_code"):
                base_ch["ctcss_privacy_code"] = str(rc["ctcss_privacy_code"])
            by_num[ch_n] = base_ch
        result["walkie_channels"] = [by_num[n] for n in sorted(by_num.keys())]

        raw_calls = result.get("scene_calls") or result.get("scene_crew") or default_scene_calls
        sc_calls = []
        for idx, sc_raw in enumerate(raw_calls):
            if not isinstance(sc_raw, dict):
                continue
            sc_c = dict(sc_raw)
            s_num = int(sc_c.get("scene_number", idx + 1) or (idx + 1))
            sc_c["scene_number"] = s_num
            sc_c.setdefault("scene_title", scene_title_map.get(s_num, f"Scene {s_num}"))
            sc_c["crew_call_hhmm"] = str(sc_c.get("crew_call_hhmm") or sc_c.get("call_hhmm") or "07:00")
            sc_c["wrap_hhmm"] = str(sc_c.get("wrap_hhmm") or "18:00")
            sc_c["projected_hours"] = float(
                sc_c.get("projected_hours")
                if sc_c.get("projected_hours") is not None
                else sc_c.get("projected_shoot_hours", 11.0)
            )
            sc_c.setdefault("active_channels", [1, 2, 4, 5, 6, 7, 16])
            sc_c.setdefault("turnaround_ok", True)
            sc_calls.append(sc_c)
        result["scene_calls"] = sc_calls or default_scene_calls
    else:
        result = {
            "project_title": project_title,
            "domain_archetype": domain_archetype,
            "project_slug": project_slug,
            "manifest_version": __version__,
            "manifest_id": f"CREW-{project_slug.upper()[:10]}",
            "crew_roster": default_roster,
            "walkie_channels": default_walkie_channels,
            "scene_calls": default_scene_calls,
        }

    roster_list = result["crew_roster"]
    computed_labor = round(sum(float(r.get("total_day_rate_usd", 0.0)) for r in roster_list), 2)
    total_labor = round(float(result.get("total_crew_payroll_usd") or result.get("total_labor_usd") or computed_labor), 2)
    cap_usd = round(float(result.get("aicp_section_b_cap_usd") or max(total_labor * 1.18, 12500.0)), 2)
    headroom_usd = round(cap_usd - total_labor, 2)
    headroom_pct = round((headroom_usd / max(1.0, cap_usd)) * 100.0, 1)
    max_hrs = max([float(r.get("projected_hours", 10.0)) for r in roster_list] or [10.0])
    turn_ok = bool(result.get("all_turnaround_ok", True)) and all(bool(r.get("turnaround_ok", True)) for r in roster_list) and all(
        bool(sc_c.get("turnaround_ok", True)) for sc_c in result["scene_calls"]
    )
    emerg_chs = [c for c in result["walkie_channels"] if c.get("is_emergency")]
    emerg_ch_num = int(emerg_chs[0].get("channel_num", 16)) if emerg_chs else 16

    result["total_labor_usd"] = total_labor
    result["aicp_section_b_cap_usd"] = cap_usd
    result["aicp_headroom_usd"] = headroom_usd
    result["aicp_headroom_pct"] = headroom_pct
    result["max_projected_hours"] = round(max_hrs, 1)
    result["turnaround_ok"] = turn_ok
    result["emergency_channel"] = emerg_ch_num
    result.setdefault(
        "crew_payroll_token",
        f"CREW-{_sha256_hex(f'{project_slug}:crew:{len(roster_list)}')[:12].upper()}",
    )
    return result


def build_v229_hud_css() -> str:
    """Builds scoped dark-room cinema CSS for #modal-temporal-identity and #modal-crew-payroll-comms."""
    return """
    /* v2.29.0 Temporal Identity & Drift QA (PM-FEAT-057) + Below-the-Line Crew Roster, Overtime Waterfall & Walkie/IFB Comms (PM-FEAT-058) HUDs */
    #modal-temporal-identity,
    #modal-crew-payroll-comms {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(7, 8, 11, 0.92);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      z-index: 10130;
      align-items: center;
      justify-content: center;
      padding: 20px;
    }
    .v229-modal-card {
      background: #0E1017;
      color: #F8FAFC;
      border: 1px solid #38BDF8;
      border-radius: 10px;
      width: 100%;
      max-width: 1240px;
      max-height: 92vh;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.92);
    }
    .v229-modal-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 14px 20px;
      background: #141722;
      border-bottom: 1px solid #334155;
    }
    .v229-modal-title {
      margin: 0;
      font-family: var(--font-sans, 'Space Grotesk', system-ui, -apple-system, sans-serif);
      font-size: 16px;
      font-weight: 700;
      color: #F8FAFC;
    }
    .v229-modal-sub {
      display: block;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
      color: #CBD5E1;
      margin-top: 2px;
    }
    .v229-close-btn {
      min-width: 44px;
      min-height: 44px;
      padding: 8px 14px;
      background: #1E293B;
      color: #F8FAFC;
      border: 1px solid #475569;
      border-radius: 6px;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }
    .v229-close-btn:hover {
      background: #334155;
      border-color: #38BDF8;
    }
    .v229-close-btn:focus-visible,
    .v229-dl-btn:focus-visible,
    .v229-pill-btn:focus-visible {
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    .v229-modal-body {
      padding: 18px 20px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    .v229-kpi-row {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      background: #141722;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 10px 14px;
    }
    .v229-badge-group {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .v229-badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
      font-weight: 700;
    }
    .v229-badge-pass {
      background: #064E3B;
      color: #A7F3D0;
      border: 1px solid #10B981;
    }
    .v229-badge-info {
      background: #0C4A6E;
      color: #E0F2FE;
      border: 1px solid #38BDF8;
    }
    .v229-badge-warn {
      background: #78350F;
      color: #FDE68A;
      border: 1px solid #F59E0B;
    }
    .v229-badge-fail {
      background: #7F1D1D;
      color: #FECACA;
      border: 1px solid #EF4444;
    }
    .v229-code {
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11.5px;
      color: #E2E8F0;
    }
    .v229-sub {
      font-size: 11.5px;
      color: #CBD5E1;
    }
    .v229-section-title {
      margin: 4px 0 0;
      font-family: var(--font-sans, 'Space Grotesk', system-ui, -apple-system, sans-serif);
      font-size: 13px;
      font-weight: 700;
      color: #BAE6FD;
    }
    .v229-svg-frame {
      background: #05070B;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .v229-svg-frame svg {
      width: 100%;
      height: auto;
      display: block;
      border-radius: 4px;
    }
    .v229-controls-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      background: #0B1120;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 10px 12px;
    }
    .v229-pill-group {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .v229-pill-btn {
      min-width: 44px;
      min-height: 44px;
      padding: 6px 12px;
      border-radius: 999px;
      background: #141722;
      color: #E2E8F0;
      border: 1px solid #475569;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
      font-weight: 700;
      cursor: pointer;
    }
    .v229-pill-btn:hover {
      border-color: #38BDF8;
      background: #1E293B;
    }
    .v229-pill-btn.active {
      background: #0369A1;
      color: #FFFFFF;
      border-color: #38BDF8;
    }
    .v229-grid-2 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
      gap: 12px;
    }
    .v229-panel {
      background: #141722;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      overflow-x: auto;
    }
    .v229-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
    }
    .v229-table th,
    .v229-table td {
      border: 1px solid #334155;
      padding: 8px 10px;
      text-align: left;
      vertical-align: middle;
    }
    .v229-table th {
      background: #1E293B;
      color: #F8FAFC;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
    }
    .v229-row-active {
      background: rgba(56, 189, 248, 0.14);
      outline: 1px solid #38BDF8;
    }
    .v229-actions-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: flex-end;
      align-items: center;
    }
    .v229-dl-btn {
      min-width: 44px;
      min-height: 44px;
      background: #0369A1;
      color: #FFFFFF;
      border: 1px solid #38BDF8;
      border-radius: 5px;
      padding: 8px 14px;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11.5px;
      font-weight: 700;
      cursor: pointer;
    }
    .v229-dl-btn:hover {
      background: #0284C7;
    }
    .v229-btn-secondary {
      background: #1E293B;
      border-color: #64748B;
    }
    .v229-btn-secondary:hover {
      background: #334155;
      border-color: #38BDF8;
    }
    @media (prefers-reduced-motion: reduce) {
      #modal-temporal-identity *,
      #modal-crew-payroll-comms * {
        transition: none !important;
      }
    }
    """


def build_v229_hud_html(
    bible: Any,
    scenes_data: Any = None,
    identity_state: Optional[Dict[str, Any]] = None,
    crew_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds HTML modal markup for #modal-temporal-identity and #modal-crew-payroll-comms."""
    if identity_state is None:
        identity_state = synthesize_v229_temporal_identity_state(bible, scenes_payload=scenes_data)
    if crew_state is None:
        crew_state = synthesize_v229_crew_payroll_state(bible, scenes_payload=scenes_data)

    # PM-FEAT-057: Temporal Identity & Drift QA
    ti_verdicts = identity_state.get("scene_verdicts") or []
    ti_anchors = identity_state.get("anchors") or []
    ti_overall_lbl, ti_overall_cls = _verdict_badge(str(identity_state.get("overall_verdict", "locked")))

    anchor_rows: List[str] = []
    for anc in ti_anchors:
        a_lbl, a_cls = _verdict_badge(str(anc.get("status", "locked")))
        anchor_rows.append(
            f'<tr>'
            f'<td><strong class="v229-code">{html_escape(str(anc.get("anchor_tag", "<image_1>")))}</strong>'
            f'<div class="v229-sub">{html_escape(str(anc.get("plate_ref", "")))}</div></td>'
            f'<td><span class="v229-code">{html_escape(str(anc.get("role", "")))}</span>'
            f'<div class="v229-sub">Hash: {html_escape(str(anc.get("embedding_hash", "")))}</div></td>'
            f'<td><code class="v229-code">{float(anc.get("lock_strength", 0.95)):.2f}</code></td>'
            f'<td><span class="v229-badge {a_cls}">{html_escape(a_lbl)}</span></td>'
            f'</tr>'
        )
    anchor_tbody_html = "\n".join(anchor_rows)

    ti_scene_rows: List[str] = []
    for sv in ti_verdicts:
        s_num = int(sv.get("scene_number", 1))
        v_raw = str(sv.get("verdict", "locked")).lower()
        v_lbl, v_cls = _verdict_badge(v_raw)
        anchors_html = " ".join(
            f'<span class="v229-badge v229-badge-info">{html_escape(str(tag))}</span>'
            for tag in (sv.get("active_anchors") or [])
        )
        fl_score = float(sv.get("flicker_risk_score", 0.06))
        fl_label = "LOW" if fl_score <= 0.10 else ("ELEVATED" if fl_score <= 0.15 else "HIGH")
        ti_scene_rows.append(
            f'<tr data-v229-ti-scene="{s_num}" data-v229-ti-verdict="{html_escape(v_raw)}">'
            f'<td><strong class="v229-code">SC{s_num:02d}</strong>'
            f'<div class="v229-sub">{html_escape(str(sv.get("scene_title", "")))}</div></td>'
            f'<td>{anchors_html}</td>'
            f'<td><code class="v229-code">{float(sv.get("cosine_similarity", 0.93)):.3f}</code>'
            f'<div class="v229-sub">ΔE {float(sv.get("delta_e_drift", 1.0)):.2f}</div></td>'
            f'<td><code class="v229-code">{fl_score:.3f} ({fl_label})</code></td>'
            f'<td><span class="v229-badge {v_cls}">{html_escape(v_lbl)}</span></td>'
            f'</tr>'
        )
    ti_scenes_tbody_html = "\n".join(ti_scene_rows)

    # PM-FEAT-058: Below-the-Line Crew Roster, Overtime Waterfall & Walkie/IFB Comms
    roster = crew_state.get("crew_roster") or []
    sc_calls = crew_state.get("scene_calls") or []
    turn_ok = bool(crew_state.get("turnaround_ok", True))
    headroom_usd = float(crew_state.get("aicp_headroom_usd", 0.0))
    headroom_ok = headroom_usd >= 0.0

    roster_rows: List[str] = []
    for cr in roster:
        dept_raw = str(cr.get("department", "production")).lower()
        cr_turn_ok = bool(cr.get("turnaround_ok", True))
        t_badge_cls = "v229-badge-pass" if cr_turn_ok else "v229-badge-fail"
        roster_rows.append(
            f'<tr data-v229-crew-dept="{html_escape(dept_raw)}">'
            f'<td><strong class="v229-code">{html_escape(str(cr.get("crew_id", "")))} · {html_escape(str(cr.get("role_title", "")))}</strong>'
            f'<div class="v229-sub">{html_escape(_crew_dept_label(dept_raw))} · {html_escape(str(cr.get("union_local", "")))} · CH {int(cr.get("walkie_channel", 2)):02d}</div></td>'
            f'<td><code class="v229-code">${float(cr.get("straight_8h_usd", 0.0)):,.0f}</code>'
            f'<div class="v229-sub">1.5×: ${float(cr.get("ot_10h_usd", 0.0)):,.0f} · 2×: ${float(cr.get("ot_12h_usd", 0.0)) + float(cr.get("golden_14h_usd", 0.0)):,.0f}</div></td>'
            f'<td><code class="v229-code">{float(cr.get("projected_hours", 10.0)):.1f}h</code></td>'
            f'<td><span class="v229-badge {t_badge_cls}">{float(cr.get("turnaround_hours", 11.5)):.1f}h {"OK" if cr_turn_ok else "SHORT"}</span></td>'
            f'<td><strong class="v229-code">${float(cr.get("total_day_rate_usd", 0.0)):,.2f}</strong></td>'
            f'</tr>'
        )
    roster_tbody_html = "\n".join(roster_rows)

    crew_scene_rows: List[str] = []
    for sc_c in sc_calls:
        s_num = int(sc_c.get("scene_number", 1))
        chs = ", ".join(f"CH{int(c):02d}" for c in (sc_c.get("active_channels") or []))
        sc_turn = bool(sc_c.get("turnaround_ok", True))
        crew_scene_rows.append(
            f'<tr data-v229-crew-scene="{s_num}">'
            f'<td><strong class="v229-code">SC{s_num:02d}</strong>'
            f'<div class="v229-sub">{html_escape(str(sc_c.get("scene_title", "")))}</div></td>'
            f'<td><code class="v229-code">{html_escape(str(sc_c.get("crew_call_hhmm", "07:00")))} → {html_escape(str(sc_c.get("wrap_hhmm", "18:00")))}</code>'
            f'<div class="v229-sub">{float(sc_c.get("projected_hours", 11.0)):.1f}h Shoot Day</div></td>'
            f'<td><code class="v229-code">{html_escape(chs)}</code></td>'
            f'<td><span class="v229-badge {"v229-badge-pass" if sc_turn else "v229-badge-fail"}">{"TURNAROUND OK" if sc_turn else "VIOLATION"}</span></td>'
            f'</tr>'
        )
    crew_scenes_tbody_html = "\n".join(crew_scene_rows)

    return f"""
<!-- v2.29.0 PM-FEAT-057: Temporal Identity & Drift QA HUD -->
<div id="modal-temporal-identity" role="dialog" aria-modal="true" aria-labelledby="v229TemporalIdentityTitle" tabindex="-1">
  <div class="v229-modal-card">
    <div class="v229-modal-header">
      <div>
        <h2 id="v229TemporalIdentityTitle" class="v229-modal-title">Temporal Identity &amp; Cross-Shot Drift QA</h2>
        <span class="v229-modal-sub">{html_escape(str(identity_state["project_title"]))} · &lt;image_1..3&gt; Reference Anchor Cosine Similarity &amp; Flicker Gate [F8]</span>
      </div>
      <button type="button" class="v229-close-btn" id="v229TemporalIdentityCloseBtn" onclick="toggleV229TemporalIdentityHUD(false)" aria-label="Close Temporal Identity and Drift QA HUD">Close [Esc]</button>
    </div>
    <div class="v229-modal-body">
      <div class="v229-kpi-row">
        <div class="v229-badge-group">
          <span class="v229-badge {ti_overall_cls}" id="v229-ti-overall-badge">QA Gate: {html_escape(ti_overall_lbl)}</span>
          <span class="v229-badge v229-badge-info">Mean Cosine: {float(identity_state.get("mean_cosine_similarity", 0.93)):.3f}</span>
          <span class="v229-badge v229-badge-pass">Min Floor: {float(identity_state.get("min_cosine_similarity", 0.91)):.3f} (Gate ≥ {float(identity_state.get("locked_threshold", 0.88)):.2f})</span>
          <span class="v229-badge {'v229-badge-pass' if float(identity_state.get('max_flicker_risk', 0.08)) <= float(identity_state.get('flicker_ceiling', 0.15)) else 'v229-badge-warn'}">Max Flicker Risk: {float(identity_state.get("max_flicker_risk", 0.08)):.3f}</span>
        </div>
        <span class="v229-sub">Token: <strong class="v229-code">{html_escape(str(identity_state.get("identity_token", "TIQA-OMNI")))}</strong> · Locked: <strong class="v229-code">{int(identity_state.get("locked_count", 0))}/{len(ti_verdicts)}</strong></span>
      </div>

      <div class="v229-controls-bar">
        <div class="v229-pill-group" role="group" aria-label="Filter Per-Scene Drift QA by Verdict">
          <button type="button" class="v229-pill-btn active" data-v229-verdict-pill="all" aria-pressed="true" onclick="filterV229TemporalVerdict('all')">All ({len(ti_verdicts)})</button>
          <button type="button" class="v229-pill-btn" data-v229-verdict-pill="locked" aria-pressed="false" onclick="filterV229TemporalVerdict('locked')">Locked ({int(identity_state.get("locked_count", 0))})</button>
          <button type="button" class="v229-pill-btn" data-v229-verdict-pill="reinject_anchor" aria-pressed="false" onclick="filterV229TemporalVerdict('reinject_anchor')">Reinject ({int(identity_state.get("reinject_count", 0))})</button>
          <button type="button" class="v229-pill-btn" data-v229-verdict-pill="retake_required" aria-pressed="false" onclick="filterV229TemporalVerdict('retake_required')">Retake ({int(identity_state.get("retake_count", 0))})</button>
        </div>
        <span class="v229-code" id="v229-ti-readout" aria-live="polite">Playhead Sync Ready · Cosine Sparkline &amp; Anchor Lock</span>
      </div>

      <h3 class="v229-section-title">Cross-Shot Cosine-Similarity Sparkline, Flicker Risk Threshold Band &amp; &lt;image_1..3&gt; Anchor Badges</h3>
      <div class="v229-svg-frame">
        <svg id="temporal-identity-drift-svg" viewBox="0 0 920 270" role="img" aria-label="Temporal Identity Cross-Shot Cosine Similarity Sparkline, Flicker Risk Threshold Band, and Reference Anchor Badges"></svg>
      </div>

      <div class="v229-grid-2">
        <div class="v229-panel">
          <h3 class="v229-section-title">Reference Anchor Plates (&lt;image_1..3&gt; Identity Locks)</h3>
          <table class="v229-table" aria-label="Reference Anchor Plates Table">
            <thead>
              <tr>
                <th>Anchor Tag</th>
                <th>Subject / Hash</th>
                <th>Strength</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody id="v229-ti-anchors-tbody">
              {anchor_tbody_html}
            </tbody>
          </table>
        </div>

        <div class="v229-panel">
          <h3 class="v229-section-title">Per-Scene Identity Drift &amp; Flicker Verdict (Playhead Synced)</h3>
          <table class="v229-table" aria-label="Per-Scene Temporal Identity Drift QA Table">
            <thead>
              <tr>
                <th>Scene</th>
                <th>Anchors</th>
                <th>Cosine / ΔE</th>
                <th>Flicker Risk</th>
                <th>Verdict</th>
              </tr>
            </thead>
            <tbody id="v229-ti-scenes-tbody">
              {ti_scenes_tbody_html}
            </tbody>
          </table>
        </div>
      </div>

      <div class="v229-actions-row">
        <button type="button" class="v229-dl-btn" id="btn-dl-v229-ti-csv" onclick="downloadV229IdentityCsv()">⤓ temporal_identity_qa_report.csv</button>
        <button type="button" class="v229-dl-btn v229-btn-secondary" id="btn-dl-v229-ti-json" onclick="downloadV229AnchorManifestJson()">⤓ anchor_reinject_manifest.json</button>
      </div>
    </div>
  </div>
</div>

<!-- v2.29.0 PM-FEAT-058: Below-the-Line Crew Roster, Overtime Waterfall & Walkie/IFB Comms HUD -->
<div id="modal-crew-payroll-comms" role="dialog" aria-modal="true" aria-labelledby="v229CrewPayrollTitle" tabindex="-1">
  <div class="v229-modal-card">
    <div class="v229-modal-header">
      <div>
        <h2 id="v229CrewPayrollTitle" class="v229-modal-title">Below-the-Line Crew Roster, Overtime Waterfall &amp; Walkie/IFB Comms</h2>
        <span class="v229-modal-sub">{html_escape(str(crew_state["project_title"]))} · 8h/10h/12h/14h Overtime Tiers, AICP Section B Headroom &amp; 16-Ch Radio Grid [F9]</span>
      </div>
      <button type="button" class="v229-close-btn" id="v229CrewPayrollCloseBtn" onclick="toggleV229CrewPayrollHUD(false)" aria-label="Close Crew Roster, Overtime Waterfall and Walkie Comms HUD">Close [Esc]</button>
    </div>
    <div class="v229-modal-body">
      <div class="v229-kpi-row">
        <div class="v229-badge-group">
          <span class="v229-badge {'v229-badge-pass' if headroom_ok else 'v229-badge-fail'}" id="v229-crew-cap-badge">AICP Sec B Headroom: ${headroom_usd:,.2f} ({float(crew_state.get("aicp_headroom_pct", 0.0)):.1f}%)</span>
          <span class="v229-badge {'v229-badge-pass' if turn_ok else 'v229-badge-fail'}">Turnaround Lock: {"VERIFIED" if turn_ok else "VIOLATION"}</span>
          <span class="v229-badge v229-badge-info">Max Day: {float(crew_state.get("max_projected_hours", 12.0)):.1f}h</span>
          <span class="v229-badge v229-badge-fail">Emergency Radio: CH {int(crew_state.get("emergency_channel", 16)):02d}</span>
        </div>
        <span class="v229-sub">Token: <strong class="v229-code">{html_escape(str(crew_state.get("crew_payroll_token", "CREW-OMNI")))}</strong> · Labor Total: <strong class="v229-code">${float(crew_state.get("total_labor_usd", 0.0)):,.2f}</strong></span>
      </div>

      <div class="v229-controls-bar">
        <div class="v229-pill-group" role="group" aria-label="Filter Below-the-Line Crew Roster by Department">
          <button type="button" class="v229-pill-btn active" data-v229-crew-pill="all" aria-pressed="true" onclick="filterV229CrewDept('all')">All ({len(roster)})</button>
          <button type="button" class="v229-pill-btn" data-v229-crew-pill="camera" aria-pressed="false" onclick="filterV229CrewDept('camera')">Camera</button>
          <button type="button" class="v229-pill-btn" data-v229-crew-pill="grip_electric" aria-pressed="false" onclick="filterV229CrewDept('grip_electric')">Grip &amp; Electric</button>
          <button type="button" class="v229-pill-btn" data-v229-crew-pill="sound" aria-pressed="false" onclick="filterV229CrewDept('sound')">Sound</button>
          <button type="button" class="v229-pill-btn" data-v229-crew-pill="art_hmu" aria-pressed="false" onclick="filterV229CrewDept('art_hmu')">Art &amp; HMU</button>
          <button type="button" class="v229-pill-btn" data-v229-crew-pill="production" aria-pressed="false" onclick="filterV229CrewDept('production')">Production</button>
        </div>
        <span class="v229-code" id="v229-crew-readout" aria-live="polite">Overtime Waterfall &amp; 16-Ch Walkie/IFB Grid · Playhead Sync Ready</span>
      </div>

      <h3 class="v229-section-title">8h / 10h / 12h / 14h Overtime Waterfall, AICP Sec B Headroom &amp; 16-Channel Walkie/IFB Radio Grid</h3>
      <div class="v229-svg-frame">
        <svg id="crew-overtime-walkie-svg" viewBox="0 0 920 280" role="img" aria-label="Below-the-Line Crew 8h/10h/12h/14h Overtime Waterfall Bars, AICP Section B Headroom, Turnaround Badges, and 16-Channel Walkie/IFB Frequency Grid"></svg>
      </div>

      <div class="v229-grid-2">
        <div class="v229-panel">
          <h3 class="v229-section-title">Below-the-Line Crew Roster &amp; Overtime Waterfall</h3>
          <table class="v229-table" aria-label="Below-the-Line Crew Roster and Overtime Waterfall Table">
            <thead>
              <tr>
                <th>Role / Local / CH</th>
                <th>8h / 10h / 12h+</th>
                <th>Hours</th>
                <th>Turnaround</th>
                <th>Day Total</th>
              </tr>
            </thead>
            <tbody id="v229-crew-roster-tbody">
              {roster_tbody_html}
            </tbody>
          </table>
        </div>

        <div class="v229-panel">
          <h3 class="v229-section-title">Per-Scene Crew Call/Wrap &amp; Active Walkie Channels (Playhead Synced)</h3>
          <table class="v229-table" aria-label="Per-Scene Crew Call, Wrap, and Active Radio Channels Table">
            <thead>
              <tr>
                <th>Scene</th>
                <th>Call → Wrap</th>
                <th>Active Walkie/IFB</th>
                <th>Gate</th>
              </tr>
            </thead>
            <tbody id="v229-crew-scenes-tbody">
              {crew_scenes_tbody_html}
            </tbody>
          </table>
        </div>
      </div>

      <div class="v229-actions-row">
        <button type="button" class="v229-dl-btn" id="btn-dl-v229-crew-csv" onclick="downloadV229CrewPayrollCsv()">⤓ crew_overtime_payroll_aicp_b.csv</button>
        <button type="button" class="v229-dl-btn v229-btn-secondary" id="btn-dl-v229-walkie-md" onclick="downloadV229WalkiePlanMd()">⤓ walkie_ifb_channel_plan.md</button>
      </div>
    </div>
  </div>
</div>
"""


def build_v229_hud_js(
    bible: Any,
    scenes_data: Any = None,
    identity_state: Optional[Dict[str, Any]] = None,
    crew_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds interactive JS state, SVG renderers, filters, playhead sync, and Blob downloads for v2.29.0."""
    if identity_state is None:
        identity_state = synthesize_v229_temporal_identity_state(bible, scenes_payload=scenes_data)
    if crew_state is None:
        crew_state = synthesize_v229_crew_payroll_state(bible, scenes_payload=scenes_data)

    ti_json = _escape_json_for_script(identity_state)
    crew_json = _escape_json_for_script(crew_state)

    js_template = """
    // v2.29.0 Temporal Identity & Drift QA (PM-FEAT-057) + Crew Roster, Overtime Waterfall & Walkie/IFB Comms (PM-FEAT-058)
    const V229_IDENTITY_STATE = __IDENTITY_JSON__;
    const V229_CREW_STATE = __CREW_JSON__;
    window.V229_IDENTITY_STATE = V229_IDENTITY_STATE;
    window.V229_CREW_STATE = V229_CREW_STATE;

    let v229TemporalIdentityOpen = false;
    window.v229TemporalIdentityOpen = false;
    let lastV229IdentityOpener = null;

    let v229CrewPayrollOpen = false;
    window.v229CrewPayrollOpen = false;
    let lastV229CrewOpener = null;

    let _v229Initialized = false;
    let _v229ActivePlayheadScene = 1;
    let _v229ActiveVerdictFilter = 'all';
    let _v229ActiveCrewDeptFilter = 'all';

    const _v229CmdIdentity = { id: 'temporalidentity', name: 'Temporal Identity & Drift QA', dept: 'VFX', key: 'F8', fn: 'toggleV229TemporalIdentityHUD' };
    const _v229CmdCrew = { id: 'crewpayroll', name: 'Below-the-Line Crew Roster, Overtime & Walkie Comms', dept: 'Prep', key: 'F9', fn: 'toggleV229CrewPayrollHUD' };

    function _v229RegisterCommands() {
      if (typeof window.registerHudCommand === 'function') {
        window.registerHudCommand(_v229CmdIdentity);
        window.registerHudCommand(_v229CmdCrew);
      } else if (typeof V216_HUD_COMMANDS !== 'undefined' && Array.isArray(V216_HUD_COMMANDS)) {
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'temporalidentity')) V216_HUD_COMMANDS.push(_v229CmdIdentity);
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'crewpayroll')) V216_HUD_COMMANDS.push(_v229CmdCrew);
      }
    }
    _v229RegisterCommands();

    function _v229ShowToast(msg, type) {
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

    function _v229DownloadBlob(content, mime, filename, toastMsg) {
      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      _v229ShowToast(toastMsg);
    }

    function _v229SvgEl(tag, attrs) {
      const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
      Object.keys(attrs || {}).forEach((k) => el.setAttribute(k, String(attrs[k])));
      return el;
    }

    function _v229CsvCell(val) {
      const s = String(val == null ? '' : val);
      return '"' + s.replace(/"/g, '""') + '"';
    }

    function _v229TrapFocus(modal, onEscape) {
      if (!modal || modal.dataset.v229FocusBound) return;
      modal.dataset.v229FocusBound = '1';
      modal.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
          e.stopPropagation();
          onEscape();
          return;
        }
        if (e.key !== 'Tab') return;
        if (typeof _handleModalTabFocusTrap === 'function') return;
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

    window.filterV229TemporalVerdict = function(verdict) {
      _v229ActiveVerdictFilter = String(verdict || 'all').toLowerCase();
      document.querySelectorAll('[data-v229-verdict-pill]').forEach((btn) => {
        const isMatch = btn.getAttribute('data-v229-verdict-pill') === _v229ActiveVerdictFilter;
        btn.classList.toggle('active', isMatch);
        btn.setAttribute('aria-pressed', isMatch ? 'true' : 'false');
      });
      let visibleCount = 0;
      document.querySelectorAll('#v229-ti-scenes-tbody tr[data-v229-ti-verdict]').forEach((tr) => {
        const v = tr.getAttribute('data-v229-ti-verdict');
        const show = _v229ActiveVerdictFilter === 'all' || v === _v229ActiveVerdictFilter;
        tr.style.display = show ? '' : 'none';
        if (show) visibleCount += 1;
      });
      const readout = document.getElementById('v229-ti-readout');
      if (readout) {
        readout.textContent = 'Filter: ' + _v229ActiveVerdictFilter.toUpperCase() + ' (' + visibleCount + ' scenes) · SC' + String(_v229ActivePlayheadScene).padStart(2, '0') + ' Active';
      }
    };

    window.renderV229TemporalIdentitySvg = function(activeSceneIdx) {
      const svg = document.getElementById('temporal-identity-drift-svg');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const sIdx = Number(activeSceneIdx || _v229ActivePlayheadScene || 1);
      const verdicts = V229_IDENTITY_STATE.scene_verdicts || [];
      const anchors = V229_IDENTITY_STATE.anchors || [];
      const activeSc = verdicts.find((v) => Number(v.scene_number) === sIdx) || verdicts[0] || {};

      document.querySelectorAll('#v229-ti-scenes-tbody tr[data-v229-ti-scene]').forEach((tr) => {
        tr.classList.toggle('v229-row-active', Number(tr.getAttribute('data-v229-ti-scene')) === sIdx);
      });

      const W = 920;
      const H = 270;
      svg.appendChild(_v229SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      // Left Panel: Cross-Shot Cosine-Similarity Sparkline & Flicker Risk Band
      svg.appendChild(_v229SvgEl('rect', { x: 14, y: 14, width: 560, height: 222, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrL = _v229SvgEl('text', { x: 26, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 10.5, 'font-weight': 700 });
      hdrL.textContent = 'CROSS-SHOT COSINE-SIMILARITY SPARKLINE & FLICKER THRESHOLD BAND';
      svg.appendChild(hdrL);

      const chartX = 64;
      const chartY = 50;
      const chartW = 490;
      const chartH = 152;
      const yMin = 0.70;
      const yMax = 1.00;
      const valToY = (val) => chartY + (1 - Math.max(0, Math.min(1, (val - yMin) / (yMax - yMin)))) * chartH;

      const lockY = valToY(Number(V229_IDENTITY_STATE.locked_threshold || 0.88));
      const retakeY = valToY(Number(V229_IDENTITY_STATE.retake_threshold || 0.80));

      // Shaded Flicker-Risk & Retake Threshold Bands
      svg.appendChild(_v229SvgEl('rect', { x: chartX, y: chartY, width: chartW, height: Math.max(2, lockY - chartY).toFixed(1), fill: 'rgba(16, 185, 129, 0.08)' }));
      svg.appendChild(_v229SvgEl('rect', { x: chartX, y: lockY.toFixed(1), width: chartW, height: Math.max(2, retakeY - lockY).toFixed(1), fill: 'rgba(245, 158, 11, 0.14)' }));
      svg.appendChild(_v229SvgEl('rect', { x: chartX, y: retakeY.toFixed(1), width: chartW, height: Math.max(2, (chartY + chartH) - retakeY).toFixed(1), fill: 'rgba(239, 68, 68, 0.16)' }));

      svg.appendChild(_v229SvgEl('line', { x1: chartX, y1: lockY.toFixed(1), x2: chartX + chartW, y2: lockY.toFixed(1), stroke: '#10B981', 'stroke-width': 1, 'stroke-dasharray': '4,3' }));
      svg.appendChild(_v229SvgEl('line', { x1: chartX, y1: retakeY.toFixed(1), x2: chartX + chartW, y2: retakeY.toFixed(1), stroke: '#EF4444', 'stroke-width': 1, 'stroke-dasharray': '4,3' }));

      [1.00, 0.88, 0.80, 0.70].forEach((tick) => {
        const ty = valToY(tick);
        const tLbl = _v229SvgEl('text', { x: chartX - 6, y: (ty + 3).toFixed(1), fill: '#94A3B8', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.5, 'text-anchor': 'end' });
        tLbl.textContent = tick.toFixed(2);
        svg.appendChild(tLbl);
      });

      const nPts = Math.max(1, verdicts.length);
      const pts = verdicts.map((sv, idx) => {
        const px = nPts === 1 ? chartX + chartW * 0.5 : chartX + 24 + (idx / (nPts - 1)) * (chartW - 48);
        const py = valToY(Number(sv.cosine_similarity || 0.92));
        return { x: px, y: py, sv: sv };
      });

      if (pts.length > 1) {
        const polyPts = pts.map((p) => p.x.toFixed(1) + ',' + p.y.toFixed(1)).join(' ');
        svg.appendChild(_v229SvgEl('polyline', { fill: 'none', stroke: '#38BDF8', 'stroke-width': 2.4, points: polyPts }));
      }

      pts.forEach((p) => {
        const isAct = Number(p.sv.scene_number) === sIdx;
        const vStr = String(p.sv.verdict || 'locked').toLowerCase();
        const dotCol = vStr === 'locked' ? '#10B981' : (vStr === 'reinject_anchor' ? '#F59E0B' : '#EF4444');
        if (isAct) {
          svg.appendChild(_v229SvgEl('line', { x1: p.x.toFixed(1), y1: chartY, x2: p.x.toFixed(1), y2: chartY + chartH, stroke: '#FACC15', 'stroke-width': 1.5, 'stroke-dasharray': '3,2' }));
          svg.appendChild(_v229SvgEl('circle', { cx: p.x.toFixed(1), cy: p.y.toFixed(1), r: 9, fill: 'none', stroke: '#FACC15', 'stroke-width': 2 }));
        }
        svg.appendChild(_v229SvgEl('circle', { cx: p.x.toFixed(1), cy: p.y.toFixed(1), r: 5, fill: dotCol, stroke: '#F8FAFC', 'stroke-width': 1.2 }));
        const xLbl = _v229SvgEl('text', { x: p.x.toFixed(1), y: chartY + chartH + 16, fill: isAct ? '#FACC15' : '#CBD5E1', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.8, 'font-weight': isAct ? 700 : 400, 'text-anchor': 'middle' });
        xLbl.textContent = 'SC' + String(p.sv.scene_number).padStart(2, '0');
        svg.appendChild(xLbl);
      });

      // Right Panel: Reference Anchor Badges (<image_1..3>) + Active Playhead Scene Callout
      svg.appendChild(_v229SvgEl('rect', { x: 588, y: 14, width: 318, height: 222, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrR = _v229SvgEl('text', { x: 602, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 10.5, 'font-weight': 700 });
      hdrR.textContent = 'REFERENCE ANCHOR LOCKS (<image_1..3>)';
      svg.appendChild(hdrR);

      anchors.slice(0, 3).forEach((anc, ai) => {
        const ay = 46 + ai * 30;
        const ok = String(anc.status || 'locked').toLowerCase() === 'locked';
        svg.appendChild(_v229SvgEl('rect', { x: 602, y: ay, width: 290, height: 24, rx: 4, fill: ok ? '#064E3B' : '#78350F', stroke: ok ? '#10B981' : '#F59E0B', 'stroke-width': 1 }));
        const at = _v229SvgEl('text', { x: 610, y: ay + 15.5, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.6, 'font-weight': 700 });
        at.textContent = String(anc.anchor_tag || '<image_' + (ai + 1) + '>') + ' · ' + String(anc.role || '').slice(0, 22) + ' (' + Number(anc.lock_strength || 0.95).toFixed(2) + ')';
        svg.appendChild(at);
      });

      svg.appendChild(_v229SvgEl('rect', { x: 602, y: 140, width: 290, height: 84, rx: 5, fill: '#141722', stroke: '#FACC15', 'stroke-width': 1.4 }));
      const actHdr = _v229SvgEl('text', { x: 612, y: 158, fill: '#FACC15', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9.8, 'font-weight': 700 });
      actHdr.textContent = 'ACTIVE PLAYHEAD: SC' + String(sIdx).padStart(2, '0') + ' — ' + String(activeSc.scene_title || 'Scene ' + sIdx).slice(0, 20);
      svg.appendChild(actHdr);

      const actL1 = _v229SvgEl('text', { x: 612, y: 176, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9.2 });
      actL1.textContent = 'Cosine Sim: ' + Number(activeSc.cosine_similarity || 0.93).toFixed(3) + ' · Drift ΔE: ' + Number(activeSc.delta_e_drift || 1.0).toFixed(2);
      svg.appendChild(actL1);

      const actL2 = _v229SvgEl('text', { x: 612, y: 194, fill: '#E2E8F0', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9.2 });
      actL2.textContent = 'Flicker Risk: ' + Number(activeSc.flicker_risk_score || 0.06).toFixed(3) + ' · Anchors: ' + (activeSc.active_anchors || []).length;
      svg.appendChild(actL2);

      const vAct = String(activeSc.verdict || 'locked').toUpperCase();
      const actL3 = _v229SvgEl('text', { x: 612, y: 212, fill: vAct === 'LOCKED' ? '#A7F3D0' : '#FDE68A', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9.2, 'font-weight': 700 });
      actL3.textContent = 'Verdict: ' + vAct;
      svg.appendChild(actL3);

      const leg = _v229SvgEl('text', { x: 16, y: 254, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9 });
      leg.textContent = 'Green Band ≥0.88 LOCKED · Amber Band 0.80–0.88 REINJECT ANCHOR · Red Band <0.80 RETAKE REQUIRED';
      svg.appendChild(leg);
    };

    window.syncV229TemporalPlayhead = function(sceneIdx) {
      const sIdx = Number(sceneIdx || _v229ActivePlayheadScene || 1);
      const verdicts = V229_IDENTITY_STATE.scene_verdicts || [];
      const activeSc = verdicts.find((v) => Number(v.scene_number) === sIdx) || verdicts[0];
      window.renderV229TemporalIdentitySvg(sIdx);
      const readout = document.getElementById('v229-ti-readout');
      if (readout && activeSc) {
        readout.textContent = 'SC' + String(sIdx).padStart(2, '0') + ' Active · Cosine ' + Number(activeSc.cosine_similarity || 0.93).toFixed(3) + ' · Flicker ' + Number(activeSc.flicker_risk_score || 0.06).toFixed(3) + ' · ' + String(activeSc.verdict || 'locked').toUpperCase();
      }
    };

    window.toggleV229TemporalIdentityHUD = function(forceOpen) {
      const modal = document.getElementById('modal-temporal-identity');
      const btn = document.getElementById('btn-temporal-identity-animatic');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v229TemporalIdentityOpen;
      if (!shouldOpen && !v229TemporalIdentityOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('temporalidentity');
        if (v229CrewPayrollOpen) window.toggleV229CrewPayrollHUD(false);
      }
      v229TemporalIdentityOpen = shouldOpen;
      window.v229TemporalIdentityOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV229IdentityOpener = openerEl;
        modal.style.display = 'flex';
        window.syncV229TemporalPlayhead(_v229ActivePlayheadScene);
        const closeBtn = document.getElementById('v229TemporalIdentityCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v229ShowToast('🧬 Temporal Identity & Drift QA HUD: ACTIVE [F8]');
      } else {
        modal.style.display = 'none';
        if (lastV229IdentityOpener && typeof lastV229IdentityOpener.focus === 'function') lastV229IdentityOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.downloadV229IdentityCsv = function() {
      const rows = [['Scene_Number', 'Scene_Title', 'Cosine_Similarity', 'Delta_E_Drift', 'Flicker_Risk', 'Active_Anchors', 'Verdict', 'Notes']];
      (V229_IDENTITY_STATE.scene_verdicts || []).forEach((sv) => {
        rows.push([
          sv.scene_number || 1,
          sv.scene_title || '',
          sv.cosine_similarity || 0.93,
          sv.delta_e_drift || 1.0,
          sv.flicker_risk_score || 0.06,
          (sv.active_anchors || []).join(';'),
          sv.verdict || 'locked',
          sv.notes || ''
        ]);
      });
      _v229DownloadBlob(
        rows.map((r) => r.map(_v229CsvCell).join(',')).join('\\n') + '\\n',
        'text/csv;charset=utf-8;',
        'temporal_identity_qa_report.csv',
        'Downloaded temporal_identity_qa_report.csv'
      );
    };

    window.downloadV229AnchorManifestJson = function() {
      _v229DownloadBlob(
        JSON.stringify(V229_IDENTITY_STATE, null, 2) + '\\n',
        'application/json;charset=utf-8;',
        'anchor_reinject_manifest.json',
        'Downloaded anchor_reinject_manifest.json'
      );
    };

    window.filterV229CrewDept = function(dept) {
      _v229ActiveCrewDeptFilter = String(dept || 'all').toLowerCase();
      document.querySelectorAll('[data-v229-crew-pill]').forEach((btn) => {
        const isMatch = btn.getAttribute('data-v229-crew-pill') === _v229ActiveCrewDeptFilter;
        btn.classList.toggle('active', isMatch);
        btn.setAttribute('aria-pressed', isMatch ? 'true' : 'false');
      });
      let visibleCount = 0;
      document.querySelectorAll('#v229-crew-roster-tbody tr[data-v229-crew-dept]').forEach((tr) => {
        const d = tr.getAttribute('data-v229-crew-dept');
        const show = _v229ActiveCrewDeptFilter === 'all' || d === _v229ActiveCrewDeptFilter;
        tr.style.display = show ? '' : 'none';
        if (show) visibleCount += 1;
      });
      window.renderV229CrewWalkieSvg(_v229ActivePlayheadScene);
      const readout = document.getElementById('v229-crew-readout');
      if (readout) {
        readout.textContent = 'Filter: ' + _v229ActiveCrewDeptFilter.toUpperCase() + ' (' + visibleCount + ' crew roles) · SC' + String(_v229ActivePlayheadScene).padStart(2, '0') + ' Active';
      }
    };

    window.renderV229CrewWalkieSvg = function(activeSceneIdx) {
      const svg = document.getElementById('crew-overtime-walkie-svg');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const sIdx = Number(activeSceneIdx || _v229ActivePlayheadScene || 1);
      const roster = (V229_CREW_STATE.crew_roster || []).filter((r) => _v229ActiveCrewDeptFilter === 'all' || String(r.department || '').toLowerCase() === _v229ActiveCrewDeptFilter);
      const channels = V229_CREW_STATE.walkie_channels || [];
      const sceneCalls = V229_CREW_STATE.scene_calls || [];
      const activeSc = sceneCalls.find((sc) => Number(sc.scene_number) === sIdx) || sceneCalls[0] || {};
      const activeChSet = new Set((activeSc.active_channels || []).map((c) => Number(c)));

      document.querySelectorAll('#v229-crew-scenes-tbody tr[data-v229-crew-scene]').forEach((tr) => {
        tr.classList.toggle('v229-row-active', Number(tr.getAttribute('data-v229-crew-scene')) === sIdx);
      });

      const W = 920;
      const H = 280;
      svg.appendChild(_v229SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      // Left Panel: 8h / 10h / 12h / 14h Overtime Waterfall Bars + AICP Sec B Headroom
      svg.appendChild(_v229SvgEl('rect', { x: 14, y: 14, width: 470, height: 232, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrL = _v229SvgEl('text', { x: 26, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 10.2, 'font-weight': 700 });
      hdrL.textContent = '8h / 10h / 12h / 14h OVERTIME WATERFALL & AICP SEC B HEADROOM';
      svg.appendChild(hdrL);

      const maxBarW = 240;
      roster.slice(0, 6).forEach((cr, idx) => {
        const y0 = 46 + idx * 24;
        const hrs = Math.min(14, Math.max(0, Number(cr.projected_hours || 10)));
        const h8 = Math.min(8, hrs);
        const h10 = Math.min(2, Math.max(0, hrs - 8));
        const h12 = Math.min(2, Math.max(0, hrs - 10));
        const h14 = Math.min(2, Math.max(0, hrs - 12));

        const lbl = _v229SvgEl('text', { x: 26, y: y0 + 13, fill: '#E2E8F0', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.6, 'font-weight': 700 });
        lbl.textContent = String(cr.crew_id || '') + ' ' + String(cr.role_title || '').slice(0, 16);
        svg.appendChild(lbl);

        const bx = 178;
        svg.appendChild(_v229SvgEl('rect', { x: bx, y: y0 + 2, width: maxBarW, height: 14, rx: 3, fill: '#1E293B' }));
        let curX = bx;
        [
          { h: h8, col: '#38BDF8' },
          { h: h10, col: '#10B981' },
          { h: h12, col: '#F59E0B' },
          { h: h14, col: '#EF4444' }
        ].forEach((seg) => {
          if (seg.h > 0) {
            const sw = (seg.h / 14) * maxBarW;
            svg.appendChild(_v229SvgEl('rect', { x: curX.toFixed(1), y: y0 + 2, width: Math.max(2, sw).toFixed(1), height: 14, fill: seg.col }));
            curX += sw;
          }
        });

        const hrTxt = _v229SvgEl('text', { x: bx + maxBarW + 8, y: y0 + 13, fill: cr.turnaround_ok !== false ? '#A7F3D0' : '#FECACA', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.5, 'font-weight': 700 });
        hrTxt.textContent = hrs.toFixed(1) + 'h';
        svg.appendChild(hrTxt);
      });

      // AICP Section B Headroom Bar
      const totalLab = Number(V229_CREW_STATE.total_labor_usd || 0);
      const capB = Math.max(1, Number(V229_CREW_STATE.aicp_section_b_cap_usd || totalLab));
      const pctUsed = Math.min(100, (totalLab / capB) * 100);
      svg.appendChild(_v229SvgEl('rect', { x: 26, y: 196, width: 446, height: 38, rx: 5, fill: '#141722', stroke: totalLab <= capB ? '#10B981' : '#EF4444', 'stroke-width': 1.2 }));
      const capLbl = _v229SvgEl('text', { x: 36, y: 211, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.8, 'font-weight': 700 });
      capLbl.textContent = 'AICP Sec B: $' + totalLab.toLocaleString() + ' / $' + capB.toLocaleString() + ' (' + pctUsed.toFixed(1) + '% used)';
      svg.appendChild(capLbl);
      svg.appendChild(_v229SvgEl('rect', { x: 36, y: 218, width: 426, height: 8, rx: 3, fill: '#1E293B' }));
      svg.appendChild(_v229SvgEl('rect', { x: 36, y: 218, width: Math.max(4, (pctUsed / 100) * 426).toFixed(1), height: 8, rx: 3, fill: totalLab <= capB ? '#10B981' : '#EF4444' }));

      // Right Panel: 16-Channel Walkie/IFB Radio Frequency Grid
      svg.appendChild(_v229SvgEl('rect', { x: 498, y: 14, width: 408, height: 232, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrR = _v229SvgEl('text', { x: 510, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 10.2, 'font-weight': 700 });
      hdrR.textContent = '16-CH WALKIE / IFB GRID (SC' + String(sIdx).padStart(2, '0') + ' ACTIVE + CH16 EMERG)';
      svg.appendChild(hdrR);

      channels.slice(0, 16).forEach((ch, ci) => {
        const col = ci % 4;
        const row = Math.floor(ci / 4);
        const cx = 510 + col * 97;
        const cy = 44 + row * 48;
        const chNum = Number(ch.channel_num || (ci + 1));
        const isEmerg = Boolean(ch.is_emergency);
        const isAct = activeChSet.has(chNum);
        const boxFill = isEmerg ? '#7F1D1D' : (isAct ? '#0C4A6E' : '#141722');
        const boxStroke = isEmerg ? '#EF4444' : (isAct ? '#FACC15' : '#334155');
        svg.appendChild(_v229SvgEl('rect', { x: cx, y: cy, width: 91, height: 42, rx: 4, fill: boxFill, stroke: boxStroke, 'stroke-width': (isEmerg || isAct) ? 1.5 : 1 }));
        const cTitle = _v229SvgEl('text', { x: cx + 6, y: cy + 14, fill: isEmerg ? '#FECACA' : (isAct ? '#FACC15' : '#F8FAFC'), 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.5, 'font-weight': 700 });
        cTitle.textContent = 'CH' + String(chNum).padStart(2, '0') + (isEmerg ? ' !EMRG' : (isAct ? ' ●ACT' : ''));
        svg.appendChild(cTitle);
        const cSub = _v229SvgEl('text', { x: cx + 6, y: cy + 26, fill: '#E2E8F0', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 7.5 });
        cSub.textContent = String(ch.label || '').slice(0, 13);
        svg.appendChild(cSub);
        const cFreq = _v229SvgEl('text', { x: cx + 6, y: cy + 37, fill: '#94A3B8', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 7.2 });
        cFreq.textContent = String(ch.freq_mhz || '464.5000') + ' MHz';
        svg.appendChild(cFreq);
      });

      const leg = _v229SvgEl('text', { x: 16, y: 266, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9 });
      leg.textContent = 'Cyan: 8h (1×) · Green: 8–10h (1.5×) · Amber: 10–12h (2×) · Red: 12–14h+ Golden · SC' + String(sIdx).padStart(2, '0') + ' Call ' + String(activeSc.crew_call_hhmm || '07:00') + '–' + String(activeSc.wrap_hhmm || '18:00');
      svg.appendChild(leg);
    };

    window.syncV229CrewPlayhead = function(sceneIdx) {
      const sIdx = Number(sceneIdx || _v229ActivePlayheadScene || 1);
      const sceneCalls = V229_CREW_STATE.scene_calls || [];
      const activeSc = sceneCalls.find((sc) => Number(sc.scene_number) === sIdx) || sceneCalls[0];
      window.renderV229CrewWalkieSvg(sIdx);
      const readout = document.getElementById('v229-crew-readout');
      if (readout && activeSc) {
        readout.textContent = 'SC' + String(sIdx).padStart(2, '0') + ' Active · Call ' + String(activeSc.crew_call_hhmm || '07:00') + ' → Wrap ' + String(activeSc.wrap_hhmm || '18:00') + ' · Active Radio: ' + (activeSc.active_channels || []).map((c) => 'CH' + String(c).padStart(2, '0')).join(', ');
      }
    };

    window.toggleV229CrewPayrollHUD = function(forceOpen) {
      const modal = document.getElementById('modal-crew-payroll-comms');
      const btn = document.getElementById('btn-crew-payroll-animatic');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v229CrewPayrollOpen;
      if (!shouldOpen && !v229CrewPayrollOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('crewpayroll');
        if (v229TemporalIdentityOpen) window.toggleV229TemporalIdentityHUD(false);
      }
      v229CrewPayrollOpen = shouldOpen;
      window.v229CrewPayrollOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV229CrewOpener = openerEl;
        modal.style.display = 'flex';
        window.syncV229CrewPlayhead(_v229ActivePlayheadScene);
        const closeBtn = document.getElementById('v229CrewPayrollCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v229ShowToast('🎧 Crew Roster, Overtime Waterfall & Walkie Comms HUD: ACTIVE [F9]');
      } else {
        modal.style.display = 'none';
        if (lastV229CrewOpener && typeof lastV229CrewOpener.focus === 'function') lastV229CrewOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.downloadV229CrewPayrollCsv = function() {
      const roster = V229_CREW_STATE.crew_roster || [];
      const filtered = roster.filter((r) => _v229ActiveCrewDeptFilter === 'all' || String(r.department || '').toLowerCase() === _v229ActiveCrewDeptFilter);
      const rows = [['Crew_ID', 'Role', 'Department', 'Union_Local', 'Hourly_USD', 'Projected_Hours', 'Straight_8h_USD', 'OT_10h_USD', 'OT_12h_USD', 'Golden_14h_USD', 'Total_Day_USD', 'Turnaround_Hours', 'Walkie_CH']];
      filtered.forEach((cr) => {
        rows.push([
          cr.crew_id || '', cr.role_title || '', cr.department || '', cr.union_local || '',
          cr.base_hourly_usd || 0, cr.projected_hours || 10, cr.straight_8h_usd || 0,
          cr.ot_10h_usd || 0, cr.ot_12h_usd || 0, cr.golden_14h_usd || 0,
          cr.total_day_rate_usd || 0, cr.turnaround_hours || 11.5, cr.walkie_channel || 2
        ]);
      });
      _v229DownloadBlob(
        rows.map((r) => r.map(_v229CsvCell).join(',')).join('\\n') + '\\n',
        'text/csv;charset=utf-8;',
        'crew_overtime_payroll_aicp_b.csv',
        'Downloaded crew_overtime_payroll_aicp_b.csv'
      );
    };

    window.downloadV229WalkiePlanMd = function() {
      const st = V229_CREW_STATE;
      const lines = [
        '# 16-Channel Walkie / IFB Comms Plan: ' + (st.project_title || 'Omni Production'),
        '',
        '- **Emergency / Medic Channel**: `CH ' + String(st.emergency_channel || 16).padStart(2, '0') + '`',
        '- **AICP Section B Total Labor**: `$' + Number(st.total_labor_usd || 0).toLocaleString() + '` (Cap `$' + Number(st.aicp_section_b_cap_usd || 0).toLocaleString() + '`)',
        '',
        '| Channel | Assignment | Frequency (MHz) | Department | Mode |',
        '|---|---|---|---|---|'
      ];
      (st.walkie_channels || []).forEach((ch) => {
        const mode = ch.is_emergency ? 'EMERGENCY' : (ch.is_ifb ? 'IFB MONITOR' : 'SIMPLEX/DUPLEX');
        lines.push('| CH' + String(ch.channel_num || 1).padStart(2, '0') + ' | ' + (ch.label || '') + ' | `' + (ch.freq_mhz || '464.5000') + '` | `' + (ch.department || '') + '` | `' + mode + '` |');
      });
      _v229DownloadBlob(
        lines.join('\\n') + '\\n',
        'text/markdown;charset=utf-8;',
        'walkie_ifb_channel_plan.md',
        'Downloaded walkie_ifb_channel_plan.md'
      );
    };

    function _syncV229DeptBadges() {
      if (typeof window.updateDeptStatusBadge !== 'function') return;
      const overallTi = String(V229_IDENTITY_STATE.overall_verdict || 'locked').toLowerCase();
      if (overallTi === 'retake_required') {
        window.updateDeptStatusBadge('color', 'hold', 'HOLD');
      } else if (overallTi === 'reinject_anchor') {
        window.updateDeptStatusBadge('color', 'warn', 'WARN');
      }
      const turnOk = Boolean(V229_CREW_STATE.turnaround_ok !== false);
      const headroomOk = Number(V229_CREW_STATE.aicp_headroom_usd || 0) >= 0;
      if (!turnOk || !headroomOk) {
        window.updateDeptStatusBadge('prep', 'hold', 'HOLD');
      }
    }

    window.initV229HUDs = function() {
      if (_v229Initialized) return;
      _v229Initialized = true;
      const tiModal = document.getElementById('modal-temporal-identity');
      const crewModal = document.getElementById('modal-crew-payroll-comms');
      _v229TrapFocus(tiModal, () => toggleV229TemporalIdentityHUD(false));
      _v229TrapFocus(crewModal, () => toggleV229CrewPayrollHUD(false));
      if (tiModal) {
        tiModal.addEventListener('click', (e) => {
          if (e.target === tiModal) toggleV229TemporalIdentityHUD(false);
        });
      }
      if (crewModal) {
        crewModal.addEventListener('click', (e) => {
          if (e.target === crewModal) toggleV229CrewPayrollHUD(false);
        });
      }
      _v229RegisterCommands();
      if (typeof window.registerHudModal === 'function') {
        window.registerHudModal({
          id: 'temporalidentity',
          open: () => window.toggleV229TemporalIdentityHUD(true),
          close: () => window.toggleV229TemporalIdentityHUD(false),
          isOpen: () => Boolean(window.v229TemporalIdentityOpen),
          toggleFn: window.toggleV229TemporalIdentityHUD,
          closeFn: () => window.toggleV229TemporalIdentityHUD(false),
          isOpenFn: () => Boolean(window.v229TemporalIdentityOpen)
        });
        window.registerHudModal({
          id: 'crewpayroll',
          open: () => window.toggleV229CrewPayrollHUD(true),
          close: () => window.toggleV229CrewPayrollHUD(false),
          isOpen: () => Boolean(window.v229CrewPayrollOpen),
          toggleFn: window.toggleV229CrewPayrollHUD,
          closeFn: () => window.toggleV229CrewPayrollHUD(false),
          isOpenFn: () => Boolean(window.v229CrewPayrollOpen)
        });
      }
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = Number(evt && typeof evt === 'object' ? evt.sceneIndex : evt);
        if (sIdx && !Number.isNaN(sIdx)) _v229ActivePlayheadScene = sIdx;
        if (window.v229TemporalIdentityOpen) {
          window.syncV229TemporalPlayhead(_v229ActivePlayheadScene);
        }
        if (window.v229CrewPayrollOpen) {
          window.syncV229CrewPlayhead(_v229ActivePlayheadScene);
        }
      });
      window.renderV229TemporalIdentitySvg(1);
      window.renderV229CrewWalkieSvg(1);
      _syncV229DeptBadges();
    };

    document.addEventListener('DOMContentLoaded', () => {
      if (typeof initV229HUDs === 'function') initV229HUDs();
    });
    """

    return (
        js_template
        .replace("__IDENTITY_JSON__", ti_json)
        .replace("__CREW_JSON__", crew_json)
    )


def build_v229_hud_bundle(
    bible: Any,
    scenes_payload: Any = None,
    output_dir: Optional[Any] = None,
) -> Dict[str, str]:
    """Builds Dark-Room Cinema v2.29.0 HUD bundle returning css, html, js, buttons, modals_html, scripts_html, and individual buttons."""
    _ = output_dir
    identity_state = synthesize_v229_temporal_identity_state(bible, scenes_payload=scenes_payload)
    crew_state = synthesize_v229_crew_payroll_state(bible, scenes_payload=scenes_payload)

    btn_temporal_identity = (
        '            <button type="button" class="btn-dit-lut" id="btn-temporal-identity-animatic" '
        'onclick="toggleV229TemporalIdentityHUD()" '
        'aria-label="Temporal Identity and Cross-Shot Drift QA HUD [F8]" '
        'aria-expanded="false" aria-controls="modal-temporal-identity" '
        'title="Temporal Identity &amp; Drift QA (F8)">\n'
        '              🧬 Identity QA [F8]\n'
        '            </button>'
    )
    btn_crew_payroll = (
        '            <button type="button" class="btn-dit-lut" id="btn-crew-payroll-animatic" '
        'onclick="toggleV229CrewPayrollHUD()" '
        'aria-label="Below-the-Line Crew Roster, Overtime Waterfall and Walkie Comms HUD [F9]" '
        'aria-expanded="false" aria-controls="modal-crew-payroll-comms" '
        'title="Crew Roster, Overtime &amp; Walkie Comms (F9)">\n'
        '              🎧 Crew &amp; Walkie [F9]\n'
        '            </button>'
    )

    modals_html = build_v229_hud_html(
        bible,
        scenes_data=scenes_payload,
        identity_state=identity_state,
        crew_state=crew_state,
    )
    scripts_html = build_v229_hud_js(
        bible,
        scenes_data=scenes_payload,
        identity_state=identity_state,
        crew_state=crew_state,
    )

    return {
        "css": build_v229_hud_css(),
        "html": modals_html,
        "js": scripts_html,
        "buttons": btn_temporal_identity + "\n" + btn_crew_payroll,
        "modals_html": modals_html,
        "scripts_html": scripts_html,
        "btn_temporal_identity": btn_temporal_identity,
        "btn_crew_payroll": btn_crew_payroll,
    }


__all__ = [
    "synthesize_v229_temporal_identity_state",
    "synthesize_v229_crew_payroll_state",
    "build_v229_hud_css",
    "build_v229_hud_html",
    "build_v229_hud_js",
    "build_v229_hud_bundle",
]
