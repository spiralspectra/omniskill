import re
with open("omni_director/__init__.py", "r") as f:
    lines = f.readlines()

new_lines = []
skip = False
for line in lines:
    if "PictureCarStatusEnum," in line:
        continue
    if "ChassisDynoSpec," in line:
        continue
    if "ConvoyTelemetrySpec," in line:
        continue
    if "ScenePictureCarSpec," in line:
        continue
    if '"PictureCarStatusEnum"' in line:
        continue
    if '"ChassisDynoSpec"' in line:
        continue
    if '"ConvoyTelemetrySpec"' in line:
        continue
    if '"ScenePictureCarSpec"' in line:
        continue
    new_lines.append(line)

with open("omni_director/__init__.py", "w") as f:
    f.writelines(new_lines)
