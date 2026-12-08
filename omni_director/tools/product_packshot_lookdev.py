"""Hero Product / SKU Packshot Geometry Lock, Label OCR Legibility & PBR Material Look-Dev Engine (PM-FEAT-059).

Pure-Python deterministic optics and look-dev engine synthesizing:
- CAD SKU dimensional envelopes & Nano Banana hero anchor bindings (`<image_2>`).
- Pinhole/sensor projection math for 1080p label height in pixels from focal length, camera
  distance, sensor vertical aperture, and oblique angle zone foreshortening.
- Cross-scene scale drift % tracking linked to OpenUSD stage prim scales and optical squeeze.
- 9:16 / 4:5 reframe containment checks against `master_reframe_manifest` safe zones.
- Calibrated PBR surface shaders (Schlick Fresnel F0, IOR, roughness, metallic, clearcoat, SSS)
  and valid Wavefront `.mtl` export.
"""

from __future__ import annotations

import csv
import hashlib
import io
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    LabelLegibilityStatusEnum,
    MasterProductPackshotManifest,
    MasterProductionBible,
    PackshotAngleZoneEnum,
    PackshotSurfaceShaderEnum,
    PbrMaterialShaderSpec,
    ScenePackshotLockSpec,
    ScenePromptSpec,
    SensorFormat,
    SkuDimensionsSpec,
)
from omni_director.tools.optical_lens import get_sensor_dimensions

FRAME_WIDTH_PX_1080P: float = 1920.0
FRAME_HEIGHT_PX_1080P: float = 1080.0
DEFAULT_MIN_LABEL_PX_1080P: float = 18.0
MAX_SCALE_DRIFT_TOLERANCE_PCT: float = 5.0

_ANGLE_FORESHORTENING: Dict[PackshotAngleZoneEnum, float] = {
    PackshotAngleZoneEnum.FRONT_ORTHO_LABEL: 1.00,
    PackshotAngleZoneEnum.THREE_QUARTER_HERO: 0.9063,  # cos(25 deg)
    PackshotAngleZoneEnum.MACRO_TEXTURE_DETAIL: 1.00,
    PackshotAngleZoneEnum.SILHOUETTE_RIM: 0.8192,  # cos(35 deg)
}

_ANGLE_DRIFT_BASE_PCT: Dict[PackshotAngleZoneEnum, float] = {
    PackshotAngleZoneEnum.FRONT_ORTHO_LABEL: 0.45,
    PackshotAngleZoneEnum.THREE_QUARTER_HERO: 1.35,
    PackshotAngleZoneEnum.MACRO_TEXTURE_DETAIL: 1.80,
    PackshotAngleZoneEnum.SILHOUETTE_RIM: 2.25,
}

# Physically-based material look-dev presets calibrated for 2026 commercial product rendering
_SHADER_PHYSICS_PRESETS: Dict[PackshotSurfaceShaderEnum, Dict[str, Any]] = {
    PackshotSurfaceShaderEnum.ANODIZED_ALUMINUM: {
        "metallic": 0.92,
        "roughness": 0.28,
        "ior": 1.45,
        "clearcoat": 0.15,
        "subsurface_radius_mm": 0.0,
        "default_hex": "#8B939C",
        "dissolve": 1.0,
    },
    PackshotSurfaceShaderEnum.BOROSILICATE_GLASS: {
        "metallic": 0.0,
        "roughness": 0.04,
        "ior": 1.47,
        "clearcoat": 0.85,
        "subsurface_radius_mm": 1.2,
        "default_hex": "#E6F2F5",
        "dissolve": 0.72,
    },
    PackshotSurfaceShaderEnum.MATTE_CERAMIC: {
        "metallic": 0.0,
        "roughness": 0.68,
        "ior": 1.52,
        "clearcoat": 0.05,
        "subsurface_radius_mm": 0.4,
        "default_hex": "#EDE8DF",
        "dissolve": 1.0,
    },
    PackshotSurfaceShaderEnum.BRUSHED_TITANIUM: {
        "metallic": 0.95,
        "roughness": 0.34,
        "ior": 1.54,
        "clearcoat": 0.10,
        "subsurface_radius_mm": 0.0,
        "default_hex": "#7D8287",
        "dissolve": 1.0,
    },
    PackshotSurfaceShaderEnum.GLOSS_LACQUER: {
        "metallic": 0.0,
        "roughness": 0.08,
        "ior": 1.55,
        "clearcoat": 0.95,
        "subsurface_radius_mm": 0.2,
        "default_hex": "#1B1E24",
        "dissolve": 1.0,
    },
    PackshotSurfaceShaderEnum.SATIN_TEXTILE: {
        "metallic": 0.0,
        "roughness": 0.58,
        "ior": 1.42,
        "clearcoat": 0.0,
        "subsurface_radius_mm": 0.6,
        "default_hex": "#2E3540",
        "dissolve": 1.0,
    },
    PackshotSurfaceShaderEnum.CARBON_WEAVE: {
        "metallic": 0.15,
        "roughness": 0.26,
        "ior": 1.50,
        "clearcoat": 0.75,
        "subsurface_radius_mm": 0.0,
        "default_hex": "#1F2226",
        "dissolve": 1.0,
    },
    PackshotSurfaceShaderEnum.TRANSLUCENT_AMBER: {
        "metallic": 0.0,
        "roughness": 0.09,
        "ior": 1.51,
        "clearcoat": 0.70,
        "subsurface_radius_mm": 3.5,
        "default_hex": "#C87D2B",
        "dissolve": 0.84,
    },
}

_FALLBACK_DOMAIN_PACKSHOT_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "sku_catalog": [
            {
                "sku_id": "SKU-AUTO-01",
                "product_name": "Carbon-Ceramic Aero Crest & Chassis Emblem",
                "width_mm": 210.0,
                "height_mm": 88.0,
                "depth_mm": 34.0,
                "label_zone_width_mm": 148.0,
                "label_zone_height_mm": 54.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
            {
                "sku_id": "SKU-AUTO-02",
                "product_name": "Forged Titanium Caliper & Actuator Housing",
                "width_mm": 265.0,
                "height_mm": 130.0,
                "depth_mm": 115.0,
                "label_zone_width_mm": 120.0,
                "label_zone_height_mm": 46.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
        ],
        "shader_presets": [
            (PackshotSurfaceShaderEnum.GLOSS_LACQUER, "#14181F"),
            (PackshotSurfaceShaderEnum.CARBON_WEAVE, "#22252A"),
            (PackshotSurfaceShaderEnum.BRUSHED_TITANIUM, "#8A9096"),
        ],
        "camera_distance_m": 1.65,
        "focal_length_mm": 35.0,
        "specular_kelvin": 5600,
    },
    "culinary_asmr": {
        "sku_catalog": [
            {
                "sku_id": "SKU-CUL-01",
                "product_name": "Ceremonial Stoneware Matcha Canister",
                "width_mm": 88.0,
                "height_mm": 142.0,
                "depth_mm": 88.0,
                "label_zone_width_mm": 64.0,
                "label_zone_height_mm": 48.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
            {
                "sku_id": "SKU-CUL-02",
                "product_name": "Borosilicate Pour-Over Carafe",
                "width_mm": 118.0,
                "height_mm": 185.0,
                "depth_mm": 118.0,
                "label_zone_width_mm": 56.0,
                "label_zone_height_mm": 40.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
        ],
        "shader_presets": [
            (PackshotSurfaceShaderEnum.MATTE_CERAMIC, "#EAE4D7"),
            (PackshotSurfaceShaderEnum.BOROSILICATE_GLASS, "#E8F4F8"),
            (PackshotSurfaceShaderEnum.TRANSLUCENT_AMBER, "#B97228"),
        ],
        "camera_distance_m": 1.15,
        "focal_length_mm": 50.0,
        "specular_kelvin": 3200,
    },
    "luxury_fashion": {
        "sku_catalog": [
            {
                "sku_id": "SKU-LUX-01",
                "product_name": "Fluted Borosilicate Serum Flacon (50ml)",
                "width_mm": 54.0,
                "height_mm": 128.0,
                "depth_mm": 38.0,
                "label_zone_width_mm": 36.0,
                "label_zone_height_mm": 34.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
            {
                "sku_id": "SKU-LUX-02",
                "product_name": "Anodized Champagne Collar & Silk Presentation Box",
                "width_mm": 96.0,
                "height_mm": 148.0,
                "depth_mm": 58.0,
                "label_zone_width_mm": 58.0,
                "label_zone_height_mm": 42.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
        ],
        "shader_presets": [
            (PackshotSurfaceShaderEnum.BOROSILICATE_GLASS, "#F0F5F7"),
            (PackshotSurfaceShaderEnum.TRANSLUCENT_AMBER, "#D18B3E"),
            (PackshotSurfaceShaderEnum.SATIN_TEXTILE, "#2B2428"),
        ],
        "angle_zones": [PackshotAngleZoneEnum.FRONT_ORTHO_LABEL.value],
        "preferred_angle_zone": PackshotAngleZoneEnum.FRONT_ORTHO_LABEL.value,
        "camera_distance_m": 1.10,
        "focal_length_mm": 50.0,
        "specular_kelvin": 4400,
    },
    "kinetic_action": {
        "sku_catalog": [
            {
                "sku_id": "SKU-KIN-01",
                "product_name": "Aero-Carbon Kinetic Runner Shell",
                "width_mm": 122.0,
                "height_mm": 138.0,
                "depth_mm": 285.0,
                "label_zone_width_mm": 84.0,
                "label_zone_height_mm": 42.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
            {
                "sku_id": "SKU-KIN-02",
                "product_name": "Ripstop Satin-Weave Performance Jacket",
                "width_mm": 380.0,
                "height_mm": 520.0,
                "depth_mm": 110.0,
                "label_zone_width_mm": 92.0,
                "label_zone_height_mm": 44.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
        ],
        "shader_presets": [
            (PackshotSurfaceShaderEnum.SATIN_TEXTILE, "#1E2A38"),
            (PackshotSurfaceShaderEnum.CARBON_WEAVE, "#202329"),
            (PackshotSurfaceShaderEnum.ANODIZED_ALUMINUM, "#9EA5AE"),
        ],
        "camera_distance_m": 1.35,
        "focal_length_mm": 35.0,
        "specular_kelvin": 5600,
    },
    "tech_hardware": {
        "sku_catalog": [
            {
                "sku_id": "SKU-TECH-01",
                "product_name": "Bead-Blasted Anodized Unibody Compute Node",
                "width_mm": 148.0,
                "height_mm": 74.0,
                "depth_mm": 9.2,
                "label_zone_width_mm": 68.0,
                "label_zone_height_mm": 32.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
            {
                "sku_id": "SKU-TECH-02",
                "product_name": "Micro-Etched Titanium Neural SoC Module",
                "width_mm": 44.0,
                "height_mm": 44.0,
                "depth_mm": 3.4,
                "label_zone_width_mm": 32.0,
                "label_zone_height_mm": 28.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
        ],
        "shader_presets": [
            (PackshotSurfaceShaderEnum.ANODIZED_ALUMINUM, "#A2A9B1"),
            (PackshotSurfaceShaderEnum.BRUSHED_TITANIUM, "#6E737B"),
            (PackshotSurfaceShaderEnum.GLOSS_LACQUER, "#0E1014"),
        ],
        "camera_distance_m": 1.15,
        "focal_length_mm": 65.0,
        "specular_kelvin": 5800,
    },
    "architectural_sanctuary": {
        "sku_catalog": [
            {
                "sku_id": "SKU-ARCH-01",
                "product_name": "Matte Ceramic Acoustic Pendant Luminaire",
                "width_mm": 240.0,
                "height_mm": 165.0,
                "depth_mm": 240.0,
                "label_zone_width_mm": 110.0,
                "label_zone_height_mm": 54.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
            {
                "sku_id": "SKU-ARCH-02",
                "product_name": "Brushed Titanium & Satin Oak Desk Console",
                "width_mm": 310.0,
                "height_mm": 98.0,
                "depth_mm": 195.0,
                "label_zone_width_mm": 124.0,
                "label_zone_height_mm": 52.0,
                "min_label_px_at_1080p": 18.0,
                "hero_anchor_image_ref": "<image_2>",
            },
        ],
        "shader_presets": [
            (PackshotSurfaceShaderEnum.MATTE_CERAMIC, "#DFD9CE"),
            (PackshotSurfaceShaderEnum.BRUSHED_TITANIUM, "#878B90"),
            (PackshotSurfaceShaderEnum.SATIN_TEXTILE, "#6B675E"),
        ],
        "camera_distance_m": 1.50,
        "focal_length_mm": 35.0,
        "specular_kelvin": 3800,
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


def _safe_float(
    val: Any,
    default: float,
    min_val: Optional[float] = None,
    max_val: Optional[float] = None,
) -> float:
    try:
        f = float(val)
    except (TypeError, ValueError):
        f = float(default)
    if not math.isfinite(f):
        f = float(default)
    if min_val is not None and f < min_val:
        f = float(min_val)
    if max_val is not None and f > max_val:
        f = float(max_val)
    return f


def _pos_float(val: Any, default: float, min_val: float = 0.01) -> float:
    try:
        f = float(val)
    except (TypeError, ValueError):
        return max(min_val, float(default))
    if not math.isfinite(f) or f <= 0.0:
        return max(min_val, float(default))
    return max(min_val, f)


def _clamp_kelvin(val: Any, default: int = 5600) -> int:
    f = _safe_float(val, float(default), min_val=2000.0, max_val=12000.0)
    return int(round(f))


def _resolve_out_file(out_path: Union[str, Path], default_filename: str) -> Path:
    p = Path(out_path)
    expected_suffix = Path(default_filename).suffix.lower()
    if p.exists() and p.is_dir():
        p.mkdir(parents=True, exist_ok=True)
        return p / default_filename
    if p.exists() and p.is_file():
        return p
    if not p.suffix or (expected_suffix and p.suffix.lower() != expected_suffix):
        p.mkdir(parents=True, exist_ok=True)
        return p / default_filename
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _resolve_domain_key(bible: Any, domain_profile: Optional[Dict[str, Any]] = None) -> str:
    raw = domain_profile.get("domain_archetype") if domain_profile else None
    if not raw:
        raw = _get(bible, "domain_archetype", None) or _get(bible, "commercial_domain", None)
    arch_str = str(_to_plain(raw) or "").strip().lower()
    if arch_str in _FALLBACK_DOMAIN_PACKSHOT_PROFILES:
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
    base = _FALLBACK_DOMAIN_PACKSHOT_PROFILES[arch]
    merged: Dict[str, Any] = {
        "domain_archetype": arch,
        "sku_catalog": [dict(item) for item in base["sku_catalog"]],
        "shader_presets": list(base["shader_presets"]),
        "camera_distance_m": base["camera_distance_m"],
        "focal_length_mm": base["focal_length_mm"],
        "specular_kelvin": base["specular_kelvin"],
    }
    if "angle_zones" in base:
        merged["angle_zones"] = list(base["angle_zones"])
    if "preferred_angle_zone" in base:
        merged["preferred_angle_zone"] = base["preferred_angle_zone"]
    if domain_profile:
        merged.update(domain_profile)
    return merged


def _hex_to_rgb01(hex_color: str) -> Tuple[float, float, float]:
    cleaned = str(hex_color or "#CCCCCC").strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(c * 2 for c in cleaned)
    if len(cleaned) != 6 or not re.match(r"^[0-9a-fA-F]{6}$", cleaned):
        return (0.75, 0.75, 0.75)
    r = int(cleaned[0:2], 16) / 255.0
    g = int(cleaned[2:4], 16) / 255.0
    b = int(cleaned[4:6], 16) / 255.0
    return (round(r, 4), round(g, 4), round(b, 4))


def compute_fresnel_f0(ior: float, metallic: float = 0.0) -> float:
    """Computes Schlick normal-incidence Fresnel F0 reflectance from IOR and metalness."""
    clamped_ior = _safe_float(ior, 1.5, min_val=1.0, max_val=2.5)
    dielectric_f0 = ((clamped_ior - 1.0) / (clamped_ior + 1.0)) ** 2
    m = _safe_float(metallic, 0.0, min_val=0.0, max_val=1.0)
    return round((1.0 - m) * dielectric_f0 + m * 0.85, 4)


def compute_scale_drift_pct(
    angle_zone: PackshotAngleZoneEnum,
    anamorphic_squeeze: float = 1.0,
    usd_scale_anomaly_pct: float = 0.0,
    seed_key: str = "",
) -> float:
    """Computes deterministic cross-scene SKU scale drift % from angle geometry, anamorphic squeeze, and USD scale anomaly."""
    squeeze = _pos_float(anamorphic_squeeze, 1.0, min_val=0.5)
    squeeze_delta = abs(squeeze - 1.0) * 1.2
    usd_anom = _safe_float(usd_scale_anomaly_pct, 0.0, min_val=0.0, max_val=50.0)
    seed_n = int(hashlib.sha256(str(seed_key).encode("utf-8")).hexdigest()[:4], 16) % 7
    base_drift = _ANGLE_DRIFT_BASE_PCT.get(angle_zone, 1.35)
    return round(base_drift + squeeze_delta + usd_anom + (seed_n * 0.08), 2)


def compute_projected_label_px(
    label_zone_height_mm: float,
    focal_length_mm: float,
    distance_m: float,
    sensor_height_mm: float = 24.0,
    angle_zone: PackshotAngleZoneEnum = PackshotAngleZoneEnum.FRONT_ORTHO_LABEL,
    frame_height_px: float = FRAME_HEIGHT_PX_1080P,
) -> float:
    """Projects physical label height (mm) onto a 1080p frame using pinhole lens optics."""
    dist_m = _pos_float(distance_m, 1.5, min_val=0.08)
    distance_mm = max(80.0, dist_m * 1000.0)
    focal_mm = _pos_float(focal_length_mm, 35.0, min_val=5.0)
    sensor_h = _pos_float(sensor_height_mm, 24.0, min_val=4.0)
    label_h = _pos_float(label_zone_height_mm, 0.1, min_val=0.1)
    frame_h = _pos_float(frame_height_px, FRAME_HEIGHT_PX_1080P, min_val=1.0)
    foreshorten = _ANGLE_FORESHORTENING.get(angle_zone, 0.9063)
    eff_distance_mm = distance_mm * (0.68 if angle_zone == PackshotAngleZoneEnum.MACRO_TEXTURE_DETAIL else 1.0)
    sensor_img_mm = (focal_mm / eff_distance_mm) * label_h * foreshorten
    return round(sensor_img_mm * (frame_h / sensor_h), 2)


def _extract_brand_palette_hex(bible: Any) -> Optional[str]:
    br = _get(bible, "master_brand_revision", None) or _get(bible, "brand_revision", None)
    if br is not None:
        rules = list(_get(br, "brand_rules", None) or [])
        ordered_rules = sorted(
            rules,
            key=lambda r: 0 if str(_to_plain(_get(r, "category", ""))).lower() == "palette_delta_e" else 1,
        )
        for rule in ordered_rules:
            hex_c = str(
                _get(rule, "locked_hex", "")
                or _get(rule, "target_hex", "")
                or _get(rule, "primary_brand_hex", "")
                or ""
            ).strip()
            if re.match(r"^#[0-9a-fA-F]{6}$", hex_c):
                return hex_c
    palette = _get(bible, "color_palette", None)
    if isinstance(palette, list) and palette:
        for item in palette:
            m = re.search(r"#[0-9a-fA-F]{6}", str(item))
            if m:
                return m.group(0)
    return None


def _extract_hero_anchor_ref(bible: Any) -> str:
    assets = list(_get(bible, "nano_banana_assets", None) or [])
    for asset in assets:
        aid = str(_get(asset, "asset_id", "") or "").strip()
        desc = f"{_get(asset, 'job_description', '')} {_get(asset, 'generation_prompt', '')}".lower()
        if aid and any(k in desc for k in ("product", "sku", "bottle", "flacon", "device", "hero", "luminaire", "canister", "shoe", "car")):
            return aid
    if len(assets) >= 2:
        aid2 = str(_get(assets[1], "asset_id", "") or "").strip()
        if aid2:
            return aid2
    if assets:
        aid1 = str(_get(assets[0], "asset_id", "") or "").strip()
        if aid1:
            return aid1
    return "<image_2>"


def _extract_specular_kelvin(
    bible: Any,
    fallback_kelvin: int,
    allow_location_scout: bool = True,
) -> int:
    for sc in list(_get(bible, "scenes", None) or []):
        l_rig = _get(sc, "lighting_rig", None)
        if l_rig is not None:
            k = _safe_float(_get(l_rig, "key_cct_kelvin", 0) or _get(l_rig, "color_temp_kelvin", 0) or 0, 0.0)
            if 2000.0 <= k <= 12000.0:
                return int(round(k))
    if allow_location_scout:
        loc = _get(bible, "master_location_scout", None) or _get(bible, "location_scout", None)
        for sf in list(_get(loc, "scene_feasibilities", None) or []):
            k = _safe_float(_get(sf, "target_solar_kelvin", 0) or 0, 0.0)
            if 2000.0 <= k <= 12000.0:
                return int(round(k))
    return _clamp_kelvin(fallback_kelvin, 5600)


def _extract_usd_scale_anomaly_pct(bible: Any) -> float:
    usd = _get(bible, "master_usd_stage", None) or _get(bible, "usd_stage", None)
    if usd is None:
        return 0.0
    max_anisotropy_pct = 0.0
    for prim in list(_get(usd, "prims", None) or []):
        scale = _get(prim, "scale_xyz", None)
        if isinstance(scale, (list, tuple)) and len(scale) == 3:
            vals = [abs(_safe_float(v, 1.0)) or 1.0 for v in scale]
            min_s = max(0.01, min(vals))
            max_s = max(vals)
            anisotropy = ((max_s - min_s) / min_s) * 100.0
            max_anisotropy_pct = max(max_anisotropy_pct, anisotropy)
    return round(min(25.0, max_anisotropy_pct), 2)


def compute_reframe_containment_pct(
    bible: Any,
    scene_index: int,
    sku: SkuDimensionsSpec,
    projected_label_height_px: float,
    explicit_override: Optional[Dict[str, Any]] = None,
) -> float:
    """Computes SKU bounding-box containment inside master_reframe_manifest safe zones."""
    if explicit_override and "reframe_containment_pct" in explicit_override:
        return round(_safe_float(explicit_override["reframe_containment_pct"], 100.0, min_val=0.0, max_val=100.0), 2)

    reframe_manifest = _get(bible, "master_reframe_manifest", None) or _get(bible, "reframe_manifest", None)
    scene_reframe = None
    if reframe_manifest is not None:
        for sr in list(_get(reframe_manifest, "scene_reframes", None) or []):
            if int(_get(sr, "scene_index", 0) or 0) == scene_index:
                scene_reframe = sr
                break
    if scene_reframe is None:
        scenes = list(_get(bible, "scenes", None) or [])
        if 1 <= scene_index <= len(scenes):
            scene_reframe = _get(scenes[scene_index - 1], "reframe_spec", None)

    # Estimate total SKU pixel footprint proportional to label zone height
    proj_h_px = _pos_float(projected_label_height_px, 18.0, min_val=0.1)
    sku_h_mm = _pos_float(getattr(sku, "height_mm", 120.0), 120.0, min_val=1.0)
    sku_lh_mm = _pos_float(getattr(sku, "label_zone_height_mm", 40.0), 40.0, min_val=1.0)
    sku_aspect = _pos_float(getattr(sku, "aspect_ratio_wh", 0.65), 0.65, min_val=0.1)
    label_to_sku_ratio = max(1.0, sku_h_mm / sku_lh_mm)
    sku_px_h = proj_h_px * min(4.0, label_to_sku_ratio)
    sku_px_w = sku_px_h * max(0.25, sku_aspect)

    if scene_reframe is None:
        fit_w = min(1.0, (FRAME_WIDTH_PX_1080P * 0.82) / max(1.0, sku_px_w))
        fit_h = min(1.0, (FRAME_HEIGHT_PX_1080P * 0.82) / max(1.0, sku_px_h))
        containment = (0.5 * fit_w + 0.5 * fit_h) * 100.0
        return round(max(0.0, min(100.0, containment)), 2)

    coi_x = _safe_float(_get(scene_reframe, "center_of_interest_x", 0.5), 0.5, min_val=0.0, max_val=1.0)
    coi_y = _safe_float(_get(scene_reframe, "center_of_interest_y", 0.48), 0.48, min_val=0.0, max_val=1.0)
    windows = list(_get(scene_reframe, "crop_windows", None) or [])
    if not windows:
        cleared = bool(_get(scene_reframe, "all_platforms_cleared", True))
        edge_penalty = max(0.0, abs(coi_x - 0.5) - 0.22) * 80.0 + max(0.0, abs(coi_y - 0.48) - 0.22) * 80.0
        fit_w = min(1.0, (FRAME_WIDTH_PX_1080P * 0.82) / max(1.0, sku_px_w))
        fit_h = min(1.0, (FRAME_HEIGHT_PX_1080P * 0.82) / max(1.0, sku_px_h))
        base_pct = (96.5 if cleared else 78.0) * (0.5 * fit_w + 0.5 * fit_h)
        return round(max(0.0, min(100.0, base_pct - edge_penalty)), 2)

    worst_containment = 100.0
    for win in windows:
        out_w = _pos_float(_get(win, "output_width_px", 1080), 1080.0, min_val=120.0)
        out_h = _pos_float(_get(win, "output_height_px", 1920), 1920.0, min_val=120.0)
        top_pct = _safe_float(_get(win, "safe_zone_top_pct", 12.0), 12.0, min_val=0.0, max_val=45.0) / 100.0
        bot_pct = _safe_float(_get(win, "safe_zone_bottom_pct", 25.0), 25.0, min_val=0.0, max_val=45.0) / 100.0
        left_pct = _safe_float(_get(win, "safe_zone_left_pct", 6.0), 6.0, min_val=0.0, max_val=45.0) / 100.0
        right_pct = _safe_float(_get(win, "safe_zone_right_pct", 12.0), 12.0, min_val=0.0, max_val=45.0) / 100.0
        safe_w = max(120.0, out_w * max(0.25, 1.0 - left_pct - right_pct))
        safe_h = max(120.0, out_h * max(0.25, 1.0 - top_pct - bot_pct))
        # Real SKU footprint against crop window safe zone (no artificial clamp hiding oversized SKUs)
        fit_w = min(1.0, safe_w / max(1.0, sku_px_w))
        fit_h = min(1.0, safe_h / max(1.0, sku_px_h))
        ui_ok = bool(_get(win, "ui_clearance_ok", True))
        coi_margin_penalty = max(0.0, abs(coi_x - 0.5) - 0.25) * 45.0
        win_pct = (0.5 * fit_w + 0.5 * fit_h) * 100.0 - coi_margin_penalty
        if not ui_ok:
            win_pct = min(win_pct, 76.0)
        worst_containment = min(worst_containment, win_pct)

    return round(max(0.0, min(100.0, worst_containment)), 2)


def _infer_angle_zone(scene: Any, idx: int) -> PackshotAngleZoneEnum:
    text = f"{_get(scene, 'scene_title', '')} {_get(scene, 'omni_prose_prompt', '')}".lower()
    if any(k in text for k in ("macro", "texture", "close-up", "closeup", "detail", "fiber", "droplet", "grain")):
        return PackshotAngleZoneEnum.MACRO_TEXTURE_DETAIL
    if any(k in text for k in ("ortho", "front", "label", "packshot", "reveal", "hero bottle", "endcard")):
        return PackshotAngleZoneEnum.FRONT_ORTHO_LABEL
    if any(k in text for k in ("silhouette", "rim", "backlight", "contour", "shadow")):
        return PackshotAngleZoneEnum.SILHOUETTE_RIM
    cycle = [
        PackshotAngleZoneEnum.THREE_QUARTER_HERO,
        PackshotAngleZoneEnum.FRONT_ORTHO_LABEL,
        PackshotAngleZoneEnum.MACRO_TEXTURE_DETAIL,
        PackshotAngleZoneEnum.SILHOUETTE_RIM,
    ]
    return cycle[(idx - 1) % len(cycle)]


def _build_sku_catalog(bible: Any, profile: Dict[str, Any]) -> List[SkuDimensionsSpec]:
    anchor_ref = _extract_hero_anchor_ref(bible)
    arch = str(profile.get("domain_archetype") or _resolve_domain_key(bible, profile))
    raw_items = list(profile.get("sku_catalog") or [])
    if not raw_items:
        fallback_prof = _FALLBACK_DOMAIN_PACKSHOT_PROFILES.get(
            arch, _FALLBACK_DOMAIN_PACKSHOT_PROFILES["architectural_sanctuary"]
        )
        raw_items = [dict(item) for item in fallback_prof["sku_catalog"]]
    catalog: List[SkuDimensionsSpec] = []
    for raw in raw_items:
        if isinstance(raw, SkuDimensionsSpec):
            catalog.append(raw)
            continue
        if not isinstance(raw, dict):
            continue
        w = _pos_float(raw.get("width_mm", 80.0), 80.0, min_val=1.0)
        h = _pos_float(raw.get("height_mm", 120.0), 120.0, min_val=1.0)
        d = _pos_float(raw.get("depth_mm", 60.0), 60.0, min_val=0.5)
        lw = _pos_float(raw.get("label_zone_width_mm", round(w * 0.65, 1)), round(w * 0.65, 1), min_val=1.0)
        lh = _pos_float(raw.get("label_zone_height_mm", round(h * 0.35, 1)), round(h * 0.35, 1), min_val=1.0)
        aspect = _pos_float(raw.get("aspect_ratio_wh", round(w / max(1.0, h), 4)), round(w / max(1.0, h), 4), min_val=0.05)
        min_px = _pos_float(raw.get("min_label_px_at_1080p", DEFAULT_MIN_LABEL_PX_1080P), DEFAULT_MIN_LABEL_PX_1080P, min_val=1.0)
        catalog.append(
            SkuDimensionsSpec(
                sku_id=str(raw.get("sku_id", f"SKU-{len(catalog) + 1:02d}")),
                product_name=str(raw.get("product_name", "Hero Commercial SKU")),
                width_mm=round(w, 2),
                height_mm=round(h, 2),
                depth_mm=round(d, 2),
                label_zone_width_mm=round(lw, 2),
                label_zone_height_mm=round(lh, 2),
                aspect_ratio_wh=round(aspect, 4),
                min_label_px_at_1080p=round(min_px, 2),
                hero_anchor_image_ref=str(raw.get("hero_anchor_image_ref", anchor_ref) or anchor_ref),
            )
        )
    if not catalog:
        fallback_prof = _FALLBACK_DOMAIN_PACKSHOT_PROFILES.get(
            arch, _FALLBACK_DOMAIN_PACKSHOT_PROFILES["architectural_sanctuary"]
        )
        return _build_sku_catalog(bible, {"domain_archetype": arch, "sku_catalog": [dict(x) for x in fallback_prof["sku_catalog"]]})
    return catalog


def _build_pbr_shaders(
    bible: Any,
    profile: Dict[str, Any],
    explicit_override: Optional[Dict[str, Any]] = None,
) -> List[PbrMaterialShaderSpec]:
    brand_hex = _extract_brand_palette_hex(bible)
    arch = str(profile.get("domain_archetype") or _resolve_domain_key(bible, profile))
    override = explicit_override or {}
    if "specular_kelvin" in override and override["specular_kelvin"] is not None:
        specular_kelvin = _clamp_kelvin(override["specular_kelvin"], 5600)
    elif profile.get("specular_kelvin") is not None:
        # Preserve profile specular_kelvin; never let location_scout.target_solar_kelvin clobber it
        specular_kelvin = _clamp_kelvin(profile["specular_kelvin"], 5600)
    else:
        specular_kelvin = _extract_specular_kelvin(bible, 5600, allow_location_scout=True)

    pin_all = bool(override.get("pin_shader_colors", False))
    raw_shaders = list(profile.get("pbr_shaders") or [])
    if raw_shaders:
        out: List[PbrMaterialShaderSpec] = []
        for idx, s in enumerate(raw_shaders, start=1):
            if isinstance(s, PbrMaterialShaderSpec):
                out.append(s)
            elif isinstance(s, dict):
                preset = _pick_enum(PackshotSurfaceShaderEnum, str(s.get("shader_preset", "anodized_aluminum")))
                phys = _SHADER_PHYSICS_PRESETS[preset]
                is_pinned = pin_all or bool(s.get("pin_base_color") or s.get("pinned"))
                raw_hex = str(s.get("base_color_hex", phys["default_hex"]) or phys["default_hex"])
                color_hex = brand_hex if (idx == 1 and brand_hex and not is_pinned) else raw_hex
                out.append(
                    PbrMaterialShaderSpec(
                        material_id=str(s.get("material_id", f"MAT-{idx:02d}-{preset.name[:6]}")),
                        shader_preset=preset,
                        base_color_hex=color_hex,
                        metallic=_safe_float(s.get("metallic", phys["metallic"]), phys["metallic"], min_val=0.0, max_val=1.0),
                        roughness=_safe_float(s.get("roughness", phys["roughness"]), phys["roughness"], min_val=0.0, max_val=1.0),
                        ior=_safe_float(s.get("ior", phys["ior"]), phys["ior"], min_val=1.0, max_val=2.5),
                        clearcoat=_safe_float(s.get("clearcoat", phys["clearcoat"]), phys["clearcoat"], min_val=0.0, max_val=1.0),
                        subsurface_radius_mm=_safe_float(
                            s.get("subsurface_radius_mm", phys["subsurface_radius_mm"]),
                            phys["subsurface_radius_mm"],
                            min_val=0.0,
                            max_val=50.0,
                        ),
                        specular_highlight_kelvin=_clamp_kelvin(
                            s.get("specular_highlight_kelvin", specular_kelvin),
                            specular_kelvin,
                        ),
                    )
                )
        if out:
            return out

    preset_items = list(profile.get("shader_presets") or [])
    if not preset_items:
        fallback_prof = _FALLBACK_DOMAIN_PACKSHOT_PROFILES.get(
            arch, _FALLBACK_DOMAIN_PACKSHOT_PROFILES["architectural_sanctuary"]
        )
        preset_items = list(fallback_prof["shader_presets"])

    shaders: List[PbrMaterialShaderSpec] = []
    for idx, item in enumerate(preset_items, start=1):
        if isinstance(item, tuple):
            preset_raw, default_hex = item
        else:
            preset_raw, default_hex = item, "#888E96"
        preset = preset_raw if isinstance(preset_raw, PackshotSurfaceShaderEnum) else _pick_enum(PackshotSurfaceShaderEnum, str(preset_raw))
        phys = _SHADER_PHYSICS_PRESETS[preset]
        color_hex = brand_hex if (idx == 1 and brand_hex and not pin_all) else (default_hex or phys["default_hex"])
        shaders.append(
            PbrMaterialShaderSpec(
                material_id=f"MAT-{idx:02d}-{preset.name[:8]}",
                shader_preset=preset,
                base_color_hex=color_hex,
                metallic=float(phys["metallic"]),
                roughness=float(phys["roughness"]),
                ior=float(phys["ior"]),
                clearcoat=float(phys["clearcoat"]),
                subsurface_radius_mm=float(phys["subsurface_radius_mm"]),
                specular_highlight_kelvin=specular_kelvin,
            )
        )
    return shaders


def format_packshot_lookdev_token(scene: Any, bible: Optional[MasterProductionBible] = None) -> str:
    """Formats the machine-parseable [PACKSHOT_LOCK: ...] telemetry token (PM-FEAT-059)."""
    if isinstance(scene, ScenePackshotLockSpec):
        if scene.packshot_lookdev_token:
            return scene.packshot_lookdev_token
        zone_val = scene.angle_zone.value if hasattr(scene.angle_zone, "value") else str(scene.angle_zone)
        shader_val = scene.primary_shader.value if hasattr(scene.primary_shader, "value") else str(scene.primary_shader)
        status_val = scene.legibility_status.value if hasattr(scene.legibility_status, "value") else str(scene.legibility_status)
        return (
            f"[PACKSHOT_LOCK: {scene.scene_id} | sku={scene.sku_id} | "
            f"zone={zone_val} | label_px={scene.projected_label_height_px:.1f}px | "
            f"drift={scene.scale_drift_pct:.2f}% | containment={scene.reframe_containment_pct:.1f}% | "
            f"shader={shader_val} | status={status_val}]"
        )

    if isinstance(scene, MasterProductPackshotManifest):
        if scene.packshot_lookdev_token:
            return scene.packshot_lookdev_token
        return (
            f"[PACKSHOT_LOCK: skus={len(scene.sku_catalog)} | shaders={len(scene.pbr_shaders)} | "
            f"min_px={scene.min_projected_label_px:.1f}px | max_drift={scene.max_scale_drift_pct:.2f}% | "
            f"ocr_passed={scene.ocr_legibility_passed}]"
        )

    if isinstance(scene, MasterProductionBible):
        existing = _get(scene, "master_product_packshot", None) or _get(scene, "product_packshot", None)
        manifest = existing if isinstance(existing, MasterProductPackshotManifest) else compile_product_packshot_manifest(scene)
        return format_packshot_lookdev_token(manifest)

    sc_spec = _get(scene, "packshot_lock_spec", None) or _get(scene, "packshot_lock", None)
    if isinstance(sc_spec, ScenePackshotLockSpec):
        return format_packshot_lookdev_token(sc_spec)

    sc_idx = int(_get(scene, "scene_index", 1) or 1)
    if bible is not None:
        existing = _get(bible, "master_product_packshot", None)
        manifest = existing if isinstance(existing, MasterProductPackshotManifest) else compile_product_packshot_manifest(bible)
        sc_id = f"SC{sc_idx:02d}"
        matched = next((s for s in manifest.scene_locks if s.scene_id == sc_id), None)
        if matched is not None:
            return format_packshot_lookdev_token(matched)

    return f"[PACKSHOT_LOCK: SC{sc_idx:02d} | sku=SKU-01 | zone=three_quarter_hero | label_px=28.0px | drift=1.35% | status=legible_locked]"


def compile_product_packshot_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterProductPackshotManifest:
    """Compiles MasterProductPackshotManifest across optical projection, USD scale, reframe & PBR look-dev (PM-FEAT-059)."""
    explicit_override = dict(domain_profile or {})
    profile = _resolve_profile(bible, domain_profile)
    arch = str(profile["domain_archetype"])
    title = str(_get(bible, "project_title", "Omni Production") or "Omni Production")

    sku_catalog = _build_sku_catalog(bible, profile)
    pbr_shaders = _build_pbr_shaders(bible, profile, explicit_override=explicit_override)
    if not sku_catalog:
        sku_catalog = _build_sku_catalog(bible, {"domain_archetype": arch})
    if not pbr_shaders:
        pbr_shaders = _build_pbr_shaders(bible, {"domain_archetype": arch})
    usd_scale_anomaly_pct = _extract_usd_scale_anomaly_pct(bible)

    scenes = list(_get(bible, "scenes", None) or [])
    if not scenes:
        scenes = [
            ScenePromptSpec(
                scene_index=1,
                timestamp_range="00:00 - 00:08",
                scene_title="Hero Product Establishing",
                omni_prose_prompt=f"{title} hero product packshot.",
            )
        ]

    default_focal_mm = _pos_float(profile.get("focal_length_mm", 35.0), 35.0, min_val=5.0)
    default_distance_m = _pos_float(profile.get("camera_distance_m", 1.50), 1.50, min_val=0.08)

    raw_allowed_zones = list(profile.get("angle_zones") or [])
    allowed_zones: List[PackshotAngleZoneEnum] = [
        z if isinstance(z, PackshotAngleZoneEnum) else _pick_enum(PackshotAngleZoneEnum, str(z))
        for z in raw_allowed_zones
    ]
    raw_pref_zone = profile.get("preferred_angle_zone")
    pref_zone: Optional[PackshotAngleZoneEnum] = (
        raw_pref_zone
        if isinstance(raw_pref_zone, PackshotAngleZoneEnum)
        else (_pick_enum(PackshotAngleZoneEnum, str(raw_pref_zone)) if raw_pref_zone else None)
    )

    scene_locks: List[ScenePackshotLockSpec] = []
    for idx, sc in enumerate(scenes, start=1):
        sc_idx = int(_get(sc, "scene_index", idx) or idx)
        sc_id = f"SC{sc_idx:02d}"
        sku = sku_catalog[(idx - 1) % len(sku_catalog)]
        shader = pbr_shaders[(idx - 1) % len(pbr_shaders)]
        angle_zone = _infer_angle_zone(sc, idx)
        if allowed_zones and angle_zone not in allowed_zones:
            angle_zone = pref_zone if (pref_zone is not None and pref_zone in allowed_zones) else allowed_zones[0]

        opt_lens = _get(sc, "optical_lens", None)
        craft_cam = _get(sc, "craft_camera", None)
        dof_spec = _get(sc, "dof_spec", None)

        sensor_fmt = _get(opt_lens, "sensor_format", SensorFormat.FULL_FRAME) if opt_lens is not None else SensorFormat.FULL_FRAME
        _, sensor_height_mm = get_sensor_dimensions(sensor_fmt)

        raw_focal = (
            explicit_override.get("focal_length_mm")
            if explicit_override.get("focal_length_mm") is not None
            else (
                (_get(opt_lens, "focal_length_mm", None) if opt_lens is not None else None)
                or (_get(craft_cam, "focal_length_mm", None) if craft_cam is not None else None)
                or default_focal_mm
            )
        )
        focal_mm = _pos_float(raw_focal, default_focal_mm, min_val=5.0)
        # Ensure preset wide lenses still calibrate hero packshot framing unless caller explicitly sets distance
        if "camera_distance_m" in explicit_override and explicit_override["camera_distance_m"] is not None:
            distance_m = _pos_float(explicit_override["camera_distance_m"], default_distance_m, min_val=0.08)
        elif dof_spec is not None and _get(dof_spec, "focus_distance_m", None) is not None:
            distance_m = _pos_float(_get(dof_spec, "focus_distance_m", default_distance_m), default_distance_m, min_val=0.08)
        else:
            # Scale distance cleanly to focal length for consistent hero packshot framing
            distance_m = round(default_distance_m * (focal_mm / max(18.0, default_focal_mm)), 3)
            distance_m = max(0.55, min(2.40, distance_m))

        projected_px = compute_projected_label_px(
            label_zone_height_mm=sku.label_zone_height_mm,
            focal_length_mm=focal_mm,
            distance_m=distance_m,
            sensor_height_mm=sensor_height_mm,
            angle_zone=angle_zone,
        )

        # Deterministic cross-scene scale drift combining angle geometry, anamorphic variance & USD scale anomaly
        if "scale_drift_pct" in explicit_override and explicit_override["scale_drift_pct"] is not None:
            drift_pct = round(_safe_float(explicit_override["scale_drift_pct"], 1.35, min_val=0.0, max_val=100.0), 2)
        else:
            squeeze = _pos_float(_get(opt_lens, "anamorphic_squeeze", 1.0) if opt_lens is not None else 1.0, 1.0, min_val=0.5)
            drift_pct = compute_scale_drift_pct(
                angle_zone=angle_zone,
                anamorphic_squeeze=squeeze,
                usd_scale_anomaly_pct=usd_scale_anomaly_pct,
                seed_key=f"{title}:{sc_id}:{sku.sku_id}",
            )

        containment_pct = compute_reframe_containment_pct(
            bible=bible,
            scene_index=sc_idx,
            sku=sku,
            projected_label_height_px=projected_px,
            explicit_override=explicit_override,
        )

        threshold_px = float(sku.min_label_px_at_1080p)
        if projected_px >= threshold_px * 1.10:
            legibility = LabelLegibilityStatusEnum.LEGIBLE_LOCKED
        elif projected_px >= threshold_px:
            legibility = LabelLegibilityStatusEnum.MARGINAL_SOFT
        else:
            legibility = LabelLegibilityStatusEnum.ILLEGIBLE_BELOW_THRESHOLD

        f0 = compute_fresnel_f0(shader.ior, shader.metallic)
        note = (
            f"Locked {sku.sku_id} ({sku.width_mm:.0f}x{sku.height_mm:.0f}x{sku.depth_mm:.0f}mm) via {sku.hero_anchor_image_ref}; "
            f"{focal_mm:.0f}mm @ {distance_m:.2f}m yields {projected_px:.1f}px label height (gate >= {threshold_px:.1f}px), "
            f"Fresnel F0={f0:.3f} ({shader.shader_preset.value} @ {shader.specular_highlight_kelvin}K)."
        )

        sc_lock = ScenePackshotLockSpec(
            scene_id=sc_id,
            sku_id=sku.sku_id,
            angle_zone=angle_zone,
            projected_label_height_px=projected_px,
            scale_drift_pct=drift_pct,
            reframe_containment_pct=containment_pct,
            legibility_status=legibility,
            primary_shader=shader.shader_preset,
            packshot_lock_note=note,
            packshot_lookdev_token="",
        )
        sc_lock.packshot_lookdev_token = format_packshot_lookdev_token(sc_lock)
        scene_locks.append(sc_lock)

    min_proj_px = round(min((s.projected_label_height_px for s in scene_locks), default=0.0), 2)
    max_drift = round(max((s.scale_drift_pct for s in scene_locks), default=0.0), 2)
    ocr_passed = (
        all(s.legibility_status != LabelLegibilityStatusEnum.ILLEGIBLE_BELOW_THRESHOLD for s in scene_locks)
        and max_drift <= MAX_SCALE_DRIFT_TOLERANCE_PCT
    )

    shader_parts = [
        f"{sh.material_id}[{sh.shader_preset.value}: IOR={sh.ior:.2f}, Pr={sh.roughness:.2f}, Pm={sh.metallic:.2f}, F0={compute_fresnel_f0(sh.ior, sh.metallic):.3f}, {sh.specular_highlight_kelvin}K]"
        for sh in pbr_shaders
    ]
    pbr_summary = f"Arch={arch} | " + "; ".join(shader_parts)

    master_token = (
        f"[PACKSHOT_LOCK: arch={arch} | skus={len(sku_catalog)} | shaders={len(pbr_shaders)} | "
        f"min_px={min_proj_px:.1f}px | max_drift={max_drift:.2f}% | ocr_passed={ocr_passed}]"
    )

    return MasterProductPackshotManifest(
        packshot_lookdev_token=master_token,
        sku_catalog=sku_catalog,
        pbr_shaders=pbr_shaders,
        scene_locks=scene_locks,
        min_projected_label_px=min_proj_px,
        max_scale_drift_pct=max_drift,
        ocr_legibility_passed=ocr_passed,
        pbr_calibration_summary=pbr_summary,
    )


synthesize_product_packshot_manifest = compile_product_packshot_manifest


def _resolve_manifest(
    bible: Any,
    manifest: Optional[MasterProductPackshotManifest] = None,
) -> MasterProductPackshotManifest:
    if isinstance(manifest, MasterProductPackshotManifest):
        return manifest
    if isinstance(bible, MasterProductPackshotManifest):
        return bible
    existing = _get(bible, "master_product_packshot", None) or _get(bible, "product_packshot", None)
    if isinstance(existing, MasterProductPackshotManifest) and existing.scene_locks:
        return existing
    return compile_product_packshot_manifest(bible)


def export_product_packshot_json(
    bible: MasterProductionBible,
    out_path: Union[str, Path],
    manifest: Optional[MasterProductPackshotManifest] = None,
) -> Path:
    """Exports MasterProductPackshotManifest to product_packshot_manifest.json."""
    resolved = _resolve_manifest(bible, manifest)
    target = _resolve_out_file(out_path, "product_packshot_manifest.json")
    target.write_text(resolved.model_dump_json(indent=2), encoding="utf-8")
    return target


def export_sku_dimensional_scale_csv(
    bible: MasterProductionBible,
    out_path: Union[str, Path],
    manifest: Optional[MasterProductPackshotManifest] = None,
) -> Path:
    """Exports per-scene SKU dimensional projection, scale drift & OCR legibility matrix to CSV."""
    resolved = _resolve_manifest(bible, manifest)
    target = _resolve_out_file(out_path, "sku_dimensional_scale_matrix.csv")

    sku_map = {s.sku_id: s for s in resolved.sku_catalog}
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "scene_id",
        "sku_id",
        "product_name",
        "width_mm",
        "height_mm",
        "depth_mm",
        "label_zone_width_mm",
        "label_zone_height_mm",
        "angle_zone",
        "projected_label_height_px",
        "min_label_px_at_1080p",
        "scale_drift_pct",
        "reframe_containment_pct",
        "legibility_status",
        "primary_shader",
        "hero_anchor_image_ref",
    ])
    for lock in resolved.scene_locks:
        sku = sku_map.get(lock.sku_id)
        zone_val = lock.angle_zone.value if hasattr(lock.angle_zone, "value") else str(lock.angle_zone)
        leg_val = lock.legibility_status.value if hasattr(lock.legibility_status, "value") else str(lock.legibility_status)
        sh_val = lock.primary_shader.value if hasattr(lock.primary_shader, "value") else str(lock.primary_shader)
        writer.writerow([
            lock.scene_id,
            lock.sku_id,
            sku.product_name if sku else "",
            f"{sku.width_mm:.2f}" if sku else "0.00",
            f"{sku.height_mm:.2f}" if sku else "0.00",
            f"{sku.depth_mm:.2f}" if sku else "0.00",
            f"{sku.label_zone_width_mm:.2f}" if sku else "0.00",
            f"{sku.label_zone_height_mm:.2f}" if sku else "0.00",
            zone_val,
            f"{lock.projected_label_height_px:.2f}",
            f"{sku.min_label_px_at_1080p:.2f}" if sku else f"{DEFAULT_MIN_LABEL_PX_1080P:.2f}",
            f"{lock.scale_drift_pct:.2f}",
            f"{lock.reframe_containment_pct:.2f}",
            leg_val,
            sh_val,
            sku.hero_anchor_image_ref if sku else "<image_2>",
        ])

    target.write_text(buf.getvalue(), encoding="utf-8")
    return target


def export_pbr_shader_mtl(
    bible: MasterProductionBible,
    out_path: Union[str, Path],
    manifest: Optional[MasterProductPackshotManifest] = None,
) -> Path:
    """Exports calibrated Wavefront PBR `.mtl` material definitions (`newmtl`, `Kd`, `Ks`, `Ns`, `Ni`, `Pr`, `Pm`, `Pc`)."""
    resolved = _resolve_manifest(bible, manifest)
    target = _resolve_out_file(out_path, "pbr_shader_lookdev.mtl")

    clean_tok = re.sub(r"[\r\n]+", " ", str(resolved.packshot_lookdev_token or "")).strip()
    lines: List[str] = [
        "# Omni Movie Director PBR Look-Dev Material Library (PM-FEAT-059)",
        f"# Token: {clean_tok}",
        "",
    ]
    for sh_idx, sh in enumerate(resolved.pbr_shaders, start=1):
        kd_r, kd_g, kd_b = _hex_to_rgb01(sh.base_color_hex)
        f0 = compute_fresnel_f0(sh.ior, sh.metallic)
        ks_r = round((1.0 - sh.metallic) * f0 + sh.metallic * kd_r, 4)
        ks_g = round((1.0 - sh.metallic) * f0 + sh.metallic * kd_g, 4)
        ks_b = round((1.0 - sh.metallic) * f0 + sh.metallic * kd_b, 4)
        ns = round(max(1.0, min(1000.0, 2.0 / ((max(0.03, sh.roughness) ** 4) + 1e-4) - 2.0)), 2)
        dissolve = _SHADER_PHYSICS_PRESETS.get(sh.shader_preset, {}).get("dissolve", 1.0)
        preset_val = re.sub(
            r"[\r\n]+",
            " ",
            str(sh.shader_preset.value if hasattr(sh.shader_preset, "value") else sh.shader_preset),
        ).strip()
        safe_mat_id = re.sub(r"[\s\x00-\x1f\x7f]+", "_", str(sh.material_id or f"MAT_{sh_idx:02d}")).strip("_") or f"MAT_{sh_idx:02d}"

        lines.extend([
            f"# Preset: {preset_val} | Specular CCT: {sh.specular_highlight_kelvin}K | SSS Radius: {sh.subsurface_radius_mm:.2f}mm",
            f"newmtl {safe_mat_id}",
            f"Kd {kd_r:.4f} {kd_g:.4f} {kd_b:.4f}",
            f"Ks {ks_r:.4f} {ks_g:.4f} {ks_b:.4f}",
            f"Ns {ns:.2f}",
            f"Ni {sh.ior:.4f}",
            f"Pr {sh.roughness:.4f}",
            f"Pm {sh.metallic:.4f}",
            f"Pc {sh.clearcoat:.4f}",
            f"d {dissolve:.4f}",
            "illum 2",
            "",
        ])

    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def export_packshot_qc_markdown(
    bible: MasterProductionBible,
    out_path: Union[str, Path],
    manifest: Optional[MasterProductPackshotManifest] = None,
) -> Path:
    """Exports Packshot Geometry Lock, Label OCR Legibility & PBR Look-Dev QC brief to Markdown."""
    resolved = _resolve_manifest(bible, manifest)
    target = _resolve_out_file(out_path, "packshot_qc_brief.md")
    title = str(_get(bible, "project_title", "Omni Production") or "Omni Production")

    lines: List[str] = [
        f"# Product Packshot Look-Dev & Label OCR QC Brief — {title}",
        "",
        f"- **Telemetry Token**: `{resolved.packshot_lookdev_token}`",
        f"- **Min Projected 1080p Label Height**: `{resolved.min_projected_label_px:.2f} px`",
        f"- **Max Cross-Scene Scale Drift**: `{resolved.max_scale_drift_pct:.2f}%` (Gate `<= {MAX_SCALE_DRIFT_TOLERANCE_PCT:.1f}%`)",
        f"- **OCR Legibility Gate Passed**: `{resolved.ocr_legibility_passed}`",
        f"- **PBR Calibration Summary**: {resolved.pbr_calibration_summary}",
        "",
        "## SKU Dimensional Envelope Catalog",
        "| SKU ID | Product Name | W x H x D (mm) | Label Zone (mm) | Aspect W/H | Min 1080p px | Anchor |",
        "|---|---|---|---|---|---|---|",
    ]
    for sku in resolved.sku_catalog:
        lines.append(
            f"| `{sku.sku_id}` | {sku.product_name} | {sku.width_mm:.1f} x {sku.height_mm:.1f} x {sku.depth_mm:.1f} | "
            f"{sku.label_zone_width_mm:.1f} x {sku.label_zone_height_mm:.1f} | {sku.aspect_ratio_wh:.3f} | "
            f"{sku.min_label_px_at_1080p:.1f} px | `{sku.hero_anchor_image_ref}` |"
        )

    lines.extend([
        "",
        "## PBR Surface Shader Calibration",
        "| Material ID | Shader Preset | Hex | Metallic | Roughness | IOR | Clearcoat | SSS (mm) | Specular CCT | Fresnel F0 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ])
    for sh in resolved.pbr_shaders:
        preset_val = sh.shader_preset.value if hasattr(sh.shader_preset, "value") else str(sh.shader_preset)
        f0 = compute_fresnel_f0(sh.ior, sh.metallic)
        lines.append(
            f"| `{sh.material_id}` | `{preset_val}` | `{sh.base_color_hex}` | {sh.metallic:.2f} | "
            f"{sh.roughness:.2f} | {sh.ior:.2f} | {sh.clearcoat:.2f} | {sh.subsurface_radius_mm:.2f} | "
            f"{sh.specular_highlight_kelvin}K | {f0:.3f} |"
        )

    lines.extend([
        "",
        "## Per-Scene Packshot Lock & Reframe Containment",
        "| Scene | SKU | Angle Zone | Label px (1080p) | Scale Drift | Reframe Containment | Legibility | Primary Shader |",
        "|---|---|---|---|---|---|---|---|",
    ])
    for lock in resolved.scene_locks:
        zone_val = lock.angle_zone.value if hasattr(lock.angle_zone, "value") else str(lock.angle_zone)
        leg_val = lock.legibility_status.value if hasattr(lock.legibility_status, "value") else str(lock.legibility_status)
        sh_val = lock.primary_shader.value if hasattr(lock.primary_shader, "value") else str(lock.primary_shader)
        lines.append(
            f"| {lock.scene_id} | `{lock.sku_id}` | `{zone_val}` | {lock.projected_label_height_px:.2f} px | "
            f"{lock.scale_drift_pct:.2f}% | {lock.reframe_containment_pct:.1f}% | `{leg_val}` | `{sh_val}` |"
        )
    lines.append("")

    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def export_product_packshot_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterProductPackshotManifest] = None,
) -> Dict[str, Path]:
    """Exports all 4 PM-FEAT-059 product packshot look-dev deliverables to output_dir."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    return {
        "packshot_json": export_product_packshot_json(bible, out_dir / "product_packshot_manifest.json", manifest=resolved),
        "sku_scale_csv": export_sku_dimensional_scale_csv(bible, out_dir / "sku_dimensional_scale_matrix.csv", manifest=resolved),
        "pbr_mtl": export_pbr_shader_mtl(bible, out_dir / "pbr_shader_lookdev.mtl", manifest=resolved),
        "packshot_qc_md": export_packshot_qc_markdown(bible, out_dir / "packshot_qc_brief.md", manifest=resolved),
    }


__all__ = [
    "FRAME_WIDTH_PX_1080P",
    "FRAME_HEIGHT_PX_1080P",
    "DEFAULT_MIN_LABEL_PX_1080P",
    "MAX_SCALE_DRIFT_TOLERANCE_PCT",
    "compute_fresnel_f0",
    "compute_scale_drift_pct",
    "compute_projected_label_px",
    "compute_reframe_containment_pct",
    "format_packshot_lookdev_token",
    "compile_product_packshot_manifest",
    "synthesize_product_packshot_manifest",
    "export_product_packshot_json",
    "export_sku_dimensional_scale_csv",
    "export_pbr_shader_mtl",
    "export_packshot_qc_markdown",
    "export_product_packshot_bundle",
]
