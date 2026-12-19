EduPath AI - Learning Analytics 1I4 FINAL

Only two existing files are updated:
07_Frontend/js/eaut_learning_analytics_v1.js
07_Frontend/css/eaut_learning_analytics_v1.css

Fix:
- Actual cumulative line ends at last week with saved completions.
- Dashed target line reflects the roadmap's per-week task distribution.
- Hover titles on target and actual dots.
- Zero-completion state has no invented actual progress line.
- Keeps existing metrics, bars, table, event refresh, theme, sticky sidebars and other features.

Install in PowerShell (after extracting ZIP):
D:\EduPath_AI\.venv\Scripts\python.exe install_edupath_analytics_1I4_final.py --dry-run
D:\EduPath_AI\.venv\Scripts\python.exe install_edupath_analytics_1I4_final.py

If Python is not in .venv, use your available python command.
Installer backs up the two original files under 99_Backups and is idempotent.
Refresh the browser with Ctrl+F5.
