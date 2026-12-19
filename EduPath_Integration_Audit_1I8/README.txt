EDUPATH 1I8 — Static integration audit (read-only)

Extract ZIP and run:
& "D:\EduPath_AI\.venv\Scripts\python.exe" .\audit_edupath_1I8.py --root "D:\EduPath_AI" --output "$env:USERPROFILE\Downloads\edupath_1i8_audit_report.json"

Checks local asset paths, duplicates, module order, required modules and JavaScript syntax (Node.js required). Does not modify project. Does not replace browser tests.
