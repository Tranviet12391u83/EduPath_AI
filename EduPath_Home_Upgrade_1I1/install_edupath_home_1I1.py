# -*- coding: utf-8 -*-
"""Safe additive installer for EduPath AI Home 1I.1.

Usage (PowerShell):
  & "D:\EduPath_AI\.venv\Scripts\python.exe" "<extracted_path>\install_edupath_home_1I1.py"

Does not read or modify app data, API credentials, LocalStorage, model files,
existing CSS/JS implementations or the theme controller.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import shutil
import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent
FILES = {
    "css/eaut_home_polish_v1.css": PACKAGE / "css" / "eaut_home_polish_v1.css",
    "css/eaut_daily_tasks_v1.css": PACKAGE / "css" / "eaut_daily_tasks_v1.css",
    "js/eaut_daily_tasks_v1.js": PACKAGE / "js" / "eaut_daily_tasks_v1.js",
}
CSS_ANCHOR = '<link rel="stylesheet" href="css/eaut_theme_background_v1.css">'
JS_ANCHOR = '<script src="js/eaut_v2_csv_export_ui.js"></script>'
LINKS = [
    '<link rel="stylesheet" href="css/eaut_home_polish_v1.css">',
    '<link rel="stylesheet" href="css/eaut_daily_tasks_v1.css">',
    '<script src="js/eaut_daily_tasks_v1.js" defer></script>',
]

def fail(reason: str) -> None:
    print("RESULT: STOP - " + reason)
    sys.exit(1)

def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def install(root: Path) -> None:
    frontend = root / "07_Frontend"
    html_path = frontend / "eaut.html"
    if not html_path.is_file():
        fail("Khong tim thay 07_Frontend/eaut.html")
    for rel, src in FILES.items():
        if not src.is_file():
            fail(f"Goi cai dat thieu: {rel}")
    html_bytes = html_path.read_bytes()
    bom = html_bytes.startswith(b"\xef\xbb\xbf")
    try:
        html = html_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        fail("eaut.html khong dung ma hoa UTF-8")
    if "id=\"personalDashboardSection\"" not in html:
        fail("Khong tim thay Dashboard, dung phien ban HTML khac")

    existing_links = sum(link in html for link in LINKS)
    if existing_links:
        if existing_links == len(LINKS) and all(
            (frontend / rel).is_file() and
            (frontend / rel).read_bytes() == src.read_bytes()
            for rel, src in FILES.items()
        ):
            print("RESULT: ALREADY_INSTALLED - Khong thay doi file")
            return
        fail("Da co mot phan patch hoac patch khac: khong ghi de")

    if html.count(CSS_ANCHOR) != 1 or html.count(JS_ANCHOR) != 1:
        fail("Moc chen CSS/JS khong khop: khong sua HTML")
    for rel in FILES:
        if (frontend / rel).exists():
            fail(f"File dich da ton tai: {rel}; khong ghi de")

    newline = "\r\n" if "\r\n" in html else "\n"
    css_markup = newline + newline.join(LINKS[:2])
    html_new = html.replace(CSS_ANCHOR, CSS_ANCHOR + css_markup, 1)
    html_new = html_new.replace(JS_ANCHOR, JS_ANCHOR + newline + LINKS[2], 1)
    html_new_bytes = html_new.encode("utf-8-sig" if bom else "utf-8")

    backup_parent = root / "99_Backups"
    timestamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup_dir = backup_parent / f"EDUPATH_HOME_1I1_{timestamp}"
    original_hash = digest(html_bytes)
    created = []
    changed_html = False
    try:
        backup_dir.mkdir(parents=True, exist_ok=False)
        (backup_dir / "eaut.html.before_1I1").write_bytes(html_bytes)
        manifest = {
            "checkpoint": "EDUPATH_HOME_1I1",
            "original_html_sha256": original_hash,
            "updated_html_sha256": digest(html_new_bytes),
            "new_files_sha256": {rel: digest(src.read_bytes()) for rel, src in FILES.items()},
            "backup_file": "eaut.html.before_1I1",
        }
        (backup_dir / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        # Copy new versioned assets only; do not overwrite old sources.
        for rel, src in FILES.items():
            dst = frontend / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            with dst.open("xb") as output:
                output.write(src.read_bytes())
            created.append(dst)
        # Final step: patch only the two CSS links and one JS link.
        html_path.write_bytes(html_new_bytes)
        changed_html = True
        if any(html_path.read_bytes().count(link.encode("utf-8")) != 1 for link in LINKS):
            raise RuntimeError("Khong xac nhan du 3 link sau khi cai dat")
    except Exception as exc:
        if changed_html or digest(html_path.read_bytes()) != original_hash:
            html_path.write_bytes(html_bytes)
        for dst in created:
            try:
                dst.unlink()
            except OSError:
                pass
        fail(f"Cai dat khong hoan tat (da khoi phuc HTML): {exc}")

    print("===== EDUPATH HOME - STEP 1I.1 =====")
    print("RESULT: INSTALL PASS")
    print("NEW CSS FILES: 2")
    print("NEW JS FILES: 1")
    print("HTML REFERENCES ADDED: 3")
    print(f"BACKUP: {backup_dir}")
    print("EXISTING CSS/JS OVERWRITTEN: 0")
    print("THEME AND BACKGROUND FILES MODIFIED: 0")
    print("LOCALSTORAGE / BACKEND / MODELS MODIFIED: 0")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=r"D:\EduPath_AI", help="EduPath AI project root")
    args = parser.parse_args()
    install(Path(args.root))
