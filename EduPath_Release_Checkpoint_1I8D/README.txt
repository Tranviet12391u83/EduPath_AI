EDUPATH 1I8.D — Release checkpoint

Creates a verified ZIP backup of the complete 07_Frontend folder. Does NOT modify the project. Every archived file gets a SHA256 entry in EDUPATH_CHECKPOINT_MANIFEST.json; ZIP CRC and hashes are checked after creation.

PowerShell:
cd "$env:USERPROFILE\Downloads\EduPath_Release_Checkpoint_1I8D"
& "D:\EduPath_AI\.venv\Scripts\python.exe" .\create_edupath_checkpoint_1I8D.py --root "D:\EduPath_AI"

Backup output: D:\EduPath_AI\99_Backups\EDUPATH_1I8D_<timestamp>.zip

This backs up frontend only, not backend/database. Keep a separate full project backup before any major backend change.
