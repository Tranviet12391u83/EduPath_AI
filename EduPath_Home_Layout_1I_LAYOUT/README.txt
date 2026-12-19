EDUPATH AI - HOME SIX-ZONE LAYOUT V1
=====================================

Muc tieu:
- Header: giu nguyen header va thanh dieu huong SPA hien tai.
- Content: giu nguyen Hero, Dashboard va tat ca the, Daily Tasks, Learning Analytics.
- Left Sidebar: dieu huong nhanh theo khu vuc Trang chu.
- Right Sidebar: tom tat du lieu that dang co tren Dashboard, mo Lo trinh/Tien do.
- Bottom Sidebar: lien ket nhanh den cac trang hien co.
- Footer: thong tin EduPath AI va trang Gioi thieu.

Khong ghi de file CSS/JS cu, khong thay doi co che Light/Dark Mode.
Responsive: desktop 3 cot; tablet 2 cot; mobile 1 cot.
Khong di chuyen #home va #personalDashboardSection vao wrapper moi,
vi SPA hien tai can hai the nay la con truc tiep cua <main>.

CAI DAT (PowerShell):
1. Tai ZIP vao Downloads va giai nen o thu muc Downloads\EduPath_Home_Layout_1I_LAYOUT.
2. Chay:
   & "D:\EduPath_AI\.venv\Scripts\python.exe" "<thu_muc_giai_nen>\install_edupath_home_layout_1I_LAYOUT.py" --dry-run
3. Neu DRY RUN PASS:
   & "D:\EduPath_AI\.venv\Scripts\python.exe" "<thu_muc_giai_nen>\install_edupath_home_layout_1I_LAYOUT.py"
4. Mo trang chu, nhan Ctrl+F5. Xac minh o Dark Mode va Light Mode.

GHI CHU:
- Neu Learning Analytics 1I.4B chua duoc cai, muc cua no trong Sidebar co the chua co noi dung de cuon den. Layout van hoat dong.
- Backup: D:\EduPath_AI\99_Backups\EDUPATH_HOME_LAYOUT_<timestamp>\eaut.html.before_home_layout
- Installer khong thay doi du lieu Roadmap hoac phan tram hoc tap.
