import re
with open("omni_director/presets.py", "r") as f:
    content = f.read()

content = content.replace("print('IMPORT ERROR:', e)", "import traceback; traceback.print_exc()")
with open("omni_director/presets.py", "w") as f:
    f.write(content)
