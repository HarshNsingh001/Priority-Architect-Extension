import os
import glob

EMOJIS = ["⚡", "🔍", "📋", "🔴", "🟡", "🟢", "⚠️", "📊", "🔥", "📌", "🔗", "🚀", "⚪", "📈", "✅", "✓", "●", "⚠"]

def clean_py_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    new_lines = []
    for line in lines:
        stripped = line.strip()
        # Skip lines that are single-line comments (but keep dividers)
        if stripped.startswith('#') and not stripped.startswith('# ==') and not stripped.startswith('# ---') and not 'type:' in stripped and stripped != '#':
            continue
            
        # Strip inline comments
        if '  # ' in line and '"' not in line[line.find('  # '):] and "'" not in line[line.find('  # '):]:
            line = line.split('  # ')[0] + '\n'
            
        # Remove emojis
        for emo in EMOJIS:
            line = line.replace(emo, '')
            
        new_lines.append(line)
        
    with open(filepath, 'w', encoding='utf-8') as f:
        f.writelines(new_lines)

def clean_md_file(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception:
        return
        
    for emo in EMOJIS:
        content = content.replace(emo, '')
        
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

base_dir = r'c:\Users\harsh\OneDrive\Desktop\personal_projects\codesx\priority-architect-agent'

py_files = glob.glob(f'{base_dir}\\**\\*.py', recursive=True)
for f in py_files:
    clean_py_file(f)

md_files = glob.glob(f'{base_dir}\\**\\*.md', recursive=True)
for f in md_files:
    clean_md_file(f)

print("Done cleaning files.")
