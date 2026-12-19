
VI_LABELS = {

    # Student
    "student_id": "Mã sinh viên",
    "career_goal": "Mục tiêu nghề nghiệp",

    # Skill Gap
    "skill": "Kỹ năng",
    "current_score": "Điểm hiện tại",
    "required_score": "Điểm yêu cầu",
    "gap": "Khoảng cách kỹ năng",
    "priority": "Mức ưu tiên",
    "priority_weight": "Trọng số ưu tiên",
    "learning_rank": "Thứ tự ưu tiên học",

    # Learning Path
    "learning_level": "Trình độ học tập",
    "recommendation": "Nội dung đề xuất",
    "learning_step": "Bước học tập",

    # Decision
    "decision_mode": "Chế độ phân tích",
    "risk_status": "Trạng thái rủi ro",
    "cluster": "Nhóm sinh viên",
    "skill_urgency": "Mức độ cần hỗ trợ",
    "top_skill_gaps": "Kỹ năng cần ưu tiên",
    "first_priority_skill": "Kỹ năng ưu tiên đầu tiên",
    "first_recommendation": "Đề xuất đầu tiên"
}


VI_VALUE_MAP = {

    # Careers
    "Data Analyst": "Chuyên viên phân tích dữ liệu",
    "Data Scientist": "Nhà khoa học dữ liệu",
    "Business Analyst": "Chuyên viên phân tích nghiệp vụ",

    # Gap priority
    "Critical": "Rất cao",
    "High": "Cao",
    "Medium": "Trung bình",
    "Low": "Thấp",
    "No Gap": "Đã đạt yêu cầu",

    # Learning levels
    "Foundation": "Nền tảng",
    "Intermediate": "Trung cấp",
    "Advanced": "Nâng cao",

    # Decision urgency
    "Urgent": "Cần ưu tiên ngay",
    "Moderate": "Ưu tiên vừa",
    "Normal": "Bình thường",

    # Decision mode
    "Skill-only": "Phân tích kỹ năng",

    # Missing AI output
    "Not Available": "Chưa có dữ liệu",

    # Skills
    "python": "Python",
    "sql": "SQL",
    "statistics": "Thống kê",
    "data_visualization": "Trực quan hóa dữ liệu",
    "power_bi": "Power BI",
    "machine_learning": "Học máy",
    "english": "Tiếng Anh",
    "communication": "Giao tiếp",
    "problem_solving": "Giải quyết vấn đề"
}



def translate_value(value):
    """
    Translate a technical EduPath value
    into its Vietnamese presentation value.
    """

    if isinstance(value, list):
        return [
            VI_VALUE_MAP.get(
                item,
                item
            )
            for item in value
        ]

    return VI_VALUE_MAP.get(
        value,
        value
    )


def translate_record(record):
    """
    Translate dictionary keys and supported
    values for presentation only.
    """

    translated = {}

    for key, value in record.items():

        vi_key = VI_LABELS.get(
            key,
            key
        )

        translated[
            vi_key
        ] = translate_value(
            value
        )

    return translated



VI_RECOMMENDATION_MAP = {

    "python": {
        "Foundation":
            "Học cú pháp Python, biến, kiểu dữ liệu, câu điều kiện và vòng lặp.",
        "Intermediate":
            "Học hàm, cấu trúc dữ liệu, xử lý tệp và Pandas.",
        "Advanced":
            "Thực hiện dự án phân tích dữ liệu và luyện tập Python nâng cao."
    },

    "sql": {
        "Foundation":
            "Học SELECT, WHERE, ORDER BY và các truy vấn SQL cơ bản.",
        "Intermediate":
            "Học JOIN, GROUP BY, truy vấn con và các hàm tổng hợp.",
        "Advanced":
            "Học CTE, Window Functions và tối ưu hóa truy vấn SQL."
    },

    "statistics": {
        "Foundation":
            "Học trung bình, trung vị, phương sai và xác suất cơ bản.",
        "Intermediate":
            "Học phân phối xác suất, tương quan và kiểm định giả thuyết.",
        "Advanced":
            "Học mô hình thống kê, suy luận và thống kê ứng dụng."
    },

    "data_visualization": {
        "Foundation":
            "Học cách lựa chọn biểu đồ và các nguyên tắc trực quan hóa cơ bản.",
        "Intermediate":
            "Học Matplotlib, thiết kế dashboard và kể chuyện bằng dữ liệu.",
        "Advanced":
            "Xây dựng dashboard nâng cao và dự án trực quan hóa dữ liệu."
    },

    "power_bi": {
        "Foundation":
            "Làm quen Power BI, nhập dữ liệu và tạo biểu đồ cơ bản.",
        "Intermediate":
            "Học mô hình dữ liệu, DAX và xây dựng dashboard tương tác.",
        "Advanced":
            "Học DAX nâng cao, tối ưu hóa và thực hiện dự án Business Intelligence."
    },

    "machine_learning": {
        "Foundation":
            "Học khái niệm Machine Learning và phân biệt học có giám sát với không giám sát.",
        "Intermediate":
            "Học Regression, Classification, Clustering và đánh giá mô hình.",
        "Advanced":
            "Học Feature Engineering, Model Tuning và xây dựng dự án Machine Learning hoàn chỉnh."
    },

    "english": {
        "Foundation":
            "Củng cố từ vựng, ngữ pháp và kỹ năng đọc hiểu cơ bản.",
        "Intermediate":
            "Học tiếng Anh chuyên ngành, viết email và từ vựng thuyết trình.",
        "Advanced":
            "Rèn luyện giao tiếp chuyên nghiệp, viết báo cáo và thuyết trình kỹ thuật."
    },

    "communication": {
        "Foundation":
            "Rèn luyện giao tiếp cơ bản và trình bày ý tưởng rõ ràng.",
        "Intermediate":
            "Rèn luyện giao tiếp nhóm, thuyết trình và làm rõ yêu cầu.",
        "Advanced":
            "Rèn luyện thuyết trình chuyên nghiệp, đàm phán và giao tiếp với các bên liên quan."
    },

    "problem_solving": {
        "Foundation":
            "Học cách phân rã vấn đề và rèn luyện tư duy logic cơ bản.",
        "Intermediate":
            "Học phân tích nguyên nhân, debugging và so sánh các giải pháp.",
        "Advanced":
            "Rèn luyện giải quyết vấn đề phức tạp, phân tích đánh đổi và ra quyết định."
    }
}


def get_vi_recommendation(
    skill,
    learning_level
):

    return (
        VI_RECOMMENDATION_MAP
        .get(skill, {})
        .get(
            learning_level,
            "Chưa có nội dung đề xuất."
        )
    )
