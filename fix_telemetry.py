with open("omni_director/agents/agent.py", "r") as f:
    content = f.read()

import re

# Insert block before metrics = {
telemetry_block = """
        # PM-FEAT-065 & PM-FEAT-066 telemetry metrics
        pc_manifest = getattr(bible, "master_picture_car", None)
        picture_car_token = str(getattr(pc_manifest, "picture_car_token", "") or "").strip() if pc_manifest else ""
        fleet_unit_count = int(getattr(pc_manifest, "fleet_unit_count", 0) or 0) if pc_manifest else 0
        convoy_max_speed_mps = round(float(getattr(pc_manifest, "convoy_max_speed_mps", 0.0) or 0.0), 2) if pc_manifest else 0.0
        min_effective_mu = round(float(getattr(pc_manifest, "min_effective_mu", 0.0) or 0.0), 2) if pc_manifest else 0.0

        vs_manifest = getattr(bible, "master_volumetric_scan", None)
        volumetric_scan_token = str(getattr(vs_manifest, "volumetric_scan_token", "") or "").strip() if vs_manifest else ""
        total_scan_stations = int(getattr(vs_manifest, "total_scan_stations", 0) or 0) if vs_manifest else 0
        lidar_mean_density_m2 = round(float(getattr(vs_manifest, "lidar_mean_density_m2", 0.0) or 0.0), 2) if vs_manifest else 0.0
        digital_doubles_count = int(getattr(vs_manifest, "digital_doubles_count", 0) or 0) if vs_manifest else 0

        metrics = {"""

content = content.replace("        metrics = {", telemetry_block)

# Insert into metrics dictionary
metrics_block = """            "post_schedule_cleared": post_schedule_cleared,
            "picture_car_token": picture_car_token,
            "fleet_unit_count": fleet_unit_count,
            "convoy_max_speed_mps": convoy_max_speed_mps,
            "min_effective_mu": min_effective_mu,
            "volumetric_scan_token": volumetric_scan_token,
            "total_scan_stations": total_scan_stations,
            "lidar_mean_density_m2": lidar_mean_density_m2,
            "digital_doubles_count": digital_doubles_count,"""
            
content = content.replace('            "post_schedule_cleared": post_schedule_cleared,', metrics_block)

with open("omni_director/agents/agent.py", "w") as f:
    f.write(content)
