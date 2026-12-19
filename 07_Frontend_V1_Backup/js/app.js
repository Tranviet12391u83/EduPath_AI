
const API_URL =
    "http://127.0.0.1:8000";


const skills = [
    ["python", "Python"],
    ["sql", "SQL"],
    ["statistics", "Thống kê"],
    [
        "data_visualization",
        "Trực quan hóa dữ liệu"
    ],
    ["power_bi", "Power BI"],
    [
        "machine_learning",
        "Học máy"
    ],
    ["english", "Tiếng Anh"],
    ["communication", "Giao tiếp"],
    [
        "problem_solving",
        "Giải quyết vấn đề"
    ]
];


const valueMap = {
    "Critical": "Rất cao",
    "High": "Cao",
    "Medium": "Trung bình",
    "Low": "Thấp",
    "No Gap": "Đã đạt yêu cầu",

    "Urgent": "Cần ưu tiên ngay",
    "Moderate": "Ưu tiên vừa",
    "Normal": "Bình thường",

    "Foundation": "Nền tảng",
    "Intermediate": "Trung cấp",
    "Advanced": "Nâng cao"
};


const skillNameMap =
    Object.fromEntries(
        skills
    );


function createSkillInputs() {

    const container =
        document.getElementById(
            "skillsContainer"
        );

    skills.forEach(
        ([key, label]) => {

            const div =
                document.createElement(
                    "div"
                );

            div.className =
                "skill-item";

            div.innerHTML = `
                <label for="${key}">
                    ${label}
                </label>

                <input
                    id="${key}"
                    type="number"
                    min="0"
                    max="100"
                    value="50"
                    required
                >
            `;

            container.appendChild(
                div
            );
        }
    );
}


function getCurrentSkills() {

    const result = {};

    for (
        const [key] of skills
    ) {

        const value =
            Number(
                document
                .getElementById(
                    key
                )
                .value
            );

        if (
            Number.isNaN(value)
            ||
            value < 0
            ||
            value > 100
        ) {

            throw new Error(
                `Điểm ${skillNameMap[key]} phải từ 0 đến 100.`
            );
        }

        result[key] =
            value;
    }

    return result;
}


function renderSkillGaps(
    skillGaps
) {

    const body =
        document.getElementById(
            "skillGapBody"
        );

    body.innerHTML = "";

    skillGaps.forEach(
        item => {

            const row =
                document.createElement(
                    "tr"
                );

            row.innerHTML = `
                <td>
                    ${skillNameMap[item.skill] ?? item.skill}
                </td>

                <td>
                    ${item.current_score}
                </td>

                <td>
                    ${item.required_score}
                </td>

                <td>
                    ${item.gap}
                </td>

                <td>
                    ${valueMap[item.priority] ?? item.priority}
                </td>
            `;

            body.appendChild(
                row
            );
        }
    );
}


function renderLearningPath(
    learningPath
) {

    const container =
        document.getElementById(
            "learningPath"
        );

    container.innerHTML = "";

    if (
        learningPath.length === 0
    ) {

        container.innerHTML = `
            <p>
                Các kỹ năng hiện tại đã đáp ứng
                yêu cầu prototype của mục tiêu nghề nghiệp.
            </p>
        `;

        return;
    }


    learningPath.forEach(
        item => {

            const div =
                document.createElement(
                    "div"
                );

            div.className =
                "learning-item";

            div.innerHTML = `
                <h3>
                    Bước ${item.learning_step}:
                    ${skillNameMap[item.skill] ?? item.skill}
                </h3>

                <p>
                    <strong>Trình độ:</strong>
                    ${valueMap[item.learning_level] ?? item.learning_level}
                </p>

                <p>
                    <strong>Khoảng cách:</strong>
                    ${item.gap}
                </p>

                <p>
                    ${item.recommendation_vi}
                </p>
            `;

            container.appendChild(
                div
            );
        }
    );
}


async function analyzeStudent() {

    const button =
        document.getElementById(
            "analyzeButton"
        );

    const errorMessage =
        document.getElementById(
            "errorMessage"
        );

    errorMessage.textContent =
        "";

    try {

        button.disabled =
            true;

        button.textContent =
            "Đang phân tích...";


        const studentId =
            document
            .getElementById(
                "studentId"
            )
            .value
            .trim();


        if (!studentId) {

            throw new Error(
                "Vui lòng nhập mã sinh viên."
            );
        }


        const careerGoal =
            document
            .getElementById(
                "careerGoal"
            )
            .value;


        const payload = {

            student_id:
                studentId,

            career_goal:
                careerGoal,

            current_skills:
                getCurrentSkills()
        };


        const response =
            await fetch(
                `${API_URL}/analyze`,
                {
                    method:
                        "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
                    },

                    body:
                        JSON.stringify(
                            payload
                        )
                }
            );


        const data =
            await response.json();


        if (!response.ok) {

            throw new Error(
                data.detail
                ??
                "Không thể phân tích dữ liệu."
            );
        }


        document
            .getElementById(
                "resultCareer"
            )
            .textContent =
                data.career_goal_vi;


        document
            .getElementById(
                "resultUrgency"
            )
            .textContent =
                valueMap[
                    data.decision
                        .skill_urgency
                ]
                ??
                data.decision
                    .skill_urgency;


        const prioritySkill =
            data.decision
                .first_priority_skill;


        document
            .getElementById(
                "resultPrioritySkill"
            )
            .textContent =
                prioritySkill
                ?
                (
                    skillNameMap[
                        prioritySkill
                    ]
                    ??
                    prioritySkill
                )
                :
                "Đã đạt yêu cầu";


        renderSkillGaps(
            data.skill_gaps
        );


        renderLearningPath(
            data.learning_path
        );


        document
            .getElementById(
                "resultsSection"
            )
            .classList
            .remove(
                "hidden"
            );


        document
            .getElementById(
                "resultsSection"
            )
            .scrollIntoView({
                behavior:
                    "smooth"
            });


    } catch (error) {

        errorMessage.textContent =
            error.message;

    } finally {

        button.disabled =
            false;

        button.textContent =
            "Phân tích với EduPath AI";
    }
}


document
    .getElementById(
        "analyzeButton"
    )
    .addEventListener(
        "click",
        analyzeStudent
    );


createSkillInputs();
