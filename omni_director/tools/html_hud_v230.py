"""Modular Dark-Room Cinema HUD Components (PM-FEAT-059 & PM-FEAT-060).

Provides Python 3.11+ builders for:
1. PM-FEAT-059: Product Packshot Scale, 1080p OCR Legibility & PBR LookDev HUD (#modal-product-packshot, [F2] hotkey)
2. PM-FEAT-060: Production Finance, 50/25/25 Cashflow & Tax-Incentive Rebate HUD (#modal-production-finance, [F4] hotkey)
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from html import escape as html_escape
from typing import Any, Dict, List, Optional

from omni_director.schemas import __version__

_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{3,8}$")


def _sanitize_hex_color(value: Any, fallback: str = "#94a3b8") -> str:
    """Validates a CSS hex color against ^#[0-9a-fA-F]{3,8}$ to prevent CSS injection."""
    raw = str(value or "").strip()
    return raw if _HEX_COLOR_RE.match(raw) else fallback


def _sanitize_json_value(obj: Any) -> Any:
    """Recursively converts non-finite floats (NaN/Inf) to None for strict JSON serialization."""
    if isinstance(obj, float):
        return None if (math.isnan(obj) or math.isinf(obj)) else obj
    if isinstance(obj, dict):
        return {k: _sanitize_json_value(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_json_value(v) for v in obj]
    return obj


def _escape_json_for_script(payload: Any) -> str:
    """Serializes JSON safely for embedding inside HTML <script> tags."""
    serialized = json.dumps(_sanitize_json_value(payload), allow_nan=False)
    return serialized.replace("</", r"<\/").replace("<!--", r"<\!--")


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


def _packshot_verdict_badge(verdict_val: str) -> tuple[str, str]:
    key = str(verdict_val or "locked").strip().lower()
    if key in ("locked", "pass", "legible"):
        return ("LOCKED", "v230-badge-pass")
    if key in ("adjust_framing", "warn", "borderline"):
        return ("ADJUST FRAMING", "v230-badge-warn")
    if key in ("retake_required", "fail", "illegible"):
        return ("RETAKE REQUIRED", "v230-badge-fail")
    return (key.upper().replace("_", " "), "v230-badge-info")


def _norm_po_status(raw_st: str) -> str:
    s = str(raw_st or "committed").strip().lower()
    if s in ("settled", "liquidated_paid", "paid"):
        return "settled"
    if s in ("invoiced", "partial_drawn", "drawn"):
        return "invoiced"
    if s in ("disputed_over_cap", "disputed", "over_cap"):
        return "disputed_over_cap"
    return "committed"


def _po_status_badge(status_val: str) -> tuple[str, str]:
    key = _norm_po_status(status_val)
    if key == "settled":
        return ("SETTLED", "v230-badge-pass")
    if key == "invoiced":
        return ("INVOICED", "v230-badge-warn")
    if key == "disputed_over_cap":
        return ("DISPUTED OVER CAP", "v230-badge-fail")
    if key == "committed":
        return ("COMMITTED", "v230-badge-info")
    return (key.upper().replace("_", " "), "v230-badge-info")


def synthesize_v230_packshot_lookdev_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_packshot: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-059 Product Packshot Scale, OCR & PBR LookDev state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_archetype = str(_get_field(bible, "domain_archetype", "general") or "general").strip().lower()
    project_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", project_title.lower()).strip("_") or "omni_production"
    scenes = _normalize_scene_list(bible, scenes_payload)

    raw_existing = (
        existing_packshot
        if existing_packshot is not None
        else (
            _get_field(bible, "master_packshot_lookdev", None)
            or _get_field(bible, "packshot_lookdev", None)
            or _get_field(bible, "packshot_lookdev_manifest", None)
            or _get_field(bible, "master_product_packshot", None)
        )
    )
    plain = _to_plain(raw_existing)

    domain_presets: Dict[str, Dict[str, Any]] = {
        "luxury_fashion": {
            "sku_code": "SKU-LUX-01",
            "sku_name": "Faceted Crystal Flacon & Gold Collar",
            "width_mm": 54.0,
            "height_mm": 128.0,
            "depth_mm": 38.0,
            "materials": [
                {
                    "shader_id": "PBR-FLACON-GLASS",
                    "material_name": "Optical Borosilicate Glass",
                    "shader_class": "dielectric",
                    "ior": 1.52,
                    "roughness": 0.06,
                    "metallic": 0.04,
                    "clearcoat": 0.95,
                    "swatch_hex": "#38BDF8",
                    "specular_tint_hex": "#F8FAFC",
                },
                {
                    "shader_id": "PBR-COLLAR-GOLD",
                    "material_name": "Brushed 18K Champagne Gold",
                    "shader_class": "metallic",
                    "ior": 0.47,
                    "roughness": 0.22,
                    "metallic": 0.96,
                    "clearcoat": 0.40,
                    "swatch_hex": "#D4AF37",
                    "specular_tint_hex": "#FEF08A",
                },
                {
                    "shader_id": "PBR-LABEL-FOIL",
                    "material_name": "Embossed Matte Silk Paper",
                    "shader_class": "matte",
                    "ior": 1.46,
                    "roughness": 0.68,
                    "metallic": 0.10,
                    "clearcoat": 0.10,
                    "swatch_hex": "#1E293B",
                    "specular_tint_hex": "#CBD5E1",
                },
            ],
        },
        "tech_hardware": {
            "sku_code": "SKU-TECH-01",
            "sku_name": "Grade-5 Titanium Pro Chassis",
            "width_mm": 76.5,
            "height_mm": 159.0,
            "depth_mm": 8.2,
            "materials": [
                {
                    "shader_id": "PBR-TI-FRAME",
                    "material_name": "Bead-Blasted Grade-5 Titanium",
                    "shader_class": "metallic",
                    "ior": 2.15,
                    "roughness": 0.26,
                    "metallic": 0.92,
                    "clearcoat": 0.25,
                    "swatch_hex": "#64748B",
                    "specular_tint_hex": "#E2E8F0",
                },
                {
                    "shader_id": "PBR-OPTIC-SHIELD",
                    "material_name": "AR-Coated Ceramic Glass",
                    "shader_class": "dielectric",
                    "ior": 1.54,
                    "roughness": 0.05,
                    "metallic": 0.02,
                    "clearcoat": 1.00,
                    "swatch_hex": "#0EA5E9",
                    "specular_tint_hex": "#BAE6FD",
                },
                {
                    "shader_id": "PBR-GRIP-FLUORO",
                    "material_name": "Micro-Textured Elastomer",
                    "shader_class": "matte",
                    "ior": 1.45,
                    "roughness": 0.72,
                    "metallic": 0.00,
                    "clearcoat": 0.05,
                    "swatch_hex": "#1E293B",
                    "specular_tint_hex": "#94A3B8",
                },
            ],
        },
        "culinary_asmr": {
            "sku_code": "SKU-CUL-01",
            "sku_name": "Double-Wall Amber Reserve Vessel",
            "width_mm": 84.0,
            "height_mm": 192.0,
            "depth_mm": 84.0,
            "materials": [
                {
                    "shader_id": "PBR-AMBER-GLASS",
                    "material_name": "Condensation Amber Glass",
                    "shader_class": "dielectric",
                    "ior": 1.51,
                    "roughness": 0.14,
                    "metallic": 0.03,
                    "clearcoat": 0.90,
                    "swatch_hex": "#D97706",
                    "specular_tint_hex": "#FDE68A",
                },
                {
                    "shader_id": "PBR-FOIL-CROWN",
                    "material_name": "Anodized Copper Seal Cap",
                    "shader_class": "metallic",
                    "ior": 0.64,
                    "roughness": 0.20,
                    "metallic": 0.94,
                    "clearcoat": 0.50,
                    "swatch_hex": "#B45309",
                    "specular_tint_hex": "#FDBA74",
                },
                {
                    "shader_id": "PBR-MATTE-SLEEVE",
                    "material_name": "Uncoated Kraft Stock Label",
                    "shader_class": "matte",
                    "ior": 1.44,
                    "roughness": 0.78,
                    "metallic": 0.00,
                    "clearcoat": 0.00,
                    "swatch_hex": "#475569",
                    "specular_tint_hex": "#E2E8F0",
                },
            ],
        },
        "automotive_robotics": {
            "sku_code": "SKU-AUTO-01",
            "sku_name": "Carbon-Ceramic Sensor & Emblem Pod",
            "width_mm": 168.0,
            "height_mm": 94.0,
            "depth_mm": 62.0,
            "materials": [
                {
                    "shader_id": "PBR-CARBON-CLEAR",
                    "material_name": "2x2 Twill Clearcoat Carbon",
                    "shader_class": "dielectric",
                    "ior": 1.58,
                    "roughness": 0.10,
                    "metallic": 0.28,
                    "clearcoat": 1.00,
                    "swatch_hex": "#1E293B",
                    "specular_tint_hex": "#38BDF8",
                },
                {
                    "shader_id": "PBR-MACHINED-AL",
                    "material_name": "CNC Brushed Billet Aluminum",
                    "shader_class": "metallic",
                    "ior": 1.39,
                    "roughness": 0.18,
                    "metallic": 0.95,
                    "clearcoat": 0.35,
                    "swatch_hex": "#94A3B8",
                    "specular_tint_hex": "#F8FAFC",
                },
                {
                    "shader_id": "PBR-MATTE-POLY",
                    "material_name": "Satin Radar-Transparent Polymer",
                    "shader_class": "matte",
                    "ior": 1.47,
                    "roughness": 0.56,
                    "metallic": 0.08,
                    "clearcoat": 0.10,
                    "swatch_hex": "#0F172A",
                    "specular_tint_hex": "#94A3B8",
                },
            ],
        },
        "architectural_sanctuary": {
            "sku_code": "SKU-ARCH-01",
            "sku_name": "Honed Travertine & Bronze Luminaire",
            "width_mm": 140.0,
            "height_mm": 225.0,
            "depth_mm": 140.0,
            "materials": [
                {
                    "shader_id": "PBR-BRONZE-PATINA",
                    "material_name": "Oil-Rubbed Architectural Bronze",
                    "shader_class": "metallic",
                    "ior": 1.18,
                    "roughness": 0.32,
                    "metallic": 0.89,
                    "clearcoat": 0.20,
                    "swatch_hex": "#92400E",
                    "specular_tint_hex": "#FDE68A",
                },
                {
                    "shader_id": "PBR-OPAL-DIFFUSER",
                    "material_name": "Acid-Etched Opal Glass",
                    "shader_class": "dielectric",
                    "ior": 1.50,
                    "roughness": 0.34,
                    "metallic": 0.00,
                    "clearcoat": 0.45,
                    "swatch_hex": "#E2E8F0",
                    "specular_tint_hex": "#FFFFFF",
                },
                {
                    "shader_id": "PBR-TRAVERTINE",
                    "material_name": "Honed Limestone Plinth",
                    "shader_class": "matte",
                    "ior": 1.48,
                    "roughness": 0.74,
                    "metallic": 0.00,
                    "clearcoat": 0.00,
                    "swatch_hex": "#64748B",
                    "specular_tint_hex": "#E2E8F0",
                },
            ],
        },
        "kinetic_action": {
            "sku_code": "SKU-ACT-01",
            "sku_name": "Reinforced Carbon Action Module",
            "width_mm": 112.0,
            "height_mm": 86.0,
            "depth_mm": 54.0,
            "materials": [
                {
                    "shader_id": "PBR-SAPPHIRE-LENS",
                    "material_name": "Sapphire Hydrophobic Optic",
                    "shader_class": "dielectric",
                    "ior": 1.77,
                    "roughness": 0.04,
                    "metallic": 0.05,
                    "clearcoat": 1.00,
                    "swatch_hex": "#0284C7",
                    "specular_tint_hex": "#E0F2FE",
                },
                {
                    "shader_id": "PBR-ANODIZED-BEZEL",
                    "material_name": "Hard-Anodized Alloy Bezel",
                    "shader_class": "metallic",
                    "ior": 1.44,
                    "roughness": 0.28,
                    "metallic": 0.88,
                    "clearcoat": 0.30,
                    "swatch_hex": "#475569",
                    "specular_tint_hex": "#F1F5F9",
                },
                {
                    "shader_id": "PBR-BALLISTIC-GRIP",
                    "material_name": "Knurled Carbon Nylon",
                    "shader_class": "matte",
                    "ior": 1.49,
                    "roughness": 0.64,
                    "metallic": 0.04,
                    "clearcoat": 0.05,
                    "swatch_hex": "#1E293B",
                    "specular_tint_hex": "#94A3B8",
                },
            ],
        },
    }

    preset = domain_presets.get(domain_archetype, domain_presets["tech_hardware"])
    default_materials = [dict(m) for m in preset["materials"]]
    ocr_threshold = 18.0

    ocr_pattern = [24.6, 21.8, 28.4, 22.4, 19.6, 31.2]
    cov_pattern = [22.5, 19.0, 34.0, 24.5, 18.0, 38.5]
    default_scene_metrics: List[Dict[str, Any]] = []
    for idx, sc in enumerate(scenes):
        s_idx = int(sc.get("scene_index", idx + 1) or (idx + 1))
        s_title = str(sc.get("scene_title") or f"Scene {s_idx}")
        sc_pk = _to_plain(
            sc.get("packshot_lookdev_spec")
            or sc.get("packshot_spec")
            or sc.get("product_packshot")
        ) or {}
        ocr_raw = (
            sc_pk["ocr_pixel_height_px"]
            if sc_pk.get("ocr_pixel_height_px") is not None
            else (
                sc_pk["projected_label_height_px"]
                if sc_pk.get("projected_label_height_px") is not None
                else ocr_pattern[idx % len(ocr_pattern)]
            )
        )
        ocr_px = round(float(ocr_raw), 1)
        reframe_raw = (
            sc_pk["reframe_containment_pct"]
            if sc_pk.get("reframe_containment_pct") is not None
            else (
                sc_pk["hero_screen_coverage_pct"]
                if sc_pk.get("hero_screen_coverage_pct") is not None
                else cov_pattern[idx % len(cov_pattern)]
            )
        )
        reframe_pct = round(float(reframe_raw), 1)
        drift_raw = (
            sc_pk["scale_drift_pct"]
            if sc_pk.get("scale_drift_pct") is not None
            else (
                sc_pk["specular_highlight_clip_pct"]
                if sc_pk.get("specular_highlight_clip_pct") is not None
                else (1.8 if idx % 2 == 0 else 2.4)
            )
        )
        drift_pct = round(float(drift_raw), 1)
        mat = default_materials[idx % len(default_materials)]
        verdict = str(
            sc_pk.get("verdict")
            or ("locked" if ocr_px >= ocr_threshold and drift_pct <= 4.0 else ("adjust_framing" if ocr_px >= 15.0 else "retake_required"))
        ).lower()
        default_scene_metrics.append(
            {
                "scene_number": s_idx,
                "scene_title": s_title,
                "ocr_pixel_height_px": ocr_px,
                "ocr_min_threshold_px": ocr_threshold,
                "ocr_legible": ocr_px >= ocr_threshold,
                "reframe_containment_pct": reframe_pct,
                "scale_drift_pct": drift_pct,
                "hero_screen_coverage_pct": reframe_pct,
                "specular_highlight_clip_pct": drift_pct,
                "pbr_shader_id": str(sc_pk.get("pbr_shader_id") or mat["shader_id"]),
                "verdict": verdict,
                "notes": str(
                    sc_pk.get("notes")
                    or (
                        f"1080p OCR {ocr_px:.1f}px >= 18.0px gate · Scale drift {drift_pct:.1f}%"
                        if ocr_px >= ocr_threshold
                        else f"OCR {ocr_px:.1f}px below 18.0px 1080p legibility floor — push macro lens"
                    )
                ),
            }
        )

    scene_title_map = {
        int(sc.get("scene_index", i + 1) or (i + 1)): str(sc.get("scene_title") or f"Scene {i + 1}")
        for i, sc in enumerate(scenes)
    }

    if isinstance(plain, dict) and (
        plain.get("pbr_materials")
        or plain.get("pbr_shaders")
        or plain.get("scene_metrics")
        or plain.get("scene_locks")
        or plain.get("scene_specs")
        or plain.get("sku_catalog")
        or plain.get("sku_code")
        or plain.get("manifest_id")
        or plain.get("packshot_lookdev_token")
    ):
        result = dict(plain)
        result.setdefault("project_title", project_title)
        result.setdefault("domain_archetype", domain_archetype)
        result.setdefault("project_slug", project_slug)
        result.setdefault("manifest_version", __version__)
        result.setdefault("manifest_id", f"PACK-{project_slug.upper()[:10]}")
        if result.get("packshot_lookdev_token") and not result.get("packshot_token"):
            result["packshot_token"] = str(result["packshot_lookdev_token"])

        sku_cat = result.get("sku_catalog") or []
        first_sku = sku_cat[0] if sku_cat and isinstance(sku_cat[0], dict) else {}
        result.setdefault("sku_code", str(first_sku.get("sku_id") or preset["sku_code"]))
        result.setdefault("sku_name", str(first_sku.get("product_name") or preset["sku_name"]))
        result.setdefault("width_mm", float(first_sku.get("width_mm") or preset["width_mm"]))
        result.setdefault("height_mm", float(first_sku.get("height_mm") or preset["height_mm"]))
        result.setdefault("depth_mm", float(first_sku.get("depth_mm") or preset["depth_mm"]))
        result.setdefault("ocr_threshold_px", float(first_sku.get("min_label_px_at_1080p") or ocr_threshold))

        raw_mats = result.get("pbr_materials") or result.get("pbr_shaders") or result.get("materials") or default_materials
        mats: List[Dict[str, Any]] = []
        for idx, m_raw in enumerate(raw_mats):
            if not isinstance(m_raw, dict):
                continue
            m = dict(m_raw)
            sh_preset = str(m.get("shader_preset") or "").replace("_", " ").title()
            m.setdefault("shader_id", str(m.get("material_id") or f"PBR-MAT-{idx + 1:02d}"))
            m.setdefault("material_name", sh_preset or f"Hero Material {idx + 1}")
            m.setdefault("shader_class", "metallic" if float(m.get("metallic", 0.0)) >= 0.5 else ("dielectric" if float(m.get("roughness", 0.5)) <= 0.35 else "matte"))
            m["ior"] = round(float(m["ior"] if m.get("ior") is not None else 1.50), 2)
            m["roughness"] = round(float(m["roughness"] if m.get("roughness") is not None else 0.25), 2)
            m["metallic"] = round(float(m["metallic"] if m.get("metallic") is not None else 0.15), 2)
            m["clearcoat"] = round(float(m["clearcoat"] if m.get("clearcoat") is not None else 0.50), 2)
            m["swatch_hex"] = _sanitize_hex_color(m.get("swatch_hex") or m.get("base_color_hex"), "#94a3b8")
            m["specular_tint_hex"] = _sanitize_hex_color(m.get("specular_tint_hex"), "#F8FAFC")
            mats.append(m)
        result["pbr_materials"] = mats or default_materials

        raw_scenes = result.get("scene_metrics") or result.get("scene_locks") or result.get("scene_specs") or default_scene_metrics
        sc_rows: List[Dict[str, Any]] = []
        for idx, sr_raw in enumerate(raw_scenes):
            if not isinstance(sr_raw, dict):
                continue
            sr = dict(sr_raw)
            sid_str = str(sr.get("scene_id") or "")
            sid_match = re.search(r"(\d+)", sid_str)
            s_num = int(sr.get("scene_number") or sr.get("scene_index") or (int(sid_match.group(1)) if sid_match else (idx + 1)))
            sr["scene_number"] = s_num
            sr.setdefault("scene_title", scene_title_map.get(s_num, f"Scene {s_num}"))
            ocr_raw = (
                sr["ocr_pixel_height_px"]
                if sr.get("ocr_pixel_height_px") is not None
                else (
                    sr["projected_label_height_px"]
                    if sr.get("projected_label_height_px") is not None
                    else 22.0
                )
            )
            ocr_v = round(float(ocr_raw), 1)
            sr["ocr_pixel_height_px"] = ocr_v
            sr["ocr_min_threshold_px"] = float(sr["ocr_min_threshold_px"] if sr.get("ocr_min_threshold_px") is not None else result["ocr_threshold_px"])
            sr["ocr_legible"] = ocr_v >= sr["ocr_min_threshold_px"]
            reframe_raw = (
                sr["reframe_containment_pct"]
                if sr.get("reframe_containment_pct") is not None
                else (
                    sr["hero_screen_coverage_pct"]
                    if sr.get("hero_screen_coverage_pct") is not None
                    else 24.0
                )
            )
            reframe_v = round(float(reframe_raw), 1)
            drift_raw = (
                sr["scale_drift_pct"]
                if sr.get("scale_drift_pct") is not None
                else (
                    sr["specular_highlight_clip_pct"]
                    if sr.get("specular_highlight_clip_pct") is not None
                    else 0.0
                )
            )
            drift_v = round(float(drift_raw), 1)
            sr["reframe_containment_pct"] = reframe_v
            sr["scale_drift_pct"] = drift_v
            sr["hero_screen_coverage_pct"] = reframe_v
            sr["specular_highlight_clip_pct"] = drift_v
            if not sr.get("pbr_shader_id"):
                prim = str(sr.get("primary_shader") or "").lower()
                matched_mat = next((mt for mt in result["pbr_materials"] if str(mt.get("shader_preset", "")).lower() == prim), None)
                sr["pbr_shader_id"] = matched_mat["shader_id"] if matched_mat else result["pbr_materials"][idx % len(result["pbr_materials"])]["shader_id"]
            leg_st = str(sr.get("legibility_status") or "").lower()
            if not sr.get("verdict"):
                if leg_st == "legible_locked":
                    sr["verdict"] = "locked"
                elif leg_st == "marginal_soft":
                    sr["verdict"] = "adjust_framing"
                elif leg_st == "illegible_below_threshold":
                    sr["verdict"] = "retake_required"
                else:
                    sr["verdict"] = "locked" if sr["ocr_legible"] else ("retake_required" if ocr_v < 15.0 else "adjust_framing")
            else:
                sr["verdict"] = str(sr["verdict"]).lower()
            sr.setdefault("notes", str(sr.get("packshot_lock_note") or f"1080p OCR {ocr_v:.1f}px"))
            sc_rows.append(sr)
        result["scene_metrics"] = sc_rows or default_scene_metrics
    else:
        result = {
            "project_title": project_title,
            "domain_archetype": domain_archetype,
            "project_slug": project_slug,
            "manifest_version": __version__,
            "manifest_id": f"PACK-{project_slug.upper()[:10]}",
            "sku_code": preset["sku_code"],
            "sku_name": preset["sku_name"],
            "width_mm": preset["width_mm"],
            "height_mm": preset["height_mm"],
            "depth_mm": preset["depth_mm"],
            "ocr_threshold_px": ocr_threshold,
            "pbr_materials": default_materials,
            "scene_metrics": default_scene_metrics,
        }

    sc_list = result["scene_metrics"]
    ocrs = [float(s["ocr_pixel_height_px"]) if s.get("ocr_pixel_height_px") is not None else 22.0 for s in sc_list]
    pass_cnt = sum(1 for s in sc_list if bool(s.get("ocr_legible", True)))
    retake_cnt = sum(1 for s in sc_list if s.get("verdict") == "retake_required")
    adjust_cnt = sum(1 for s in sc_list if s.get("verdict") == "adjust_framing")

    result["min_ocr_px"] = round(min(ocrs) if ocrs else 20.0, 1)
    result["mean_ocr_px"] = round(sum(ocrs) / max(1, len(ocrs)), 1)
    result["ocr_pass_count"] = pass_cnt
    result["total_scenes"] = len(sc_list)
    if retake_cnt > 0:
        result["overall_verdict"] = "retake_required"
    elif adjust_cnt > 0 or pass_cnt < len(sc_list):
        result["overall_verdict"] = "adjust_framing"
    else:
        result["overall_verdict"] = "locked"
    result.setdefault(
        "packshot_token",
        f"PACK-{_sha256_hex(f'{project_slug}:pack:{len(sc_list)}')[:12].upper()}",
    )
    return result


def synthesize_v230_production_finance_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_finance: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-060 Production Finance, 50/25/25 Cashflow & Tax Rebate state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_archetype = str(_get_field(bible, "domain_archetype", "general") or "general").strip().lower()
    project_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", project_title.lower()).strip("_") or "omni_production"
    scenes = _normalize_scene_list(bible, scenes_payload)

    raw_existing = (
        existing_finance
        if existing_finance is not None
        else (
            _get_field(bible, "master_production_finance", None)
            or _get_field(bible, "production_finance", None)
            or _get_field(bible, "production_finance_manifest", None)
            or _get_field(bible, "master_finance_rebate", None)
        )
    )
    plain = _to_plain(raw_existing)

    # Resolve gross budget from AICP bid if available
    aicp_spec = _to_plain(_get_field(bible, "master_aicp_bid", None) or _get_field(bible, "aicp_bid", None))
    base_budget = 185000.0
    if isinstance(aicp_spec, dict):
        for k in ("grand_total_usd", "grand_total"):
            if aicp_spec.get(k) and float(aicp_spec[k]) > 0:
                base_budget = float(aicp_spec[k])
                break
        top_sh = aicp_spec.get("top_sheet")
        if isinstance(top_sh, dict) and top_sh.get("grand_total_bid_usd"):
            val = float(top_sh["grand_total_bid_usd"])
            if val > 0:
                base_budget = val
    base_budget = round(base_budget, 2)

    m1_inflow = round(base_budget * 0.50, 2)
    m2_inflow = round(base_budget * 0.25, 2)
    m3_inflow = round(base_budget - m1_inflow - m2_inflow, 2)

    default_cashflow_phases: List[Dict[str, Any]] = [
        {
            "phase_id": "PH-01",
            "phase_label": "M1 Award (50%)",
            "milestone_tag": "50% Award",
            "inflow_step_usd": m1_inflow,
            "cumulative_inflow_usd": m1_inflow,
            "po_encumbrance_delta_usd": round(base_budget * 0.22, 2),
            "cumulative_po_usd": round(base_budget * 0.22, 2),
        },
        {
            "phase_id": "PH-02",
            "phase_label": "Prep & Casting",
            "milestone_tag": "Pre-Shoot Hold",
            "inflow_step_usd": 0.0,
            "cumulative_inflow_usd": m1_inflow,
            "po_encumbrance_delta_usd": round(base_budget * 0.20, 2),
            "cumulative_po_usd": round(base_budget * 0.42, 2),
        },
        {
            "phase_id": "PH-03",
            "phase_label": "M2 Shoot (25%)",
            "milestone_tag": "25% Principal",
            "inflow_step_usd": m2_inflow,
            "cumulative_inflow_usd": round(m1_inflow + m2_inflow, 2),
            "po_encumbrance_delta_usd": round(base_budget * 0.29, 2),
            "cumulative_po_usd": round(base_budget * 0.71, 2),
        },
        {
            "phase_id": "PH-04",
            "phase_label": "Post & Color",
            "milestone_tag": "Online Conform",
            "inflow_step_usd": 0.0,
            "cumulative_inflow_usd": round(m1_inflow + m2_inflow, 2),
            "po_encumbrance_delta_usd": round(base_budget * 0.14, 2),
            "cumulative_po_usd": round(base_budget * 0.85, 2),
        },
        {
            "phase_id": "PH-05",
            "phase_label": "M3 Wrap (25%)",
            "milestone_tag": "25% Delivery",
            "inflow_step_usd": m3_inflow,
            "cumulative_inflow_usd": base_budget,
            "po_encumbrance_delta_usd": round(base_budget * 0.15, 2),
            "cumulative_po_usd": base_budget,
        },
    ]
    for ph in default_cashflow_phases:
        ph["net_cash_usd"] = round(ph["cumulative_inflow_usd"] - ph["cumulative_po_usd"], 2)

    default_po_items: List[Dict[str, Any]] = [
        {"po_id": "PO-101", "vendor": "Panavision Camera & Optics", "department": "Camera", "milestone": "M1 Award", "amount_usd": round(base_budget * 0.16, 2), "status": "settled", "qualified_rebate": True},
        {"po_id": "PO-102", "vendor": "Studio Stage & LED Volume", "department": "Stage / G&E", "milestone": "M1 Award", "amount_usd": round(base_budget * 0.18, 2), "status": "settled", "qualified_rebate": True},
        {"po_id": "PO-103", "vendor": "IATSE Below-the-Line Payroll", "department": "Crew Payroll", "milestone": "M2 Shoot", "amount_usd": round(base_budget * 0.28, 2), "status": "invoiced", "qualified_rebate": True},
        {"po_id": "PO-104", "vendor": "SAG-AFTRA Cast & HMU", "department": "Talent / Art", "milestone": "M2 Shoot", "amount_usd": round(base_budget * 0.14, 2), "status": "invoiced", "qualified_rebate": True},
        {"po_id": "PO-105", "vendor": "DI Finishing & Spatial Audio", "department": "Post / Audio", "milestone": "M3 Delivery", "amount_usd": round(base_budget * 0.14, 2), "status": "committed", "qualified_rebate": True},
        {"po_id": "PO-106", "vendor": "Insurance, Agency & Out-of-State", "department": "Production", "milestone": "M3 Delivery", "amount_usd": round(base_budget * 0.10, 2), "status": "committed", "qualified_rebate": False},
    ]

    default_scene_allocs: List[Dict[str, Any]] = []
    n_sc = max(1, len(scenes))
    per_sc_base = base_budget / n_sc
    for idx, sc in enumerate(scenes):
        s_idx = int(sc.get("scene_index", idx + 1) or (idx + 1))
        s_title = str(sc.get("scene_title") or f"Scene {s_idx}")
        sc_fin = _to_plain(sc.get("production_finance_spec") or sc.get("finance_allocation")) or {}
        weight = 1.15 if idx == 0 else (1.05 if idx == n_sc - 1 else 0.90)
        sc_cost = round(float(sc_fin.get("allocated_cost_usd", per_sc_base * weight)), 2)
        sc_qual = round(float(sc_fin.get("qualified_spend_usd", sc_cost * 0.88)), 2)
        sc_reb = round(float(sc_fin.get("estimated_rebate_usd", sc_qual * 0.25)), 2)
        default_scene_allocs.append(
            {
                "scene_number": s_idx,
                "scene_title": s_title,
                "milestone_phase": default_cashflow_phases[min(idx, len(default_cashflow_phases) - 1)]["phase_label"],
                "allocated_cost_usd": sc_cost,
                "qualified_spend_usd": sc_qual,
                "estimated_rebate_usd": sc_reb,
                "po_status": "settled" if idx == 0 else ("invoiced" if idx == 1 else "committed"),
            }
        )

    scene_title_map = {
        int(sc.get("scene_index", i + 1) or (i + 1)): str(sc.get("scene_title") or f"Scene {i + 1}")
        for i, sc in enumerate(scenes)
    }

    has_existing_manifest = False
    if isinstance(plain, dict) and (
        plain.get("cashflow_phases")
        or plain.get("milestones")
        or plain.get("po_items")
        or plain.get("po_ledger")
        or plain.get("rebate_waterfall")
        or plain.get("tax_incentive")
        or plain.get("manifest_id")
        or plain.get("production_finance_token")
    ):
        has_existing_manifest = True
        result = dict(plain)
        result.setdefault("project_title", project_title)
        result.setdefault("domain_archetype", domain_archetype)
        result.setdefault("project_slug", project_slug)
        result.setdefault("manifest_version", __version__)
        result.setdefault("manifest_id", f"FIN-{project_slug.upper()[:10]}")
        if result.get("production_finance_token") and not result.get("finance_token"):
            result["finance_token"] = str(result["production_finance_token"])
        gross_raw = (
            result["gross_budget_usd"]
            if result.get("gross_budget_usd") is not None
            else (
                result["aicp_grand_total_usd"]
                if result.get("aicp_grand_total_usd") is not None
                else base_budget
            )
        )
        result["gross_budget_usd"] = round(float(gross_raw), 2)
        result.setdefault("payment_schedule", "50 / 25 / 25")

        ti_raw = result.get("tax_incentive") if isinstance(result.get("tax_incentive"), dict) else {}
        jur_raw = str(ti_raw.get("jurisdiction") or result.get("rebate_jurisdiction") or "Georgia Film Tax Credit (20% Base + 10% Uplift)")
        result["rebate_jurisdiction"] = jur_raw.replace("_", " ").upper() if "_" in jur_raw else jur_raw

        if not result.get("cashflow_phases") and isinstance(result.get("milestones"), list):
            tranche_labels = {
                "award_pre_prod_50": ("M1 Award (50%)", "50% Award"),
                "rough_cut_25": ("M2 Shoot/Cut (25%)", "25% Milestone"),
                "final_master_25": ("M3 Delivery (25%)", "25% Delivery"),
            }
            phases_norm: List[Dict[str, Any]] = []
            for idx, ms in enumerate(result["milestones"]):
                if not isinstance(ms, dict):
                    continue
                tr = str(ms.get("tranche") or "").lower()
                lbl, mtag = tranche_labels.get(tr, (f"Phase {idx + 1}", f"{float(ms.get('share_pct', 25.0)):.0f}% Tranche"))
                cum_in = round(float(ms.get("cumulative_inflow_usd", 0.0)), 2)
                cum_po = round(float(ms.get("projected_outflow_usd", 0.0)), 2)
                phases_norm.append(
                    {
                        "phase_id": f"PH-{idx + 1:02d}",
                        "phase_label": lbl,
                        "milestone_tag": mtag,
                        "inflow_step_usd": round(float(ms.get("invoice_amount_usd", 0.0)), 2),
                        "cumulative_inflow_usd": cum_in,
                        "po_encumbrance_delta_usd": cum_po,
                        "cumulative_po_usd": cum_po,
                        "net_cash_usd": round(float(ms.get("net_cash_balance_usd", cum_in - cum_po)), 2),
                    }
                )
            result["cashflow_phases"] = phases_norm or default_cashflow_phases
        else:
            result.setdefault("cashflow_phases", default_cashflow_phases)

        if not result.get("po_items") and isinstance(result.get("po_ledger"), list):
            po_norm: List[Dict[str, Any]] = []
            for idx, pl in enumerate(result["po_ledger"]):
                if not isinstance(pl, dict):
                    continue
                po_norm.append(
                    {
                        "po_id": str(pl.get("po_number") or f"PO-{101 + idx}"),
                        "vendor": str(pl.get("vendor_department") or "Production Vendor"),
                        "department": str(pl.get("aicp_section_ref") or "Production"),
                        "milestone": str(pl.get("payment_terms") or "Net 30"),
                        "amount_usd": round(float(pl.get("committed_usd", 0.0)), 2),
                        "status": _norm_po_status(str(pl.get("status") or "committed")),
                        "qualified_rebate": bool(pl.get("qualifies_for_rebate", True)),
                    }
                )
            result["po_items"] = po_norm or default_po_items
        else:
            raw_pos = result.get("po_items")
            if isinstance(raw_pos, list) and raw_pos:
                result["po_items"] = [
                    {**p, "status": _norm_po_status(str(p.get("status") or "committed"))}
                    if isinstance(p, dict)
                    else p
                    for p in raw_pos
                ]
            else:
                result["po_items"] = default_po_items

        raw_sc_allocs = result.get("scene_allocations") or default_scene_allocs
        sc_norm: List[Dict[str, Any]] = []
        is_non_inc_ti = str(ti_raw.get("jurisdiction") or "").strip().lower() == "non_incentivized"
        rate_pct = float(
            ti_raw["rebate_rate_pct"]
            if ti_raw.get("rebate_rate_pct") is not None
            else (0.0 if is_non_inc_ti else 20.0)
        )
        for idx, sa_raw in enumerate(raw_sc_allocs):
            if not isinstance(sa_raw, dict):
                continue
            sa = dict(sa_raw)
            sid_match = re.search(r"(\d+)", str(sa.get("scene_id") or ""))
            s_num = int(sa.get("scene_number") or (int(sid_match.group(1)) if sid_match else (idx + 1)))
            sa["scene_number"] = s_num
            sa.setdefault("scene_title", scene_title_map.get(s_num, f"Scene {s_num}"))
            sa.setdefault("milestone_phase", str(sa.get("tranche_tag") or "50/25/25").replace("_", " ").upper())
            sa["allocated_cost_usd"] = round(float(sa.get("allocated_cost_usd") if sa.get("allocated_cost_usd") is not None else sa.get("allocated_direct_cost_usd", per_sc_base)), 2)
            qual_u = float(
                sa["qualified_spend_usd"]
                if sa.get("qualified_spend_usd") is not None
                else (
                    sa["qualified_incentive_spend_usd"]
                    if sa.get("qualified_incentive_spend_usd") is not None
                    else (0.0 if is_non_inc_ti else sa["allocated_cost_usd"] * 0.88)
                )
            )
            sa["qualified_spend_usd"] = round(qual_u, 2)
            sa["estimated_rebate_usd"] = round(
                float(
                    sa["estimated_rebate_usd"]
                    if sa.get("estimated_rebate_usd") is not None
                    else qual_u * (rate_pct / 100.0)
                ),
                2,
            )
            sa["po_status"] = _norm_po_status(str(sa.get("po_status") or ("settled" if idx == 0 else ("invoiced" if idx == 1 else "committed"))))
            sc_norm.append(sa)
        result["scene_allocations"] = sc_norm or default_scene_allocs

        if ti_raw and not result.get("rebate_waterfall"):
            qual_s = round(
                float(ti_raw["qualified_spend_usd"])
                if ti_raw.get("qualified_spend_usd") is not None
                else (0.0 if is_non_inc_ti else result["gross_budget_usd"] * 0.88),
                2,
            )
            rate_p = round(
                float(ti_raw["rebate_rate_pct"])
                if ti_raw.get("rebate_rate_pct") is not None
                else (0.0 if is_non_inc_ti else 20.0),
                1,
            )
            gross_r = round(
                float(ti_raw["estimated_rebate_usd"])
                if ti_raw.get("estimated_rebate_usd") is not None
                else qual_s * (rate_p / 100.0),
                2,
            )
            fee_r = round(
                float(ti_raw["audit_cpa_fee_usd"])
                if ti_raw.get("audit_cpa_fee_usd") is not None
                else gross_r * 0.08,
                2,
            )
            net_r = round(
                float(ti_raw["net_effective_rebate_usd"])
                if ti_raw.get("net_effective_rebate_usd") is not None
                else max(0.0, gross_r - fee_r),
                2,
            )
            result["rebate_waterfall"] = {
                "gross_spend_usd": result["gross_budget_usd"],
                "qualified_spend_usd": qual_s,
                "base_credit_pct": rate_p,
                "uplift_pct": 0.0,
                "effective_rebate_pct": round((net_r / max(1.0, result["gross_budget_usd"])) * 100.0, 1),
                "gross_rebate_usd": gross_r,
                "audit_brokerage_fee_usd": fee_r,
                "net_rebate_usd": net_r,
                "net_out_of_pocket_usd": round(max(0.0, result["gross_budget_usd"] - net_r), 2),
            }
    else:
        result = {
            "project_title": project_title,
            "domain_archetype": domain_archetype,
            "project_slug": project_slug,
            "manifest_version": __version__,
            "manifest_id": f"FIN-{project_slug.upper()[:10]}",
            "gross_budget_usd": base_budget,
            "payment_schedule": "50 / 25 / 25",
            "rebate_jurisdiction": "Georgia Film Tax Credit (20% Base + 10% Uplift)",
            "cashflow_phases": default_cashflow_phases,
            "po_items": default_po_items,
            "scene_allocations": default_scene_allocs,
        }

    gross_b = round(float(result["gross_budget_usd"]) if result.get("gross_budget_usd") is not None else base_budget, 2)
    phases = result.get("cashflow_phases") or default_cashflow_phases
    pos = result.get("po_items") or default_po_items
    rw = result.get("rebate_waterfall") if isinstance(result.get("rebate_waterfall"), dict) else {}
    ti_dict = result.get("tax_incentive") if isinstance(result.get("tax_incentive"), dict) else {}
    is_non_incentivized = (
        "non_incentivized" in str(result.get("rebate_jurisdiction") or "").lower().replace(" ", "_")
        or str(ti_dict.get("jurisdiction") or "").strip().lower() == "non_incentivized"
    )

    if rw.get("qualified_spend_usd") is not None:
        qual_spend = round(float(rw["qualified_spend_usd"]), 2)
    elif has_existing_manifest:
        if is_non_incentivized:
            qual_spend = 0.0
        else:
            qual_spend = round(sum(float(p.get("amount_usd", 0.0)) for p in pos if p.get("qualified_rebate", True)), 2)
    else:
        qual_spend = round(sum(float(p.get("amount_usd", 0.0)) for p in pos if p.get("qualified_rebate", True)), 2)
        if qual_spend <= 0:
            qual_spend = round(gross_b * 0.88, 2)

    base_pct = (
        float(rw["base_credit_pct"])
        if rw.get("base_credit_pct") is not None
        else (0.0 if is_non_incentivized else 20.0)
    )
    uplift_pct = (
        float(rw["uplift_pct"])
        if rw.get("uplift_pct") is not None
        else (0.0 if (has_existing_manifest or is_non_incentivized) else 10.0)
    )
    gross_reb = round(
        float(rw["gross_rebate_usd"])
        if rw.get("gross_rebate_usd") is not None
        else qual_spend * ((base_pct + uplift_pct) / 100.0),
        2,
    )
    broker_fee = round(
        float(rw["audit_brokerage_fee_usd"])
        if rw.get("audit_brokerage_fee_usd") is not None
        else gross_reb * 0.08,
        2,
    )
    net_reb = round(
        float(rw["net_rebate_usd"])
        if rw.get("net_rebate_usd") is not None
        else max(0.0, gross_reb - broker_fee),
        2,
    )

    result["rebate_waterfall"] = {
        "gross_spend_usd": gross_b,
        "qualified_spend_usd": qual_spend,
        "base_credit_pct": base_pct,
        "uplift_pct": uplift_pct,
        "effective_rebate_pct": round((net_reb / max(1.0, gross_b)) * 100.0, 1),
        "gross_rebate_usd": gross_reb,
        "audit_brokerage_fee_usd": broker_fee,
        "net_rebate_usd": net_reb,
        "net_out_of_pocket_usd": round(max(0.0, gross_b - net_reb), 2),
    }

    min_cash = min([float(ph.get("net_cash_usd", float(ph.get("cumulative_inflow_usd", 0.0)) - float(ph.get("cumulative_po_usd", 0.0)))) for ph in phases] or [0.0])
    total_po = round(sum(float(p.get("amount_usd", 0.0)) for p in pos), 2)
    po_status_counts = {
        "settled": sum(1 for p in pos if _norm_po_status(str(p.get("status", ""))) == "settled"),
        "invoiced": sum(1 for p in pos if _norm_po_status(str(p.get("status", ""))) == "invoiced"),
        "committed": sum(1 for p in pos if _norm_po_status(str(p.get("status", ""))) == "committed"),
        "disputed_over_cap": sum(1 for p in pos if _norm_po_status(str(p.get("status", ""))) == "disputed_over_cap"),
    }
    result["po_status_counts"] = po_status_counts
    result["disputed_po_count"] = po_status_counts["disputed_over_cap"]
    result["total_inflow_usd"] = round(float(phases[-1].get("cumulative_inflow_usd", gross_b)) if phases else gross_b, 2)
    result["total_po_encumbrance_usd"] = total_po
    result["min_cash_balance_usd"] = round(min_cash, 2)
    result["net_rebate_usd"] = net_reb
    result["net_effective_cost_usd"] = result["rebate_waterfall"]["net_out_of_pocket_usd"]
    result["cashflow_healthy"] = min_cash >= 0.0
    result["rebate_verified"] = net_reb > 0.0
    result.setdefault(
        "finance_token",
        f"FIN-{_sha256_hex(f'{project_slug}:fin:{len(pos)}')[:12].upper()}",
    )
    return result


def build_v230_hud_css() -> str:
    """Builds scoped dark-room cinema CSS for #modal-product-packshot and #modal-production-finance."""
    return """
    /* PM-FEAT-059 Product Packshot Scale, OCR & PBR LookDev + PM-FEAT-060 Production Finance, 50/25/25 Cashflow & Tax Rebate HUDs */
    #modal-product-packshot,
    #modal-production-finance {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(7, 8, 11, 0.92);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      z-index: 10140;
      align-items: center;
      justify-content: center;
      padding: 20px;
    }
    .v230-modal-card {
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
    .v230-modal-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 14px 20px;
      background: #141722;
      border-bottom: 1px solid #334155;
    }
    .v230-modal-title {
      margin: 0;
      font-family: var(--font-sans, 'Space Grotesk', system-ui, -apple-system, sans-serif);
      font-size: 16px;
      font-weight: 700;
      color: #F8FAFC;
    }
    .v230-modal-sub {
      display: block;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
      color: #CBD5E1;
      margin-top: 2px;
    }
    .v230-close-btn {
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
    .v230-close-btn:hover {
      background: #334155;
      border-color: #38BDF8;
    }
    .v230-close-btn:focus-visible,
    .v230-dl-btn:focus-visible,
    .v230-pill-btn:focus-visible,
    .v230-row-btn:focus-visible {
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    .v230-modal-body {
      padding: 18px 20px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    .v230-kpi-row {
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
    .v230-badge-group {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .v230-badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
      font-weight: 700;
    }
    .v230-badge-pass {
      background: #064E3B;
      color: #A7F3D0;
      border: 1px solid #10B981;
    }
    .v230-badge-info {
      background: #0C4A6E;
      color: #E0F2FE;
      border: 1px solid #38BDF8;
    }
    .v230-badge-warn {
      background: #78350F;
      color: #FDE68A;
      border: 1px solid #F59E0B;
    }
    .v230-badge-fail {
      background: #7F1D1D;
      color: #FECACA;
      border: 1px solid #EF4444;
    }
    .v230-code {
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11.5px;
      color: #E2E8F0;
    }
    .v230-sub {
      font-size: 11.5px;
      color: #CBD5E1;
    }
    .v230-section-title {
      margin: 4px 0 0;
      font-family: var(--font-sans, 'Space Grotesk', system-ui, -apple-system, sans-serif);
      font-size: 13px;
      font-weight: 700;
      color: #BAE6FD;
    }
    .v230-svg-frame {
      background: #05070B;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .v230-svg-frame svg {
      width: 100%;
      height: auto;
      display: block;
      border-radius: 4px;
    }
    .v230-controls-bar {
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
    .v230-pill-group {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .v230-pill-btn {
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
    .v230-pill-btn:hover {
      border-color: #38BDF8;
      background: #1E293B;
    }
    .v230-pill-btn.active {
      background: #0369A1;
      color: #FFFFFF;
      border-color: #38BDF8;
    }
    .v230-row-btn {
      min-width: 44px;
      min-height: 44px;
      padding: 4px 10px;
      border-radius: 6px;
      background: #1E293B;
      color: #F8FAFC;
      border: 1px solid #475569;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
      font-weight: 700;
      cursor: pointer;
    }
    .v230-row-btn:hover,
    .v230-row-btn.active {
      background: #0369A1;
      border-color: #FACC15;
    }
    .v230-grid-2 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
      gap: 12px;
    }
    .v230-panel {
      background: #141722;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      overflow-x: auto;
    }
    .v230-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
    }
    .v230-table th,
    .v230-table td {
      border: 1px solid #334155;
      padding: 8px 10px;
      text-align: left;
      vertical-align: middle;
    }
    .v230-table th {
      background: #1E293B;
      color: #F8FAFC;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
    }
    .v230-row-active {
      background: rgba(56, 189, 248, 0.14);
      outline: 1px solid #38BDF8;
    }
    .v230-actions-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: flex-end;
      align-items: center;
    }
    .v230-dl-btn {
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
    .v230-dl-btn:hover {
      background: #0284C7;
    }
    .v230-btn-secondary {
      background: #1E293B;
      border-color: #64748B;
    }
    .v230-btn-secondary:hover {
      background: #334155;
      border-color: #38BDF8;
    }
    @media (prefers-reduced-motion: reduce) {
      #modal-product-packshot *,
      #modal-production-finance * {
        transition: none !important;
      }
    }
    """


def build_v230_hud_html(
    bible: Any,
    scenes_data: Any = None,
    packshot_state: Optional[Dict[str, Any]] = None,
    finance_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds HTML modal markup for #modal-product-packshot and #modal-production-finance."""
    if packshot_state is None:
        packshot_state = synthesize_v230_packshot_lookdev_state(bible, scenes_payload=scenes_data)
    if finance_state is None:
        finance_state = synthesize_v230_production_finance_state(bible, scenes_payload=scenes_data)

    # PM-FEAT-059: Product Packshot Scale, OCR & PBR LookDev
    pk_mats = packshot_state.get("pbr_materials") or []
    pk_scenes = packshot_state.get("scene_metrics") or []
    pk_overall_lbl, pk_overall_cls = _packshot_verdict_badge(str(packshot_state.get("overall_verdict", "locked")))

    mat_rows: List[str] = []
    for idx, mat in enumerate(pk_mats):
        sh_id = str(mat.get("shader_id", f"PBR-MAT-{idx + 1:02d}"))
        sh_cls = str(mat.get("shader_class", "dielectric")).lower()
        sw_hex = _sanitize_hex_color(mat.get("swatch_hex") or mat.get("base_color_hex"), "#94a3b8")
        mat_rows.append(
            f'<tr data-v230-pbr-class="{html_escape(sh_cls, quote=True)}" data-v230-shader-id="{html_escape(sh_id, quote=True)}">'
            f'<td><span style="display:inline-block;width:12px;height:12px;border-radius:50%;background:{sw_hex};border:1px solid #F8FAFC;vertical-align:middle;margin-right:6px;" aria-hidden="true"></span>'
            f'<strong class="v230-code">{html_escape(sh_id)}</strong>'
            f'<div class="v230-sub">{html_escape(str(mat.get("material_name", "")))}</div></td>'
            f'<td><code class="v230-code">IOR {float(mat["ior"] if mat.get("ior") is not None else 1.50):.2f}</code>'
            f'<div class="v230-sub">R: {float(mat["roughness"] if mat.get("roughness") is not None else 0.25):.2f} · M: {float(mat["metallic"] if mat.get("metallic") is not None else 0.15):.2f}</div></td>'
            f'<td><span class="v230-badge v230-badge-info">{html_escape(sh_cls.upper())}</span></td>'
            f'<td><button type="button" class="v230-row-btn" data-shader-id="{html_escape(sh_id, quote=True)}" onclick="selectV230PbrShader(this.dataset.shaderId)" aria-label="Preview PBR sphere for {html_escape(sh_id, quote=True)}">Inspect</button></td>'
            f'</tr>'
        )
    mat_tbody_html = "\n".join(mat_rows)

    pk_scene_rows: List[str] = []
    for sm in pk_scenes:
        s_num = int(sm.get("scene_number", 1))
        ocr_px = float(sm["ocr_pixel_height_px"]) if sm.get("ocr_pixel_height_px") is not None else 22.0
        thr_px = float(sm["ocr_min_threshold_px"]) if sm.get("ocr_min_threshold_px") is not None else 18.0
        ocr_ok = ocr_px >= thr_px
        reframe_pct = (
            float(sm["reframe_containment_pct"])
            if sm.get("reframe_containment_pct") is not None
            else (
                float(sm["hero_screen_coverage_pct"])
                if sm.get("hero_screen_coverage_pct") is not None
                else 24.0
            )
        )
        drift_pct = (
            float(sm["scale_drift_pct"])
            if sm.get("scale_drift_pct") is not None
            else (
                float(sm["specular_highlight_clip_pct"])
                if sm.get("specular_highlight_clip_pct") is not None
                else 0.0
            )
        )
        v_raw = str(sm.get("verdict", "locked")).lower()
        v_lbl, v_cls = _packshot_verdict_badge(v_raw)
        pk_scene_rows.append(
            f'<tr data-v230-pk-scene="{s_num}">'
            f'<td><strong class="v230-code">SC{s_num:02d}</strong>'
            f'<div class="v230-sub">{html_escape(str(sm.get("scene_title", "")))}</div></td>'
            f'<td><code class="v230-code">{ocr_px:.1f} px</code>'
            f'<div class="v230-sub">{"≥" if ocr_ok else "<"} {thr_px:.1f}px 1080p Gate</div></td>'
            f'<td><code class="v230-code">{reframe_pct:.1f}%</code>'
            f'<div class="v230-sub">Scale Drift {drift_pct:.1f}%</div></td>'
            f'<td><span class="v230-badge {v_cls}">{html_escape(v_lbl)}</span></td>'
            f'</tr>'
        )
    pk_scenes_tbody_html = "\n".join(pk_scene_rows)

    # PM-FEAT-060: Production Finance, 50/25/25 Cashflow & Tax-Incentive Rebate
    fin_pos = finance_state.get("po_items") or []
    fin_scenes = finance_state.get("scene_allocations") or []
    rw = finance_state.get("rebate_waterfall") or {}
    cash_ok = bool(finance_state.get("cashflow_healthy", True))
    po_counts = finance_state.get("po_status_counts") or {
        "settled": sum(1 for p in fin_pos if _norm_po_status(str(p.get("status", ""))) == "settled"),
        "invoiced": sum(1 for p in fin_pos if _norm_po_status(str(p.get("status", ""))) == "invoiced"),
        "committed": sum(1 for p in fin_pos if _norm_po_status(str(p.get("status", ""))) == "committed"),
        "disputed_over_cap": sum(1 for p in fin_pos if _norm_po_status(str(p.get("status", ""))) == "disputed_over_cap"),
    }
    disputed_cnt = int(po_counts.get("disputed_over_cap", 0))
    disputed_badge_html = (
        f'<span class="v230-badge v230-badge-fail" id="v230-finance-disputed-badge">Disputed Over Cap: {disputed_cnt}</span>'
        if disputed_cnt > 0
        else ""
    )

    po_rows: List[str] = []
    for po in fin_pos:
        st_raw = _norm_po_status(str(po.get("status", "committed")))
        st_lbl, st_cls = _po_status_badge(st_raw)
        qual = bool(po.get("qualified_rebate", True))
        po_rows.append(
            f'<tr data-v230-po-status="{html_escape(st_raw, quote=True)}">'
            f'<td><strong class="v230-code">{html_escape(str(po.get("po_id", "")))} · {html_escape(str(po.get("vendor", "")))}</strong>'
            f'<div class="v230-sub">{html_escape(str(po.get("department", "")))} · {html_escape(str(po.get("milestone", "")))}</div></td>'
            f'<td><strong class="v230-code">${float(po.get("amount_usd", 0.0)):,.2f}</strong></td>'
            f'<td><span class="v230-badge {"v230-badge-pass" if qual else "v230-badge-warn"}">{"ELIGIBLE" if qual else "NON-QUAL"}</span></td>'
            f'<td><span class="v230-badge {st_cls}">{html_escape(st_lbl)}</span></td>'
            f'</tr>'
        )
    po_tbody_html = "\n".join(po_rows)

    fin_scene_rows: List[str] = []
    for scf in fin_scenes:
        s_num = int(scf.get("scene_number", 1))
        st_lbl, st_cls = _po_status_badge(str(scf.get("po_status", "committed")))
        fin_scene_rows.append(
            f'<tr data-v230-fin-scene="{s_num}">'
            f'<td><strong class="v230-code">SC{s_num:02d}</strong>'
            f'<div class="v230-sub">{html_escape(str(scf.get("scene_title", "")))}</div></td>'
            f'<td><code class="v230-code">{html_escape(str(scf.get("milestone_phase", "")))}</code></td>'
            f'<td><code class="v230-code">${float(scf.get("allocated_cost_usd", 0.0)):,.2f}</code>'
            f'<div class="v230-sub">Rebate Est: ${float(scf.get("estimated_rebate_usd", 0.0)):,.2f}</div></td>'
            f'<td><span class="v230-badge {st_cls}">{html_escape(st_lbl)}</span></td>'
            f'</tr>'
        )
    fin_scenes_tbody_html = "\n".join(fin_scene_rows)

    return f"""
<!-- PM-FEAT-059: Product Packshot Scale, 1080p OCR Legibility & PBR LookDev HUD -->
<div id="modal-product-packshot" role="dialog" aria-modal="true" aria-hidden="true" aria-labelledby="v230PackshotLookdevTitle" tabindex="-1">
  <div class="v230-modal-card">
    <div class="v230-modal-header">
      <div>
        <h2 id="v230PackshotLookdevTitle" class="v230-modal-title">Product Packshot Scale, 1080p OCR Legibility &amp; PBR LookDev</h2>
        <span class="v230-modal-sub">{html_escape(str(packshot_state["project_title"]))} · {html_escape(str(packshot_state.get("sku_code", "SKU-01")))} ({float(packshot_state.get("width_mm", 75.0)):.1f} × {float(packshot_state.get("height_mm", 150.0)):.1f} × {float(packshot_state.get("depth_mm", 25.0)):.1f} mm) · 18.0px OCR Gate [F2]</span>
      </div>
      <button type="button" class="v230-close-btn" id="v230PackshotLookdevCloseBtn" onclick="toggleV230PackshotLookdevHUD(false)" aria-label="Close Product Packshot Scale and PBR LookDev HUD">Close [Esc]</button>
    </div>
    <div class="v230-modal-body">
      <div class="v230-kpi-row">
        <div class="v230-badge-group">
          <span class="v230-badge {pk_overall_cls}" id="v230-packshot-overall-badge">LookDev Gate: {html_escape(pk_overall_lbl)}</span>
          <span class="v230-badge v230-badge-info">SKU: {float(packshot_state.get("width_mm", 75.0)):.1f}×{float(packshot_state.get("height_mm", 150.0)):.1f}×{float(packshot_state.get("depth_mm", 25.0)):.1f} mm</span>
          <span class="v230-badge {'v230-badge-pass' if float(packshot_state.get('min_ocr_px', 20.0)) >= 18.0 else 'v230-badge-warn'}">Min OCR: {float(packshot_state.get("min_ocr_px", 20.0)):.1f}px (Gate ≥ {float(packshot_state.get("ocr_threshold_px", 18.0)):.1f}px)</span>
          <span class="v230-badge v230-badge-pass">OCR Pass: {int(packshot_state.get("ocr_pass_count", 0))}/{len(pk_scenes)}</span>
        </div>
        <span class="v230-sub">Token: <strong class="v230-code">{html_escape(str(packshot_state.get("packshot_token", "PACK-OMNI")))}</strong> · Mean OCR: <strong class="v230-code">{float(packshot_state.get("mean_ocr_px", 22.0)):.1f}px</strong></span>
      </div>

      <div class="v230-controls-bar">
        <div class="v230-pill-group" role="group" aria-label="Filter PBR Shader Materials by Class">
          <button type="button" class="v230-pill-btn active" data-v230-pbr-pill="all" aria-pressed="true" onclick="filterV230PbrClass('all')">All Shaders ({len(pk_mats)})</button>
          <button type="button" class="v230-pill-btn" data-v230-pbr-pill="dielectric" aria-pressed="false" onclick="filterV230PbrClass('dielectric')">Dielectric / Glass</button>
          <button type="button" class="v230-pill-btn" data-v230-pbr-pill="metallic" aria-pressed="false" onclick="filterV230PbrClass('metallic')">Metallic</button>
          <button type="button" class="v230-pill-btn" data-v230-pbr-pill="matte" aria-pressed="false" onclick="filterV230PbrClass('matte')">Matte / Diffuse</button>
        </div>
        <span class="v230-code" id="v230-packshot-readout" aria-live="polite">Playhead Sync Ready · SKU mm Blueprint, 18.0px OCR Gate &amp; PBR Sphere</span>
      </div>

      <h3 class="v230-section-title">SKU Millimeter Scale Blueprint, 1080p 18.0px OCR Legibility Threshold &amp; PBR Shader Sphere Swatch</h3>
      <div class="v230-svg-frame">
        <svg id="packshot-scale-pbr-svg" viewBox="0 0 920 280" role="img" aria-label="Product Packshot SKU Millimeter Dimensions, 18.0px 1080p OCR Legibility Threshold Across Scenes, and PBR Material Shader IOR Roughness Metallic Sphere Swatch"></svg>
      </div>

      <div class="v230-grid-2">
        <div class="v230-panel">
          <h3 class="v230-section-title">PBR Material Shaders (IOR / Roughness / Metallic Swatches)</h3>
          <table class="v230-table" aria-label="PBR Material Shader LookDev Table">
            <thead>
              <tr>
                <th>Shader / Material</th>
                <th>IOR / Rough / Metal</th>
                <th>Class</th>
                <th>Sphere</th>
              </tr>
            </thead>
            <tbody id="v230-pbr-materials-tbody">
              {mat_tbody_html}
            </tbody>
          </table>
        </div>

        <div class="v230-panel">
          <h3 class="v230-section-title">Per-Scene 1080p OCR Legibility &amp; Scale Drift Gate (Playhead Synced)</h3>
          <table class="v230-table" aria-label="Per-Scene Packshot OCR and Scale Drift Gate Table">
            <thead>
              <tr>
                <th>Scene</th>
                <th>1080p OCR</th>
                <th>Reframe / Scale Drift</th>
                <th>Gate</th>
              </tr>
            </thead>
            <tbody id="v230-packshot-scenes-tbody">
              {pk_scenes_tbody_html}
            </tbody>
          </table>
        </div>
      </div>

      <div class="v230-actions-row">
        <button type="button" class="v230-dl-btn" id="btn-dl-v230-packshot-csv" onclick="downloadV230PackshotCsv()">⤓ packshot_ocr_pbr_report.csv</button>
        <button type="button" class="v230-dl-btn v230-btn-secondary" id="btn-dl-v230-packshot-json" onclick="downloadV230PackshotJson()">⤓ packshot_lookdev_manifest.json</button>
      </div>
    </div>
  </div>
</div>

<!-- PM-FEAT-060: Production Finance, 50/25/25 Cashflow & Tax-Incentive Rebate HUD -->
<div id="modal-production-finance" role="dialog" aria-modal="true" aria-hidden="true" aria-labelledby="v230ProductionFinanceTitle" tabindex="-1">
  <div class="v230-modal-card">
    <div class="v230-modal-header">
      <div>
        <h2 id="v230ProductionFinanceTitle" class="v230-modal-title">Production Finance, 50/25/25 Cashflow &amp; Tax-Incentive Rebate</h2>
        <span class="v230-modal-sub">{html_escape(str(finance_state["project_title"]))} · {html_escape(str(finance_state.get("payment_schedule", "50 / 25 / 25")))} Stepped Inflow vs PO Encumbrance &amp; {html_escape(str(finance_state.get("rebate_jurisdiction", "Film Tax Credit")))} [F4]</span>
      </div>
      <button type="button" class="v230-close-btn" id="v230ProductionFinanceCloseBtn" onclick="toggleV230ProductionFinanceHUD(false)" aria-label="Close Production Finance and Tax Rebate HUD">Close [Esc]</button>
    </div>
    <div class="v230-modal-body">
      <div class="v230-kpi-row">
        <div class="v230-badge-group">
          <span class="v230-badge {'v230-badge-pass' if cash_ok else 'v230-badge-fail'}" id="v230-finance-cashflow-badge">Cash Trough: ${float(finance_state.get("min_cash_balance_usd", 0.0)):,.2f} ({"LIQUID" if cash_ok else "DEFICIT"})</span>
          {disputed_badge_html}
          <span class="v230-badge v230-badge-info">Gross Bid: ${float(finance_state.get("gross_budget_usd", 0.0)):,.2f}</span>
          <span class="v230-badge v230-badge-pass">Net Rebate: ${float(rw.get("net_rebate_usd", 0.0)):,.2f} ({float(rw["effective_rebate_pct"] if rw.get("effective_rebate_pct") is not None else 0.0):.1f}%)</span>
          <span class="v230-badge v230-badge-info">Net Out-of-Pocket: ${float(rw.get("net_out_of_pocket_usd", 0.0)):,.2f}</span>
        </div>
        <span class="v230-sub">Token: <strong class="v230-code">{html_escape(str(finance_state.get("finance_token", "FIN-OMNI")))}</strong> · PO Total: <strong class="v230-code">${float(finance_state.get("total_po_encumbrance_usd", 0.0)):,.2f}</strong></span>
      </div>

      <div class="v230-controls-bar">
        <div class="v230-pill-group" role="group" aria-label="Filter Purchase Orders by Settlement Status">
          <button type="button" class="v230-pill-btn active" data-v230-po-pill="all" aria-pressed="true" onclick="filterV230PoStatus('all')">All POs ({len(fin_pos)})</button>
          <button type="button" class="v230-pill-btn" data-v230-po-pill="settled" aria-pressed="false" onclick="filterV230PoStatus('settled')">Settled ({int(po_counts.get("settled", 0))})</button>
          <button type="button" class="v230-pill-btn" data-v230-po-pill="invoiced" aria-pressed="false" onclick="filterV230PoStatus('invoiced')">Invoiced ({int(po_counts.get("invoiced", 0))})</button>
          <button type="button" class="v230-pill-btn" data-v230-po-pill="committed" aria-pressed="false" onclick="filterV230PoStatus('committed')">Committed ({int(po_counts.get("committed", 0))})</button>
          <button type="button" class="v230-pill-btn" data-v230-po-pill="disputed_over_cap" aria-pressed="false" onclick="filterV230PoStatus('disputed_over_cap')">Disputed Over Cap ({disputed_cnt})</button>
        </div>
        <span class="v230-code" id="v230-finance-readout" aria-live="polite">50/25/25 Cashflow Curve &amp; Tax Rebate Waterfall · Playhead Sync Ready</span>
      </div>

      <h3 class="v230-section-title">50/25/25 Stepped Client Inflow vs PO Encumbrance Curve &amp; Net Film Tax-Incentive Rebate Waterfall</h3>
      <div class="v230-svg-frame">
        <svg id="finance-cashflow-rebate-svg" viewBox="0 0 920 280" role="img" aria-label="50/25/25 Stepped Client Cash Inflow vs PO Encumbrance Curve and Net Film Tax-Incentive Rebate Waterfall Bar"></svg>
      </div>

      <div class="v230-grid-2">
        <div class="v230-panel">
          <h3 class="v230-section-title">Purchase Order (PO) Encumbrance &amp; Rebate Eligibility Ledger</h3>
          <table class="v230-table" aria-label="Purchase Order Encumbrance and Rebate Eligibility Table">
            <thead>
              <tr>
                <th>PO / Vendor / Milestone</th>
                <th>Amount</th>
                <th>Tax Qual</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody id="v230-po-ledger-tbody">
              {po_tbody_html}
            </tbody>
          </table>
        </div>

        <div class="v230-panel">
          <h3 class="v230-section-title">Per-Scene Cost &amp; Estimated Rebate Allocation (Playhead Synced)</h3>
          <table class="v230-table" aria-label="Per-Scene Cost Allocation and Rebate Table">
            <thead>
              <tr>
                <th>Scene</th>
                <th>Phase</th>
                <th>Allocated / Rebate</th>
                <th>PO Status</th>
              </tr>
            </thead>
            <tbody id="v230-finance-scenes-tbody">
              {fin_scenes_tbody_html}
            </tbody>
          </table>
        </div>
      </div>

      <div class="v230-actions-row">
        <button type="button" class="v230-dl-btn" id="btn-dl-v230-finance-csv" onclick="downloadV230FinanceCashflowCsv()">⤓ production_cashflow_po_ledger.csv</button>
        <button type="button" class="v230-dl-btn v230-btn-secondary" id="btn-dl-v230-rebate-md" onclick="downloadV230TaxRebateMd()">⤓ tax_incentive_rebate_waterfall.md</button>
      </div>
    </div>
  </div>
</div>
"""


def build_v230_hud_js(
    bible: Any,
    scenes_data: Any = None,
    packshot_state: Optional[Dict[str, Any]] = None,
    finance_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds interactive JS state, SVG renderers, filters, playhead sync, and Blob downloads for v2.30 HUDs."""
    if packshot_state is None:
        packshot_state = synthesize_v230_packshot_lookdev_state(bible, scenes_payload=scenes_data)
    if finance_state is None:
        finance_state = synthesize_v230_production_finance_state(bible, scenes_payload=scenes_data)

    packshot_json = _escape_json_for_script(packshot_state)
    finance_json = _escape_json_for_script(finance_state)

    js_template = """
    // PM-FEAT-059 Product Packshot Scale, OCR & PBR LookDev + PM-FEAT-060 Production Finance, 50/25/25 Cashflow & Tax Rebate
    const V230_PACKSHOT_STATE = __PACKSHOT_JSON__;
    const V230_FINANCE_STATE = __FINANCE_JSON__;
    window.V230_PACKSHOT_STATE = V230_PACKSHOT_STATE;
    window.V230_FINANCE_STATE = V230_FINANCE_STATE;

    let v230PackshotLookdevOpen = false;
    window.v230PackshotLookdevOpen = false;
    let lastV230PackshotOpener = null;

    let v230ProductionFinanceOpen = false;
    window.v230ProductionFinanceOpen = false;
    let lastV230FinanceOpener = null;

    let _v230Initialized = false;
    let _v230ActivePlayheadScene = 1;
    let _v230ActivePbrFilter = 'all';
    let _v230SelectedShaderId = (V230_PACKSHOT_STATE.pbr_materials && V230_PACKSHOT_STATE.pbr_materials[0]) ? V230_PACKSHOT_STATE.pbr_materials[0].shader_id : '';
    let _v230ActivePoFilter = 'all';

    const _v230CmdPackshot = { id: 'packshotlookdev', name: 'Product Packshot Scale, OCR & PBR LookDev', dept: 'Color', key: 'F2', fn: 'toggleV230PackshotLookdevHUD' };
    const _v230CmdFinance = { id: 'productionfinance', name: 'Production Finance, 50/25/25 Cashflow & Tax Rebate', dept: 'Prep', key: 'F4', fn: 'toggleV230ProductionFinanceHUD' };

    function _v230RegisterCommands() {
      if (typeof window.registerHudCommand === 'function') {
        window.registerHudCommand(_v230CmdPackshot);
        window.registerHudCommand(_v230CmdFinance);
      } else if (typeof V216_HUD_COMMANDS !== 'undefined' && Array.isArray(V216_HUD_COMMANDS)) {
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'packshotlookdev')) V216_HUD_COMMANDS.push(_v230CmdPackshot);
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'productionfinance')) V216_HUD_COMMANDS.push(_v230CmdFinance);
      }
    }
    _v230RegisterCommands();

    function _v230ShowToast(msg, type) {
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

    function _v230DownloadBlob(content, mime, filename, toastMsg) {
      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      _v230ShowToast(toastMsg);
    }

    function _v230SvgEl(tag, attrs) {
      const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
      Object.keys(attrs || {}).forEach((k) => el.setAttribute(k, String(attrs[k])));
      return el;
    }

    function _v230CsvCell(val) {
      const s = String(val == null ? '' : val);
      return '"' + s.replace(/"/g, '""') + '"';
    }

    function _v230TrapFocus(modal, onEscape) {
      if (!modal || modal.dataset.v230FocusBound) return;
      modal.dataset.v230FocusBound = '1';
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

    window.filterV230PbrClass = function(shaderClass) {
      _v230ActivePbrFilter = String(shaderClass || 'all').toLowerCase();
      document.querySelectorAll('[data-v230-pbr-pill]').forEach((btn) => {
        const isMatch = btn.getAttribute('data-v230-pbr-pill') === _v230ActivePbrFilter;
        btn.classList.toggle('active', isMatch);
        btn.setAttribute('aria-pressed', isMatch ? 'true' : 'false');
      });
      let visibleCount = 0;
      document.querySelectorAll('#v230-pbr-materials-tbody tr[data-v230-pbr-class]').forEach((tr) => {
        const cls = tr.getAttribute('data-v230-pbr-class');
        const show = _v230ActivePbrFilter === 'all' || cls === _v230ActivePbrFilter;
        tr.style.display = show ? '' : 'none';
        if (show) visibleCount += 1;
      });
      const readout = document.getElementById('v230-packshot-readout');
      if (readout) {
        readout.textContent = 'PBR Filter: ' + _v230ActivePbrFilter.toUpperCase() + ' (' + visibleCount + ' shaders) · SC' + String(_v230ActivePlayheadScene).padStart(2, '0') + ' Active';
      }
    };

    window.selectV230PbrShader = function(shaderId) {
      _v230SelectedShaderId = String(shaderId || '');
      document.querySelectorAll('#v230-pbr-materials-tbody tr[data-v230-shader-id]').forEach((tr) => {
        const match = tr.getAttribute('data-v230-shader-id') === _v230SelectedShaderId;
        tr.classList.toggle('v230-row-active', match);
      });
      window.renderV230PackshotSvg(_v230ActivePlayheadScene);
      const mats = V230_PACKSHOT_STATE.pbr_materials || [];
      const found = mats.find((m) => m.shader_id === _v230SelectedShaderId) || mats[0];
      if (found) {
        const iorVal = found.ior != null ? Number(found.ior) : 1.5;
        const roughVal = found.roughness != null ? Number(found.roughness) : 0.2;
        _v230ShowToast('PBR Swatch: ' + found.material_name + ' (IOR ' + iorVal.toFixed(2) + ', R ' + roughVal.toFixed(2) + ')');
      }
    };

    window.renderV230PackshotSvg = function(activeSceneIdx) {
      const svg = document.getElementById('packshot-scale-pbr-svg');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const sIdx = Number(activeSceneIdx || _v230ActivePlayheadScene || 1);
      const scenes = V230_PACKSHOT_STATE.scene_metrics || [];
      const mats = V230_PACKSHOT_STATE.pbr_materials || [];
      const activeSc = scenes.find((s) => Number(s.scene_number) === sIdx) || scenes[0] || {};
      const activeMat = mats.find((m) => m.shader_id === _v230SelectedShaderId) || mats.find((m) => m.shader_id === activeSc.pbr_shader_id) || mats[0] || {};

      document.querySelectorAll('#v230-packshot-scenes-tbody tr[data-v230-pk-scene]').forEach((tr) => {
        tr.classList.toggle('v230-row-active', Number(tr.getAttribute('data-v230-pk-scene')) === sIdx);
      });

      const W = 920;
      const H = 280;
      svg.appendChild(_v230SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      // Panel 1: SKU Millimeter Scale Blueprint (Left)
      svg.appendChild(_v230SvgEl('rect', { x: 14, y: 14, width: 228, height: 230, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrL = _v230SvgEl('text', { x: 26, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 10, 'font-weight': 700 });
      hdrL.textContent = 'SKU SCALE BLUEPRINT (mm)';
      svg.appendChild(hdrL);

      const wMm = V230_PACKSHOT_STATE.width_mm != null ? Number(V230_PACKSHOT_STATE.width_mm) : 76.0;
      const hMm = V230_PACKSHOT_STATE.height_mm != null ? Number(V230_PACKSHOT_STATE.height_mm) : 158.0;
      const dMm = V230_PACKSHOT_STATE.depth_mm != null ? Number(V230_PACKSHOT_STATE.depth_mm) : 12.0;
      const maxDim = Math.max(wMm, hMm, 40);
      const boxW = Math.max(36, Math.min(96, (wMm / maxDim) * 106));
      const boxH = Math.max(44, Math.min(118, (hMm / maxDim) * 118));
      const bx = 112 - boxW * 0.5;
      const by = 122 - boxH * 0.5;

      // Orthographic silhouette + depth extrusion
      svg.appendChild(_v230SvgEl('rect', { x: (bx + 10).toFixed(1), y: (by - 8).toFixed(1), width: boxW.toFixed(1), height: boxH.toFixed(1), rx: 4, fill: 'rgba(56, 189, 248, 0.08)', stroke: '#475569', 'stroke-width': 1, 'stroke-dasharray': '3,2' }));
      svg.appendChild(_v230SvgEl('rect', { x: bx.toFixed(1), y: by.toFixed(1), width: boxW.toFixed(1), height: boxH.toFixed(1), rx: 4, fill: '#141722', stroke: '#38BDF8', 'stroke-width': 1.8 }));
      // Width caliper line
      svg.appendChild(_v230SvgEl('line', { x1: bx.toFixed(1), y1: (by + boxH + 14).toFixed(1), x2: (bx + boxW).toFixed(1), y2: (by + boxH + 14).toFixed(1), stroke: '#FACC15', 'stroke-width': 1.2 }));
      const wTxt = _v230SvgEl('text', { x: (bx + boxW * 0.5).toFixed(1), y: (by + boxH + 26).toFixed(1), fill: '#FACC15', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.6, 'font-weight': 700, 'text-anchor': 'middle' });
      wTxt.textContent = 'W: ' + wMm.toFixed(1) + ' mm';
      svg.appendChild(wTxt);
      // Height caliper line
      svg.appendChild(_v230SvgEl('line', { x1: (bx - 12).toFixed(1), y1: by.toFixed(1), x2: (bx - 12).toFixed(1), y2: (by + boxH).toFixed(1), stroke: '#10B981', 'stroke-width': 1.2 }));
      const hTxt = _v230SvgEl('text', { x: (bx - 18).toFixed(1), y: (by + boxH * 0.5 + 3).toFixed(1), fill: '#A7F3D0', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.2, 'font-weight': 700, 'text-anchor': 'end' });
      hTxt.textContent = hMm.toFixed(0) + 'mm';
      svg.appendChild(hTxt);

      const dTxt = _v230SvgEl('text', { x: 26, y: 222, fill: '#E2E8F0', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.5 });
      dTxt.textContent = String(V230_PACKSHOT_STATE.sku_code || 'SKU-01') + ' · Depth: ' + dMm.toFixed(1) + ' mm';
      svg.appendChild(dTxt);

      // Panel 2: 1080p OCR Legibility Threshold Line Across Scenes (Center)
      svg.appendChild(_v230SvgEl('rect', { x: 254, y: 14, width: 394, height: 230, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrC = _v230SvgEl('text', { x: 266, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 10, 'font-weight': 700 });
      hdrC.textContent = '1080p OCR LEGIBILITY ACROSS SCENES (18.0px GATE)';
      svg.appendChild(hdrC);

      const cx = 298;
      const cy = 52;
      const cw = 332;
      const ch = 152;
      const ocrMin = 10.0;
      const ocrMax = 36.0;
      const ocrToY = (pxVal) => cy + (1 - Math.max(0, Math.min(1, (pxVal - ocrMin) / (ocrMax - ocrMin)))) * ch;
      const gatePx = V230_PACKSHOT_STATE.ocr_threshold_px != null ? Number(V230_PACKSHOT_STATE.ocr_threshold_px) : 18.0;
      const gateY = ocrToY(gatePx);

      svg.appendChild(_v230SvgEl('rect', { x: cx, y: cy, width: cw, height: Math.max(2, gateY - cy).toFixed(1), fill: 'rgba(16, 185, 129, 0.08)' }));
      svg.appendChild(_v230SvgEl('rect', { x: cx, y: gateY.toFixed(1), width: cw, height: Math.max(2, (cy + ch) - gateY).toFixed(1), fill: 'rgba(239, 68, 68, 0.14)' }));
      svg.appendChild(_v230SvgEl('line', { x1: cx, y1: gateY.toFixed(1), x2: cx + cw, y2: gateY.toFixed(1), stroke: '#FACC15', 'stroke-width': 1.4, 'stroke-dasharray': '5,3' }));

      const gateLbl = _v230SvgEl('text', { x: cx + cw - 4, y: (gateY - 5).toFixed(1), fill: '#FACC15', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.2, 'font-weight': 700, 'text-anchor': 'end' });
      gateLbl.textContent = '18.0px 1080p OCR THRESHOLD';
      svg.appendChild(gateLbl);

      [36, 24, 18, 10].forEach((tick) => {
        const ty = ocrToY(tick);
        const tLbl = _v230SvgEl('text', { x: cx - 6, y: (ty + 3).toFixed(1), fill: '#94A3B8', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.2, 'text-anchor': 'end' });
        tLbl.textContent = tick + 'px';
        svg.appendChild(tLbl);
      });

      const nSc = Math.max(1, scenes.length);
      const barSpan = cw / nSc;
      const barW = Math.min(34, Math.max(14, barSpan * 0.48));
      scenes.forEach((sc, idx) => {
        const ocrV = sc.ocr_pixel_height_px != null ? Number(sc.ocr_pixel_height_px) : 20.0;
        const bxPos = cx + idx * barSpan + (barSpan - barW) * 0.5;
        const byTop = ocrToY(ocrV);
        const bh = Math.max(4, (cy + ch) - byTop);
        const isAct = Number(sc.scene_number) === sIdx;
        const ok = ocrV >= gatePx;
        svg.appendChild(_v230SvgEl('rect', {
          x: bxPos.toFixed(1),
          y: byTop.toFixed(1),
          width: barW.toFixed(1),
          height: bh.toFixed(1),
          rx: 3,
          fill: ok ? '#10B981' : '#EF4444',
          stroke: isAct ? '#FACC15' : '#0F172A',
          'stroke-width': isAct ? 2 : 1
        }));
        const vTxt = _v230SvgEl('text', { x: (bxPos + barW * 0.5).toFixed(1), y: (byTop - 4).toFixed(1), fill: isAct ? '#FACC15' : '#E2E8F0', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8, 'font-weight': 700, 'text-anchor': 'middle' });
        vTxt.textContent = ocrV.toFixed(1);
        svg.appendChild(vTxt);
        const sLbl = _v230SvgEl('text', { x: (bxPos + barW * 0.5).toFixed(1), y: cy + ch + 15, fill: isAct ? '#FACC15' : '#CBD5E1', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.5, 'font-weight': isAct ? 700 : 400, 'text-anchor': 'middle' });
        sLbl.textContent = 'SC' + String(sc.scene_number).padStart(2, '0');
        svg.appendChild(sLbl);
      });

      // Panel 3: PBR Material Shader IOR / Roughness / Metallic Sphere Swatch (Right)
      svg.appendChild(_v230SvgEl('rect', { x: 660, y: 14, width: 246, height: 230, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrR = _v230SvgEl('text', { x: 672, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 10, 'font-weight': 700 });
      hdrR.textContent = 'PBR SHADER SPHERE SWATCH';
      svg.appendChild(hdrR);

      const defs = _v230SvgEl('defs', {});
      const gradId = 'v230PbrSphereGrad';
      const rough = Math.max(0.03, Math.min(1.0, Number(activeMat.roughness != null ? activeMat.roughness : 0.25)));
      const metal = Math.max(0.0, Math.min(1.0, Number(activeMat.metallic != null ? activeMat.metallic : 0.15)));
      const ior = Number(activeMat.ior != null ? activeMat.ior : 1.52);
      const rawBaseCol = String(activeMat.swatch_hex || '').trim();
      const rawSpecCol = String(activeMat.specular_tint_hex || '').trim();
      const baseCol = /^#[0-9a-fA-F]{3,8}$/.test(rawBaseCol) ? rawBaseCol : '#94a3b8';
      const specCol = /^#[0-9a-fA-F]{3,8}$/.test(rawSpecCol) ? rawSpecCol : '#F8FAFC';

      const radGrad = _v230SvgEl('radialGradient', { id: gradId, cx: '34%', cy: '30%', r: '68%', fx: '30%', fy: '26%' });
      radGrad.appendChild(_v230SvgEl('stop', { offset: '0%', 'stop-color': specCol, 'stop-opacity': (1.0 - rough * 0.45).toFixed(2) }));
      radGrad.appendChild(_v230SvgEl('stop', { offset: (18 + rough * 35).toFixed(0) + '%', 'stop-color': baseCol, 'stop-opacity': '1' }));
      radGrad.appendChild(_v230SvgEl('stop', { offset: '100%', 'stop-color': '#05070B', 'stop-opacity': '1' }));
      defs.appendChild(radGrad);
      svg.appendChild(defs);

      const sphCx = 783;
      const sphCy = 108;
      svg.appendChild(_v230SvgEl('circle', { cx: sphCx, cy: sphCy, r: 52, fill: 'url(#' + gradId + ')', stroke: metal >= 0.5 ? '#FACC15' : '#38BDF8', 'stroke-width': 1.6 }));
      // Fresnel clearcoat ring
      svg.appendChild(_v230SvgEl('circle', { cx: sphCx, cy: sphCy, r: 48, fill: 'none', stroke: specCol, 'stroke-opacity': (0.15 + metal * 0.35).toFixed(2), 'stroke-width': 1.2 }));

      const matTitle = _v230SvgEl('text', { x: 672, y: 182, fill: '#FACC15', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9.2, 'font-weight': 700 });
      matTitle.textContent = String(activeMat.shader_id || 'PBR-HERO') + ' · ' + String(activeMat.material_name || '').slice(0, 18);
      svg.appendChild(matTitle);

      const matVals = _v230SvgEl('text', { x: 672, y: 200, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9 });
      matVals.textContent = 'IOR ' + ior.toFixed(2) + ' · Rough ' + rough.toFixed(2) + ' · Metal ' + metal.toFixed(2);
      svg.appendChild(matVals);

      const scReframe = activeSc.reframe_containment_pct != null ? Number(activeSc.reframe_containment_pct) : (activeSc.hero_screen_coverage_pct != null ? Number(activeSc.hero_screen_coverage_pct) : 24.0);
      const scDrift = activeSc.scale_drift_pct != null ? Number(activeSc.scale_drift_pct) : (activeSc.specular_highlight_clip_pct != null ? Number(activeSc.specular_highlight_clip_pct) : 0);
      const matSc = _v230SvgEl('text', { x: 672, y: 218, fill: '#A7F3D0', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.6 });
      matSc.textContent = 'SC' + String(sIdx).padStart(2, '0') + ' Reframe: ' + scReframe.toFixed(1) + '% · Scale Drift: ' + scDrift.toFixed(1) + '%';
      svg.appendChild(matSc);

      const leg = _v230SvgEl('text', { x: 16, y: 266, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9 });
      leg.textContent = 'Green Bar ≥18.0px 1080p OCR Legible · Red Bar <18.0px Macro Reframe Required · Gold Outline: Active Playhead SC' + String(sIdx).padStart(2, '0');
      svg.appendChild(leg);
    };

    window.syncV230PackshotPlayhead = function(sceneIdx) {
      const sIdx = Number(sceneIdx || _v230ActivePlayheadScene || 1);
      const scenes = V230_PACKSHOT_STATE.scene_metrics || [];
      const activeSc = scenes.find((s) => Number(s.scene_number) === sIdx) || scenes[0];
      if (activeSc && activeSc.pbr_shader_id) _v230SelectedShaderId = activeSc.pbr_shader_id;
      window.renderV230PackshotSvg(sIdx);
      const readout = document.getElementById('v230-packshot-readout');
      if (readout && activeSc) {
        const activeOcr = activeSc.ocr_pixel_height_px != null ? Number(activeSc.ocr_pixel_height_px) : 20.0;
        readout.textContent = 'SC' + String(sIdx).padStart(2, '0') + ' Active · 1080p OCR ' + activeOcr.toFixed(1) + 'px · Shader ' + String(activeSc.pbr_shader_id || '') + ' · ' + String(activeSc.verdict || 'locked').toUpperCase();
      }
    };

    window.toggleV230PackshotLookdevHUD = function(forceOpen) {
      const modal = document.getElementById('modal-product-packshot');
      const btn = document.getElementById('btn-packshot-lookdev-animatic');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v230PackshotLookdevOpen;
      if (!shouldOpen && !v230PackshotLookdevOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('packshotlookdev');
        if (v230ProductionFinanceOpen) window.toggleV230ProductionFinanceHUD(false);
      }
      v230PackshotLookdevOpen = shouldOpen;
      window.v230PackshotLookdevOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      modal.classList.toggle('open', shouldOpen);
      modal.setAttribute('aria-hidden', shouldOpen ? 'false' : 'true');
      if (shouldOpen) {
        lastV230PackshotOpener = openerEl;
        modal.style.display = 'flex';
        window.syncV230PackshotPlayhead(_v230ActivePlayheadScene);
        const closeBtn = document.getElementById('v230PackshotLookdevCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v230ShowToast('📦 Product Packshot Scale, OCR & PBR LookDev HUD: ACTIVE [F2]');
      } else {
        modal.style.display = 'none';
        if (lastV230PackshotOpener && typeof lastV230PackshotOpener.focus === 'function') lastV230PackshotOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.downloadV230PackshotCsv = function() {
      const rows = [['Scene_Number', 'Scene_Title', 'OCR_Pixel_Height_px', 'OCR_Threshold_px', 'OCR_Legible', 'Reframe_Containment_Pct', 'Scale_Drift_Pct', 'PBR_Shader_ID', 'Verdict', 'Notes']];
      (V230_PACKSHOT_STATE.scene_metrics || []).forEach((s) => {
        const ocrPx = s.ocr_pixel_height_px != null ? Number(s.ocr_pixel_height_px) : 20.0;
        const thrPx = s.ocr_min_threshold_px != null ? Number(s.ocr_min_threshold_px) : 18.0;
        const reframePct = s.reframe_containment_pct != null ? Number(s.reframe_containment_pct) : (s.hero_screen_coverage_pct != null ? Number(s.hero_screen_coverage_pct) : 24.0);
        const driftPct = s.scale_drift_pct != null ? Number(s.scale_drift_pct) : (s.specular_highlight_clip_pct != null ? Number(s.specular_highlight_clip_pct) : 0);
        rows.push([
          s.scene_number != null ? s.scene_number : 1,
          s.scene_title || '',
          ocrPx,
          thrPx,
          Boolean(s.ocr_legible),
          reframePct,
          driftPct,
          s.pbr_shader_id || '',
          s.verdict || 'locked',
          s.notes || ''
        ]);
      });
      _v230DownloadBlob(
        rows.map((r) => r.map(_v230CsvCell).join(',')).join('\\n') + '\\n',
        'text/csv;charset=utf-8;',
        'packshot_ocr_pbr_report.csv',
        'Downloaded packshot_ocr_pbr_report.csv'
      );
    };

    window.downloadV230PackshotJson = function() {
      _v230DownloadBlob(
        JSON.stringify(V230_PACKSHOT_STATE, null, 2) + '\\n',
        'application/json;charset=utf-8;',
        'packshot_lookdev_manifest.json',
        'Downloaded packshot_lookdev_manifest.json'
      );
    };

    window.filterV230PoStatus = function(statusKey) {
      _v230ActivePoFilter = String(statusKey || 'all').toLowerCase();
      document.querySelectorAll('[data-v230-po-pill]').forEach((btn) => {
        const isMatch = btn.getAttribute('data-v230-po-pill') === _v230ActivePoFilter;
        btn.classList.toggle('active', isMatch);
        btn.setAttribute('aria-pressed', isMatch ? 'true' : 'false');
      });
      let visibleCount = 0;
      document.querySelectorAll('#v230-po-ledger-tbody tr[data-v230-po-status]').forEach((tr) => {
        const st = tr.getAttribute('data-v230-po-status');
        const show = _v230ActivePoFilter === 'all' || st === _v230ActivePoFilter;
        tr.style.display = show ? '' : 'none';
        if (show) visibleCount += 1;
      });
      const readout = document.getElementById('v230-finance-readout');
      if (readout) {
        readout.textContent = 'PO Filter: ' + _v230ActivePoFilter.toUpperCase() + ' (' + visibleCount + ' POs) · SC' + String(_v230ActivePlayheadScene).padStart(2, '0') + ' Active';
      }
    };

    window.renderV230FinanceSvg = function(activeSceneIdx) {
      const svg = document.getElementById('finance-cashflow-rebate-svg');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const sIdx = Number(activeSceneIdx || _v230ActivePlayheadScene || 1);
      const phases = V230_FINANCE_STATE.cashflow_phases || [];
      const rw = V230_FINANCE_STATE.rebate_waterfall || {};
      const sceneAllocs = V230_FINANCE_STATE.scene_allocations || [];
      const activeSc = sceneAllocs.find((s) => Number(s.scene_number) === sIdx) || sceneAllocs[0] || {};

      document.querySelectorAll('#v230-finance-scenes-tbody tr[data-v230-fin-scene]').forEach((tr) => {
        tr.classList.toggle('v230-row-active', Number(tr.getAttribute('data-v230-fin-scene')) === sIdx);
      });

      const W = 920;
      const H = 280;
      svg.appendChild(_v230SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      // Left Panel: 50/25/25 Stepped Inflow vs PO Encumbrance Curve
      svg.appendChild(_v230SvgEl('rect', { x: 14, y: 14, width: 512, height: 230, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrL = _v230SvgEl('text', { x: 26, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 10, 'font-weight': 700 });
      hdrL.textContent = '50/25/25 STEPPED CLIENT INFLOW VS PO ENCUMBRANCE CURVE';
      svg.appendChild(hdrL);

      const cx = 76;
      const cy = 50;
      const cw = 424;
      const ch = 148;
      const grossB = Math.max(1, Number(V230_FINANCE_STATE.gross_budget_usd || 185000));
      const usdToY = (u) => cy + (1 - Math.max(0, Math.min(1.05, u / grossB))) * ch;

      [1.0, 0.75, 0.50, 0.25, 0.0].forEach((frac) => {
        const ty = cy + (1 - frac) * ch;
        svg.appendChild(_v230SvgEl('line', { x1: cx, y1: ty.toFixed(1), x2: cx + cw, y2: ty.toFixed(1), stroke: '#1E293B', 'stroke-width': 1 }));
        const tLbl = _v230SvgEl('text', { x: cx - 6, y: (ty + 3).toFixed(1), fill: '#94A3B8', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.2, 'text-anchor': 'end' });
        tLbl.textContent = '$' + Math.round((grossB * frac) / 1000) + 'k';
        svg.appendChild(tLbl);
      });

      const nPh = Math.max(1, phases.length);
      const stepCoords = [];
      const poCoords = [];
      phases.forEach((ph, idx) => {
        const px = nPh === 1 ? cx + cw * 0.5 : cx + 22 + (idx / (nPh - 1)) * (cw - 44);
        const inY = usdToY(Number(ph.cumulative_inflow_usd || 0));
        const poY = usdToY(Number(ph.cumulative_po_usd || 0));
        if (idx > 0 && stepCoords.length) {
          stepCoords.push({ x: px, y: stepCoords[stepCoords.length - 1].y });
        }
        stepCoords.push({ x: px, y: inY, ph: ph });
        poCoords.push({ x: px, y: poY, ph: ph });
      });

      if (stepCoords.length > 1) {
        svg.appendChild(_v230SvgEl('polyline', {
          fill: 'none',
          stroke: '#10B981',
          'stroke-width': 2.5,
          points: stepCoords.map((p) => p.x.toFixed(1) + ',' + p.y.toFixed(1)).join(' ')
        }));
      }
      if (poCoords.length > 1) {
        svg.appendChild(_v230SvgEl('polyline', {
          fill: 'none',
          stroke: '#F59E0B',
          'stroke-width': 2.2,
          'stroke-dasharray': '5,3',
          points: poCoords.map((p) => p.x.toFixed(1) + ',' + p.y.toFixed(1)).join(' ')
        }));
      }

      const activePhIdx = Math.min(nPh - 1, Math.max(0, (sIdx - 1) % nPh));
      poCoords.forEach((pt, idx) => {
        const inPt = stepCoords.find((sp) => sp.ph === pt.ph) || pt;
        const isAct = idx === activePhIdx;
        if (isAct) {
          svg.appendChild(_v230SvgEl('line', { x1: pt.x.toFixed(1), y1: cy, x2: pt.x.toFixed(1), y2: cy + ch, stroke: '#FACC15', 'stroke-width': 1.4, 'stroke-dasharray': '3,2' }));
        }
        svg.appendChild(_v230SvgEl('circle', { cx: inPt.x.toFixed(1), cy: inPt.y.toFixed(1), r: 4.5, fill: '#10B981', stroke: '#F8FAFC', 'stroke-width': 1 }));
        svg.appendChild(_v230SvgEl('circle', { cx: pt.x.toFixed(1), cy: pt.y.toFixed(1), r: 4.5, fill: '#F59E0B', stroke: '#F8FAFC', 'stroke-width': 1 }));
        const xLbl = _v230SvgEl('text', { x: pt.x.toFixed(1), y: cy + ch + 16, fill: isAct ? '#FACC15' : '#CBD5E1', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.2, 'font-weight': isAct ? 700 : 400, 'text-anchor': 'middle' });
        xLbl.textContent = String((pt.ph && pt.ph.phase_label) || ('PH-' + (idx + 1))).slice(0, 12);
        svg.appendChild(xLbl);
      });

      // Right Panel: Net Film Tax-Incentive Rebate Waterfall Bar
      svg.appendChild(_v230SvgEl('rect', { x: 540, y: 14, width: 366, height: 230, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrR = _v230SvgEl('text', { x: 554, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 10, 'font-weight': 700 });
      hdrR.textContent = 'TAX-INCENTIVE REBATE WATERFALL';
      svg.appendChild(hdrR);

      const qualS = rw.qualified_spend_usd != null ? Number(rw.qualified_spend_usd) : grossB * 0.88;
      const grossR = rw.gross_rebate_usd != null ? Number(rw.gross_rebate_usd) : qualS * 0.30;
      const feeR = rw.audit_brokerage_fee_usd != null ? Number(rw.audit_brokerage_fee_usd) : grossR * 0.08;
      const netR = rw.net_rebate_usd != null ? Number(rw.net_rebate_usd) : Math.max(0, grossR - feeR);
      const netOop = rw.net_out_of_pocket_usd != null ? Number(rw.net_out_of_pocket_usd) : Math.max(0, grossB - netR);

      const wfRows = [
        { label: 'Gross Budget', val: grossB, col: '#38BDF8' },
        { label: 'Qualified Spend', val: qualS, col: '#0EA5E9' },
        { label: 'Gross Tax Credit', val: grossR, col: '#10B981' },
        { label: 'Audit / Broker Fee', val: -feeR, col: '#EF4444' },
        { label: 'Net Cash Rebate', val: netR, col: '#34D399' },
        { label: 'Net Out-of-Pocket', val: netOop, col: '#FACC15' }
      ];
      const maxBarW = 185;
      wfRows.forEach((row, idx) => {
        const y0 = 50 + idx * 28;
        const lbl = _v230SvgEl('text', { x: 554, y: y0 + 13, fill: '#E2E8F0', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.4, 'font-weight': 700 });
        lbl.textContent = row.label;
        svg.appendChild(lbl);
        const bx = 674;
        svg.appendChild(_v230SvgEl('rect', { x: bx, y: y0 + 3, width: maxBarW, height: 12, rx: 3, fill: '#1E293B' }));
        const frac = Math.abs(row.val) === 0 ? 0 : Math.min(1, Math.max(0.04, Math.abs(row.val) / grossB));
        svg.appendChild(_v230SvgEl('rect', { x: bx, y: y0 + 3, width: (frac * maxBarW).toFixed(1), height: 12, rx: 3, fill: row.col }));
        const vLbl = _v230SvgEl('text', { x: bx + maxBarW + 6, y: y0 + 13, fill: row.val < 0 ? '#FECACA' : '#F8FAFC', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.2, 'font-weight': 700 });
        vLbl.textContent = (row.val < 0 ? '-$' : '$') + Math.round(Math.abs(row.val)).toLocaleString();
        svg.appendChild(vLbl);
      });

      const leg = _v230SvgEl('text', { x: 16, y: 266, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9 });
      const activeAlloc = activeSc.allocated_cost_usd != null ? Number(activeSc.allocated_cost_usd) : 0;
      leg.textContent = 'Green Step: 50/25/25 Client Cash Inflow · Amber Dash: PO Encumbrance · SC' + String(sIdx).padStart(2, '0') + ' Alloc: $' + Math.round(activeAlloc).toLocaleString();
      svg.appendChild(leg);
    };

    window.syncV230FinancePlayhead = function(sceneIdx) {
      const sIdx = Number(sceneIdx || _v230ActivePlayheadScene || 1);
      const sceneAllocs = V230_FINANCE_STATE.scene_allocations || [];
      const activeSc = sceneAllocs.find((s) => Number(s.scene_number) === sIdx) || sceneAllocs[0];
      window.renderV230FinanceSvg(sIdx);
      const readout = document.getElementById('v230-finance-readout');
      if (readout && activeSc) {
        const scCost = activeSc.allocated_cost_usd != null ? Number(activeSc.allocated_cost_usd) : 0;
        const scReb = activeSc.estimated_rebate_usd != null ? Number(activeSc.estimated_rebate_usd) : 0;
        readout.textContent = 'SC' + String(sIdx).padStart(2, '0') + ' Active · Phase ' + String(activeSc.milestone_phase || '') + ' · Cost $' + scCost.toLocaleString() + ' · Rebate Est $' + scReb.toLocaleString();
      }
    };

    window.toggleV230ProductionFinanceHUD = function(forceOpen) {
      const modal = document.getElementById('modal-production-finance');
      const btn = document.getElementById('btn-production-finance-animatic');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v230ProductionFinanceOpen;
      if (!shouldOpen && !v230ProductionFinanceOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('productionfinance');
        if (v230PackshotLookdevOpen) window.toggleV230PackshotLookdevHUD(false);
      }
      v230ProductionFinanceOpen = shouldOpen;
      window.v230ProductionFinanceOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      modal.classList.toggle('open', shouldOpen);
      modal.setAttribute('aria-hidden', shouldOpen ? 'false' : 'true');
      if (shouldOpen) {
        lastV230FinanceOpener = openerEl;
        modal.style.display = 'flex';
        window.syncV230FinancePlayhead(_v230ActivePlayheadScene);
        const closeBtn = document.getElementById('v230ProductionFinanceCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v230ShowToast('💰 Production Finance, 50/25/25 Cashflow & Tax Rebate HUD: ACTIVE [F4]');
      } else {
        modal.style.display = 'none';
        if (lastV230FinanceOpener && typeof lastV230FinanceOpener.focus === 'function') lastV230FinanceOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.downloadV230FinanceCashflowCsv = function() {
      const pos = V230_FINANCE_STATE.po_items || [];
      const filtered = pos.filter((p) => _v230ActivePoFilter === 'all' || String(p.status || '').toLowerCase() === _v230ActivePoFilter);
      const rows = [['PO_ID', 'Vendor', 'Department', 'Milestone', 'Amount_USD', 'Rebate_Eligible', 'Status']];
      filtered.forEach((p) => {
        rows.push([
          p.po_id || '',
          p.vendor || '',
          p.department || '',
          p.milestone || '',
          p.amount_usd != null ? Number(p.amount_usd) : 0,
          Boolean(p.qualified_rebate),
          p.status || 'committed'
        ]);
      });
      _v230DownloadBlob(
        rows.map((r) => r.map(_v230CsvCell).join(',')).join('\\n') + '\\n',
        'text/csv;charset=utf-8;',
        'production_cashflow_po_ledger.csv',
        'Downloaded production_cashflow_po_ledger.csv'
      );
    };

    window.downloadV230TaxRebateMd = function() {
      const st = V230_FINANCE_STATE;
      const rw = st.rebate_waterfall || {};
      const grossMd = rw.gross_spend_usd != null ? Number(rw.gross_spend_usd) : (st.gross_budget_usd != null ? Number(st.gross_budget_usd) : 0);
      const qualMd = rw.qualified_spend_usd != null ? Number(rw.qualified_spend_usd) : 0;
      const grossRebMd = rw.gross_rebate_usd != null ? Number(rw.gross_rebate_usd) : 0;
      const feeMd = rw.audit_brokerage_fee_usd != null ? Number(rw.audit_brokerage_fee_usd) : 0;
      const netRebMd = rw.net_rebate_usd != null ? Number(rw.net_rebate_usd) : 0;
      const netOopMd = rw.net_out_of_pocket_usd != null ? Number(rw.net_out_of_pocket_usd) : 0;
      const lines = [
        '# Film Tax-Incentive Rebate Waterfall & 50/25/25 Cashflow: ' + (st.project_title || 'Omni Production'),
        '',
        '- **Payment Schedule**: `' + (st.payment_schedule || '50 / 25 / 25') + '`',
        '- **Rebate Jurisdiction**: `' + (st.rebate_jurisdiction || 'Film Tax Credit') + '`',
        '- **Gross Budget**: `$' + grossMd.toLocaleString() + '`',
        '- **Qualified Spend**: `$' + qualMd.toLocaleString() + '`',
        '- **Gross Tax Credit**: `$' + grossRebMd.toLocaleString() + '`',
        '- **Audit / Brokerage Fee**: `-$' + feeMd.toLocaleString() + '`',
        '- **Net Cash Rebate**: `$' + netRebMd.toLocaleString() + '`',
        '- **Net Out-of-Pocket Cost**: `$' + netOopMd.toLocaleString() + '`',
        '',
        '| Phase | Milestone | Cumulative Inflow (USD) | Cumulative PO (USD) | Net Cash (USD) |',
        '|---|---|---|---|---|'
      ];
      (st.cashflow_phases || []).forEach((ph) => {
        lines.push('| ' + (ph.phase_label || '') + ' | ' + (ph.milestone_tag || '') + ' | $' + Number(ph.cumulative_inflow_usd || 0).toLocaleString() + ' | $' + Number(ph.cumulative_po_usd || 0).toLocaleString() + ' | $' + Number(ph.net_cash_usd || 0).toLocaleString() + ' |');
      });
      _v230DownloadBlob(
        lines.join('\\n') + '\\n',
        'text/markdown;charset=utf-8;',
        'tax_incentive_rebate_waterfall.md',
        'Downloaded tax_incentive_rebate_waterfall.md'
      );
    };

    function _syncV230DeptBadges() {
      if (typeof window.updateDeptStatusBadge !== 'function') return;
      const pkVerdict = String(V230_PACKSHOT_STATE.overall_verdict || 'locked').toLowerCase();
      if (pkVerdict === 'retake_required') {
        window.updateDeptStatusBadge('color', 'hold', 'HOLD');
      } else if (pkVerdict === 'adjust_framing') {
        window.updateDeptStatusBadge('color', 'warn', 'WARN');
      }
      const cashHealthy = Boolean(V230_FINANCE_STATE.cashflow_healthy !== false);
      const disputedCnt = Number(V230_FINANCE_STATE.disputed_po_count || 0);
      if (!cashHealthy || disputedCnt > 0) {
        window.updateDeptStatusBadge('prep', 'hold', 'HOLD');
      }
    }

    window.initV230HUDs = function() {
      if (_v230Initialized) return;
      _v230Initialized = true;
      const pkModal = document.getElementById('modal-product-packshot');
      const finModal = document.getElementById('modal-production-finance');
      _v230TrapFocus(pkModal, () => toggleV230PackshotLookdevHUD(false));
      _v230TrapFocus(finModal, () => toggleV230ProductionFinanceHUD(false));
      if (pkModal) {
        pkModal.addEventListener('click', (e) => {
          if (e.target === pkModal) toggleV230PackshotLookdevHUD(false);
        });
      }
      if (finModal) {
        finModal.addEventListener('click', (e) => {
          if (e.target === finModal) toggleV230ProductionFinanceHUD(false);
        });
      }
      _v230RegisterCommands();
      if (typeof window.registerHudModal === 'function') {
        window.registerHudModal({
          id: 'packshotlookdev',
          open: () => window.toggleV230PackshotLookdevHUD(true),
          close: () => window.toggleV230PackshotLookdevHUD(false),
          isOpen: () => Boolean(window.v230PackshotLookdevOpen),
          toggleFn: window.toggleV230PackshotLookdevHUD,
          closeFn: () => window.toggleV230PackshotLookdevHUD(false),
          isOpenFn: () => Boolean(window.v230PackshotLookdevOpen)
        });
        window.registerHudModal({
          id: 'productionfinance',
          open: () => window.toggleV230ProductionFinanceHUD(true),
          close: () => window.toggleV230ProductionFinanceHUD(false),
          isOpen: () => Boolean(window.v230ProductionFinanceOpen),
          toggleFn: window.toggleV230ProductionFinanceHUD,
          closeFn: () => window.toggleV230ProductionFinanceHUD(false),
          isOpenFn: () => Boolean(window.v230ProductionFinanceOpen)
        });
      }
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = Number(evt && typeof evt === 'object' ? evt.sceneIndex : evt);
        if (sIdx && !Number.isNaN(sIdx)) _v230ActivePlayheadScene = sIdx;
        if (window.v230PackshotLookdevOpen) {
          window.syncV230PackshotPlayhead(_v230ActivePlayheadScene);
        }
        if (window.v230ProductionFinanceOpen) {
          window.syncV230FinancePlayhead(_v230ActivePlayheadScene);
        }
      });
      window.renderV230PackshotSvg(1);
      window.renderV230FinanceSvg(1);
      _syncV230DeptBadges();
    };

    document.addEventListener('DOMContentLoaded', () => {
      if (typeof initV230HUDs === 'function') initV230HUDs();
    });
    """

    return (
        js_template
        .replace("__PACKSHOT_JSON__", packshot_json)
        .replace("__FINANCE_JSON__", finance_json)
    )


def build_v230_hud_bundle(
    bible: Any,
    scenes_payload: Any = None,
    output_dir: Optional[Any] = None,
) -> Dict[str, str]:
    """Builds Dark-Room Cinema HUD bundle returning css, html, js, buttons, modals_html, scripts_html, and individual buttons."""
    _ = output_dir
    packshot_state = synthesize_v230_packshot_lookdev_state(bible, scenes_payload=scenes_payload)
    finance_state = synthesize_v230_production_finance_state(bible, scenes_payload=scenes_payload)

    btn_packshot_lookdev = (
        '            <button type="button" class="btn-dit-lut" id="btn-packshot-lookdev-animatic" '
        'onclick="toggleV230PackshotLookdevHUD()" '
        'aria-label="Product Packshot Scale, 1080p OCR Legibility and PBR LookDev HUD [F2]" '
        'aria-expanded="false" aria-controls="modal-product-packshot" '
        'title="Product Packshot Scale, OCR &amp; PBR LookDev (F2)">\n'
        '              📦 Packshot LookDev [F2]\n'
        '            </button>'
    )
    btn_production_finance = (
        '            <button type="button" class="btn-dit-lut" id="btn-production-finance-animatic" '
        'onclick="toggleV230ProductionFinanceHUD()" '
        'aria-label="Production Finance, 50/25/25 Cashflow and Tax-Incentive Rebate HUD [F4]" '
        'aria-expanded="false" aria-controls="modal-production-finance" '
        'title="Production Finance, Cashflow &amp; Rebate (F4)">\n'
        '              💰 Finance &amp; Rebate [F4]\n'
        '            </button>'
    )

    modals_html = build_v230_hud_html(
        bible,
        scenes_data=scenes_payload,
        packshot_state=packshot_state,
        finance_state=finance_state,
    )
    scripts_html = build_v230_hud_js(
        bible,
        scenes_data=scenes_payload,
        packshot_state=packshot_state,
        finance_state=finance_state,
    )

    return {
        "css": build_v230_hud_css(),
        "html": modals_html,
        "js": scripts_html,
        "buttons": btn_packshot_lookdev + "\n" + btn_production_finance,
        "modals_html": modals_html,
        "scripts_html": scripts_html,
        "btn_packshot_lookdev": btn_packshot_lookdev,
        "btn_production_finance": btn_production_finance,
    }


__all__ = [
    "synthesize_v230_packshot_lookdev_state",
    "synthesize_v230_production_finance_state",
    "build_v230_hud_css",
    "build_v230_hud_html",
    "build_v230_hud_js",
    "build_v230_hud_bundle",
]
