import os
import re

project_root = r"c:\Users\user\Desktop\knowledge\verification\modules"
for root, _, files in os.walk(project_root):
    for f in files:
        if f.endswith(".py"):
            path = os.path.join(root, f)
            with open(path, "r", encoding="utf-8") as file:
                content = file.read()
            
            # Replace str(e) with repr(e) in exception appending
            new_content = content.replace("str(e)", "repr(e)")
            
            if new_content != content:
                with open(path, "w", encoding="utf-8") as file:
                    file.write(new_content)
                print(f"Fixed exception string in {path}")
