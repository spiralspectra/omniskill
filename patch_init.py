import re

with open("omni_director/__init__.py", "r") as f:
    content = f.read()

schemas_to_add = [
    # PM-FEAT-065 (Picture Car)
    "VehicleModalityEnum", "PictureCarStatusEnum", "ChassisDynoSpec", 
    "ConvoyTelemetrySpec", "ScenePictureCarSpec", "MasterPictureCarManifest",
    # PM-FEAT-066 (Volumetric Scan)
    "ScanModalityEnum", "VolumetricScanStatusEnum", "LidarPulseSpec", 
    "PhotogrammetryOverlapSpec", "DigitalDoubleSpec", "SceneVolumetricScanSpec", 
    "MasterVolumetricScanManifest"
]

tools_to_add = [
    # PM-FEAT-065
    "compile_picture_car_manifest", "export_picture_car_bundle", 
    "compute_load_degraded_mu", "compute_convoy_braking_distance_m", 
    "compute_min_safe_convoy_gap_m", "evaluate_convoy_safety",
    # PM-FEAT-066
    "compile_volumetric_scan_manifest", "export_volumetric_scan_bundle", 
    "compute_point_cloud_density_m2", "compute_cross_polarized_albedo_purity", 
    "evaluate_volumetric_scan_qa",
    # Presets & HUD
    "get_domain_picture_car_profile", "get_domain_volumetric_scan_profile", 
    "hydrate_picture_car_and_volumetric_scan_specs", "build_v233_hud_assets"
]

if "VehicleModalityEnum" not in content:
    schema_imports = ",\n    ".join(schemas_to_add)
    content = content.replace(
        "from omni_director.schemas import (",
        f"from omni_director.schemas import (\n    {schema_imports},"
    )

if "compile_picture_car_manifest" not in content:
    tools_imports = """
from omni_director.presets import (
    get_domain_picture_car_profile,
    get_domain_volumetric_scan_profile,
    hydrate_picture_car_and_volumetric_scan_specs,
)

try:
    from omni_director.tools.picture_car_logistics import (
        compile_picture_car_manifest, export_picture_car_bundle, 
        compute_load_degraded_mu, compute_convoy_braking_distance_m, 
        compute_min_safe_convoy_gap_m, evaluate_convoy_safety
    )
except ImportError:
    pass

try:
    from omni_director.tools.lidar_photogrammetry import (
        compile_volumetric_scan_manifest, export_volumetric_scan_bundle, 
        compute_point_cloud_density_m2, compute_cross_polarized_albedo_purity, 
        evaluate_volumetric_scan_qa
    )
except ImportError:
    pass

try:
    from omni_director.tools.dark_room_cinema_v233 import build_v233_hud_assets
except ImportError:
    pass
"""
    content = content.replace("from omni_director.presets import (", tools_imports + "\nfrom omni_director.presets import (", 1)
    
    # Also add to __all__
    all_exports = ",\n    ".join([f'"{x}"' for x in schemas_to_add + tools_to_add])
    content = content.replace("__all__ = [", f"__all__ = [\n    {all_exports},")

with open("omni_director/__init__.py", "w") as f:
    f.write(content)
