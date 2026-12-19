# -*- coding: utf-8 -*-
"""Non-destructive, versioned CSS-only install for EduPath AI Home hero Dark Mode.

Usage: python install_edupath_hero_dark_1I1B.py [--root D:\\EduPath_AI]

- Adds css/eaut_home_hero_dark_v1b.css (fails if file already exists).
- Adds exactly one CSS link after the 1I.1 daily-tasks CSS.
- Backs up the original eaut.html and produces a SHA-256 manifest.
- Does NOT change existing CSS/JS, theme, images, LocalStorage, API or data.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import sys
from pathlib import Path

CSS_REL = "css/eaut_home_hero_dark_v1b.css"
LINK = f'<link rel="stylesheet" href="{CSS_REL}">'
ANCHOR = '<link rel="stylesheet" href="css/eaut_daily_tasks_v1.css">'
PRECONDITION = '<link rel="stylesheet" href="css/eaut_home_polish_v1.css">'
PACKAGE = Path(__file__).resolve().parent
SOURCE_CSS = PACKAGE / CSS_REL


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fail(reason: str) -> None:
    print("RESULT: STOP - " + reason)
    sys.exit(1)


def install(root: Path) -> None:
    html_path = root / "07_Frontend" / "eaut.html"
    destination = root / "07_Frontend" / CSS_REL
    if not html_path.is_file() or not SOURCE_CSS.is_file():
        fail("Khong tim thay eaut.html hoac CSS trong goi patch")
    try:
        html_original = html_path.read_bytes()
        html = html_original.decode("utf-8-sig")
    except UnicodeDecodeError:
        fail("eaut.html khong phai UTF-8")

    # Be idempotent only for a complete installation of this exact package.
    if LINK in html or destination.exists():
        if (html.count(LINK) == 1 and destination.is_file()
                and destination.read_bytes() == SOURCE_CSS.read_bytes()):
            print("RESULT: ALREADY_INSTALLED - Khong thay doi file")
            return
        fail("Patch dang cai dat do hoac file trung ten; khong ghi de")

    if html.count(ANCHOR) != 1 or html.count(PRECONDITION) != 1:
        fail("Khong khop HTML cua ban 1I.1; khong tu y sua")
    if 'id="home" class="hero"' not in html:
        fail("Khong tim thay Home hero; khong tu y sua")
    if not (root / "07_Frontend" / "css" / "eaut_home_polish_v1.css").is_file():
        fail("Thieu eaut_home_polish_v1.css")

    newline = "\r\n" if "\r\n" in html else "\n"
    updated = html.replace(ANCHOR, ANCHOR + newline + LINK, 1)
    bom = html_original.startswith(b"\xef\xbb\xbf")
    html_new = updated.encode("utf-8-sig" if bom else "utf-8")
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup_dir = root / "99_Backups" / f"EDUPATH_HOME_HERO_1I1B_{stamp}"

    created_css = False
    try:
        backup_dir.mkdir(parents=True, exist_ok=False)
        (backup_dir / "eaut.html.before_1I1B").write_bytes(html_original)
        manifest = {
            "checkpoint": "EDUPATH_HOME_HERO_1I1B",
            "original_html_sha256": sha(html_original),
            "patched_html_sha256": sha(html_new),
            "new_css_sha256": sha(SOURCE_CSS.read_bytes()),
            "new_css": CSS_REL,
        }
        (backup_dir / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("xb") as output:
            output.write(SOURCE_CSS.read_bytes())
        created_css = True
        html_path.write_bytes(html_new)
        if (html_path.read_bytes().count(LINK.encode("utf-8")) != 1
                or destination.read_bytes() != SOURCE_CSS.read_bytes()):
            raise RuntimeError("Xac minh patch khong thanh cong")
    except Exception as exc:
        # Restore only assets that this installer owns.
        if html_path.is_file() and html_path.read_bytes() != html_original:
            html_path.write_bytes(html_original)
        if created_css:
            try:
                destination.unlink()
            except OSError:
                pass
        fail(f"Cai dat loi, da khoi phuc HTML: {exc}")

    print("===== EDUPATH HOME - STEP 1I.1B =====")
    print("RESULT: INSTALL PASS")
    print("NEW CSS FILES: 1")
    print("HTML REFERENCES ADDED: 1")
    print(f"BACKUP: {backup_dir}")
    print("LIGHT MODE MODIFIED: 0")
    print("EXISTING CSS/JS OVERWRITTEN: 0")
    print("THEME/BACKGROUND/DATA MODIFIED: 0")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=r"D:\EduPath_AI")
    args = parser.parse_args()
    install(Path(args.root))
