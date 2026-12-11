import re
with open("omni_director/__init__.py", "r") as f:
    content = f.read()

content = content.replace("VehicleModalityEnum", "PictureCarClassEnum")
content = content.replace("PictureCarStatusEnum, ChassisDynoSpec, \n    ConvoyTelemetrySpec, ScenePictureCarSpec,", "SceneConvoySpec,")
content = content.replace('"VehicleModalityEnum"', '"PictureCarClassEnum"')
content = content.replace('"PictureCarStatusEnum",\n    "ChassisDynoSpec",\n    "ConvoyTelemetrySpec",\n    "ScenePictureCarSpec",', '"SceneConvoySpec",')

with open("omni_director/__init__.py", "w") as f:
    f.write(content)

