# -*- coding: utf-8 -*-
"""Non-destructive patch: constrain Home sticky sidebars above the bottom summary.

Usage:
  python install_edupath_sticky_boundary_1I_LAYOUT_A2.py --dry-run
  python install_edupath_sticky_boundary_1I_LAYOUT_A2.py
  python install_edupath_sticky_boundary_1I_LAYOUT_A2.py --root D:\\EduPath_AI
"""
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
    'css/eaut_home_sticky_boundary_v1.css': HERE / 'css/eaut_home_sticky_boundary_v1.css',
    'js/eaut_home_sticky_boundary_v1.js': HERE / 'js/eaut_home_sticky_boundary_v1.js',
}
LINKS = (
    '<link rel="stylesheet" href="css/eaut_home_sticky_boundary_v1.css">',
    '<script src="js/eaut_home_sticky_boundary_v1.js" defer></script>',
)
PREREQUISITES = (
    'id="home" class="hero"',
    'id="personalDashboardSection"',
    'href="css/eaut_home_layout_v1.css"',
    'src="js/eaut_home_layout_v1.js"',
    'href="css/eaut_home_sticky_summary_v1.css"',
    'src="js/eaut_home_sticky_summary_v1.js"',
)


def stop(message: str) -> None:
    print('RESULT: STOP - ' + message)
    sys.exit(1)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def install(root: Path, dry_run: bool) -> None:
    frontend = root / '07_Frontend'
    html_file = frontend / 'eaut.html'
    if not html_file.is_file():
        stop('Thieu 07_Frontend/eaut.html')
    if any(not src.is_file() for src in FILES.values()):
        stop('Goi cai dat thieu CSS/JS')
    original = html_file.read_bytes()
    has_bom = original.startswith(b'\xef\xbb\xbf')
    try:
        html = original.decode('utf-8-sig')
    except UnicodeDecodeError:
        stop('eaut.html phai la UTF-8')
    for marker in PREREQUISITES:
        if marker not in html:
            stop('Chua co patch can thiet: ' + marker)
    for rel in (
        'css/eaut_home_layout_v1.css', 'js/eaut_home_layout_v1.js',
        'css/eaut_home_sticky_summary_v1.css', 'js/eaut_home_sticky_summary_v1.js'
    ):
        if not (frontend / rel).is_file():
            stop('Thieu file da cai: ' + rel)
    if html.count('</head>') != 1 or html.count('</body>') != 1:
        stop('HTML khong co moc duy nhat')
    existing_links = [link in html for link in LINKS]
    existing_files = [(frontend / rel).exists() for rel in FILES]
    if any(existing_links) or any(existing_files):
        if all(existing_links) and all(existing_files) and all(html.count(link) == 1 for link in LINKS) and all(
            (frontend / rel).is_file() and (frontend / rel).read_bytes() == src.read_bytes()
            for rel, src in FILES.items()
        ):
            print('RESULT: ALREADY_INSTALLED - 0 files changed')
            return
        stop('Phat hien file/HTML trung ten khac noi dung; khong ghi de')
    newline = '\r\n' if '\r\n' in html else '\n'
    changed = html.replace('</head>', '    ' + LINKS[0] + newline + '</head>', 1)
    changed = changed.replace('</body>', '    ' + LINKS[1] + newline + '</body>', 1)
    encoded = changed.encode('utf-8-sig' if has_bom else 'utf-8')
    if dry_run:
        print('===== EDUPATH STICKY OVERLAP FIX 1I_LAYOUT_A2 =====')
        print('RESULT: DRY RUN PASS')
        print('HTML REFERENCES TO ADD: 2 | NEW FILES: 2')
        print('PROJECT SOURCE MODIFIED: 0')
        return

    stamp = dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    backup = root / '99_Backups' / f'EDUPATH_STICKY_OVERLAP_FIX_A2_{stamp}'
    created = []
    pending = None
    try:
        backup.mkdir(parents=True, exist_ok=False)
        (backup / 'eaut.html.before_sticky_fix').write_bytes(original)
        (backup / 'manifest.json').write_text(json.dumps({
            'patch': 'EDUPATH_STICKY_OVERLAP_FIX_1I_LAYOUT_A2',
            'old_html_sha256': sha256(original),
            'new_html_sha256': sha256(encoded),
            'added_file_sha256': {rel: sha256(src.read_bytes()) for rel, src in FILES.items()},
            'source_files_overwritten': 0
        }, indent=2, ensure_ascii=False), encoding='utf-8')
        for rel, src in FILES.items():
            target = frontend / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as fp:
                created.append(target)
                fp.write(src.read_bytes())
        pending = html_file.with_name('eaut.html.pending_sticky_boundary_A2')
        with pending.open('xb') as fp:
            fp.write(encoded)
        os.replace(pending, html_file)
        if html_file.read_bytes() != encoded or any(
            html_file.read_bytes().count(link.encode('utf-8')) != 1 for link in LINKS
        ):
            raise RuntimeError('Kiem tra HTML sau cai dat khong dat')
    except Exception as exc:
        if html_file.exists() and html_file.read_bytes() != original:
            html_file.write_bytes(original)
        if pending is not None and pending.exists():
            pending.unlink()
        for target in created:
            try:
                target.unlink()
            except OSError:
                pass
        stop('INSTALL FAIL - rollback: ' + str(exc))

    print('===== EDUPATH STICKY OVERLAP FIX 1I_LAYOUT_A2 =====')
    print('RESULT: INSTALL PASS')
    print('NEW CSS FILES: 1')
    print('NEW JS FILES: 1')
    print('HTML REFERENCES ADDED: 2')
    print('BACKUP: ' + str(backup))
    print('HERO / DASHBOARD / SUMMARY / THEME FILES OVERWRITTEN: 0')
    print('LOCALSTORAGE / ROADMAP / BACKEND MODIFIED: 0')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', default=r'D:\EduPath_AI')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    install(Path(args.root), args.dry_run)
