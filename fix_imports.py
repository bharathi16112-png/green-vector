import os
import re

def fix_imports(dir_path):
    for root, _, files in os.walk(dir_path):
        for file in files:
            if not file.endswith(('.ts', '.tsx')): continue
            path = os.path.join(root, file)
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            def replacer(match):
                prefix = match.group(1) or ''
                imports = match.group(2)
                # Calculate depth from apps/web
                rel_path = os.path.relpath(path, 'apps/web')
                depth = rel_path.count(os.sep)
                new_path = '../' * depth + 'packages/types'
                return f'import {prefix}{{{imports}}} from \'{new_path}\';'

            new_content = re.sub(r'import\s+(type\s+)?{([^}]+)}\s+from\s+[\'\"].*?packages/types[\'\"];?', replacer, content)
            if new_content != content:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                print(f'Fixed {path}')

fix_imports('apps/web/src')
