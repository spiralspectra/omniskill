with open("omni_director/agents/agent.py", "r") as f:
    content = f.read()

import re

# 1. Master specs reset
content = re.sub(
    r'("master_storyboard_layers",\s*)\n(\s*"master_post_schedule_cpm",)',
    r'\1\n\2\n\2'.replace('"master_post_schedule_cpm",', '"master_picture_car",\n        "master_volumetric_scan",\n        "master_post_schedule_cpm",'),
    content,
    count=1
)

# 2. Scene specs reset
content = re.sub(
    r'("storyboard_layers_spec",\s*)\n(\s*"post_finishing_spec",)',
    r'\1\n\2'.replace('"post_finishing_spec",', '"picture_car_spec",\n            "volumetric_scan_spec",\n            "post_finishing_spec",'),
    content,
    count=1
)

with open("omni_director/agents/agent.py", "w") as f:
    f.write(content)
