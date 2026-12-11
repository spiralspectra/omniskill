with open("omni_director/presets.py", "r") as f:
    lines = f.readlines()

new_lines = []
skip = False
for line in lines:
    if line.strip() == "try:":
        if len(new_lines) > 0 and new_lines[-1].strip() == "try:":
            # This is the bad insertion
            new_lines.pop()
            # we need to remove up to the 'pass'
            skip = True
            continue
    if skip and line.strip() == "pass":
        skip = False
        continue
    if skip:
        continue
    new_lines.append(line)

content = "".join(new_lines)
# Remove the bad import manually
content = content.replace("try:\n    from omni_director.tools.picture_car_logistics import compile_picture_car_manifest\n    from omni_director.tools.lidar_photogrammetry import compile_volumetric_scan_manifest\nexcept ImportError:\n    pass\n\n", "")

# Add imports at the very top of the file
import_stmt = """
try:
    from omni_director.tools.picture_car_logistics import compile_picture_car_manifest
    from omni_director.tools.lidar_photogrammetry import compile_volumetric_scan_manifest
except ImportError:
    pass
"""
content = import_stmt + content

with open("omni_director/presets.py", "w") as f:
    f.write(content)

