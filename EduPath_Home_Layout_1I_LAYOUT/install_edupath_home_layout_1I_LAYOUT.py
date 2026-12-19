# -*- coding: utf-8 -*-
r"""Safe additive installer for EduPath AI Home 6-zone layout V1.

python install_edupath_home_layout_1I_LAYOUT.py --dry-run [--root D:\\EduPath_AI]
python install_edupath_home_layout_1I_LAYOUT.py [--root D:\EduPath_AI]

Adds only one CSS + one JS, and exactly two links in eaut.html.
Does not alter existing sections/IDs, theme, roadmap, model, API, or localStorage.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = {
    "css/eaut_home_layout_v1.css": HERE / "css/eaut_home_layout_v1.css",
    "js/eaut_home_layout_v1.js": HERE / "js/eaut_home_layout_v1.js",
}
LINKS = (
    '<link rel="stylesheet" href="css/eaut_home_layout_v1.css">',
    '<script src="js/eaut_home_layout_v1.js" defer></script>',
)

def fail(reason: str) -> None:
    print("RESULT: STOP - " + reason)
    sys.exit(1)

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def run(root: Path, dry_run: bool) -> None:
    front = root / "07_Frontend"
    html_file = front / "eaut.html"
    if not html_file.is_file():
        fail("Khong tim thay 07_Frontend/eaut.html")
    for rel, src in FILES.items():
        if not src.is_file():
            fail("Goi cai dat thieu file: " + rel)
    original = html_file.read_bytes()
    bom = original.startswith(b"\xef\xbb\xbf")
    try:
        html = original.decode("utf-8-sig")
    except UnicodeDecodeError:
        fail("eaut.html khong phai UTF-8")
    required = (
        'id="home" class="hero"',
        'id="personalDashboardSection"',
        'id="epMainNav"',
        'src="js/eaut_spa_navigation.js"',
        'href="css/eaut_home_polish_v1.css"',
        'href="css/eaut_home_hero_dark_v1b.css"',
        'src="js/eaut_daily_tasks_v1.js"',
    )
    for text in required:
        if text not in html:
            fail("Khong tim thay moc giao dien: " + text)
    if html.count("</head>") != 1 or html.count("</body>") != 1:
        fail("HTML khong co du mot moc </head> va </body>")

    present = tuple(link in html for link in LINKS)
    files_present = tuple((front / rel).exists() for rel in FILES)
    if any(present) or any(files_present):
        if (all(present) and all(files_present) and
            all(html.count(link) == 1 for link in LINKS) and
            all((front / rel).is_file() and (front / rel).read_bytes() == src.read_bytes()
                for rel, src in FILES.items())):
            print("RESULT: ALREADY_INSTALLED - Khong thay doi file")
            return
        fail("Phat hien file trung ten/ban cai do, khong ghi de")

    # No movement of old markup. New links after all existing CSS and JS.
    newline = "\r\n" if "\r\n" in html else "\n"
    updated = html.replace("</head>", "    " + LINKS[0] + newline + "</head>", 1)
    updated = updated.replace("</body>", "    " + LINKS[1] + newline + "</body>", 1)
    patched = updated.encode("utf-8-sig" if bom else "utf-8")

    if dry_run:
        print("===== EDUPATH HOME LAYOUT - DRY RUN =====")
        print("RESULT: DRY RUN PASS")
        print("HTML REFERENCES TO ADD: 2")
        print("NEW CSS: 1 | NEW JS: 1")
        print("SOURCE FILES MODIFIED: 0")
        return

    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup = root / "99_Backups" / f"EDUPATH_HOME_LAYOUT_{stamp}"
    created = []
    try:
        backup.mkdir(parents=True, exist_ok=False)
        (backup / "eaut.html.before_home_layout").write_bytes(original)
        (backup / "manifest.json").write_text(
            json.dumps({
                "checkpoint": "EDUPATH_HOME_LAYOUT_V1",
                "original_html_sha256": sha(original),
                "patched_html_sha256": sha(patched),
                "added_file_sha256": {rel: sha(src.read_bytes()) for rel, src in FILES.items()},
                "backup_html": "eaut.html.before_home_layout",
                "previous_patches_preserved": True,
            }, indent=2, ensure_ascii=False), encoding="utf-8")
        for rel, src in FILES.items():
            dest = front / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as out:
                created.append(dest)
                out.write(src.read_bytes())
        html_file.write_bytes(patched)
        if html_file.read_bytes() != patched or not all(html_file.read_bytes().count(link.encode("utf-8")) == 1 for link in LINKS):
            raise RuntimeError("Link verification failed")
    except Exception as exc:
        if html_file.is_file() and html_file.read_bytes() != original:
            html_file.write_bytes(original)
        for f in created:
            try:
                f.unlink()
            except OSError:
                pass
        fail("Cai dat loi; HTML da duoc khoi phuc: " + str(exc))

    print("===== EDUPATH AI - HOME SIX-ZONE LAYOUT V1 =====")
    print("RESULT: INSTALL PASS")
    print("NEW CSS FILES: 1")
    print("NEW JS FILES: 1")
    print("HTML REFERENCES ADDED: 2")
    print("BACKUP: " + str(backup))
    print("EXISTING HERO, DASHBOARD, TASKS, ANALYTICS MODIFIED: 0")
    print("EXISTING CSS/JS OVERWRITTEN: 0")
    print("THEME/IMAGES/LOCALSTORAGE/BACKEND/MODELS MODIFIED: 0")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=r"D:\EduPath_AI")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    run(Path(args.root), args.dry_run)
