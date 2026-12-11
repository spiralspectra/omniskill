with open("omni_director/agents/agent.py", "r") as f:
    content = f.read()

content = content.replace(
'''        "master_storyboard_layers",
        "master_post_schedule_cpm",
        "master_post_schedule_cpm",
        "master_otio_coherence",''',
'''        "master_storyboard_layers",
        "master_picture_car",
        "master_volumetric_scan",
        "master_post_schedule_cpm",
        "master_otio_coherence",'''
)

content = content.replace(
'''            "storyboard_layers_spec",
            "post_finishing_spec",''',
'''            "storyboard_layers_spec",
            "picture_car_spec",
            "volumetric_scan_spec",
            "post_finishing_spec",'''
)

with open("omni_director/agents/agent.py", "w") as f:
    f.write(content)
