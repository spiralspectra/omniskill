with open("omni_director/presets.py", "r") as f:
    lines = f.readlines()

new_code_start = -1
for i, line in enumerate(lines):
    if line.startswith("_DOMAIN_PICTURE_CAR_CALIBRATIONS = {"):
        new_code_start = i
        break

if new_code_start != -1:
    new_code = lines[new_code_start:]
    lines = lines[:new_code_start]
    
    insert_idx = -1
    for i, line in enumerate(lines):
        if line.startswith("def _hydrate_bible_domain_specs"):
            insert_idx = i
            break
            
    if insert_idx != -1:
        lines = lines[:insert_idx] + new_code + lines[insert_idx:]
        
    with open("omni_director/presets.py", "w") as f:
        f.writelines(lines)
