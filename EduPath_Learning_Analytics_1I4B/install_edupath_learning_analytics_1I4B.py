# -*- coding: utf-8 -*-
"""EduPath AI additive home learning analytics installation (Checkpoint 1I.4B).

Usage:
  python install_edupath_learning_analytics_1I4B.py [--root D:\\EduPath_AI]
  python install_edupath_learning_analytics_1I4B.py --dry-run

Does not alter any existing JS/CSS, theme, roadmap, LocalStorage, database, or model.
It creates one CSS file, one JS file, and adds two links to eaut.html.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEW_ASSETS = {
    "css/eaut_learning_analytics_v1.css": HERE / "css" / "eaut_learning_analytics_v1.css",
    "js/eaut_learning_analytics_v1.js": HERE / "js" / "eaut_learning_analytics_v1.js",
}
CSS_LINK = '<link rel="stylesheet" href="css/eaut_learning_analytics_v1.css">'
JS_LINK = '<script src="js/eaut_learning_analytics_v1.js" defer></script>'
CSS_ANCHOR = '<link rel="stylesheet" href="css/eaut_home_hero_dark_v1b.css">'
JS_ANCHOR = '<script src="js/eaut_daily_tasks_v1.js" defer></script>'
PREVIOUS_ASSETS = (
    "css/eaut_home_polish_v1.css",
    "css/eaut_daily_tasks_v1.css",
    "css/eaut_home_hero_dark_v1b.css",
    "js/eaut_daily_tasks_v1.js",
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def stop(message: str) -> None:
    print("RESULT: STOP - " + message)
    sys.exit(1)


def install(root: Path, dry_run: bool) -> None:
    frontend = root / "07_Frontend"
    html_path = frontend / "eaut.html"
    if not html_path.is_file():
        stop("Khong tim thay eaut.html")
    for rel in PREVIOUS_ASSETS:
        if not (frontend / rel).is_file():
            stop(f"Thieu ban nang cap truoc do: {rel}")
    for rel, source in NEW_ASSETS.items():
        if not source.is_file():
            stop(f"File trong goi cai dat bi thieu: {rel}")
    original = html_path.read_bytes()
    bom = original.startswith(b"\xef\xbb\xbf")
    try:
        html = original.decode("utf-8-sig")
    except UnicodeDecodeError:
        stop("eaut.html phai co encoding UTF-8")

    if not ('id="personalDashboardSection"' in html and 'id="home" class="hero"' in html):
        stop("HTML hien tai khong phai phien ban EduPath da xac nhan")

    links_present = (CSS_LINK in html, JS_LINK in html)
    destinations_exist = tuple((frontend / rel).exists() for rel in NEW_ASSETS)
    if any(links_present) or any(destinations_exist):
        if (all(links_present) and all(destinations_exist) and
            html.count(CSS_LINK) == 1 and html.count(JS_LINK) == 1 and
            all((frontend / rel).is_file() and
                (frontend / rel).read_bytes() == source.read_bytes()
                for rel, source in NEW_ASSETS.items())):
            print("RESULT: ALREADY_INSTALLED - Khong thay doi file")
            return
        stop("Phat hien ban 1I.4B chua day du hoac file trung ten; khong ghi de")

    if html.count(CSS_ANCHOR) != 1 or html.count(JS_ANCHOR) != 1:
        stop("Khong tim thay duy nhat 2 moc chen; khong sua HTML")

    newline = "\r\n" if "\r\n" in html else "\n"
    updated = html.replace(CSS_ANCHOR, CSS_ANCHOR + newline + CSS_LINK, 1)
    updated = updated.replace(JS_ANCHOR, JS_ANCHOR + newline + JS_LINK, 1)
    updated_bytes = updated.encode("utf-8-sig" if bom else "utf-8")
    if dry_run:
        print("===== EDUPATH HOME - STEP 1I.4B DRY RUN =====")
        print("RESULT: DRY RUN PASS")
        print("NEW CSS FILES: 1 | NEW JS FILES: 1 | HTML REFERENCES: 2")
        print("SOURCE FILES MODIFIED: 0")
        return

    timestamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup_dir = root / "99_Backups" / f"EDUPATH_HOME_1I4B_{timestamp}"
    created = []
    try:
        backup_dir.mkdir(parents=True, exist_ok=False)
        (backup_dir / "eaut.html.before_1I4B").write_bytes(original)
        (backup_dir / "manifest.json").write_text(
            json.dumps({
                "checkpoint": "EDUPATH_HOME_1I4B",
                "previous_html_sha256": sha256(original),
                "updated_html_sha256": sha256(updated_bytes),
                "new_asset_sha256": {
                    rel: sha256(source.read_bytes()) for rel, source in NEW_ASSETS.items()
                },
                "backup_file": "eaut.html.before_1I4B",
            }, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        # Exclusive create: never overwrite existing CSS/JS.
        for rel, source in NEW_ASSETS.items():
            destination = frontend / rel
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as file:
                created.append(destination)
                file.write(source.read_bytes())

        html_path.write_bytes(updated_bytes)
        if not (html_path.read_bytes() == updated_bytes and
                all(updated.count(link) == 1 for link in (CSS_LINK, JS_LINK)) and
                all((frontend / rel).read_bytes() == source.read_bytes()
                    for rel, source in NEW_ASSETS.items())):
            raise RuntimeError("Verification mismatch")
    except Exception as error:
        if html_path.is_file() and html_path.read_bytes() != original:
            html_path.write_bytes(original)
        for path in created:
            try:
                path.unlink()
            except OSError:
                pass
        stop(f"Cai dat loi, HTML da duoc khoi phuc: {error}")

    print("===== EDUPATH HOME - STEP 1I.4B =====")
    print("RESULT: INSTALL PASS")
    print("NEW CSS FILES: 1")
    print("NEW JS FILES: 1")
    print("HTML REFERENCES ADDED: 2")
    print(f"BACKUP: {backup_dir}")
    print("EXISTING CSS/JS OVERWRITTEN: 0")
    print("THEME/BACKGROUND/ROADMAP DATA MODIFIED: 0")
    print("LOCALSTORAGE / BACKEND / MODELS MODIFIED: 0")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=r"D:\EduPath_AI")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    install(Path(args.root), args.dry_run)
