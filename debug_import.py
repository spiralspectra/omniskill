import re
with open("omni_director/presets.py", "r") as f:
    content = f.read()

content = content.replace("except ImportError:\n    pass", "except ImportError as e:\n    print('IMPORT ERROR:', e)")
with open("omni_director/presets.py", "w") as f:
    f.write(content)
