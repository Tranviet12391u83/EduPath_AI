(() => {
    "use strict";

    // Vietnamese labels only.
    // The original model feature keys are never modified.
    const labels = [
        "Tình trạng hôn nhân",
        "Phương thức xét tuyển",
        "Thứ tự nguyện vọng đăng ký",
        "Mã ngành hoặc chương trình học",
        "Hình thức học ban ngày / buổi tối",
        "Trình độ học vấn trước khi nhập học",
        "Điểm của trình độ học vấn trước đó",
        "Mã quốc tịch",
        "Trình độ học vấn của mẹ",
        "Trình độ học vấn của cha",
        "Nghề nghiệp của mẹ",
        "Nghề nghiệp của cha",
        "Điểm xét tuyển đầu vào",
        "Tình trạng cư trú xa nơi học",
        "Nhu cầu hỗ trợ giáo dục đặc biệt",
        "Tình trạng nợ học phí",
        "Tình trạng cập nhật học phí",
        "Mã giới tính",
        "Tình trạng nhận học bổng",
        "Tuổi khi nhập học",
        "Tình trạng sinh viên quốc tế",
        "Số học phần được công nhận ở học kỳ 1",
        "Số học phần đăng ký ở học kỳ 1",
        "Số lần đánh giá học phần ở học kỳ 1",
        "Số học phần đạt ở học kỳ 1",
        "Điểm trung bình học phần học kỳ 1",
        "Số học phần không được đánh giá ở học kỳ 1",
        "Tỷ lệ thất nghiệp",
        "Tỷ lệ lạm phát",
        "Chỉ số GDP"
    ];

    if (labels.length !== 30) {
        console.error("Risk labels: Expected 30 labels.");
        return;
    }

    let updated = 0;

    labels.forEach((name, index) => {
        const input = document.getElementById(
            "risk_feature_" + index
        );

        if (!input) return;

        const label = document.querySelector(
            'label[for="risk_feature_' + index + '"]'
        );

        if (!label) return;

        const original = label.textContent.trim();

        label.textContent =
            (index + 1) + ". " + name;

        input.title =
            "Tên đặc trưng gốc: " + original;

        updated++;
    });

    if (updated !== 30) {
        console.warn(
            "Risk labels: Updated " + updated + "/30 fields."
        );
    } else {
        console.info(
            "EduPath Risk: 30 Vietnamese labels loaded."
        );
    }
})();