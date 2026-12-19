
import json
from pathlib import Path

folder = Path(r"D:\EduPath_AI\01_Data\config")
output = folder / "eaut_thermal_questions.json"

if output.exists():
    raise SystemExit("STOP - File already exists. No overwrite.")

questions = [
    {
        "id": "T01", "group": "T1",
        "label": "Bạn hiểu các nguyên lý cơ bản của nhiệt động lực học ở mức nào?",
        "type": "rating", "min": 1, "max": 5,
        "required": True
    },
    {
        "id": "T02", "group": "T1",
        "label": "Bạn có thể giải thích các hình thức truyền nhiệt không?",
        "type": "rating", "min": 1, "max": 5,
        "required": True
    },
    {
        "id": "T03", "group": "T1",
        "label": "Bạn tự đánh giá kiến thức cơ học chất lưu của mình như thế nào?",
        "type": "rating", "min": 1, "max": 5,
        "required": True
    },
    {
        "id": "T04", "group": "T2",
        "label": "Bạn hiểu nguyên lý hoạt động của chu trình lạnh nén hơi ở mức nào?",
        "type": "rating", "min": 1, "max": 5,
        "required": True
    },
    {
        "id": "T05", "group": "T2",
        "label": "Bạn có khả năng phân tích hệ thống điều hòa không khí không?",
        "type": "rating", "min": 1, "max": 5,
        "required": True
    },
    {
        "id": "T06", "group": "T2",
        "label": "Bạn hiểu cấu tạo và chức năng của các thiết bị trao đổi nhiệt ở mức nào?",
        "type": "rating", "min": 1, "max": 5,
        "required": True
    },
    {
        "id": "T07", "group": "T3",
        "label": "Bạn có thể đọc sơ đồ nguyên lý hoặc bản vẽ hệ thống lạnh không?",
        "type": "rating", "min": 1, "max": 5,
        "required": True
    },
    {
        "id": "T08", "group": "T3",
        "label": "Bạn tự đánh giá khả năng vận hành và kiểm tra thiết bị lạnh như thế nào?",
        "type": "rating", "min": 1, "max": 5,
        "required": True
    },
    {
        "id": "T09", "group": "T3",
        "label": "Bạn hiểu các nguyên tắc an toàn điện và an toàn môi chất lạnh ở mức nào?",
        "type": "rating", "min": 1, "max": 5,
        "required": True
    },
    {
        "id": "T10", "group": "T4",
        "label": "Bạn muốn phát triển theo lĩnh vực nào?",
        "type": "select",
        "options": [
            "Điều hòa không khí và thông gió",
            "Hệ thống lạnh công nghiệp",
            "Thiết kế hệ thống HVAC",
            "Bảo trì và vận hành thiết bị",
            "Năng lượng và tiết kiệm năng lượng",
            "Chưa xác định"
        ],
        "required": True
    },
    {
        "id": "T11", "group": "T4",
        "label": "Mục tiêu chuyên môn trong thời gian tới của bạn là gì?",
        "type": "select",
        "options": [
            "Củng cố kiến thức cơ sở",
            "Nâng cao kỹ năng thực hành",
            "Học thiết kế và tính toán",
            "Chuẩn bị thực tập",
            "Chuẩn bị việc làm"
        ],
        "required": True
    },
    {
        "id": "T12", "group": "T4",
        "label": "Bạn muốn ưu tiên cải thiện kỹ năng nào?",
        "type": "select",
        "options": [
            "Tính toán nhiệt",
            "Đọc bản vẽ kỹ thuật",
            "Thiết kế HVAC",
            "Vận hành và bảo trì",
            "An toàn kỹ thuật",
            "Tiếng Anh chuyên ngành"
        ],
        "required": True
    }
]

assert len(questions) == 12
assert len({q["id"] for q in questions}) == 12

groups = {
    group: sum(q["group"] == group for q in questions)
    for group in ("T1", "T2", "T3", "T4")
}
assert groups == {"T1": 3, "T2": 3, "T3": 3, "T4": 3}

# Tạo file mới, không ghi đè dữ liệu hiện có
with output.open("x", encoding="utf-8") as f:
    json.dump(questions, f, ensure_ascii=False, indent=2)

verified = json.loads(output.read_text(encoding="utf-8"))

assert len(verified) == 12
assert len({q["id"] for q in verified}) == 12
assert verified[0]["label"] == questions[0]["label"]
assert verified[-1]["options"] == questions[-1]["options"]

print("===== STEP 61.2B.1 =====")
print("PASS - 12 thermal questions")
print("PASS - 4 question groups")
print("PASS - Unique question IDs")
print("PASS - Vietnamese JSON verified")
print("PASS - Existing source code unchanged")
print("FILE:", output)

