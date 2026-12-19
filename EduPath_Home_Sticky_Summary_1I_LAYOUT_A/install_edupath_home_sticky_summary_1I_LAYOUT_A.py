# -*- coding: utf-8 -*-
"""Add-on installer: sticky home sidebars and roadmap quick summary. No overwrite."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = {
    'css/eaut_home_sticky_summary_v1.css': HERE / 'css/eaut_home_sticky_summary_v1.css',
    'js/eaut_home_sticky_summary_v1.js': HERE / 'js/eaut_home_sticky_summary_v1.js',
}
LINKS = (
    '<link rel="stylesheet" href="css/eaut_home_sticky_summary_v1.css">',
    '<script src="js/eaut_home_sticky_summary_v1.js" defer></script>',
)
PREREQS = (
    'id="home" class="hero"',
    'id="personalDashboardSection"',
    'href="css/eaut_home_layout_v1.css"',
    'src="js/eaut_home_layout_v1.js"',
    'src="js/eaut_roadmap_store.js"',
    'src="js/eaut_dashboard_controller.js"',
)

def digest(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def fail(message: str) -> None:
    print('RESULT: STOP - ' + message)
    sys.exit(1)

def install(root: Path, dry_run: bool) -> None:
    html_path = root / '07_Frontend' / 'eaut.html'
    front = html_path.parent
    if not html_path.is_file():
        fail('Khong tim thay eaut.html')
    if any(not src.is_file() for src in FILES.values()):
        fail('Goi cai dat thieu CSS hoac JS')
    original = html_path.read_bytes()
    has_bom = original.startswith(b'\xef\xbb\xbf')
    try:
        html = original.decode('utf-8-sig')
    except UnicodeDecodeError:
        fail('HTML khong phai UTF-8')
    for item in PREREQS:
        if item not in html:
            fail('Thieu moc kiem tra: ' + item)
    for rel in ('css/eaut_home_layout_v1.css', 'js/eaut_home_layout_v1.js'):
        if not (front / rel).is_file():
            fail('Chua cai dat Home Layout V1: ' + rel)
    if html.count('</head>') != 1 or html.count('</body>') != 1:
        fail('Thieu moc HTML duy nhat')
    present = [link in html for link in LINKS]
    present_files = [(front / rel).exists() for rel in FILES]
    if any(present) or any(present_files):
        if all(present) and all(present_files) and all(html.count(link)==1 for link in LINKS) and all(
            (front / rel).is_file() and (front / rel).read_bytes() == src.read_bytes()
            for rel, src in FILES.items()
        ):
            print('RESULT: ALREADY_INSTALLED - No changes')
            return
        fail('File moi da ton tai, khong ghi de')
    newline = '\r\n' if '\r\n' in html else '\n'
    changed = html.replace('</head>', '    ' + LINKS[0] + newline + '</head>', 1)
    changed = changed.replace('</body>', '    ' + LINKS[1] + newline + '</body>', 1)
    patched = changed.encode('utf-8-sig' if has_bom else 'utf-8')
    if dry_run:
        print('===== EDUPATH HOME STICKY SUMMARY - PRECHECK =====')
        print('RESULT: DRY RUN PASS')
        print('FILES TO ADD: 2 | HTML LINKS TO ADD: 2 | SOURCE MODIFIED: 0')
        return
    timestamp = dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    backup = root / '99_Backups' / ('EDUPATH_HOME_LAYOUT_A_' + timestamp)
    created = []
    try:
        backup.mkdir(parents=True, exist_ok=False)
        (backup / 'eaut.html.before_sticky_summary').write_bytes(original)
        (backup / 'manifest.json').write_text(json.dumps({
            'version': 'EDUPATH_HOME_STICKY_SUMMARY_1I_LAYOUT_A',
            'old_html_sha256': digest(original),
            'new_html_sha256': digest(patched),
            'added_files': {name: digest(src.read_bytes()) for name, src in FILES.items()},
            'source_files_overwritten': 0,
        }, indent=2), encoding='utf-8')
        for rel, src in FILES.items():
            dest = front / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open('xb') as out:
                created.append(dest)
                out.write(src.read_bytes())
        # Atomic HTML replacement. The original bytes remain in the backup above.
        temp = html_path.with_name('eaut.html.pending_home_layout_A')
        with temp.open('xb') as out:
            out.write(patched)
        try:
            os.replace(temp, html_path)
        finally:
            if temp.exists(): temp.unlink()
        current = html_path.read_bytes()
        if current != patched or any(current.count(link.encode('utf-8')) != 1 for link in LINKS):
            raise RuntimeError('Verification failed')
    except Exception as error:
        if html_path.is_file() and html_path.read_bytes() != original:
            html_path.write_bytes(original)
        for item in created:
            try: item.unlink()
            except OSError: pass
        fail('INSTALL FAIL - Rollback performed: ' + str(error))
    print('===== EDUPATH HOME - STEP 1I LAYOUT A =====')
    print('RESULT: INSTALL PASS')
    print('NEW CSS FILES: 1')
    print('NEW JS FILES: 1')
    print('HTML REFERENCES ADDED: 2')
    print('BACKUP: ' + str(backup))
    print('EXISTING HTML COMPONENTS MOVED: 0')
    print('EXISTING CSS/JS OVERWRITTEN: 0')
    print('THEME / ROADMAP / LOCALSTORAGE / BACKEND MODIFIED: 0')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', default=r'D:\EduPath_AI')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    install(Path(args.root), args.dry_run)
