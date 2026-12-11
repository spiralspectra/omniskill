with open("omni_director/presets.py", "r") as f:
    content = f.read()

content = content.replace("        try:\n            \nfrom omni_director.tools.storyboard_layer_split import compile_storyboard_layers_manifest", 
"        try:\n            from omni_director.tools.storyboard_layer_split import compile_storyboard_layers_manifest")

with open("omni_director/presets.py", "w") as f:
    f.write(content)
