EDUPATH AI — HOME UPGRADE 1I.4B — LEARNING ANALYTICS
=======================================================

No packages are installed; no CDN or external assets used.

FILES
 css/eaut_learning_analytics_v1.css
 js/eaut_learning_analytics_v1.js
 install_edupath_learning_analytics_1I4B.py

REQUIRES PREVIOUSLY INSTALLED
 - Home 1I.1 (daily tasks and home polish)
 - Hero dark fix 1I.1B

INSTALL IN WINDOWS POWERSHELL
  1. Download EduPath_Learning_Analytics_1I4B.zip to Downloads.
  2. Extract the ZIP into Downloads\EduPath_Learning_Analytics_1I4B.
  3. Run:
     & "D:\EduPath_AI\.venv\Scripts\python.exe" "$env:USERPROFILE\Downloads\EduPath_Learning_Analytics_1I4B\install_edupath_learning_analytics_1I4B.py" --dry-run
  4. If DRY RUN PASS, run the same command without --dry-run.
  5. Ctrl+F5 on EduPath Home.

SAFETY
 - Creates 1 versioned CSS file and 1 versioned JS file.
 - Adds 2 references in 07_Frontend/eaut.html only.
 - Original eaut.html is backed up into 99_Backups along with hashes.
 - Stops if expected anchors are absent or files already exist.
 - No changes to previous features, other CSS/JS, theme, database, model, or localStorage.

FUNCTION
 - Uses selected IT/THERMAL profile and saved current roadmap.
 - 3 KPIs: completed tasks, roadmap weeks with completed tasks, planned hours for completed tasks.
 - Weekly task completion stacked bars and cumulative progress by roadmap week.
 - Clear data table and link to Progress page.
 - Empty state if profile/roadmap unavailable; never fabricates progress or historical dates.
 - Updates on progress-updated event and reload/navigation.

IMPORTANT
 "Hours" represents hours planned for completed tasks, NOT measured study duration.
 Cumulative progress is grouped by roadmap week, NOT actual study-calendar history.

TEST CHECKLIST
 [ ] Home loads with section "Hoat dong hoc tap" below "Viec can lam tiep theo"
 [ ] IT: numbers match actual completed tasks by week
 [ ] THERMAL: separate data for selected major
 [ ] Check a Roadmap task -> analytics updates after returning home
 [ ] F5 -> same data; Light Mode -> Dark Mode no loss of contrast
 [ ] No console JavaScript errors in the added file

If a STOP occurs, send the complete PowerShell output; do not overwrite files manually.
