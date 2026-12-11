with open("omni_director/presets.py", "r") as f:
    content = f.read()

# remove the top import block
content = content.replace("try:\n    from omni_director.tools.picture_car_logistics import compile_picture_car_manifest\n    from omni_director.tools.lidar_photogrammetry import compile_volumetric_scan_manifest\nexcept ImportError as e:\n    import traceback; traceback.print_exc()\n", "")
content = content.replace("try:\n    from omni_director.tools.picture_car_logistics import compile_picture_car_manifest\n    from omni_director.tools.lidar_photogrammetry import compile_volumetric_scan_manifest\nexcept ImportError:\n    pass\n", "")

# insert inside hydrate_picture_car_and_volumetric_scan_specs
hydrate_func = """def hydrate_picture_car_and_volumetric_scan_specs(
    bible: Any,
    force: bool = False,
    picture_car_profile: Any = None,
    volumetric_scan_profile: Any = None,
) -> Any:
    try:
        from omni_director.tools.picture_car_logistics import compile_picture_car_manifest
    except ImportError:
        compile_picture_car_manifest = None
    try:
        from omni_director.tools.lidar_photogrammetry import compile_volumetric_scan_manifest
    except ImportError:
        compile_volumetric_scan_manifest = None

    arch = _normalize_domain_key(bible)
"""
import re
content = re.sub(r'def hydrate_picture_car_and_volumetric_scan_specs\([^)]+\) -> Any:\n    arch = _normalize_domain_key\(bible\)', hydrate_func, content, flags=re.MULTILINE)

content = content.replace("except NameError:\n            pass", "except Exception:\n            pass")
content = content.replace("compile_picture_car_manifest(bible, resolved_pc)", "compile_picture_car_manifest(bible, resolved_pc) if compile_picture_car_manifest else None")
content = content.replace("compile_volumetric_scan_manifest(bible, resolved_vs)", "compile_volumetric_scan_manifest(bible, resolved_vs) if compile_volumetric_scan_manifest else None")

with open("omni_director/presets.py", "w") as f:
    f.write(content)
