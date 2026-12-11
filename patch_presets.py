import re

with open("omni_director/presets.py", "r") as f:
    content = f.read()

# 1. Add tool imports
imports = """
try:
    from omni_director.tools.picture_car_logistics import compile_picture_car_manifest
    from omni_director.tools.lidar_photogrammetry import compile_volumetric_scan_manifest
except ImportError:
    pass
"""
if "compile_picture_car_manifest" not in content:
    content = content.replace("from omni_director.tools.storyboard_layer_split import", imports + "\nfrom omni_director.tools.storyboard_layer_split import")

# 2. Add profiles
profiles = """
_DOMAIN_PICTURE_CAR_CALIBRATIONS = {
    "general": {"convoy_spacing_m": 10.0},
    "automotive_robotics": {"convoy_spacing_m": 5.0},
    "culinary_asmr": {"convoy_spacing_m": 15.0},
    "luxury_fashion": {"convoy_spacing_m": 15.0},
    "kinetic_action": {"convoy_spacing_m": 3.0},
    "tech_hardware": {"convoy_spacing_m": 15.0},
    "architectural_sanctuary": {"convoy_spacing_m": 15.0},
}

def get_domain_picture_car_profile(domain_or_bible: Any = "general") -> dict:
    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "general"
    else:
        resolved = _normalize_domain_key(domain_or_bible if domain_or_bible is not None else "architectural_sanctuary")
    return _DOMAIN_PICTURE_CAR_CALIBRATIONS.get(resolved, _DOMAIN_PICTURE_CAR_CALIBRATIONS["general"])

_DOMAIN_VOLUMETRIC_SCAN_CALIBRATIONS = {
    "general": {"lidar_density_m2": 5500.0},
    "automotive_robotics": {"lidar_density_m2": 6000.0},
    "culinary_asmr": {"lidar_density_m2": 5500.0},
    "luxury_fashion": {"lidar_density_m2": 5500.0},
    "kinetic_action": {"lidar_density_m2": 7000.0},
    "tech_hardware": {"lidar_density_m2": 6000.0},
    "architectural_sanctuary": {"lidar_density_m2": 6500.0},
}

def get_domain_volumetric_scan_profile(domain_or_bible: Any = "general") -> dict:
    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "general"
    else:
        resolved = _normalize_domain_key(domain_or_bible if domain_or_bible is not None else "architectural_sanctuary")
    return _DOMAIN_VOLUMETRIC_SCAN_CALIBRATIONS.get(resolved, _DOMAIN_VOLUMETRIC_SCAN_CALIBRATIONS["general"])

def hydrate_picture_car_and_volumetric_scan_specs(
    bible: Any,
    force: bool = False,
    picture_car_profile: Any = None,
    volumetric_scan_profile: Any = None,
) -> Any:
    arch = _normalize_domain_key(bible)
    resolved_pc = picture_car_profile or get_domain_picture_car_profile(arch)
    resolved_vs = volumetric_scan_profile or get_domain_volumetric_scan_profile(arch)

    if not getattr(bible, "master_picture_car", None) or force:
        try:
            bible.master_picture_car = compile_picture_car_manifest(bible, resolved_pc)
        except NameError:
            pass

    if not getattr(bible, "master_volumetric_scan", None) or force:
        try:
            bible.master_volumetric_scan = compile_volumetric_scan_manifest(bible, resolved_vs)
        except NameError:
            pass
            
    return bible
"""

if "get_domain_picture_car_profile" not in content:
    content = content + "\n" + profiles

# 3. Modify _hydrate_bible_domain_specs
if "hydrate_picture_car_and_volumetric_scan_specs(bible)" not in content:
    content = content.replace(
        "    upstream_changed = _upstream_manifest_snapshot(bible) != _before_upstream_snap",
        "    hydrate_picture_car_and_volumetric_scan_specs(bible)\n    upstream_changed = _upstream_manifest_snapshot(bible) != _before_upstream_snap"
    )

# 4. Modify _upstream_manifest_snapshot
if '"master_picture_car"' not in content:
    content = content.replace(
        "    for _attr in dir(bible):",
        "    for _attr in dir(bible):"
    )
    # The actual string building logic is below
    snapshot_func = """
    for _attr in dir(bible):
        if _attr.startswith("master_") and _attr not in _otio_fields:
"""
    new_snapshot_func = """
    for _attr in dir(bible):
        if (_attr.startswith("master_") or _attr in ["master_picture_car", "master_volumetric_scan"]) and _attr not in _otio_fields:
"""
    content = content.replace(snapshot_func, new_snapshot_func)

with open("omni_director/presets.py", "w") as f:
    f.write(content)
