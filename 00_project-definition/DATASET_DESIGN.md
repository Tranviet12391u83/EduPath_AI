# EDUPATH AI - DATASET DESIGN

## 1. Mục tiêu của Dataset

Dataset EduPath AI được xây dựng nhằm phục vụ:

1. Phân tích đặc điểm học tập của sinh viên.
2. Dự đoán mức độ rủi ro học tập.
3. Phân nhóm sinh viên có đặc điểm tương đồng.
4. Phân tích khoảng cách kỹ năng (Skill Gap).
5. Hỗ trợ đề xuất lộ trình học tập cá nhân hóa.

---

## 2. Các nhóm dữ liệu

### A. Thông tin cơ bản
- student_id
- age
- gender
- year_of_study
- major

### B. Kết quả học tập
- gpa
- math_score
- programming_score
- database_score
- network_score
- project_score

### C. Kỹ năng
- python_skill
- sql_skill
- programming_skill
- data_analysis_skill
- communication_skill

### D. Ngoại ngữ
- english_score

### E. Hành vi học tập
- study_hours_per_week
- attendance_rate
- self_study_hours
- assignment_completion_rate

### F. Mục tiêu nghề nghiệp
- career_goal

### G. Biến phục vụ Machine Learning
- risk_level
- student_cluster

---

## 3. Nguồn dữ liệu dự kiến

Dataset EduPath AI sẽ kết hợp:

- Public Dataset
- Dữ liệu khảo sát sinh viên
- Dữ liệu tổng hợp (Synthetic Data) khi cần thiết

Dữ liệu tổng hợp phải được đánh dấu rõ và không được trình bày như dữ liệu thực tế.

---

## 4. Các bài toán Machine Learning

### Model 1 - Risk Prediction
Input:
- GPA
- Attendance
- Study Hours
- Assignment Completion
- Academic Scores

Output:
- Low Risk
- Medium Risk
- High Risk

### Model 2 - Student Clustering
Input:
- Academic performance
- Skills
- Study behavior
- English ability

Output:
- Các nhóm sinh viên có đặc điểm tương đồng

Không xác định trước ý nghĩa của từng cluster.
Ý nghĩa cluster sẽ được phân tích sau khi mô hình K-Means hoàn thành.

---

## 5. Skill Gap Analysis

Current Skills
        ↓
Compare
        ↓
Required Skills for Career
        ↓
Skill Gap

Ví dụ:

Career Goal: Data Analyst

Required Skills:
- SQL
- Python
- Statistics
- Data Visualization
- Power BI

---

## 6. Personalized Learning Path

Student Profile
        +
Risk Prediction
        +
Student Cluster
        +
Skill Gap
        ↓
Decision Engine
        ↓
Personalized Learning Path