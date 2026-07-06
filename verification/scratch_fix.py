import os
modules_dir = 'verification/modules'
for f in os.listdir(modules_dir):
    if not f.endswith('.py'): continue
    path = os.path.join(modules_dir, f)
    with open(path, 'r', encoding='utf-8') as file:
        content = file.read()
    if '"artifacts": {,' in content:
        content = content.replace('"artifacts": {,', '"artifacts": {},')
        with open(path, 'w', encoding='utf-8') as file:
            file.write(content)
print('Fixed syntax errors')
