"""Modular v2.27.0 Dark-Room Cinema HUD Components (PM-FEAT-053 & PM-FEAT-054).

Provides Python 3.11+ builders for:
1. PM-FEAT-053: DCO Campaign Matrix, Permutation Deduplicator & Trafficking HUD (#modal-dco-campaign-matrix, ["] hotkey)
2. PM-FEAT-054: Audio AAF Turnover & Picture-Lock Recon Simulator HUD (#modal-audio-aaf-turnover, [|] hotkey)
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


def _extract_scene_duration_sec(sc: Dict[str, Any]) -> float:
    dur = sc.get("duration_seconds")
    if dur is not None:
        return max(1.0, float(dur))
    ts = str(sc.get("timestamp_range") or "")
    m = re.search(r"(\d+):(\d+)\s*[-–—]\s*(\d+):(\d+)", ts)
    if m:
        start_s = int(m.group(1)) * 60 + int(m.group(2))
        end_s = int(m.group(3)) * 60 + int(m.group(4))
        if end_s > start_s:
            return float(end_s - start_s)
    return 6.0


def _frames_to_smpte(total_frames: int, fps: int = 24, base_hour: int = 0) -> str:
    safe_fps = max(1, int(fps))
    f_val = max(0, int(total_frames))
    ff = f_val % safe_fps
    total_sec = f_val // safe_fps
    ss = total_sec % 60
    mm = (total_sec // 60) % 60
    hh = base_hour + (total_sec // 3600)
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def _smpte_to_frames(tc_str: str, fps: int = 24) -> int:
    """Converts HH:MM:SS:FF SMPTE timecode to total frames."""
    parts = [int(p) for p in re.findall(r"\d+", str(tc_str or ""))[:4]]
    if len(parts) != 4:
        return 0
    hh, mm, ss, ff = parts
    return ((hh * 3600) + (mm * 60) + ss) * max(1, int(fps)) + ff


def _classify_scene_dco_role(idx: int, total: int) -> str:
    if idx == 0:
        return "hook"
    if idx == total - 1 and total > 1:
        return "cta_endcard"
    if idx == 1 and total >= 3:
        return "body"
    return "offer"


def _dco_platform_display(platform_val: str) -> str:
    mapping = {
        "youtube_abcd": "YouTube ABCD",
        "meta_advantage_plus": "Meta Advantage+",
        "tiktok_smart_creative": "TikTok Smart Creative",
        "ctv_innovid": "CTV Innovid",
    }
    key = str(platform_val or "").strip().lower()
    return mapping.get(key, str(platform_val or "YouTube ABCD"))


def _normalize_pull_mode(pull_val: str) -> str:
    key = str(pull_val or "no_pull_true_24").strip().lower()
    alias_map = {
        "none_24_true": "no_pull_true_24",
        "no_pull_true_24": "no_pull_true_24",
        "pull_down_23976": "pull_down_01_23976",
        "pull_down_01_23976": "pull_down_01_23976",
        "pull_up_48048": "pal_25_speedup",
        "pal_25_speedup": "pal_25_speedup",
    }
    return alias_map.get(key, "no_pull_true_24")


def synthesize_v227_dco_matrix_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_matrix: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-053 MasterDcoCampaignMatrixManifest state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_archetype = str(_get_field(bible, "domain_archetype", "general") or "general")
    project_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", project_title.lower()).strip("_") or "omni_production"
    scenes = _normalize_scene_list(bible, scenes_payload)

    raw_existing = (
        existing_matrix
        if existing_matrix is not None
        else (
            _get_field(bible, "master_dco_matrix", None)
            or _get_field(bible, "dco_matrix", None)
            or _get_field(bible, "dco_campaign_matrix", None)
        )
    )
    plain = _to_plain(raw_existing)

    scene_roles: List[Dict[str, Any]] = []
    default_participations: List[Dict[str, Any]] = []
    total_scenes = len(scenes)
    for idx, sc in enumerate(scenes):
        s_idx = int(sc.get("scene_index", idx + 1) or (idx + 1))
        s_title = str(sc.get("scene_title") or f"Scene {s_idx}")
        dur_sec = _extract_scene_duration_sec(sc)
        sc_part = _to_plain(sc.get("dco_participation_spec") or sc.get("dco_spec")) or {}
        role_raw = str(sc_part.get("module_role") or _classify_scene_dco_role(idx, total_scenes)).lower()
        role_upper = "CTA" if role_raw == "cta_endcard" else role_raw.upper()
        usage_cnt = int(sc_part.get("variant_usage_count", 4 if role_raw in ("body", "offer") else 2) or 1)
        is_backbone = bool(sc_part.get("is_shared_backbone", role_raw in ("body", "offer")))
        dco_tok = str(sc_part.get("dco_token") or f"DCO-SC{s_idx:02d}-{_sha256_hex(f'{project_slug}:sc{s_idx}')[:8].upper()}")
        default_participations.append(
            {
                "scene_index": s_idx,
                "module_role": role_raw,
                "variant_usage_count": usage_cnt,
                "is_shared_backbone": is_backbone,
                "dco_token": dco_tok,
            }
        )
        scene_roles.append(
            {
                "scene_index": s_idx,
                "scene_title": s_title,
                "dco_role": role_upper,
                "module_role": role_raw,
                "duration_seconds": round(dur_sec, 2),
                "reusable_module_id": f"MOD-{role_upper}-SC{s_idx:02d}",
                "variant_usage_count": usage_cnt,
                "is_shared_backbone": is_backbone,
                "dco_token": dco_tok,
                "render_slots": 2 if role_upper in ("HOOK", "CTA") else 1,
            }
        )

    sc0 = scene_roles[0]["scene_index"]
    sc1 = scene_roles[min(1, len(scene_roles) - 1)]["scene_index"]
    sc_last = scene_roles[-1]["scene_index"]

    default_modules: List[Dict[str, Any]] = [
        {
            "module_id": "H1",
            "role": "hook",
            "variant_label": "Kinetic Macro Open",
            "source_scene_indices": [sc0],
            "duration_sec": 3.0,
            "aspect_ratios": ["16:9", "9:16", "1:1", "4:5"],
            "locale_tag": "en-US",
            "headline_copy": "Engineered Beyond Stillness",
            "cta_copy": "",
            "requires_legal_super": False,
            "legal_hold_sec": 0.0,
            "sha256_cache_key": _sha256_hex(f"{project_slug}:H1")[:16],
        },
        {
            "module_id": "H2",
            "role": "hook",
            "variant_label": "ASMR Foley Cold-Open",
            "source_scene_indices": [sc0],
            "duration_sec": 3.0,
            "aspect_ratios": ["16:9", "9:16", "1:1", "4:5"],
            "locale_tag": "en-US",
            "headline_copy": "Feel Every Precision Click",
            "cta_copy": "",
            "requires_legal_super": False,
            "legal_hold_sec": 0.0,
            "sha256_cache_key": _sha256_hex(f"{project_slug}:H2")[:16],
        },
        {
            "module_id": "H3",
            "role": "hook",
            "variant_label": "Founder POV Reveal",
            "source_scene_indices": [sc1],
            "duration_sec": 3.0,
            "aspect_ratios": ["16:9", "9:16", "1:1", "4:5"],
            "locale_tag": "en-US",
            "headline_copy": "Designed for Zero Compromise",
            "cta_copy": "",
            "requires_legal_super": False,
            "legal_hold_sec": 0.0,
            "sha256_cache_key": _sha256_hex(f"{project_slug}:H3")[:16],
        },
        {
            "module_id": "B1",
            "role": "body",
            "variant_label": "Hero Craft Cut (15s)",
            "source_scene_indices": [sc1],
            "duration_sec": 8.0,
            "aspect_ratios": ["16:9", "9:16", "1:1", "4:5"],
            "locale_tag": "en-US",
            "headline_copy": "24fps optical continuity across modular scenes",
            "cta_copy": "",
            "requires_legal_super": False,
            "legal_hold_sec": 0.0,
            "sha256_cache_key": _sha256_hex(f"{project_slug}:B1")[:16],
        },
        {
            "module_id": "B2",
            "role": "body",
            "variant_label": "Spec Proof Cut (30s)",
            "source_scene_indices": [sc1],
            "duration_sec": 12.0,
            "aspect_ratios": ["16:9", "9:16", "1:1", "4:5"],
            "locale_tag": "en-US",
            "headline_copy": "Full multi-sensor telemetry & studio lighting",
            "cta_copy": "",
            "requires_legal_super": False,
            "legal_hold_sec": 0.0,
            "sha256_cache_key": _sha256_hex(f"{project_slug}:B2")[:16],
        },
        {
            "module_id": "O1",
            "role": "offer",
            "variant_label": "Launch Offer Slate",
            "source_scene_indices": [sc1],
            "duration_sec": 2.5,
            "aspect_ratios": ["16:9", "9:16", "1:1", "4:5"],
            "locale_tag": "en-US",
            "headline_copy": "Limited Release Edition",
            "cta_copy": "",
            "requires_legal_super": False,
            "legal_hold_sec": 0.0,
            "sha256_cache_key": _sha256_hex(f"{project_slug}:O1")[:16],
        },
        {
            "module_id": "C1",
            "role": "cta_endcard",
            "variant_label": "Shop Collection",
            "source_scene_indices": [sc_last],
            "duration_sec": 4.0,
            "aspect_ratios": ["16:9", "9:16", "1:1", "4:5"],
            "locale_tag": "en-US",
            "headline_copy": "",
            "cta_copy": "Explore Now",
            "requires_legal_super": False,
            "legal_hold_sec": 0.0,
            "sha256_cache_key": _sha256_hex(f"{project_slug}:C1")[:16],
        },
        {
            "module_id": "C2",
            "role": "cta_endcard",
            "variant_label": "Book Private Demo",
            "source_scene_indices": [sc_last],
            "duration_sec": 4.0,
            "aspect_ratios": ["16:9", "9:16", "1:1", "4:5"],
            "locale_tag": "en-US",
            "headline_copy": "",
            "cta_copy": "Reserve Session",
            "requires_legal_super": False,
            "legal_hold_sec": 0.0,
            "sha256_cache_key": _sha256_hex(f"{project_slug}:C2")[:16],
        },
    ]

    def _extract_module_groups(mods: List[Dict[str, Any]]) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
        h_list: List[Dict[str, Any]] = []
        b_list: List[Dict[str, Any]] = []
        c_list: List[Dict[str, Any]] = []
        for m in mods:
            role = str(m.get("role") or "body").lower()
            src_scenes = m.get("source_scene_indices") or [sc0]
            s_idx = int(src_scenes[0]) if src_scenes else sc0
            entry = {
                "id": str(m.get("module_id") or m.get("id") or "MOD"),
                "module_id": str(m.get("module_id") or m.get("id") or "MOD"),
                "label": str(m.get("variant_label") or m.get("label") or "Module"),
                "scene_index": s_idx,
                "headline": str(m.get("headline_copy") or m.get("headline") or ""),
                "body_copy": str(m.get("headline_copy") or m.get("body_copy") or ""),
                "cta_text": str(m.get("cta_copy") or m.get("cta_text") or "Explore Now"),
                "locale_tag": str(m.get("locale_tag") or "en-US"),
            }
            if role == "hook":
                h_list.append(entry)
            elif role in ("cta_endcard", "cta"):
                c_list.append(entry)
            elif role == "body":
                b_list.append(entry)
        return h_list, b_list, c_list

    hooks, bodies, ctas = _extract_module_groups(default_modules)

    platform_matrix = [
        ("youtube_abcd", "16:9", "1920x1080", "en-US", "-14.0 LUFS"),
        ("meta_advantage_plus", "9:16", "1080x1920", "en-US", "-14.0 LUFS"),
        ("tiktok_smart_creative", "9:16", "1080x1920", "en-US", "-14.0 LUFS"),
        ("ctv_innovid", "16:9", "1920x1080", "en-US", "-24.0 LKFS"),
        ("meta_advantage_plus", "1:1", "1080x1080", "es-MX", "-14.0 LUFS"),
        ("meta_advantage_plus", "4:5", "1080x1350", "fr-FR", "-14.0 LUFS"),
    ]

    default_variants: List[Dict[str, Any]] = []
    v_counter = 1
    for h_item in hooks:
        for b_item in bodies:
            for c_item in ctas:
                plat, ar, res_px, locale, loudness = platform_matrix[(v_counter - 1) % len(platform_matrix)]
                v_id = f"DCO-{h_item['id']}-{b_item['id']}-{c_item['id']}"
                ad_suffix = f"OMNI-{_sha256_hex(f'{project_slug}:{v_id}')[:6].upper()}"
                shared_indices = [r["scene_index"] for r in scene_roles]
                reused_indices = shared_indices[1:] if v_counter > 1 else []
                saved_usd = round(len(reused_indices) * 1.45, 2) if v_counter > 1 else 0.0
                default_variants.append(
                    {
                        "variant_id": v_id,
                        "variant_index": v_counter,
                        "ad_id_suffix": ad_suffix,
                        "ad_id": ad_suffix,
                        "platform": plat,
                        "platform_label": _dco_platform_display(plat),
                        "aspect_ratio": ar,
                        "resolution_px": res_px,
                        "locale": locale,
                        "loudness_target": loudness,
                        "hook_module_id": h_item["id"],
                        "body_module_id": b_item["id"],
                        "offer_module_id": "O1",
                        "cta_module_id": c_item["id"],
                        "hook_id": h_item["id"],
                        "hook_label": h_item["label"],
                        "body_id": b_item["id"],
                        "body_label": b_item["label"],
                        "cta_id": c_item["id"],
                        "cta_label": c_item["label"],
                        "cta_text": c_item["cta_text"],
                        "headline": h_item["headline"],
                        "body_copy": b_item["body_copy"],
                        "target_duration_sec": 15.0,
                        "reused_scene_indices": reused_indices,
                        "unique_render_scenes_count": len(shared_indices) if v_counter == 1 else 1,
                        "dedup_compute_saved_usd": saved_usd,
                        "legal_hold_sec": 0.0,
                        "status": "traffic_ready",
                        "hook_scene_index": h_item["scene_index"],
                        "body_scene_index": b_item["scene_index"],
                        "cta_scene_index": c_item["scene_index"],
                        "dedup_reused": v_counter > 1,
                        "unique_render_units": len(shared_indices) if v_counter == 1 else 1,
                        "utm_campaign": f"{project_slug}_{h_item['id'].lower()}_{b_item['id'].lower()}_{c_item['id'].lower()}",
                    }
                )
                v_counter += 1

    if isinstance(plain, dict) and (
        plain.get("variants")
        or plain.get("modules")
        or plain.get("scene_participations")
        or plain.get("total_variants_count")
        or plain.get("hooks")
        or plain.get("total_permutations")
    ):
        result = dict(plain)
        result.setdefault("project_title", project_title)
        result.setdefault("domain_archetype", domain_archetype)
        result.setdefault("project_slug", project_slug)
        result.setdefault("campaign_matrix_id", f"DCO-{project_slug.upper()[:12]}")
        result.setdefault("manifest_version", "2.27.0")

        raw_modules = list(result.get("modules") or [])
        if raw_modules:
            norm_modules: List[Dict[str, Any]] = []
            for m_idx, m in enumerate(raw_modules):
                if not isinstance(m, dict):
                    continue
                mrow = dict(m)
                mrow.setdefault("module_id", f"MOD-{m_idx + 1:02d}")
                mrow.setdefault("role", "body")
                mrow.setdefault("variant_label", mrow["module_id"])
                mrow.setdefault("source_scene_indices", [sc0])
                mrow.setdefault("duration_sec", 5.0)
                mrow.setdefault("aspect_ratios", ["16:9"])
                mrow.setdefault("locale_tag", "en-US")
                mrow.setdefault("headline_copy", mrow["variant_label"])
                mrow.setdefault("cta_copy", "Explore Now" if str(mrow["role"]).lower() in ("cta_endcard", "cta") else "")
                mrow.setdefault("requires_legal_super", False)
                mrow.setdefault("legal_hold_sec", 0.0)
                mrow.setdefault("sha256_cache_key", _sha256_hex(f"{project_slug}:{mrow['module_id']}")[:16])
                norm_modules.append(mrow)
            result["modules"] = norm_modules
            ext_h, ext_b, ext_c = _extract_module_groups(norm_modules)
            if ext_h:
                hooks = ext_h
            if ext_b:
                bodies = ext_b
            if ext_c:
                ctas = ext_c
        else:
            result["modules"] = default_modules

        result.setdefault("hooks", hooks)
        result.setdefault("bodies", bodies)
        result.setdefault("ctas", ctas)
        mod_by_id = {str(m["module_id"]): m for m in result["modules"] if isinstance(m, dict) and m.get("module_id")}

        raw_parts = list(result.get("scene_participations") or [])
        if raw_parts:
            title_by_idx = {r["scene_index"]: r["scene_title"] for r in scene_roles}
            dur_by_idx = {r["scene_index"]: r["duration_seconds"] for r in scene_roles}
            norm_parts: List[Dict[str, Any]] = []
            norm_roles: List[Dict[str, Any]] = []
            for p_idx, sp in enumerate(raw_parts):
                if not isinstance(sp, dict):
                    continue
                sprow = dict(sp)
                s_idx = int(sprow.get("scene_index", p_idx + 1) or (p_idx + 1))
                role_raw = str(sprow.get("module_role") or "body").lower()
                role_upper = "CTA" if role_raw == "cta_endcard" else role_raw.upper()
                sprow.setdefault("scene_index", s_idx)
                sprow.setdefault("module_role", role_raw)
                sprow.setdefault("variant_usage_count", 1)
                sprow.setdefault("is_shared_backbone", False)
                sprow.setdefault("dco_token", f"DCO-SC{s_idx:02d}")
                norm_parts.append(sprow)
                norm_roles.append(
                    {
                        "scene_index": s_idx,
                        "scene_title": title_by_idx.get(s_idx, f"Scene {s_idx}"),
                        "dco_role": role_upper,
                        "module_role": role_raw,
                        "duration_seconds": dur_by_idx.get(s_idx, 6.0),
                        "reusable_module_id": f"MOD-{role_upper}-SC{s_idx:02d}",
                        "variant_usage_count": int(sprow["variant_usage_count"]),
                        "is_shared_backbone": bool(sprow["is_shared_backbone"]),
                        "dco_token": str(sprow["dco_token"]),
                        "render_slots": 2 if role_upper in ("HOOK", "CTA") else 1,
                    }
                )
            result["scene_participations"] = norm_parts or default_participations
            result.setdefault("scene_roles", norm_roles or scene_roles)
        else:
            result["scene_participations"] = default_participations
            result.setdefault("scene_roles", scene_roles)

        variants = list(result.get("variants") or default_variants)
        normalized_variants: List[Dict[str, Any]] = []
        for idx, v in enumerate(variants):
            if not isinstance(v, dict):
                continue
            row = dict(v)
            row.setdefault("variant_id", f"DCO-V{idx + 1:02d}")
            row.setdefault("variant_index", idx + 1)

            h_id = str(row.get("hook_module_id") or row.get("hook_id") or hooks[idx % len(hooks)]["id"])
            b_id = str(row.get("body_module_id") or row.get("body_id") or bodies[(idx // len(hooks)) % len(bodies)]["id"])
            o_id = str(row.get("offer_module_id") or row.get("offer_id") or "O1")
            c_id = str(row.get("cta_module_id") or row.get("cta_id") or ctas[(idx // (len(hooks) * len(bodies))) % len(ctas)]["id"])

            row["hook_module_id"] = h_id
            row["body_module_id"] = b_id
            row["offer_module_id"] = o_id
            row["cta_module_id"] = c_id
            row.setdefault("hook_id", h_id)
            row.setdefault("body_id", b_id)
            row.setdefault("offer_id", o_id)
            row.setdefault("cta_id", c_id)

            h_mod = mod_by_id.get(h_id, {})
            b_mod = mod_by_id.get(b_id, {})
            c_mod = mod_by_id.get(c_id, {})

            row.setdefault("hook_label", h_mod.get("variant_label") or h_id)
            row.setdefault("body_label", b_mod.get("variant_label") or b_id)
            row.setdefault("cta_label", c_mod.get("variant_label") or c_id)
            row.setdefault("cta_text", c_mod.get("cta_copy") or "Explore Now")
            row.setdefault("headline", h_mod.get("headline_copy") or hooks[idx % len(hooks)]["headline"])
            row.setdefault("body_copy", b_mod.get("headline_copy") or bodies[0]["body_copy"])

            plat, ar, res_px, locale, loudness = platform_matrix[idx % len(platform_matrix)]
            row.setdefault("platform", plat)
            row["platform_label"] = _dco_platform_display(str(row["platform"]))
            row.setdefault("aspect_ratio", ar)
            row.setdefault("resolution_px", res_px)
            row.setdefault("locale", h_mod.get("locale_tag") or locale)
            row.setdefault("loudness_target", "-24.0 LKFS" if "ctv" in str(row["platform"]).lower() else loudness)

            v_id_val = row["variant_id"]
            ad_suffix = str(row.get("ad_id_suffix") or row.get("ad_id") or f"OMNI-{_sha256_hex(f'{project_slug}:{v_id_val}')[:6].upper()}")
            row["ad_id_suffix"] = ad_suffix
            row.setdefault("ad_id", ad_suffix)

            row.setdefault("target_duration_sec", 15.0)
            row.setdefault("reused_scene_indices", [r["scene_index"] for r in scene_roles[1:]] if idx > 0 else [])
            row.setdefault("unique_render_scenes_count", 1 if idx > 0 else len(scene_roles))
            row.setdefault("dedup_compute_saved_usd", round(len(row["reused_scene_indices"]) * 1.45, 2))
            row.setdefault("legal_hold_sec", 0.0)
            row.setdefault("status", "traffic_ready")

            h_scenes = h_mod.get("source_scene_indices") or [sc0]
            b_scenes = b_mod.get("source_scene_indices") or [sc1]
            c_scenes = c_mod.get("source_scene_indices") or [sc_last]
            row.setdefault("hook_scene_index", int(h_scenes[0]))
            row.setdefault("body_scene_index", int(b_scenes[0]))
            row.setdefault("cta_scene_index", int(c_scenes[0]))
            row.setdefault("dedup_reused", bool(row["reused_scene_indices"]) or idx > 0)
            row.setdefault("utm_campaign", f"{project_slug}_{v_id_val.lower()}")
            normalized_variants.append(row)

        result["variants"] = normalized_variants or default_variants
        raw_total = int(result.get("total_variants_count") or result.get("total_permutations") or len(result["variants"]))
        unique_units = int(
            result.get("unique_render_units")
            or result.get("deduplicated_render_units")
            or max(1, len(result["modules"]))
        )
        naive_units = int(result.get("naive_render_units") or max(1, raw_total * max(1, len(result["scene_roles"]))))
        raw_sav = result.get("deduplicated_compute_savings_pct")
        if raw_sav is None:
            raw_sav = result.get("dedup_savings_pct")
        savings_pct = float(raw_sav) if raw_sav is not None else round(max(0.0, (1.0 - (unique_units / float(max(1, naive_units)))) * 100.0), 1)
        total_saved_usd = float(
            result.get("total_compute_saved_usd")
            if result.get("total_compute_saved_usd") is not None
            else round(sum(float(v.get("dedup_compute_saved_usd", 0.0) or 0.0) for v in result["variants"]), 2)
        )
        blocked_count = int(
            result.get("blocked_variants_count")
            if result.get("blocked_variants_count") is not None
            else sum(1 for v in result["variants"] if str(v.get("status", "traffic_ready")).lower() != "traffic_ready")
        )
        all_cleared = bool(result.get("all_variants_cleared") if result.get("all_variants_cleared") is not None else (blocked_count == 0))

        result["total_variants_count"] = raw_total
        result["total_permutations"] = raw_total
        result["unique_render_units"] = unique_units
        result["deduplicated_render_units"] = unique_units
        result["naive_render_units"] = naive_units
        result["deduplicated_compute_savings_pct"] = savings_pct
        result["dedup_savings_pct"] = savings_pct
        result["total_compute_saved_usd"] = total_saved_usd
        result["blocked_variants_count"] = blocked_count
        result["all_variants_cleared"] = all_cleared
        result.setdefault("dco_master_token", _sha256_hex(f"dco:{project_title}:{raw_total}:{unique_units}")[:16])
        result.setdefault("dco_matrix_sha256", _sha256_hex(f"dco:{project_title}:{raw_total}:{unique_units}"))
        return result

    total_perms = len(default_variants)
    naive_units = total_perms * max(1, len(scene_roles))
    dedup_units = len(default_modules)
    savings_pct = round(max(0.0, (1.0 - (dedup_units / float(max(1, naive_units)))) * 100.0), 1)
    total_saved_usd = round(sum(float(v["dedup_compute_saved_usd"]) for v in default_variants), 2)
    return {
        "project_title": project_title,
        "domain_archetype": domain_archetype,
        "project_slug": project_slug,
        "campaign_matrix_id": f"DCO-{project_slug.upper()[:12]}",
        "manifest_version": "2.27.0",
        "modules": default_modules,
        "variants": default_variants,
        "scene_participations": default_participations,
        "total_variants_count": total_perms,
        "unique_render_units": dedup_units,
        "naive_render_units": naive_units,
        "deduplicated_compute_savings_pct": savings_pct,
        "total_compute_saved_usd": total_saved_usd,
        "all_variants_cleared": True,
        "blocked_variants_count": 0,
        "dco_master_token": _sha256_hex(f"dco:{project_title}:{total_perms}:{dedup_units}")[:16],
        "total_permutations": total_perms,
        "deduplicated_render_units": dedup_units,
        "dedup_savings_pct": savings_pct,
        "estimated_render_credits_saved": max(1, naive_units - dedup_units),
        "hooks": hooks,
        "bodies": bodies,
        "ctas": ctas,
        "scene_roles": scene_roles,
        "dco_matrix_sha256": _sha256_hex(f"dco:{project_title}:{total_perms}:{dedup_units}"),
    }


def synthesize_v227_audio_turnover_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_turnover: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-054 MasterAudioTurnoverManifest state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_archetype = str(_get_field(bible, "domain_archetype", "general") or "general")
    project_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", project_title.lower()).strip("_") or "omni_production"
    fps = 24
    handle_frames = 120
    scenes = _normalize_scene_list(bible, scenes_payload)

    raw_existing = (
        existing_turnover
        if existing_turnover is not None
        else (
            _get_field(bible, "master_audio_turnover", None)
            or _get_field(bible, "audio_turnover", None)
            or _get_field(bible, "audio_aaf_turnover", None)
        )
    )
    plain = _to_plain(raw_existing)

    bus_colors = {
        "DX": "#38BDF8",
        "ADR": "#818CF8",
        "FOLEY": "#F59E0B",
        "FX": "#F97316",
        "BG": "#2DD4BF",
        "MX": "#10B981",
    }
    default_bus_mappings = [
        {"track_index": 1, "track_name": "A1-A2 DX", "channel_width": "Mono/Stereo", "vca_group": "VCA_DX", "bus_output": "DX", "lufs_target": -24.0, "sample_rate_hz": 48000, "bit_depth": 24},
        {"track_index": 2, "track_name": "A3 ADR", "channel_width": "Mono", "vca_group": "VCA_DX", "bus_output": "ADR", "lufs_target": -24.0, "sample_rate_hz": 48000, "bit_depth": 24},
        {"track_index": 3, "track_name": "A4-A5 FOLEY", "channel_width": "Stereo", "vca_group": "VCA_FX", "bus_output": "FOLEY", "lufs_target": -24.0, "sample_rate_hz": 48000, "bit_depth": 24},
        {"track_index": 4, "track_name": "A6-A7 FX", "channel_width": "Stereo", "vca_group": "VCA_FX", "bus_output": "FX", "lufs_target": -24.0, "sample_rate_hz": 48000, "bit_depth": 24},
        {"track_index": 5, "track_name": "A8-A9 BG", "channel_width": "5.1 / Stereo", "vca_group": "VCA_BG", "bus_output": "BG", "lufs_target": -27.0, "sample_rate_hz": 48000, "bit_depth": 24},
        {"track_index": 6, "track_name": "A10-A11 MX", "channel_width": "Stereo", "vca_group": "VCA_MX", "bus_output": "MX", "lufs_target": -24.0, "sample_rate_hz": 48000, "bit_depth": 24},
    ]

    def _bus_to_stem_tracks(mappings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        palette = ["#38BDF8", "#818CF8", "#F59E0B", "#F97316", "#2DD4BF", "#10B981"]
        tracks: List[Dict[str, Any]] = []
        for idx, bm in enumerate(mappings):
            bus_out = str(bm.get("bus_output") or bm.get("bus") or f"STEM{idx + 1}").upper()
            t_name = str(bm.get("track_name") or f"A{idx + 1}")
            tracks.append(
                {
                    "track_id": t_name.split(" ")[0] if " " in t_name else f"A{idx + 1}",
                    "bus": bus_out,
                    "label": t_name,
                    "channel_format": str(bm.get("channel_width") or "Stereo"),
                    "color": bus_colors.get(bus_out, palette[idx % len(palette)]),
                }
            )
        return tracks

    stem_tracks = _bus_to_stem_tracks(default_bus_mappings)

    default_scene_specs: List[Dict[str, Any]] = []
    default_recon_events: List[Dict[str, Any]] = []
    scene_events: List[Dict[str, Any]] = []
    cursor_f = 0
    for idx, sc in enumerate(scenes):
        s_idx = int(sc.get("scene_index", idx + 1) or (idx + 1))
        s_title = str(sc.get("scene_title") or f"Scene {s_idx}")
        dur_sec = _extract_scene_duration_sec(sc)
        dur_f = max(24, int(round(dur_sec * fps)))
        in_f = cursor_f
        out_f = cursor_f + dur_f
        rec_tc_in = _frames_to_smpte(in_f, fps=fps, base_hour=1)
        rec_tc_out = _frames_to_smpte(out_f, fps=fps, base_hour=1)
        src_tc_in = _frames_to_smpte(in_f, fps=fps, base_hour=10)
        src_tc_out = _frames_to_smpte(out_f, fps=fps, base_hour=10)
        pull_in_tc = _frames_to_smpte(max(0, 3600 * fps + in_f - handle_frames), fps=fps, base_hour=0)
        pull_out_tc = _frames_to_smpte(3600 * fps + out_f + handle_frames, fps=fps, base_hour=0)
        bwf_umid = f"BWF-{_sha256_hex(f'{project_slug}:SC{s_idx:02d}')[:10].upper()}"
        stems = ["DX", "FOLEY", "FX", "BG", "MX"] if s_idx % 2 == 1 else ["DX", "ADR", "FX", "BG", "MX"]
        default_scene_specs.append(
            {
                "scene_index": s_idx,
                "scene_title": s_title,
                "cut_in_tc": rec_tc_in,
                "cut_out_tc": rec_tc_out,
                "cut_duration_frames": dur_f,
                "audio_handle_frames": handle_frames,
                "pull_in_tc": pull_in_tc,
                "pull_out_tc": pull_out_tc,
                "bwf_umid_prefix": bwf_umid,
                "stem_clip_count": len(stems),
                "phase_correlation_min": 0.62,
                "sample_sync_drift_ms": 0.0,
                "audio_turnover_token": f"AAF-SC{s_idx:02d}-{_sha256_hex(f'{project_slug}:aaf:{s_idx}')[:8].upper()}",
            }
        )
        default_recon_events.append(
            {
                "event_id": f"RECON-SC{s_idx:02d}",
                "scene_index": s_idx,
                "opcode": "unchanged",
                "old_in_tc": rec_tc_in,
                "old_out_tc": rec_tc_out,
                "new_in_tc": rec_tc_in,
                "new_out_tc": rec_tc_out,
                "delta_frames": 0,
                "affected_stems": stems,
                "reconform_notes": "Picture lock verified at 0f drift",
            }
        )
        scene_events.append(
            {
                "scene_index": s_idx,
                "scene_title": s_title,
                "duration_seconds": round(dur_f / float(fps), 2),
                "duration_frames": dur_f,
                "in_frame": in_f,
                "out_frame": out_f,
                "rec_tc_in": rec_tc_in,
                "rec_tc_out": rec_tc_out,
                "src_tc_in": src_tc_in,
                "src_tc_out": src_tc_out,
                "handle_frames": handle_frames,
                "bwf_umid": bwf_umid,
                "active_stems": stems,
                "recon_op": "LOCKED",
                "recon_delta_frames": 0,
                "loudness_lufs": -24.0,
            }
        )
        cursor_f = out_f

    total_frames = max(24, cursor_f)
    if isinstance(plain, dict) and (
        plain.get("scene_specs")
        or plain.get("bus_mappings")
        or plain.get("recon_events")
        or plain.get("scene_events")
        or plain.get("stem_tracks")
        or plain.get("sample_rate_hz")
    ):
        result = dict(plain)
        result.setdefault("project_title", project_title)
        result.setdefault("domain_archetype", domain_archetype)
        result.setdefault("project_slug", project_slug)
        result.setdefault("manifest_version", "2.27.0")
        safe_fps = int(round(float(result.get("fps") or fps)))
        result["fps"] = safe_fps
        result.setdefault("turnover_format", "aaf_linked_bwf")
        result.setdefault("sample_rate_hz", 48000)
        result.setdefault("bit_depth", 24)
        eff_pull = _normalize_pull_mode(str(result.get("pull_mode") or "no_pull_true_24"))
        result["pull_mode"] = eff_pull
        eff_handles = int(
            result.get("default_audio_handle_frames")
            if result.get("default_audio_handle_frames") is not None
            else (result.get("handle_frames") or handle_frames)
        )
        result["default_audio_handle_frames"] = eff_handles
        result["handle_frames"] = eff_handles
        ffoa_tc = str(result.get("ffoa_tc") or "01:00:00:00")
        two_pop_tc = str(result.get("two_pop_tc") or "00:59:58:00")
        result["ffoa_tc"] = ffoa_tc
        result["two_pop_tc"] = two_pop_tc
        result.setdefault("head_slate_tc", "00:59:50:00")
        result.setdefault("aaf_media_mode", "EMBEDDED_BWF" if "embedded" in str(result["turnover_format"]).lower() else "AAF_LINKED_BWF")

        bus_mappings = list(result.get("bus_mappings") or default_bus_mappings)
        result["bus_mappings"] = bus_mappings
        if not result.get("stem_tracks"):
            result["stem_tracks"] = _bus_to_stem_tracks(bus_mappings)

        recon_events = list(result.get("recon_events") or default_recon_events)
        result["recon_events"] = recon_events
        recon_by_scene = {int(ev.get("scene_index", 0) or 0): ev for ev in recon_events if isinstance(ev, dict)}

        scene_specs = list(result.get("scene_specs") or default_scene_specs)
        result["scene_specs"] = scene_specs

        if not result.get("scene_events"):
            ffoa_frames = _smpte_to_frames(ffoa_tc, fps=safe_fps)
            built_events: List[Dict[str, Any]] = []
            running_f = 0
            for idx, sp in enumerate(scene_specs):
                if not isinstance(sp, dict):
                    continue
                s_idx = int(sp.get("scene_index", idx + 1) or (idx + 1))
                dur_f = max(24, int(sp.get("cut_duration_frames") or 144))
                in_tc = str(sp.get("cut_in_tc") or _frames_to_smpte(running_f, fps=safe_fps, base_hour=1))
                out_tc = str(sp.get("cut_out_tc") or _frames_to_smpte(running_f + dur_f, fps=safe_fps, base_hour=1))
                in_f = max(0, _smpte_to_frames(in_tc, fps=safe_fps) - ffoa_frames)
                out_f = max(in_f + 24, _smpte_to_frames(out_tc, fps=safe_fps) - ffoa_frames)
                ev_recon = recon_by_scene.get(s_idx, {})
                raw_opcode = str(ev_recon.get("opcode") or "unchanged").lower()
                if raw_opcode == "unchanged":
                    op_ui = "LOCKED"
                elif raw_opcode == "slip":
                    op_ui = "SLIP"
                else:
                    op_ui = "TRIM"
                delta_f = int(ev_recon.get("delta_frames", 0) or 0)
                stems = list(ev_recon.get("affected_stems") or [t["bus"] for t in result["stem_tracks"][:5]])
                built_events.append(
                    {
                        "scene_index": s_idx,
                        "scene_title": str(sp.get("scene_title") or f"Scene {s_idx}"),
                        "duration_seconds": round(dur_f / float(safe_fps), 2),
                        "duration_frames": dur_f,
                        "in_frame": in_f,
                        "out_frame": out_f,
                        "rec_tc_in": in_tc,
                        "rec_tc_out": out_tc,
                        "src_tc_in": _frames_to_smpte(in_f, fps=safe_fps, base_hour=10),
                        "src_tc_out": _frames_to_smpte(out_f, fps=safe_fps, base_hour=10),
                        "handle_frames": int(sp.get("audio_handle_frames") or eff_handles),
                        "bwf_umid": str(sp.get("bwf_umid_prefix") or f"BWF-SC{s_idx:02d}"),
                        "active_stems": stems,
                        "recon_op": op_ui,
                        "recon_delta_frames": delta_f,
                        "loudness_lufs": -24.0,
                    }
                )
                running_f = out_f
            result["scene_events"] = built_events or scene_events

        computed_total_f = max(
            [24] + [int(ev.get("out_frame", 0) or 0) for ev in result["scene_events"] if isinstance(ev, dict)]
        )
        result["total_frames"] = max(24, int(result.get("total_frames") or computed_total_f))
        result.setdefault("lfoa_tc", _frames_to_smpte(result["total_frames"], fps=safe_fps, base_hour=1))
        result.setdefault("total_runtime_seconds", round(result["total_frames"] / float(safe_fps), 2))
        total_bwf = int(result.get("total_bwf_clips") or sum(int(sp.get("stem_clip_count", 6) or 6) for sp in scene_specs if isinstance(sp, dict)))
        total_delta = int(result.get("total_recon_delta_frames") if result.get("total_recon_delta_frames") is not None else sum(int(ev.get("delta_frames", 0) or 0) for ev in recon_events if isinstance(ev, dict)))
        zero_drift = bool(result.get("zero_drift_verified", True))
        result["total_bwf_clips"] = total_bwf
        result["total_recon_delta_frames"] = total_delta
        result["zero_drift_verified"] = zero_drift
        result.setdefault("recon_status", "PICTURE_LOCK_SYNCED" if zero_drift and total_delta == 0 else "RECON_STAGED")
        result.setdefault("turnover_master_token", f"AAF-{_sha256_hex(f'{project_title}:{total_frames}')[:12].upper()}")
        result.setdefault("audio_turnover_sha256", _sha256_hex(f"audio_aaf:{project_title}:{result['total_frames']}:{eff_handles}"))
        return result

    total_bwf = sum(int(sp["stem_clip_count"]) for sp in default_scene_specs)
    return {
        "project_title": project_title,
        "domain_archetype": domain_archetype,
        "project_slug": project_slug,
        "manifest_version": "2.27.0",
        "turnover_format": "aaf_linked_bwf",
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "fps": fps,
        "pull_mode": "no_pull_true_24",
        "default_audio_handle_frames": handle_frames,
        "ffoa_tc": "01:00:00:00",
        "two_pop_tc": "00:59:58:00",
        "bus_mappings": default_bus_mappings,
        "scene_specs": default_scene_specs,
        "recon_events": default_recon_events,
        "total_bwf_clips": total_bwf,
        "total_recon_delta_frames": 0,
        "zero_drift_verified": True,
        "turnover_master_token": f"AAF-{_sha256_hex(f'{project_title}:{total_frames}')[:12].upper()}",
        "aaf_media_mode": "AAF_LINKED_BWF",
        "handle_frames": handle_frames,
        "head_slate_tc": "00:59:50:00",
        "lfoa_tc": _frames_to_smpte(total_frames, fps=fps, base_hour=1),
        "total_frames": total_frames,
        "total_runtime_seconds": round(total_frames / float(fps), 2),
        "recon_status": "PICTURE_LOCK_SYNCED",
        "stem_tracks": stem_tracks,
        "scene_events": scene_events,
        "audio_turnover_sha256": _sha256_hex(f"audio_aaf:{project_title}:{total_frames}:{handle_frames}"),
    }


def build_v227_hud_css() -> str:
    """Builds scoped dark-room cinema CSS for #modal-dco-campaign-matrix and #modal-audio-aaf-turnover."""
    return """
    /* v2.27.0 DCO Campaign Matrix (PM-FEAT-053) & Audio AAF Turnover / Picture-Lock Recon (PM-FEAT-054) HUDs */
    #modal-dco-campaign-matrix,
    #modal-audio-aaf-turnover {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(7, 8, 11, 0.92);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      z-index: 10118;
      align-items: center;
      justify-content: center;
      padding: 20px;
    }
    .v227-modal-card {
      background: #0E1017;
      color: #F8FAFC;
      border: 1px solid #38BDF8;
      border-radius: 10px;
      width: 100%;
      max-width: 1220px;
      max-height: 92vh;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.92);
    }
    .v227-modal-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 14px 20px;
      background: #141722;
      border-bottom: 1px solid #334155;
    }
    .v227-modal-title {
      margin: 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 16px;
      font-weight: 700;
      color: #F8FAFC;
    }
    .v227-modal-sub {
      display: block;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      color: #CBD5E1;
      margin-top: 2px;
    }
    .v227-close-btn {
      min-width: 44px;
      min-height: 44px;
      padding: 8px 14px;
      background: #1E293B;
      color: #F8FAFC;
      border: 1px solid #475569;
      border-radius: 6px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }
    .v227-close-btn:hover {
      background: #334155;
      border-color: #38BDF8;
    }
    .v227-close-btn:focus-visible,
    .v227-dl-btn:focus-visible,
    .v227-select:focus-visible,
    .v227-input:focus-visible,
    .v227-cell-btn:focus-visible {
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    .v227-modal-body {
      padding: 18px 20px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    .v227-kpi-row {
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
    .v227-badge-group {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .v227-badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      font-weight: 700;
    }
    .v227-badge-pass {
      background: #064E3B;
      color: #A7F3D0;
      border: 1px solid #10B981;
    }
    .v227-badge-info {
      background: #0C4A6E;
      color: #E0F2FE;
      border: 1px solid #38BDF8;
    }
    .v227-badge-warn {
      background: #78350F;
      color: #FDE68A;
      border: 1px solid #F59E0B;
    }
    .v227-badge-fail {
      background: #7F1D1D;
      color: #FECACA;
      border: 1px solid #EF4444;
    }
    .v227-code {
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
      color: #E2E8F0;
    }
    .v227-sub {
      font-size: 11.5px;
      color: #E2E8F0;
    }
    .v227-section-title {
      margin: 4px 0 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 13px;
      font-weight: 700;
      color: #BAE6FD;
    }
    .v227-svg-frame {
      background: #05070B;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .v227-svg-frame svg {
      width: 100%;
      height: auto;
      display: block;
      border-radius: 4px;
    }
    .v227-controls-bar {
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
    .v227-ctrl-group {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
    }
    .v227-select,
    .v227-input {
      min-height: 44px;
      background: #141722;
      color: #F8FAFC;
      border: 1px solid #475569;
      border-radius: 5px;
      padding: 6px 10px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
    }
    .v227-panel {
      background: #141722;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      overflow-x: auto;
    }
    .v227-grid-2 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
      gap: 12px;
    }
    .v227-form-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
      gap: 10px;
    }
    .v227-field {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .v227-inspector-box {
      background: #0B1120;
      border: 1px solid #38BDF8;
      border-radius: 6px;
      padding: 10px 12px;
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 8px;
    }
    .v227-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
    }
    .v227-table th,
    .v227-table td {
      border: 1px solid #334155;
      padding: 8px 10px;
      text-align: left;
      vertical-align: middle;
    }
    .v227-table th {
      background: #1E293B;
      color: #F8FAFC;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
    }
    .v227-row-active {
      background: rgba(56, 189, 248, 0.14);
      outline: 1px solid #38BDF8;
    }
    .v227-cell-btn {
      min-width: 44px;
      min-height: 44px;
      padding: 6px 10px;
      background: #1E293B;
      color: #E0F2FE;
      border: 1px solid #38BDF8;
      border-radius: 5px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      font-weight: 700;
      cursor: pointer;
    }
    .v227-cell-btn:hover {
      background: #0369A1;
      color: #FFFFFF;
    }
    .v227-actions-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: flex-end;
      align-items: center;
    }
    .v227-dl-btn {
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
    .v227-dl-btn:hover {
      background: #0284C7;
    }
    .v227-btn-secondary {
      background: #1E293B;
      border-color: #64748B;
    }
    .v227-btn-secondary:hover {
      background: #334155;
      border-color: #38BDF8;
    }
    @media (prefers-reduced-motion: reduce) {
      #modal-dco-campaign-matrix *,
      #modal-audio-aaf-turnover * {
        transition: none !important;
      }
    }
    """


def build_v227_hud_html(
    bible: Any,
    scenes_data: Any = None,
    dco_state: Optional[Dict[str, Any]] = None,
    audio_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds HTML modal markup for #modal-dco-campaign-matrix and #modal-audio-aaf-turnover."""
    if dco_state is None:
        dco_state = synthesize_v227_dco_matrix_state(bible, scenes_payload=scenes_data)
    if audio_state is None:
        audio_state = synthesize_v227_audio_turnover_state(bible, scenes_payload=scenes_data)

    # PM-FEAT-053: DCO Campaign Matrix
    variants = dco_state.get("variants") or []
    scene_roles = dco_state.get("scene_roles") or []
    platforms = sorted({str(v.get("platform", "")) for v in variants if v.get("platform")})
    aspects = sorted({str(v.get("aspect_ratio", "")) for v in variants if v.get("aspect_ratio")})

    plat_opts = "\n".join(
        f'<option value="{html_escape(p)}">{html_escape(_dco_platform_display(p))}</option>' for p in platforms
    )
    aspect_opts = "\n".join(
        f'<option value="{html_escape(a)}">{html_escape(a)}</option>' for a in aspects
    )

    first_var = variants[0] if variants else {}
    dco_rows: List[str] = []
    for v in variants:
        v_id = str(v.get("variant_id", "DCO-01"))
        ad_suffix = str(v.get("ad_id_suffix") or v.get("ad_id") or "")
        plat_raw = str(v.get("platform", ""))
        plat_disp = str(v.get("platform_label") or _dco_platform_display(plat_raw))
        v_status = str(v.get("status", "traffic_ready")).lower()
        dedup_lbl = "REUSED MODULE" if v.get("dedup_reused") else "UNIQUE MASTER"
        if v_status == "requires_legal_hold":
            dedup_lbl = "LEGAL HOLD"
            dedup_cls = "v227-badge-warn"
        elif v_status == "compute_duplicate_warn":
            dedup_lbl = "DUP WARN"
            dedup_cls = "v227-badge-warn"
        else:
            dedup_cls = "v227-badge-pass" if v.get("dedup_reused") else "v227-badge-info"
        dco_rows.append(
            f'<tr data-v227-dco-variant="{html_escape(v_id)}" '
            f'data-v227-platform="{html_escape(plat_raw)}" '
            f'data-v227-aspect="{html_escape(str(v.get("aspect_ratio", "")))}" '
            f'data-v227-scenes="{int(v.get("hook_scene_index", 1))},{int(v.get("body_scene_index", 1))},{int(v.get("cta_scene_index", 1))}">'
            f'<td><strong class="v227-code">{html_escape(v_id)}</strong>'
            f'<div class="v227-sub">{html_escape(ad_suffix)}</div></td>'
            f'<td><span class="v227-code">{html_escape(str(v.get("hook_module_id") or v.get("hook_id", "")))} × {html_escape(str(v.get("body_module_id") or v.get("body_id", "")))} × {html_escape(str(v.get("cta_module_id") or v.get("cta_id", "")))}</span>'
            f'<div class="v227-sub">{html_escape(str(v.get("headline", "")))}</div></td>'
            f'<td><span class="v227-code">{html_escape(plat_disp)}</span>'
            f'<div class="v227-sub">{html_escape(str(v.get("aspect_ratio", "")))} · {html_escape(str(v.get("resolution_px", "")))} · {html_escape(str(v.get("locale", "en-US")))}</div></td>'
            f'<td><span class="v227-badge {dedup_cls}">{dedup_lbl}</span></td>'
            f'<td><button type="button" class="v227-cell-btn" onclick="inspectV227DcoVariant(\'{html_escape(v_id)}\')">Inspect</button></td>'
            f'</tr>'
        )
    dco_tbody_html = "\n".join(dco_rows)

    role_rows: List[str] = []
    for sr in scene_roles:
        s_idx = int(sr.get("scene_index", 1))
        role_rows.append(
            f'<tr data-v227-dco-scene="{s_idx}">'
            f'<td><strong class="v227-code">SC{s_idx:02d}</strong></td>'
            f'<td><span class="v227-sub">{html_escape(str(sr.get("scene_title", "")))}</span></td>'
            f'<td><span class="v227-badge v227-badge-info">{html_escape(str(sr.get("dco_role", "BODY")))}</span></td>'
            f'<td><code class="v227-code">{html_escape(str(sr.get("reusable_module_id", "")))}</code></td>'
            f'<td><code class="v227-code">{float(sr.get("duration_seconds", 6.0)):.1f}s</code></td>'
            f'</tr>'
        )
    role_tbody_html = "\n".join(role_rows)

    # PM-FEAT-054: Audio AAF Turnover & Picture-Lock Recon
    audio_events = audio_state.get("scene_events") or []
    recon_scene_opts = "\n".join(
        f'<option value="{int(ev.get("scene_index", i + 1))}">SC{int(ev.get("scene_index", i + 1)):02d} — {html_escape(str(ev.get("scene_title", "")))}</option>'
        for i, ev in enumerate(audio_events)
    )
    audio_rows: List[str] = []
    for ev in audio_events:
        s_idx = int(ev.get("scene_index", 1))
        op = str(ev.get("recon_op", "LOCKED")).upper()
        op_cls = "v227-badge-pass" if op == "LOCKED" else "v227-badge-warn"
        stems_str = ", ".join(str(x) for x in (ev.get("active_stems") or []))
        audio_rows.append(
            f'<tr data-v227-audio-scene="{s_idx}">'
            f'<td><strong class="v227-code">SC{s_idx:02d}</strong>'
            f'<div class="v227-sub">{html_escape(str(ev.get("scene_title", "")))}</div></td>'
            f'<td><code class="v227-code">{html_escape(str(ev.get("rec_tc_in", "01:00:00:00")))} → {html_escape(str(ev.get("rec_tc_out", "01:00:06:00")))}</code></td>'
            f'<td><code class="v227-code">{html_escape(str(ev.get("src_tc_in", "10:00:00:00")))} (+{int(ev.get("handle_frames", 120))}f)</code>'
            f'<div class="v227-sub">{html_escape(str(ev.get("bwf_umid", "")))}</div></td>'
            f'<td><span class="v227-code">{html_escape(stems_str)}</span></td>'
            f'<td><span class="v227-badge {op_cls}" id="v227-audio-row-op-{s_idx}">{html_escape(op)}</span></td>'
            f'</tr>'
        )
    audio_tbody_html = "\n".join(audio_rows)

    total_variants = int(dco_state.get("total_variants_count", dco_state.get("total_permutations", len(variants))))
    unique_units = int(dco_state.get("unique_render_units", dco_state.get("deduplicated_render_units", 8)))
    naive_units = int(dco_state.get("naive_render_units", 36))
    savings_pct = float(dco_state.get("deduplicated_compute_savings_pct", dco_state.get("dedup_savings_pct", 77.8)))
    saved_usd = float(dco_state.get("total_compute_saved_usd", 0.0))
    blocked_cnt = int(dco_state.get("blocked_variants_count", 0))
    blocked_cls = "v227-badge-pass" if blocked_cnt == 0 else "v227-badge-warn"
    blocked_txt = "All Cleared (0 Blocked)" if blocked_cnt == 0 else f"Blocked Variants: {blocked_cnt}"

    audio_handles = int(audio_state.get("default_audio_handle_frames", audio_state.get("handle_frames", 120)))
    audio_two_pop = str(audio_state.get("two_pop_tc", "00:59:58:00"))
    audio_ffoa = str(audio_state.get("ffoa_tc", "01:00:00:00"))
    audio_zero_drift = bool(audio_state.get("zero_drift_verified", True))
    audio_pull_mode = _normalize_pull_mode(str(audio_state.get("pull_mode", "no_pull_true_24")))
    audio_status_cls = "v227-badge-pass" if audio_zero_drift else "v227-badge-warn"
    pull_badge_text = {
        "pull_down_01_23976": "Pull: -0.1% Pull-Down (23.976)",
        "pal_25_speedup": "Pull: 25fps PAL Speedup (+4.17%)",
    }.get(audio_pull_mode, "Pull: 24.000 True (0.00%)")

    return f"""
<!-- v2.27.0 PM-FEAT-053: DCO Campaign Matrix, Permutation Deduplicator & Trafficking HUD -->
<div id="modal-dco-campaign-matrix" role="dialog" aria-modal="true" aria-labelledby="v227DcoMatrixTitle" tabindex="-1">
  <div class="v227-modal-card">
    <div class="v227-modal-header">
      <div>
        <h2 id="v227DcoMatrixTitle" class="v227-modal-title">DCO Campaign Matrix &amp; Variant Trafficking</h2>
        <span class="v227-modal-sub">{html_escape(str(dco_state["project_title"]))} · Hook × Body × CTA Combinatorial Engine &amp; Render Dedup [&quot;]</span>
      </div>
      <button type="button" class="v227-close-btn" id="v227DcoMatrixCloseBtn" onclick="toggleV227DcoMatrixHUD(false)" aria-label="Close DCO Campaign Matrix HUD">Close [Esc]</button>
    </div>
    <div class="v227-modal-body">
      <div class="v227-kpi-row">
        <div class="v227-badge-group">
          <span class="v227-badge v227-badge-info" id="v227-dco-perms-badge">Variants: {total_variants}</span>
          <span class="v227-badge v227-badge-pass" id="v227-dco-dedup-badge">Dedup Render Units: {unique_units} / {naive_units} ({savings_pct:.1f}% · ${saved_usd:.2f} Saved)</span>
          <span class="v227-badge {blocked_cls}" id="v227-dco-blocked-badge">{blocked_txt}</span>
          <span class="v227-badge v227-badge-info">{len(platforms)} Platforms · {len(aspects)} Aspect Ratios</span>
        </div>
        <span class="v227-sub">Token: <strong class="v227-code">{html_escape(str(dco_state.get("dco_master_token") or dco_state.get("dco_matrix_sha256", ""))[:16])}</strong></span>
      </div>

      <div class="v227-controls-bar">
        <div class="v227-ctrl-group">
          <label for="v227-dco-platform-filter" class="v227-sub"><strong>Platform:</strong></label>
          <select id="v227-dco-platform-filter" class="v227-select" onchange="filterV227DcoMatrix()">
            <option value="ALL">All Platforms</option>
            {plat_opts}
          </select>
          <label for="v227-dco-aspect-filter" class="v227-sub"><strong>Aspect Ratio:</strong></label>
          <select id="v227-dco-aspect-filter" class="v227-select" onchange="filterV227DcoMatrix()">
            <option value="ALL">All Ratios</option>
            {aspect_opts}
          </select>
        </div>
        <span class="v227-code" id="v227-dco-readout" aria-live="polite">Showing {len(variants)} of {len(variants)} variants · Playhead Sync Ready</span>
      </div>

      <h3 class="v227-section-title">Combinatorial Permutation Grid (Hook × Body × CTA) &amp; Deduplication Savings Meter</h3>
      <div class="v227-svg-frame">
        <svg id="dco-permutation-svg" viewBox="0 0 920 265" role="img" aria-label="DCO Hook by Body by CTA Permutation Matrix and Deduplication Render Savings Meter"></svg>
      </div>

      <div class="v227-panel">
        <h3 class="v227-section-title">Interactive Cell Inspector</h3>
        <div class="v227-inspector-box" id="v227-dco-inspector-panel" aria-live="polite">
          <div><span class="v227-sub">Variant:</span> <strong class="v227-code" id="v227-insp-id">{html_escape(str(first_var.get("variant_id", "DCO-H1-B1-C1")))}</strong></div>
          <div><span class="v227-sub">Channel / Ratio:</span> <strong class="v227-code" id="v227-insp-platform">{html_escape(str(first_var.get("platform_label") or _dco_platform_display(str(first_var.get("platform", "youtube_abcd")))))} ({html_escape(str(first_var.get("aspect_ratio", "16:9")))})</strong></div>
          <div><span class="v227-sub">Headline / CTA:</span> <strong class="v227-code" id="v227-insp-copy">{html_escape(str(first_var.get("headline", "")))} / {html_escape(str(first_var.get("cta_text", "Explore Now")))}</strong></div>
          <div><span class="v227-sub">Ad-ID / Dedup:</span> <strong class="v227-code" id="v227-insp-meta">{html_escape(str(first_var.get("ad_id_suffix") or first_var.get("ad_id", "OMNI-DCO")))} · {html_escape(str(first_var.get("locale", "en-US")))}</strong></div>
        </div>
      </div>

      <div class="v227-grid-2">
        <div class="v227-panel">
          <h3 class="v227-section-title">Modular Scene Role Mapping (Playhead Synced)</h3>
          <table class="v227-table" aria-label="Scene Role Mapping for DCO Assembly">
            <thead>
              <tr>
                <th>Scene</th>
                <th>Title</th>
                <th>DCO Role</th>
                <th>Module ID</th>
                <th>Dur</th>
              </tr>
            </thead>
            <tbody id="v227-dco-roles-tbody">
              {role_tbody_html}
            </tbody>
          </table>
        </div>

        <div class="v227-panel">
          <h3 class="v227-section-title">Trafficking Variant Feed</h3>
          <table class="v227-table" aria-label="DCO Trafficking Variant Matrix Table">
            <thead>
              <tr>
                <th>Variant</th>
                <th>H × B × C</th>
                <th>Platform &amp; Spec</th>
                <th>Dedup</th>
                <th>Inspect</th>
              </tr>
            </thead>
            <tbody id="v227-dco-variants-tbody">
              {dco_tbody_html}
            </tbody>
          </table>
        </div>
      </div>

      <div class="v227-actions-row">
        <button type="button" class="v227-dl-btn" id="btn-dl-v227-dco-json" onclick="downloadV227DcoJson()">⤓ dco_campaign_matrix.json</button>
        <button type="button" class="v227-dl-btn" id="btn-dl-v227-dco-csv" onclick="downloadV227DcoCsv()">⤓ dco_trafficking_feed.csv</button>
        <button type="button" class="v227-dl-btn" id="btn-dl-v227-dco-fcpxml" onclick="downloadV227DcoFcpxml()">⤓ dco_variant_assembly.fcpxml</button>
        <button type="button" class="v227-dl-btn v227-btn-secondary" id="btn-dl-v227-dco-md" onclick="downloadV227DcoBriefMd()">⤓ dco_campaign_brief.md</button>
      </div>
    </div>
  </div>
</div>

<!-- v2.27.0 PM-FEAT-054: Audio AAF Turnover & Picture-Lock Recon HUD -->
<div id="modal-audio-aaf-turnover" role="dialog" aria-modal="true" aria-labelledby="v227AudioTurnoverTitle" tabindex="-1">
  <div class="v227-modal-card">
    <div class="v227-modal-header">
      <div>
        <h2 id="v227AudioTurnoverTitle" class="v227-modal-title">Audio AAF Turnover &amp; Picture-Lock Recon</h2>
        <span class="v227-modal-sub">{html_escape(str(audio_state["project_title"]))} · 48kHz/24-bit BWF · {audio_handles}f Handles · 2-Pop {html_escape(audio_two_pop)} &amp; FFOA {html_escape(audio_ffoa)} [|]</span>
      </div>
      <button type="button" class="v227-close-btn" id="v227AudioTurnoverCloseBtn" onclick="toggleV227AudioTurnoverHUD(false)" aria-label="Close Audio AAF Turnover and Picture-Lock Recon HUD">Close [Esc]</button>
    </div>
    <div class="v227-modal-body">
      <div class="v227-kpi-row">
        <div class="v227-badge-group">
          <span class="v227-badge {audio_status_cls}" id="v227-audio-status-badge">{html_escape(str(audio_state.get("recon_status", "PICTURE_LOCK_SYNCED")))}</span>
          <span class="v227-badge v227-badge-info" id="v227-audio-sr-badge">{int(audio_state.get("sample_rate_hz", 48000)) // 1000} kHz / {int(audio_state.get("bit_depth", 24))}-bit BWF</span>
          <span class="v227-badge v227-badge-info" id="v227-audio-pull-badge">{html_escape(pull_badge_text)}</span>
          <span class="v227-badge v227-badge-info">Handles: {audio_handles}f ({audio_handles / max(1.0, float(audio_state.get("fps", 24))):.1f}s) · 2-Pop {html_escape(audio_two_pop)}</span>
          <span class="v227-badge {audio_status_cls}" id="v227-audio-drift-badge">Zero Drift: {"VERIFIED" if audio_zero_drift else "CHECK RECON"}</span>
        </div>
        <span class="v227-sub">Token: <strong class="v227-code">{html_escape(str(audio_state.get("turnover_master_token") or audio_state.get("audio_turnover_sha256", ""))[:16])}</strong></span>
      </div>

      <h3 class="v227-section-title">Pro Tools Stem Timeline, {audio_handles}f Handle Bars &amp; Picture-Lock Recon Delta Tracks</h3>
      <div class="v227-svg-frame">
        <div class="v227-controls-bar">
          <span class="v227-code" id="v227-audio-recon-readout" aria-live="polite">Picture Lock Verified · FFOA {html_escape(audio_ffoa)} · LFOA {html_escape(str(audio_state.get("lfoa_tc", "01:00:20:00")))} · {int(audio_state.get("total_recon_delta_frames", 0))}f Recon Drift</span>
          <div class="v227-ctrl-group">
            <label for="v227-audio-pull-select" class="v227-sub"><strong>Sample Rate / Pull Mode:</strong></label>
            <select id="v227-audio-pull-select" class="v227-select" onchange="updateV227AudioPullMode()">
              <option value="no_pull_true_24"{' selected' if audio_pull_mode == 'no_pull_true_24' else ''}>48.000 kHz · 24.000 True (No Pull)</option>
              <option value="pull_down_01_23976"{' selected' if audio_pull_mode == 'pull_down_01_23976' else ''}>47.952 kHz · 0.1% Pull-Down (23.976)</option>
              <option value="pal_25_speedup"{' selected' if audio_pull_mode == 'pal_25_speedup' else ''}>50.000 kHz · 25fps PAL Speedup</option>
            </select>
          </div>
        </div>
        <svg id="audio-turnover-recon-svg" viewBox="0 0 920 295" role="img" aria-label="Pro Tools Audio Stem Timeline with 120 frame handles, 2-Pop at 00:59:58:00, FFOA at 01:00:00:00, and Picture-Lock Recon Delta Tracks"></svg>
      </div>

      <div class="v227-panel">
        <h3 class="v227-section-title">Interactive Scene Picture-Lock Recon Simulator (TRIM / SLIP Delta Preview)</h3>
        <div class="v227-form-grid">
          <div class="v227-field">
            <label for="v227-recon-scene-select" class="v227-sub"><strong>Target Scene</strong></label>
            <select id="v227-recon-scene-select" class="v227-select" onchange="loadV227ReconSceneInputs()">
              {recon_scene_opts}
            </select>
          </div>
          <div class="v227-field">
            <label for="v227-recon-op-select" class="v227-sub"><strong>Recon Operation</strong></label>
            <select id="v227-recon-op-select" class="v227-select" onchange="simulateV227AudioRecon()">
              <option value="LOCKED">LOCKED (0f Delta)</option>
              <option value="TRIM">TRIM (Tail/Head Ripple)</option>
              <option value="SLIP">SLIP (Sync Content Offset)</option>
            </select>
          </div>
          <div class="v227-field">
            <label for="v227-recon-delta-input" class="v227-sub"><strong>Frame Delta (-120 to +120f)</strong></label>
            <input id="v227-recon-delta-input" class="v227-input" type="number" min="-120" max="120" step="1" value="0" oninput="simulateV227AudioRecon()" />
          </div>
          <div class="v227-field" style="justify-content: flex-end;">
            <button type="button" class="v227-dl-btn v227-btn-secondary" id="btn-v227-reset-recon" onclick="resetV227AudioRecon()">Reset Recon Deltas</button>
          </div>
        </div>
      </div>

      <h3 class="v227-section-title">Per-Scene AAF Event &amp; Recon Delta Sheet</h3>
      <table class="v227-table" aria-label="Per-Scene Audio AAF Turnover and Recon Table">
        <thead>
          <tr>
            <th>Scene</th>
            <th>Master TC (FFOA 01:00:00:00)</th>
            <th>Source BWF &amp; Handles</th>
            <th>Active Stems</th>
            <th>Recon Status</th>
          </tr>
        </thead>
        <tbody id="v227-audio-scenes-tbody">
          {audio_tbody_html}
        </tbody>
      </table>

      <div class="v227-actions-row">
        <button type="button" class="v227-dl-btn" id="btn-dl-v227-aaf-json" onclick="downloadV227AudioJson()">⤓ audio_aaf_turnover.json</button>
        <button type="button" class="v227-dl-btn" id="btn-dl-v227-pt-csv" onclick="downloadV227ProToolsCsv()">⤓ pro_tools_track_sheet.csv</button>
        <button type="button" class="v227-dl-btn" id="btn-dl-v227-recon-edl" onclick="downloadV227ReconEdl()">⤓ picture_lock_changelist.edl</button>
        <button type="button" class="v227-dl-btn v227-btn-secondary" id="btn-dl-v227-audio-md" onclick="downloadV227AudioSpecMd()">⤓ audio_turnover_spec.md</button>
      </div>
    </div>
  </div>
</div>
"""


def build_v227_hud_js(
    bible: Any,
    scenes_data: Any = None,
    dco_state: Optional[Dict[str, Any]] = None,
    audio_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds interactive JS state, SVG renderers, playhead sync, recon simulator, and client-side downloads for v2.27.0."""
    if dco_state is None:
        dco_state = synthesize_v227_dco_matrix_state(bible, scenes_payload=scenes_data)
    if audio_state is None:
        audio_state = synthesize_v227_audio_turnover_state(bible, scenes_payload=scenes_data)

    dco_json = _escape_json_for_script(dco_state)
    audio_json = _escape_json_for_script(audio_state)

    js_template = """
    // v2.27.0 DCO Campaign Matrix (PM-FEAT-053) & Audio AAF Turnover / Picture-Lock Recon (PM-FEAT-054)
    const V227_DCO_STATE = __DCO_JSON__;
    const V227_AUDIO_STATE = __AUDIO_JSON__;
    window.V227_DCO_STATE = V227_DCO_STATE;
    window.V227_AUDIO_STATE = V227_AUDIO_STATE;

    let v227DcoMatrixOpen = false;
    window.v227DcoMatrixOpen = false;
    let lastV227DcoOpener = null;

    let v227AudioTurnoverOpen = false;
    window.v227AudioTurnoverOpen = false;
    let lastV227AudioOpener = null;

    let _v227Initialized = false;
    let _v227ActivePlayheadScene = 1;
    let _v227SelectedVariantId = (V227_DCO_STATE.variants && V227_DCO_STATE.variants[0]) ? V227_DCO_STATE.variants[0].variant_id : 'DCO-H1-B1-C1';
    let _v227ReconEdits = {};

    const _v227CmdDCO = { id: 'dcomatrix', name: 'DCO Campaign Matrix & Variant Trafficking', dept: 'Delivery', key: '"', fn: 'toggleV227DcoMatrixHUD' };
    const _v227CmdAAF = { id: 'audioturnover', name: 'Audio AAF Turnover & Picture-Lock Recon', dept: 'Audio', key: '|', fn: 'toggleV227AudioTurnoverHUD' };

    function _v227RegisterCommands() {
      if (typeof window.registerHudCommand === 'function') {
        window.registerHudCommand(_v227CmdDCO);
        window.registerHudCommand(_v227CmdAAF);
      } else if (typeof V216_HUD_COMMANDS !== 'undefined' && Array.isArray(V216_HUD_COMMANDS)) {
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'dcomatrix')) V216_HUD_COMMANDS.push(_v227CmdDCO);
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'audioturnover')) V216_HUD_COMMANDS.push(_v227CmdAAF);
      }
    }
    _v227RegisterCommands();

    function _v227ShowToast(msg, type) {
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

    function _v227DownloadBlob(content, mime, filename, toastMsg) {
      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      _v227ShowToast(toastMsg);
    }

    function _v227SvgEl(tag, attrs) {
      const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
      Object.keys(attrs || {}).forEach((k) => el.setAttribute(k, String(attrs[k])));
      return el;
    }

    function _v227CsvCell(val) {
      const s = String(val == null ? '' : val);
      return '"' + s.replace(/"/g, '""') + '"';
    }

    function _v227FramesToSmpte(totalFrames, fps, baseHour) {
      const safeFps = Math.max(1, Number(fps || 24));
      const fVal = Math.max(0, Math.round(Number(totalFrames || 0)));
      const ff = fVal % safeFps;
      const totalSec = Math.floor(fVal / safeFps);
      const ss = totalSec % 60;
      const mm = Math.floor(totalSec / 60) % 60;
      const hh = Number(baseHour || 0) + Math.floor(totalSec / 3600);
      return String(hh).padStart(2, '0') + ':' + String(mm).padStart(2, '0') + ':' + String(ss).padStart(2, '0') + ':' + String(ff).padStart(2, '0');
    }

    function _v227TrapFocus(modal, onEscape) {
      if (!modal || modal.dataset.v227FocusBound) return;
      modal.dataset.v227FocusBound = '1';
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

    function _v227GetFilteredDcoVariants() {
      const pEl = document.getElementById('v227-dco-platform-filter');
      const aEl = document.getElementById('v227-dco-aspect-filter');
      const pVal = pEl ? pEl.value : 'ALL';
      const aVal = aEl ? aEl.value : 'ALL';
      return (V227_DCO_STATE.variants || []).filter((v) => {
        const pOk = pVal === 'ALL' || String(v.platform || '') === pVal;
        const aOk = aVal === 'ALL' || String(v.aspect_ratio || '') === aVal;
        return pOk && aOk;
      });
    }

    window.inspectV227DcoVariant = function(variantId) {
      const variants = V227_DCO_STATE.variants || [];
      const found = variants.find((v) => v.variant_id === variantId) || variants[0];
      if (!found) return;
      _v227SelectedVariantId = found.variant_id;

      const idEl = document.getElementById('v227-insp-id');
      const platEl = document.getElementById('v227-insp-platform');
      const copyEl = document.getElementById('v227-insp-copy');
      const metaEl = document.getElementById('v227-insp-meta');
      const hId = found.hook_module_id || found.hook_id || '';
      const bId = found.body_module_id || found.body_id || '';
      const cId = found.cta_module_id || found.cta_id || '';
      const adSuf = found.ad_id_suffix || found.ad_id || '';
      if (idEl) idEl.textContent = found.variant_id + ' (' + hId + '×' + bId + '×' + cId + ')';
      if (platEl) platEl.textContent = (found.platform_label || found.platform) + ' · ' + found.aspect_ratio + ' (' + (found.resolution_px || '1920x1080') + ')';
      if (copyEl) copyEl.textContent = (found.headline || '') + ' / [' + (found.cta_text || 'Explore Now') + ']';
      if (metaEl) metaEl.textContent = adSuf + ' · ' + (found.locale || 'en-US') + ' · ' + (found.dedup_reused ? 'Reused Dedup Module' : 'Primary Master');

      document.querySelectorAll('#v227-dco-variants-tbody tr[data-v227-dco-variant]').forEach((tr) => {
        tr.classList.toggle('v227-row-active', tr.getAttribute('data-v227-dco-variant') === found.variant_id);
      });
      window.renderV227DcoSvg();
    };

    window.filterV227DcoMatrix = function() {
      const filtered = _v227GetFilteredDcoVariants();
      const allowed = new Set(filtered.map((v) => v.variant_id));
      document.querySelectorAll('#v227-dco-variants-tbody tr[data-v227-dco-variant]').forEach((tr) => {
        const vid = tr.getAttribute('data-v227-dco-variant');
        tr.style.display = allowed.has(vid) ? '' : 'none';
      });
      if (filtered.length && !allowed.has(_v227SelectedVariantId)) {
        _v227SelectedVariantId = filtered[0].variant_id;
      }
      const readout = document.getElementById('v227-dco-readout');
      if (readout) {
        const total = (V227_DCO_STATE.variants || []).length;
        readout.textContent = 'Showing ' + filtered.length + ' of ' + total + ' variants · SC' + String(_v227ActivePlayheadScene).padStart(2, '0') + ' Active';
      }
      window.renderV227DcoSvg();
    };

    window.syncV227DcoPlayhead = function(sceneIdx) {
      const sIdx = Number(sceneIdx || _v227ActivePlayheadScene || 1);
      const roles = V227_DCO_STATE.scene_roles || [];
      const activeRole = roles.find((r) => Number(r.scene_index) === sIdx);
      document.querySelectorAll('#v227-dco-roles-tbody tr[data-v227-dco-scene]').forEach((tr) => {
        tr.classList.toggle('v227-row-active', Number(tr.getAttribute('data-v227-dco-scene')) === sIdx);
      });
      const readout = document.getElementById('v227-dco-readout');
      if (readout && activeRole) {
        const filtered = _v227GetFilteredDcoVariants();
        const total = (V227_DCO_STATE.variants || []).length;
        readout.textContent = 'SC' + String(sIdx).padStart(2, '0') + ' [' + activeRole.dco_role + ' · ' + activeRole.reusable_module_id + '] Active · Showing ' + filtered.length + ' of ' + total + ' variants';
      }
      if (window.v227DcoMatrixOpen) window.renderV227DcoSvg();
    };

    window.renderV227DcoSvg = function() {
      const svg = document.getElementById('dco-permutation-svg');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const W = 920;
      const H = 265;
      svg.appendChild(_v227SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      const hooks = V227_DCO_STATE.hooks || [];
      const bodies = V227_DCO_STATE.bodies || [];
      const ctas = V227_DCO_STATE.ctas || [];
      const filtered = _v227GetFilteredDcoVariants();
      const filteredSet = new Set(filtered.map((v) => v.variant_id));
      const allVariants = V227_DCO_STATE.variants || [];

      // Left Panel: Hook x Body x CTA Matrix Grid
      svg.appendChild(_v227SvgEl('rect', { x: 14, y: 14, width: 572, height: 220, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const lHdr = _v227SvgEl('text', { x: 26, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      lHdr.textContent = 'HOOK × BODY × CTA COMBINATORIAL MATRIX (CLICK CELL TO INSPECT)';
      svg.appendChild(lHdr);

      const cols = [];
      bodies.forEach((b) => {
        ctas.forEach((c) => {
          cols.push({ bId: b.id, cId: c.id, label: b.id + '×' + c.id });
        });
      });

      const startX = 112;
      const startY = 66;
      const colW = Math.max(90, Math.floor(455 / Math.max(1, cols.length)));
      const rowH = Math.max(42, Math.floor(150 / Math.max(1, hooks.length)));

      cols.forEach((col, cIdx) => {
        const cx = startX + cIdx * colW + (colW - 6) / 2;
        const cTxt = _v227SvgEl('text', { x: cx, y: 55, fill: '#94A3B8', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9, 'text-anchor': 'middle', 'font-weight': 700 });
        cTxt.textContent = col.label;
        svg.appendChild(cTxt);
      });

      hooks.forEach((h, rIdx) => {
        const ry = startY + rIdx * rowH;
        const hTxt = _v227SvgEl('text', { x: 26, y: ry + 20, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'font-weight': 700 });
        hTxt.textContent = h.id + ' (SC' + String(h.scene_index || 1).padStart(2, '0') + ')';
        svg.appendChild(hTxt);
        const hSub = _v227SvgEl('text', { x: 26, y: ry + 33, fill: '#94A3B8', 'font-family': 'JetBrains Mono, monospace', 'font-size': 7.5 });
        hSub.textContent = String(h.label || '').slice(0, 14);
        svg.appendChild(hSub);

        cols.forEach((col, cIdx) => {
          const v = allVariants.find((item) => (item.hook_module_id || item.hook_id) === h.id && (item.body_module_id || item.body_id) === col.bId && (item.cta_module_id || item.cta_id) === col.cId);
          const vId = v ? v.variant_id : ('DCO-' + h.id + '-' + col.bId + '-' + col.cId);
          const isMatch = filteredSet.has(vId);
          const isSel = vId === _v227SelectedVariantId;
          const bx = startX + cIdx * colW;
          const bw = colW - 8;
          const bh = rowH - 8;

          const grp = _v227SvgEl('g', {
            role: 'button',
            tabindex: 0,
            'aria-label': 'Inspect variant ' + vId,
            style: 'cursor:pointer;'
          });
          grp.appendChild(_v227SvgEl('rect', {
            x: bx,
            y: ry,
            width: bw,
            height: bh,
            rx: 5,
            fill: isSel ? '#0369A1' : (isMatch ? '#064E3B' : '#141722'),
            stroke: isSel ? '#FACC15' : (isMatch ? '#10B981' : '#334155'),
            'stroke-width': isSel ? 2 : 1
          }));
          const t1 = _v227SvgEl('text', { x: bx + bw / 2, y: ry + 16, fill: isMatch ? '#F8FAFC' : '#64748B', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'text-anchor': 'middle', 'font-weight': 700 });
          t1.textContent = vId.replace('DCO-', '');
          grp.appendChild(t1);
          const t2 = _v227SvgEl('text', { x: bx + bw / 2, y: ry + 29, fill: isMatch ? '#A7F3D0' : '#475569', 'font-family': 'JetBrains Mono, monospace', 'font-size': 7.5, 'text-anchor': 'middle' });
          t2.textContent = v ? (v.aspect_ratio + ' · ' + String(v.platform || '').split(' ')[0]) : 'N/A';
          grp.appendChild(t2);

          grp.addEventListener('click', () => window.inspectV227DcoVariant(vId));
          grp.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ' ') {
              e.preventDefault();
              window.inspectV227DcoVariant(vId);
            }
          });
          svg.appendChild(grp);
        });
      });

      // Right Panel: Deduplication Savings Meter
      const rx = 600;
      svg.appendChild(_v227SvgEl('rect', { x: rx, y: 14, width: 306, height: 220, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const rHdr = _v227SvgEl('text', { x: rx + 14, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      rHdr.textContent = 'MODULAR DEDUP SAVINGS METER';
      svg.appendChild(rHdr);

      const naiveU = Math.max(1, Number(V227_DCO_STATE.naive_render_units || 36));
      const dedupU = Math.max(1, Number(V227_DCO_STATE.unique_render_units || V227_DCO_STATE.deduplicated_render_units || 8));
      const savPct = Number(
        V227_DCO_STATE.deduplicated_compute_savings_pct != null
          ? V227_DCO_STATE.deduplicated_compute_savings_pct
          : (V227_DCO_STATE.dedup_savings_pct != null ? V227_DCO_STATE.dedup_savings_pct : 77.8)
      );

      const m1 = _v227SvgEl('text', { x: rx + 14, y: 62, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9 });
      m1.textContent = 'Naive Full Renders: ' + naiveU + ' Scene Clips';
      svg.appendChild(m1);
      svg.appendChild(_v227SvgEl('rect', { x: rx + 14, y: 70, width: 276, height: 18, rx: 4, fill: '#7F1D1D', stroke: '#EF4444', 'stroke-width': 1 }));

      const m2 = _v227SvgEl('text', { x: rx + 14, y: 112, fill: '#A7F3D0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9, 'font-weight': 700 });
      m2.textContent = 'Dedup Modular Renders: ' + dedupU + ' Unique Units';
      svg.appendChild(m2);
      const dBarW = Math.max(24, Math.min(276, (dedupU / naiveU) * 276));
      svg.appendChild(_v227SvgEl('rect', { x: rx + 14, y: 120, width: 276, height: 18, rx: 4, fill: '#141722', stroke: '#334155', 'stroke-width': 1 }));
      svg.appendChild(_v227SvgEl('rect', { x: rx + 14, y: 120, width: dBarW.toFixed(1), height: 18, rx: 4, fill: '#10B981' }));

      svg.appendChild(_v227SvgEl('rect', { x: rx + 14, y: 154, width: 276, height: 64, rx: 6, fill: '#064E3B', stroke: '#10B981', 'stroke-width': 1.2 }));
      const sBig = _v227SvgEl('text', { x: rx + 152, y: 182, fill: '#A7F3D0', 'font-family': 'Space Grotesk, sans-serif', 'font-size': 20, 'text-anchor': 'middle', 'font-weight': 700 });
      sBig.textContent = savPct.toFixed(1) + '% SAVED';
      svg.appendChild(sBig);
      const sSub = _v227SvgEl('text', { x: rx + 152, y: 204, fill: '#E2E8F0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'text-anchor': 'middle' });
      sSub.textContent = (naiveU - dedupU) + ' redundant Omni Video renders avoided';
      svg.appendChild(sSub);

      const leg = _v227SvgEl('text', { x: 18, y: 254, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9 });
      leg.textContent = 'Gold Outline: Inspected Variant · Green Cell: Matches Platform/Aspect Filter · Dedup reuses shared Hook/Body/CTA renders';
      svg.appendChild(leg);
    };

    window.toggleV227DcoMatrixHUD = function(forceOpen) {
      const modal = document.getElementById('modal-dco-campaign-matrix');
      const btn = document.getElementById('btn-dco-matrix-animatic');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v227DcoMatrixOpen;
      if (!shouldOpen && !v227DcoMatrixOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('dcomatrix');
        if (v227AudioTurnoverOpen) window.toggleV227AudioTurnoverHUD(false);
      }
      v227DcoMatrixOpen = shouldOpen;
      window.v227DcoMatrixOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV227DcoOpener = openerEl;
        modal.style.display = 'flex';
        window.filterV227DcoMatrix();
        window.syncV227DcoPlayhead(_v227ActivePlayheadScene);
        const closeBtn = document.getElementById('v227DcoMatrixCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v227ShowToast('🔀 DCO Campaign Matrix HUD: ACTIVE ["]');
      } else {
        modal.style.display = 'none';
        if (lastV227DcoOpener && typeof lastV227DcoOpener.focus === 'function') lastV227DcoOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.downloadV227DcoJson = function() {
      _v227DownloadBlob(
        JSON.stringify(V227_DCO_STATE, null, 2),
        'application/json;charset=utf-8;',
        'dco_campaign_matrix.json',
        'Downloaded dco_campaign_matrix.json'
      );
    };

    window.downloadV227DcoCsv = function() {
      const rows = [['Variant_ID', 'Ad_ID_Suffix', 'Hook_Module', 'Body_Module', 'CTA_Module', 'Platform', 'Aspect_Ratio', 'Resolution', 'Locale', 'Loudness', 'Headline', 'CTA_Text', 'UTM_Campaign', 'Saved_USD', 'Status']];
      _v227GetFilteredDcoVariants().forEach((v) => {
        rows.push([
          v.variant_id, v.ad_id_suffix || v.ad_id, v.hook_module_id || v.hook_id, v.body_module_id || v.body_id, v.cta_module_id || v.cta_id,
          v.platform, v.aspect_ratio, v.resolution_px, v.locale, v.loudness_target,
          v.headline, v.cta_text, v.utm_campaign, v.dedup_compute_saved_usd || 0, v.status || 'traffic_ready'
        ]);
      });
      _v227DownloadBlob(
        rows.map((r) => r.map(_v227CsvCell).join(',')).join('\\n') + '\\n',
        'text/csv;charset=utf-8;',
        'dco_trafficking_feed.csv',
        'Downloaded dco_trafficking_feed.csv'
      );
    };

    function _v227EscXml(val) {
      return String(val == null ? '' : val)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&apos;');
    }

    window.downloadV227DcoFcpxml = function() {
      const st = V227_DCO_STATE;
      const variants = _v227GetFilteredDcoVariants();
      const fmtMap = { '16:9': 'r1', '9:16': 'r2', '4:5': 'r3', '1:1': 'r4' };
      const seqXml = variants.map((v) => {
        const aspect = String(v.aspect_ratio || '16:9');
        const fmtId = fmtMap[aspect] || 'r1';
        const vId = _v227EscXml(v.variant_id);
        const adId = _v227EscXml(v.ad_id_suffix || v.ad_id);
        const hookName = _v227EscXml((v.hook_module_id || v.hook_id || 'HOOK') + '_SC' + String(v.hook_scene_index || 1).padStart(2, '0'));
        const bodyName = _v227EscXml((v.body_module_id || v.body_id || 'BODY') + '_SC' + String(v.body_scene_index || 2).padStart(2, '0'));
        const ctaName = _v227EscXml((v.cta_module_id || v.cta_id || 'CTA') + '_SC' + String(v.cta_scene_index || 3).padStart(2, '0'));
        return (
          '      <event name="' + vId + ' (' + _v227EscXml(aspect) + ')">\\n' +
          '        <project name="' + vId + '_' + adId + '">\\n' +
          '          <sequence format="' + fmtId + '" tcStart="3600s" tcFormat="NDF">\\n' +
          '            <spine>\\n' +
          '              <asset-clip name="' + hookName + '" duration="6s" />\\n' +
          '              <asset-clip name="' + bodyName + '" duration="8s" />\\n' +
          '              <asset-clip name="' + ctaName + '" duration="6s" />\\n' +
          '            </spine>\\n' +
          '          </sequence>\\n' +
          '        </project>\\n' +
          '      </event>'
        );
      }).join('\\n');
      const xml = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<fcpxml version="1.10">',
        '  <resources>',
        '    <format id="r1" name="FFVideoFormat1080p24" frameDuration="100/2400s" width="1920" height="1080" />',
        '    <format id="r2" name="FFVideoFormatVertical1080p24" frameDuration="100/2400s" width="1080" height="1920" />',
        '    <format id="r3" name="FFVideoFormatSocial4x5p24" frameDuration="100/2400s" width="1080" height="1350" />',
        '    <format id="r4" name="FFVideoFormatSquare1080p24" frameDuration="100/2400s" width="1080" height="1080" />',
        '  </resources>',
        '  <library location="file:///omni_dco/' + _v227EscXml(st.project_slug || 'omni') + '.fcpbundle">',
        seqXml,
        '  </library>',
        '</fcpxml>'
      ].join('\\n') + '\\n';
      _v227DownloadBlob(xml, 'application/xml;charset=utf-8;', 'dco_variant_assembly.fcpxml', 'Downloaded dco_variant_assembly.fcpxml');
    };

    window.downloadV227DcoBriefMd = function() {
      const st = V227_DCO_STATE;
      const totalVars = st.total_variants_count || st.total_permutations || 12;
      const uniqUnits = st.unique_render_units || st.deduplicated_render_units || 8;
      const savPct = st.deduplicated_compute_savings_pct != null ? st.deduplicated_compute_savings_pct : (st.dedup_savings_pct || 77.8);
      const savedUsd = Number(st.total_compute_saved_usd || 0).toFixed(2);
      const lines = [
        '# DCO Campaign Matrix Brief: ' + (st.project_title || 'Omni Production'),
        '',
        '- **Total Variants**: `' + totalVars + '` (Blocked: `' + (st.blocked_variants_count || 0) + '`)',
        '- **Deduplicated Render Units**: `' + uniqUnits + ' / ' + (st.naive_render_units || 36) + '`',
        '- **Render Savings**: `' + Number(savPct).toFixed(1) + '%` (`$' + savedUsd + '` Saved)',
        '',
        '## Variants',
        '| Variant | Platform | Aspect | Ad-ID Suffix | Headline | CTA |',
        '|---|---|---|---|---|---|'
      ];
      _v227GetFilteredDcoVariants().forEach((v) => {
        lines.push('| `' + v.variant_id + '` | ' + (v.platform_label || v.platform) + ' | `' + v.aspect_ratio + '` | `' + (v.ad_id_suffix || v.ad_id) + '` | ' + v.headline + ' | ' + v.cta_text + ' |');
      });
      _v227DownloadBlob(lines.join('\\n') + '\\n', 'text/markdown;charset=utf-8;', 'dco_campaign_brief.md', 'Downloaded dco_campaign_brief.md');
    };

    // PM-FEAT-054: Audio AAF Turnover & Picture-Lock Recon Simulator
    function _v227GetComputedAudioEvents() {
      const baseEvents = V227_AUDIO_STATE.scene_events || [];
      const fps = Number(V227_AUDIO_STATE.fps || 24);
      let cursorF = 0;
      return baseEvents.map((ev) => {
        const sIdx = Number(ev.scene_index || 1);
        const edit = _v227ReconEdits[sIdx] || { op: ev.recon_op || 'LOCKED', delta: Number(ev.recon_delta_frames || 0) };
        const op = String(edit.op || 'LOCKED').toUpperCase();
        const deltaF = op === 'LOCKED' ? 0 : Math.max(-120, Math.min(120, Math.round(Number(edit.delta || 0))));
        const baseDur = Math.max(24, Number(ev.duration_frames || 144));
        const effDur = op === 'TRIM' ? Math.max(24, baseDur + deltaF) : baseDur;
        const inF = cursorF;
        const outF = cursorF + effDur;
        const slipOffset = op === 'SLIP' ? deltaF : 0;
        cursorF = outF;
        return {
          scene_index: sIdx,
          scene_title: ev.scene_title,
          base_in_frame: Number(ev.in_frame || 0),
          base_out_frame: Number(ev.out_frame || baseDur),
          in_frame: inF,
          out_frame: outF,
          duration_frames: effDur,
          rec_tc_in: _v227FramesToSmpte(inF, fps, 1),
          rec_tc_out: _v227FramesToSmpte(outF, fps, 1),
          src_tc_in: _v227FramesToSmpte(Math.max(0, Number(ev.in_frame || 0) + slipOffset), fps, 10),
          src_tc_out: _v227FramesToSmpte(Math.max(24, Number(ev.in_frame || 0) + slipOffset + effDur), fps, 10),
          handle_frames: Number(ev.handle_frames || 120),
          bwf_umid: ev.bwf_umid || ('BWF-SC' + String(sIdx).padStart(2, '0')),
          active_stems: ev.active_stems || ['DX', 'FX', 'BG', 'MX'],
          recon_op: op,
          recon_delta_frames: deltaF
        };
      });
    }

    window.updateV227AudioPullMode = function() {
      const sel = document.getElementById('v227-audio-pull-select');
      const srBadge = document.getElementById('v227-audio-sr-badge');
      const pullBadge = document.getElementById('v227-audio-pull-badge');
      const mode = sel ? sel.value : 'no_pull_true_24';
      V227_AUDIO_STATE.pull_mode = mode;
      if (mode === 'pull_down_01_23976' || mode === 'PULL_DOWN_23976') {
        V227_AUDIO_STATE.sample_rate_hz = 47952;
        V227_AUDIO_STATE.fps = 23.976;
        if (srBadge) srBadge.textContent = '47.952 kHz / 24-bit BWF';
        if (pullBadge) pullBadge.textContent = 'Pull: -0.1% Pull-Down (23.976)';
      } else if (mode === 'pal_25_speedup' || mode === 'PULL_UP_48048') {
        V227_AUDIO_STATE.sample_rate_hz = 50000;
        V227_AUDIO_STATE.fps = 25;
        if (srBadge) srBadge.textContent = '50.000 kHz / 24-bit BWF';
        if (pullBadge) pullBadge.textContent = 'Pull: 25fps PAL Speedup (+4.17%)';
      } else {
        V227_AUDIO_STATE.sample_rate_hz = V227_AUDIO_STATE.base_sample_rate_hz || 48000;
        V227_AUDIO_STATE.fps = 24;
        if (srBadge) srBadge.textContent = (Number(V227_AUDIO_STATE.sample_rate_hz || 48000) / 1000).toFixed(0) + ' kHz / 24-bit BWF';
        if (pullBadge) pullBadge.textContent = 'Pull: 24.000 True (0.00%)';
      }
      window.renderV227AudioTurnoverSvg(_v227ActivePlayheadScene);
    };

    window.loadV227ReconSceneInputs = function() {
      const scSel = document.getElementById('v227-recon-scene-select');
      const opSel = document.getElementById('v227-recon-op-select');
      const dInput = document.getElementById('v227-recon-delta-input');
      if (!scSel) return;
      const sIdx = Number(scSel.value || 1);
      const saved = _v227ReconEdits[sIdx] || { op: 'LOCKED', delta: 0 };
      if (opSel) opSel.value = saved.op;
      if (dInput) dInput.value = saved.delta;
    };

    window.simulateV227AudioRecon = function() {
      const scSel = document.getElementById('v227-recon-scene-select');
      const opSel = document.getElementById('v227-recon-op-select');
      const dInput = document.getElementById('v227-recon-delta-input');
      if (!scSel) return;
      const sIdx = Number(scSel.value || 1);
      const op = opSel ? opSel.value : 'LOCKED';
      const delta = op === 'LOCKED' ? 0 : Math.max(-120, Math.min(120, Math.round(Number(dInput ? dInput.value : 0))));
      if (op === 'LOCKED' || delta === 0) {
        delete _v227ReconEdits[sIdx];
      } else {
        _v227ReconEdits[sIdx] = { op: op, delta: delta };
      }

      const computed = _v227GetComputedAudioEvents();
      let netDelta = 0;
      computed.forEach((ev) => {
        const badge = document.getElementById('v227-audio-row-op-' + ev.scene_index);
        if (badge) {
          const isLocked = ev.recon_op === 'LOCKED' || ev.recon_delta_frames === 0;
          badge.className = 'v227-badge ' + (isLocked ? 'v227-badge-pass' : 'v227-badge-warn');
          badge.textContent = isLocked ? 'LOCKED' : (ev.recon_op + ' (' + (ev.recon_delta_frames >= 0 ? '+' : '') + ev.recon_delta_frames + 'f)');
        }
        if (ev.recon_op === 'TRIM') netDelta += ev.recon_delta_frames;
      });
      const statusBadge = document.getElementById('v227-audio-status-badge');
      if (statusBadge) {
        const hasEdits = Object.keys(_v227ReconEdits).length > 0;
        statusBadge.className = 'v227-badge ' + (hasEdits ? 'v227-badge-warn' : 'v227-badge-pass');
        statusBadge.textContent = hasEdits ? ('RECON_STAGED (' + (netDelta >= 0 ? '+' : '') + netDelta + 'f)') : 'PICTURE_LOCK_SYNCED';
      }
      window.renderV227AudioTurnoverSvg(_v227ActivePlayheadScene);
    };

    window.resetV227AudioRecon = function() {
      _v227ReconEdits = {};
      const opSel = document.getElementById('v227-recon-op-select');
      const dInput = document.getElementById('v227-recon-delta-input');
      if (opSel) opSel.value = 'LOCKED';
      if (dInput) dInput.value = 0;
      window.simulateV227AudioRecon();
      _v227ShowToast('Reset Picture-Lock Recon TRIM/SLIP deltas');
    };

    window.renderV227AudioTurnoverSvg = function(activeSceneIdx, playheadSec) {
      const svg = document.getElementById('audio-turnover-recon-svg');
      const readout = document.getElementById('v227-audio-recon-readout');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const events = _v227GetComputedAudioEvents();
      const tracks = V227_AUDIO_STATE.stem_tracks || [];
      const fps = Number(V227_AUDIO_STATE.fps || 24);
      const totalFrames = Math.max(24, events.reduce((acc, ev) => Math.max(acc, ev.out_frame), Number(V227_AUDIO_STATE.total_frames || 480)));
      const focusIdx = Number(activeSceneIdx || _v227ActivePlayheadScene || 1);

      document.querySelectorAll('#v227-audio-scenes-tbody tr[data-v227-audio-scene]').forEach((tr) => {
        tr.classList.toggle('v227-row-active', Number(tr.getAttribute('data-v227-audio-scene')) === focusIdx);
      });

      const W = 920;
      const H = 295;
      svg.appendChild(_v227SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      const hdr = _v227SvgEl('text', { x: 18, y: 22, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      hdr.textContent = 'PRO TOOLS AAF STEM TIMELINE · 120f HANDLES · 2-POP @ 00:59:58:00 · FFOA @ 01:00:00:00 · RECON DELTA TRACK';
      svg.appendChild(hdr);

      const labelW = 136;
      const leadW = 84;
      const progX = labelW + leadW;
      const progW = W - progX - 24;

      // Head Slate & 2-POP @ 00:59:58:00
      svg.appendChild(_v227SvgEl('rect', { x: labelW, y: 40, width: leadW - 14, height: 178, rx: 4, fill: '#141722', stroke: '#334155', 'stroke-width': 1 }));
      const slTxt = _v227SvgEl('text', { x: labelW + 6, y: 58, fill: '#94A3B8', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8 });
      slTxt.textContent = '00:59:50:00';
      svg.appendChild(slTxt);

      const popX = labelW + leadW - 12;
      svg.appendChild(_v227SvgEl('rect', { x: popX, y: 40, width: 10, height: 178, rx: 2, fill: '#FACC15' }));
      const popLbl = _v227SvgEl('text', { x: popX + 4, y: 35, fill: '#FACC15', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8, 'text-anchor': 'middle', 'font-weight': 700 });
      popLbl.textContent = '2-POP @ 00:59:58:00';
      svg.appendChild(popLbl);

      // FFOA @ 01:00:00:00 gate
      svg.appendChild(_v227SvgEl('line', { x1: progX, y1: 32, x2: progX, y2: 266, stroke: '#10B981', 'stroke-width': 1.8, 'stroke-dasharray': '3,3' }));
      const ffoaLbl = _v227SvgEl('text', { x: progX + 4, y: 35, fill: '#A7F3D0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8, 'font-weight': 700 });
      ffoaLbl.textContent = 'FFOA @ 01:00:00:00';
      svg.appendChild(ffoaLbl);

      // 6 Pro Tools Stem Tracks
      tracks.slice(0, 6).forEach((tk, tIdx) => {
        const ty = 42 + tIdx * 29;
        svg.appendChild(_v227SvgEl('rect', { x: 14, y: ty, width: labelW - 20, height: 24, rx: 4, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1 }));
        const tLbl = _v227SvgEl('text', { x: 20, y: ty + 15, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'font-weight': 700 });
        tLbl.textContent = tk.track_id + ' ' + tk.bus;
        svg.appendChild(tLbl);

        events.forEach((ev) => {
          if (!ev.active_stems.includes(tk.bus)) return;
          const bx = progX + (ev.in_frame / totalFrames) * progW;
          const bw = Math.max(16, (ev.duration_frames / totalFrames) * progW - 4);
          const isActive = ev.scene_index === focusIdx;
          const handlePx = Math.min(10, Math.max(4, (120 / totalFrames) * progW * 0.14));

          // 120f Handle Bars (head & tail translucent extensions)
          svg.appendChild(_v227SvgEl('rect', { x: Math.max(progX - 6, bx - handlePx).toFixed(1), y: ty + 5, width: handlePx.toFixed(1), height: 14, rx: 2, fill: tk.color, opacity: 0.35 }));
          svg.appendChild(_v227SvgEl('rect', { x: (bx + bw).toFixed(1), y: ty + 5, width: handlePx.toFixed(1), height: 14, rx: 2, fill: tk.color, opacity: 0.35 }));

          svg.appendChild(_v227SvgEl('rect', {
            x: bx.toFixed(1),
            y: ty + 2,
            width: bw.toFixed(1),
            height: 20,
            rx: 3,
            fill: tk.color,
            opacity: isActive ? 0.92 : 0.65,
            stroke: isActive ? '#FACC15' : '#0F172A',
            'stroke-width': isActive ? 1.6 : 1
          }));
        });
      });

      // Recon Delta Track at bottom (y=222..258)
      svg.appendChild(_v227SvgEl('rect', { x: 14, y: 222, width: labelW - 20, height: 34, rx: 4, fill: '#0B1120', stroke: '#F59E0B', 'stroke-width': 1 }));
      const rLbl = _v227SvgEl('text', { x: 20, y: 243, fill: '#FDE68A', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'font-weight': 700 });
      rLbl.textContent = 'RECON DELTA';
      svg.appendChild(rLbl);

      events.forEach((ev) => {
        const bx = progX + (ev.in_frame / totalFrames) * progW;
        const bw = Math.max(18, (ev.duration_frames / totalFrames) * progW - 4);
        const isEdited = ev.recon_op !== 'LOCKED' && ev.recon_delta_frames !== 0;
        svg.appendChild(_v227SvgEl('rect', {
          x: bx.toFixed(1),
          y: 224,
          width: bw.toFixed(1),
          height: 30,
          rx: 4,
          fill: isEdited ? '#78350F' : '#064E3B',
          stroke: isEdited ? '#F59E0B' : '#10B981',
          'stroke-width': 1.2
        }));
        const dTxt = _v227SvgEl('text', { x: (bx + bw / 2).toFixed(1), y: 243, fill: isEdited ? '#FDE68A' : '#A7F3D0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'text-anchor': 'middle', 'font-weight': 700 });
        dTxt.textContent = 'SC' + String(ev.scene_index).padStart(2, '0') + ' ' + (isEdited ? (ev.recon_op + ' ' + (ev.recon_delta_frames >= 0 ? '+' : '') + ev.recon_delta_frames + 'f') : 'LOCKED');
        svg.appendChild(dTxt);
      });

      // Live Playhead Needle
      const activeEv = events.find((e) => e.scene_index === focusIdx) || events[0];
      const approxFrame = playheadSec != null
        ? Math.max(0, Math.min(totalFrames, Math.round(Number(playheadSec) * fps)))
        : (activeEv ? activeEv.in_frame : 0);
      const needleX = progX + (approxFrame / totalFrames) * progW;
      svg.appendChild(_v227SvgEl('line', { x1: needleX.toFixed(1), y1: 32, x2: needleX.toFixed(1), y2: 262, stroke: '#00F0FF', 'stroke-width': 2 }));
      svg.appendChild(_v227SvgEl('polygon', { points: (needleX - 5).toFixed(1) + ',30 ' + (needleX + 5).toFixed(1) + ',30 ' + needleX.toFixed(1) + ',38', fill: '#00F0FF' }));

      const leg = _v227SvgEl('text', { x: 18, y: 282, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9 });
      leg.textContent = 'Translucent Clip Ends: 120f (5.0s) Handles · Gold: 2-Pop 00:59:58:00 · Green: FFOA 01:00:00:00 · Amber: TRIM/SLIP Recon Delta';
      svg.appendChild(leg);

      if (readout && activeEv) {
        const pull = V227_AUDIO_STATE.pull_mode || 'NONE_24_TRUE';
        readout.textContent = 'SC' + String(activeEv.scene_index).padStart(2, '0') + ' Active · Master ' + activeEv.rec_tc_in + ' · Recon: ' + activeEv.recon_op + ' (' + activeEv.recon_delta_frames + 'f) · Pull: ' + pull;
      }
    };

    window.toggleV227AudioTurnoverHUD = function(forceOpen) {
      const modal = document.getElementById('modal-audio-aaf-turnover');
      const btn = document.getElementById('btn-audio-turnover-animatic');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v227AudioTurnoverOpen;
      if (!shouldOpen && !v227AudioTurnoverOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('audioturnover');
        if (v227DcoMatrixOpen) window.toggleV227DcoMatrixHUD(false);
      }
      v227AudioTurnoverOpen = shouldOpen;
      window.v227AudioTurnoverOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV227AudioOpener = openerEl;
        modal.style.display = 'flex';
        window.renderV227AudioTurnoverSvg(_v227ActivePlayheadScene);
        const closeBtn = document.getElementById('v227AudioTurnoverCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v227ShowToast('🎛️ Audio AAF Turnover & Recon HUD: ACTIVE [|]');
      } else {
        modal.style.display = 'none';
        if (lastV227AudioOpener && typeof lastV227AudioOpener.focus === 'function') lastV227AudioOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.downloadV227AudioJson = function() {
      const payload = Object.assign({}, V227_AUDIO_STATE, {
        computed_scene_events: _v227GetComputedAudioEvents(),
        staged_recon_edits: _v227ReconEdits
      });
      _v227DownloadBlob(
        JSON.stringify(payload, null, 2),
        'application/json;charset=utf-8;',
        'audio_aaf_turnover.json',
        'Downloaded audio_aaf_turnover.json'
      );
    };

    window.downloadV227ProToolsCsv = function() {
      const rows = [['Scene', 'Title', 'Track_ID', 'Bus', 'Master_TC_In', 'Master_TC_Out', 'Source_BWF_In', 'Handles_Frames', 'BWF_UMID', 'Recon_Op', 'Delta_Frames']];
      const tracks = V227_AUDIO_STATE.stem_tracks || [];
      _v227GetComputedAudioEvents().forEach((ev) => {
        tracks.forEach((tk) => {
          if (!ev.active_stems.includes(tk.bus)) return;
          rows.push([
            ev.scene_index, ev.scene_title, tk.track_id, tk.bus,
            ev.rec_tc_in, ev.rec_tc_out, ev.src_tc_in, ev.handle_frames,
            ev.bwf_umid, ev.recon_op, ev.recon_delta_frames
          ]);
        });
      });
      _v227DownloadBlob(
        rows.map((r) => r.map(_v227CsvCell).join(',')).join('\\n') + '\\n',
        'text/csv;charset=utf-8;',
        'pro_tools_track_sheet.csv',
        'Downloaded pro_tools_track_sheet.csv'
      );
    };

    window.downloadV227ReconEdl = function() {
      const st = V227_AUDIO_STATE;
      const lines = [
        'TITLE: ' + String(st.project_title || 'OMNI AUDIO RECON').toUpperCase().slice(0, 48) + '_RECON',
        'FCM: NON-DROP FRAME',
        '* SAMPLE_RATE: ' + String(st.sample_rate_hz || 48000) + 'HZ  PULL_MODE: ' + String(st.pull_mode || 'no_pull_true_24'),
        '* TWO_POP: ' + String(st.two_pop_tc || '00:59:58:00') + '  FFOA: ' + String(st.ffoa_tc || '01:00:00:00'),
        ''
      ];
      _v227GetComputedAudioEvents().forEach((ev, idx) => {
        const num = String(idx + 1).padStart(3, '0');
        lines.push(num + '  BWF' + String(ev.scene_index).padStart(2, '0') + '    AA/V  C        ' + ev.src_tc_in + ' ' + ev.src_tc_out + ' ' + ev.rec_tc_in + ' ' + ev.rec_tc_out);
        lines.push('* RECON_OP: ' + ev.recon_op + ' DELTA_FRAMES: ' + ev.recon_delta_frames + ' HANDLES: ' + ev.handle_frames + 'F');
        lines.push('* UMID: ' + ev.bwf_umid);
        lines.push('');
      });
      _v227DownloadBlob(lines.join('\\n') + '\\n', 'text/plain;charset=utf-8;', 'picture_lock_changelist.edl', 'Downloaded picture_lock_changelist.edl');
    };

    window.downloadV227AudioSpecMd = function() {
      const st = V227_AUDIO_STATE;
      const handlesF = st.default_audio_handle_frames || st.handle_frames || 120;
      const lines = [
        '# Audio AAF Turnover & Picture-Lock Recon Spec: ' + (st.project_title || 'Omni Production'),
        '',
        '- **Sample Rate / Bit Depth**: `' + (st.sample_rate_hz || 48000) + ' Hz / ' + (st.bit_depth || 24) + '-bit BWF`',
        '- **Pull Mode**: `' + (st.pull_mode || 'no_pull_true_24') + '`',
        '- **Handles**: `' + handlesF + ' frames (' + (handlesF / Number(st.fps || 24)).toFixed(1) + 's @ ' + Number(st.fps || 24) + 'fps)`',
        '- **2-Pop**: `' + (st.two_pop_tc || '00:59:58:00') + '` · **FFOA**: `' + (st.ffoa_tc || '01:00:00:00') + '` · **Zero Drift Verified**: `' + String(st.zero_drift_verified !== false) + '`',
        '',
        '## Scene Recon Table',
        '| Scene | Master In | Master Out | BWF UMID | Recon Op | Delta |',
        '|---|---|---|---|---|---|'
      ];
      _v227GetComputedAudioEvents().forEach((ev) => {
        lines.push('| SC' + String(ev.scene_index).padStart(2, '0') + ' | `' + ev.rec_tc_in + '` | `' + ev.rec_tc_out + '` | `' + ev.bwf_umid + '` | `' + ev.recon_op + '` | `' + ev.recon_delta_frames + 'f` |');
      });
      _v227DownloadBlob(lines.join('\\n') + '\\n', 'text/markdown;charset=utf-8;', 'audio_turnover_spec.md', 'Downloaded audio_turnover_spec.md');
    };

    window.initV227HUDs = function() {
      if (_v227Initialized) return;
      _v227Initialized = true;
      const dcoModal = document.getElementById('modal-dco-campaign-matrix');
      const audioModal = document.getElementById('modal-audio-aaf-turnover');
      _v227TrapFocus(dcoModal, () => toggleV227DcoMatrixHUD(false));
      _v227TrapFocus(audioModal, () => toggleV227AudioTurnoverHUD(false));
      if (dcoModal) {
        dcoModal.addEventListener('click', (e) => {
          if (e.target === dcoModal) toggleV227DcoMatrixHUD(false);
        });
      }
      if (audioModal) {
        audioModal.addEventListener('click', (e) => {
          if (e.target === audioModal) toggleV227AudioTurnoverHUD(false);
        });
      }
      if (typeof window.registerHudCommand === 'function') {
        window.registerHudCommand(_v227CmdDCO);
        window.registerHudCommand(_v227CmdAAF);
      } else if (typeof V216_HUD_COMMANDS !== 'undefined' && Array.isArray(V216_HUD_COMMANDS)) {
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'dcomatrix')) V216_HUD_COMMANDS.push(_v227CmdDCO);
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'audioturnover')) V216_HUD_COMMANDS.push(_v227CmdAAF);
      }
      if (typeof window.registerHudModal === 'function') {
        window.registerHudModal({
          id: 'dcomatrix',
          toggleFn: window.toggleV227DcoMatrixHUD,
          closeFn: () => window.toggleV227DcoMatrixHUD(false),
          isOpenFn: () => Boolean(window.v227DcoMatrixOpen)
        });
        window.registerHudModal({
          id: 'audioturnover',
          toggleFn: window.toggleV227AudioTurnoverHUD,
          closeFn: () => window.toggleV227AudioTurnoverHUD(false),
          isOpenFn: () => Boolean(window.v227AudioTurnoverOpen)
        });
      }
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = Number(evt && typeof evt === 'object' ? evt.sceneIndex : evt);
        const secVal = (evt && typeof evt === 'object' && evt.timeSec != null) ? Number(evt.timeSec) : null;
        if (sIdx && !Number.isNaN(sIdx)) _v227ActivePlayheadScene = sIdx;
        if (window.v227DcoMatrixOpen) {
          window.syncV227DcoPlayhead(_v227ActivePlayheadScene);
        }
        if (window.v227AudioTurnoverOpen) {
          window.renderV227AudioTurnoverSvg(_v227ActivePlayheadScene, secVal);
        }
      });
      window.renderV227DcoSvg();
      window.renderV227AudioTurnoverSvg(1);
    };

    document.addEventListener('DOMContentLoaded', () => {
      if (typeof initV227HUDs === 'function') initV227HUDs();
    });
    """

    return (
        js_template
        .replace("__DCO_JSON__", dco_json)
        .replace("__AUDIO_JSON__", audio_json)
    )


def build_v227_hud_bundle(
    bible: Any,
    scenes_payload: Any = None,
    output_dir: Optional[Any] = None,
) -> Dict[str, str]:
    """Builds Dark-Room Cinema v2.27.0 HUD bundle returning css, html, js, buttons, modals_html, scripts_html, and individual buttons."""
    _ = output_dir
    dco_state = synthesize_v227_dco_matrix_state(bible, scenes_payload=scenes_payload)
    audio_state = synthesize_v227_audio_turnover_state(bible, scenes_payload=scenes_payload)

    btn_dco_matrix = (
        '            <button type="button" class="btn-dit-lut" id="btn-dco-matrix-animatic" '
        'onclick="toggleV227DcoMatrixHUD()" '
        'aria-label="DCO Campaign Matrix and Variant Trafficking HUD [&quot;]" '
        'aria-expanded="false" aria-controls="modal-dco-campaign-matrix" '
        'title="DCO Campaign Matrix (&quot;)">\n'
        '              🔀 DCO Matrix [&quot;]\n'
        '            </button>'
    )
    btn_audio_turnover = (
        '            <button type="button" class="btn-dof" id="btn-audio-turnover-animatic" '
        'onclick="toggleV227AudioTurnoverHUD()" '
        'aria-label="Audio AAF Turnover and Picture-Lock Recon HUD [|]" '
        'aria-expanded="false" aria-controls="modal-audio-aaf-turnover" '
        'title="Audio AAF Turnover &amp; Recon (|)">\n'
        '              🎛️ AAF Turnover [|]\n'
        '            </button>'
    )

    modals_html = build_v227_hud_html(bible, scenes_data=scenes_payload, dco_state=dco_state, audio_state=audio_state)
    scripts_html = build_v227_hud_js(bible, scenes_data=scenes_payload, dco_state=dco_state, audio_state=audio_state)

    return {
        "css": build_v227_hud_css(),
        "html": modals_html,
        "js": scripts_html,
        "buttons": btn_dco_matrix + "\n" + btn_audio_turnover,
        "modals_html": modals_html,
        "scripts_html": scripts_html,
        "btn_dco_matrix": btn_dco_matrix,
        "btn_audio_turnover": btn_audio_turnover,
    }


__all__ = [
    "synthesize_v227_dco_matrix_state",
    "synthesize_v227_audio_turnover_state",
    "build_v227_hud_css",
    "build_v227_hud_html",
    "build_v227_hud_js",
    "build_v227_hud_bundle",
]
