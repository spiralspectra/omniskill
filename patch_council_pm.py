with open("omni_director/agents/council.py", "r") as f:
    content = f.read()

old_pm_064 = """            ProductFeatureProposal(
                feature_id="PM-FEAT-064",
                title="Post-Production Critical-Path (CPM) Finishing Schedule, Suite Bookings & Air-Date Engine",
                problem_statement="Complex VFX/Sound mastering pipelines require strict reverse-scheduled CPM milestone tracking from the air-date to prevent late deliveries and unbudgeted rush overtime.",
                proposed_solution="Ship `omni_director.tools.post_schedule_cpm` to calculate a 12-stage critical-path finishing schedule, allocating total AICP post-budget dollars, enforcing >=24h broadcast air-date buffers, and exporting deterministic `.ics` finishing suite calendar bookings and Gantt `.csv` charts.",
                target_modules=["omni_director/tools/post_schedule_cpm.py", "omni_director/schemas.py", "omni_director/agents/council.py"],
                priority="P0",
                status="implemented",
            ),
        ]"""

new_pm_065_066 = """            ProductFeatureProposal(
                feature_id="PM-FEAT-064",
                title="Post-Production Critical-Path (CPM) Finishing Schedule, Suite Bookings & Air-Date Engine",
                problem_statement="Complex VFX/Sound mastering pipelines require strict reverse-scheduled CPM milestone tracking from the air-date to prevent late deliveries and unbudgeted rush overtime.",
                proposed_solution="Ship `omni_director.tools.post_schedule_cpm` to calculate a 12-stage critical-path finishing schedule, allocating total AICP post-budget dollars, enforcing >=24h broadcast air-date buffers, and exporting deterministic `.ics` finishing suite calendar bookings and Gantt `.csv` charts.",
                target_modules=["omni_director/tools/post_schedule_cpm.py", "omni_director/schemas.py", "omni_director/agents/council.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-065",
                title="Picture Car Fleet, Insert Trailer & Rolling Roadblock Logistics Engine",
                problem_statement="High-kinetic automotive setups require physical evaluation of friction mu, payload towing ratings, min safe convoy gaps, and Rolling Roadblock ITC clearances.",
                proposed_solution="Ship `omni_director.tools.picture_car_logistics` implementing payload-degraded mu simulation, kinematic braking distance verification, and export of convoy spacing physics CSVs and load sheets.",
                target_modules=["omni_director/tools/picture_car_logistics.py", "omni_director/schemas.py", "omni_director/agents/council.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-066",
                title="Volumetric LiDAR Scanning, Photogrammetry & Digital Double Acquisition Engine",
                problem_statement="VFX matchmove and virtual production environments require dense point clouds, strict RMSE registration limits, cross-polarized specular suppression, and explicit digital double consent tracking.",
                proposed_solution="Ship `omni_director.tools.lidar_photogrammetry` to synthesize Lidar pulses, compute cross-polarized overlaps, track 4D Lightstage digital double blends, and ensure VFX turnover/matchmove bounds are cleared.",
                target_modules=["omni_director/tools/lidar_photogrammetry.py", "omni_director/schemas.py", "omni_director/agents/council.py"],
                priority="P0",
                status="implemented",
            ),
        ]"""

content = content.replace(old_pm_064, new_pm_065_066)

with open("omni_director/agents/council.py", "w") as f:
    f.write(content)
print("Patched ProductManagerAgent successfully")
