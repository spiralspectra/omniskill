import re

with open("omni_director/agents/agent.py", "r") as f:
    content = f.read()

# 1. Update synthesize_custom_bible in agent.py
if "master_picture_car" not in content:
    content = content.replace('"master_storyboard_layers",', '"master_storyboard_layers",\n        "master_picture_car",\n        "master_volumetric_scan",')
    content = content.replace('"storyboard_layers_spec",', '"storyboard_layers_spec",\n        "picture_car_spec",\n        "volumetric_scan_spec",')
    
with open("omni_director/agents/agent.py", "w") as f:
    f.write(content)
