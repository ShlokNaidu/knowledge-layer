import os
import re

project_root = r"c:\Users\user\Desktop\knowledge\knowledge_service"
for root, _, files in os.walk(project_root):
    for f in files:
        if f.endswith(".py"):
            path = os.path.join(root, f)
            with open(path, "r", encoding="utf-8") as file:
                content = file.read()
            # Replace lines that only contain "pass" or "        pass" with "        ..."
            # Let's just use regex to replace pass on its own line with ...
            new_content = re.sub(r"^\s*pass\s*$", lambda m: m.group(0).replace("pass", "..."), content, flags=re.MULTILINE)
            if new_content != content:
                with open(path, "w", encoding="utf-8") as file:
                    file.write(new_content)
                print(f"Fixed {path}")
