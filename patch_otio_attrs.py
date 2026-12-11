with open("omni_director/tools/otio_coherence.py", "r") as f:
    content = f.read()

# Update docstring
content = content.replace("23 cross-department coherence checks (`CHK-01`..`CHK-23`).", "25 cross-department coherence checks (`CHK-01`..`CHK-25`).")
content = content.replace("Evaluates all 23 cross-department coherence pairs (`CHK-01` through `CHK-23`)", "Evaluates all 25 cross-department coherence pairs (`CHK-01` through `CHK-25`)")


# Add to OTIO_RECONCILED_MASTER_ATTRS
old_master_attrs = """    "master_storyboard_layers",
    "master_post_schedule_cpm",
    "master_insurance_wrap",
)"""
new_master_attrs = """    "master_storyboard_layers",
    "master_post_schedule_cpm",
    "master_insurance_wrap",
    "master_picture_car",
    "master_volumetric_scan",
)"""
content = content.replace(old_master_attrs, new_master_attrs)

# Add to OTIO_RECONCILED_SCENE_ATTRS
old_scene_attrs = """    "storyboard_layers_spec",
    "post_finishing_spec",
    "otio_sync_token",
)"""
new_scene_attrs = """    "storyboard_layers_spec",
    "post_finishing_spec",
    "picture_car_spec",
    "volumetric_scan_spec",
    "otio_sync_token",
)"""
content = content.replace(old_scene_attrs, new_scene_attrs)

with open("omni_director/tools/otio_coherence.py", "w") as f:
    f.write(content)
print("Patched OTIO ATTRS successfully")
