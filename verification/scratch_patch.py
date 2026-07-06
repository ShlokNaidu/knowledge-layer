import os
import re

modules_dir = 'verification/modules'
files = [f for f in os.listdir(modules_dir) if f.endswith('.py') and not f in ['15_ui.py', '06_database.py', '12_conversation.py', '16_code_audit.py', '07_planner.py', '08_retrieval.py', '__init__.py']]

for f in files:
    path = os.path.join(modules_dir, f)
    with open(path, 'r', encoding='utf-8') as file:
        content = file.read()
        
    if 'verification.framework.error_classifier' in content:
        continue
        
    import_insert = 'from verification.framework.error_classifier import classify\n'
    content = content.replace('from verification.framework.timing import timing_framework\n', 'from verification.framework.timing import timing_framework\n' + import_insert)
    
    init_replace = r'(status = "PASS"\s*(?:\n\s*artifacts = \{\})?)'
    content = re.sub(init_replace, r'\1\n        evidence = {\n            "key_observations": [],\n            "artifact_paths": []\n        }\n        error_class = None', content, count=1)
    
    content = re.sub(r'except Exception as e:\n(\s*)errors\.append\((.*?)\)\n(\s*)status = "FAIL"', r'except Exception as e:\n\1errors.append(\2)\n\3status = "FAIL"\n\3error_class = classify(e).value', content)
    
    ret_pattern = r'return \{\s*"status": [^,]+,\s*"metrics": [^,]+,\s*"logs": [^,]+,\s*"errors": [^,]+(?:,\s*"artifacts": [^\}]+)?\s*\}'
    
    def replacer(match):
        text = match.group(0)
        text = text.rsplit('}', 1)[0].strip()
        if '"artifacts"' not in text:
            text += ',\n            "artifacts": {}'
        text += ',\n            "evidence": evidence,\n            "error_classification": error_class\n        }'
        return text
        
    content = re.sub(ret_pattern, replacer, content)
    
    with open(path, 'w', encoding='utf-8') as file:
        file.write(content)
        
print('Patched remaining modules')
