EDUPATH AI — HOME 1I.1
===============================================
01: Việc cần làm tiếp theo + Đồng bộ bảng màu trang chủ Dark/Light.

CÁCH CÀI (Windows PowerShell)
1. Giải nén toàn bộ file ZIP vào thư mục Downloads\EduPath_Home_Upgrade_1I1
2. Chạy lệnh:
   & "D:\EduPath_AI\.venv\Scripts\python.exe" "$env:USERPROFILE\Downloads\EduPath_Home_Upgrade_1I1\install_edupath_home_1I1.py"
3. Kiểm tra RESULT: INSTALL PASS, mở /eaut.html#home và Ctrl+F5.

Bản vá chỉ tạo 3 file mới và chèn 3 dòng vào eaut.html.
Bản gốc eaut.html được lưu tại 99_Backups\EDUPATH_HOME_1I1_<timestamp>.
Không sửa localStorage, dữ liệu Roadmap, Backend, chế độ theme hoặc ảnh nền.

Kiểm thử đề nghị:
- Trang chủ hiển thị 3-5 nhiệm vụ tiếp theo, hoặc trạng thái trống nếu chưa có Roadmap.
- Sau khi đánh dấu hoàn thành ở Lộ trình, trở về Trang chủ: danh sách đổi.
- Ctrl+F5: trạng thái và Dark/Light Mode không mất.
- Chuyển giữa 6 trang như trước, không có JS error mới.
- Bố cục tốt trên laptop và màn hình nhỏ.

Đây là giao diện thử nghiệm vòng 1; chỉ chuyển tính năng khi người dùng xác nhận hài lòng.
