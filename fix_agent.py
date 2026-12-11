with open("omni_director/agents/agent.py", "r") as f:
    content = f.read()

# restore bad replace
content = content.replace('"master_storyboard_layers",\n        "master_picture_car",\n        "master_volumetric_scan",', '"master_storyboard_layers",')
content = content.replace('"storyboard_layers_spec",\n        "picture_car_spec",\n        "volumetric_scan_spec",', '"storyboard_layers_spec",')

with open("omni_director/agents/agent.py", "w") as f:
    f.write(content)
