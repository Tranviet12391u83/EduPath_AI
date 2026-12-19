
import json
import shutil
from datetime import datetime
from pathlib import Path

folder = Path(r"D:\EduPath_AI\01_Data\config")
file = folder / "eaut_common_questions.json"

# Nội dung tiếng Việt chuẩn cho 23 câu hỏi
labels = {
    "A1": "Bạn đang học khóa đào tạo nào?",
    "A2": "Bạn đang học năm thứ mấy?",
    "A3": "Bạn đang ở học kỳ nào?",
    "A4": "Bạn theo phiên bản chương trình đào tạo nào?",
    "B1": "GPA tích lũy hệ 4",
    "B2": "Điểm trung bình tích lũy hệ 10",
    "B3": "Tổng tín chỉ đã học",
    "B4": "Tổng tín chỉ tích lũy",
    "B5": "Tổng tín chỉ chương trình",
    "B6": "GPA học kỳ gần nhất hệ 4",
    "C1": "Bạn có học phần chưa đạt không?",
    "C2": "Các học phần chưa đạt",
    "C3": "Các học phần muốn cải thiện điểm",
    "C4": "Bạn có thông báo cảnh báo học vụ chính thức không?",
    "D1": "Khả năng tiếp thu lý thuyết",
    "D2": "Khả năng giải bài tập và vận dụng kiến thức",
    "D3": "Khả năng tự học",
    "E1": "Mục tiêu học tập ưu tiên",
    "E2": "GPA mục tiêu hệ 4",
    "E3": "Thời hạn mong muốn",
    "F1": "Số giờ tự học mỗi tuần",
    "F2": "Khó khăn lớn nhất khi học",
    "F3": "Phương pháp học yêu thích",
}

options = {
    "A2": ["1", "2", "3", "4", "Khác"],
    "A3": ["1", "2", "3"],
    "C1": ["Không", "Có", "Chưa rõ"],
    "C4": ["Không", "Có", "Chưa rõ"],
    "E1": [
        "Cải thiện GPA",
        "Đúng tiến độ",
        "Củng cố kiến thức",
        "Phát triển kỹ năng",
        "Chuẩn bị nghề nghiệp",
    ],
    "E3": ["4 tuần", "8 tuần", "12 tuần", "Một học kỳ"],
    "F1": [
        "Dưới 5 giờ",
        "6-10 giờ",
        "11-15 giờ",
        "Trên 15 giờ",
    ],
    "F2": [
        "Lý thuyết",
        "Bài tập",
        "Thực hành",
        "Ngoại ngữ",
        "Quản lý thời gian",
        "Khác",
    ],
    "F3": [
        "Video",
        "Đọc tài liệu",
        "Bài tập",
        "Thực hành",
        "Kết hợp",
    ],
}

if not file.exists():
    raise SystemExit("FAIL - Không tìm thấy file JSON")

data = json.loads(file.read_text(encoding="utf-8-sig"))

if not isinstance(data, list) or len(data) != 23:
    raise SystemExit("FAIL - JSON không có đúng 23 câu hỏi")

ids = [q["id"] for q in data]
if set(ids) != set(labels) or len(set(ids)) != 23:
    raise SystemExit("FAIL - Mã câu hỏi không khớp")

# Sao lưu trước khi sửa
backup = folder / (
    "eaut_common_questions.backup_"
    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    + ".json"
)
shutil.copy2(file, backup)

for q in data:
    q["label"] = labels[q["id"]]
    if q["id"] in options:
        q["options"] = options[q["id"]]

# Ghi file tạm và kiểm tra trước khi thay thế
temp = folder / "eaut_common_questions.tmp"
temp.write_text(
    json.dumps(data, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

verified = json.loads(temp.read_text(encoding="utf-8"))
assert len(verified) == 23
assert all(q["label"] == labels[q["id"]] for q in verified)
assert all(
    q.get("options") == opts
    for q in verified
    for key, opts in options.items()
    if q["id"] == key
)
# Kiem tra noi dung tieng Viet khop ban goc
assert all(
    q["label"] == labels[q["id"]]
    for q in verified
)

assert all(
    q.get("options") == options[q["id"]]
    for q in verified
    if q["id"] in options
)

print("PASS - Vietnamese text matches source")

temp.replace(file)

print("===== STEP 61.2A.2 =====")
print("PASS - 23 Vietnamese labels restored")
print("PASS - Select options restored")
print("PASS - JSON verified")
print("PASS - Original file backed up")
print("FILE:", file)
print("BACKUP:", backup)
