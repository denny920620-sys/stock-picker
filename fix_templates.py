"""
修复HTML模板文件 - 取消转义
"""
from pathlib import Path
import html

templates_dir = Path(__file__).parent / 'backend' / 'web' / 'templates'

print("Fixing HTML templates...")
print()

for template_file in templates_dir.glob('*.html'):
    print(f"Processing: {template_file.name}")

    content = template_file.read_text(encoding='utf-8')

    if '&lt;' in content or '&gt;' in content:
        print(f"  Found escaped HTML entities, fixing...")
        fixed_content = html.unescape(content)
        template_file.write_text(fixed_content, encoding='utf-8')
        print(f"  Fixed!")
    else:
        print(f"  Already OK")

print()
print("All templates fixed!")
