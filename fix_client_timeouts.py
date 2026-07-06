import os
import re

project_root = r"c:\Users\user\Desktop\knowledge\verification\modules"
for root, _, files in os.walk(project_root):
    for f in files:
        if f.endswith(".py"):
            path = os.path.join(root, f)
            with open(path, "r", encoding="utf-8") as file:
                content = file.read()
            
            # Replace httpx.AsyncClient(base_url=base_url) 
            # with httpx.AsyncClient(base_url=base_url, timeout=config.get("api", {}).get("timeout_seconds", 120.0))
            new_content = re.sub(r"httpx\.AsyncClient\(base_url=base_url\)", 'httpx.AsyncClient(base_url=base_url, timeout=config.get("api", {}).get("timeout_seconds", 120.0))', content)
            
            if new_content != content:
                with open(path, "w", encoding="utf-8") as file:
                    file.write(new_content)
                print(f"Fixed client timeout in {path}")
