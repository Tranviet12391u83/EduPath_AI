
const API_URL =
    "http://127.0.0.1:8000";


const skills = [
    ["python", "Python"],
    ["sql", "SQL"],
    ["statistics", "Thống kê"],
    ["data_visualization", "Trực quan hóa"],
    ["power_bi", "Power BI"],
    ["machine_learning", "Học máy"],
    ["english", "Tiếng Anh"],
    ["communication", "Giao tiếp"],
    ["problem_solving", "Giải quyết vấn đề"]
];


const skillNameMap =
    Object.fromEntries(skills);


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


let radarChart = null;
let gapChart = null;


function createSkillInputs() {

    const container =
        document.getElementById(
            "skillsContainer"
        );

    container.innerHTML = "";

    skills.forEach(([key, label]) => {

        const div =
            document.createElement("div");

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
            >
        `;

        container.appendChild(div);
    });
}


function getCurrentSkills() {

    const result = {};

    for (const [key, label] of skills) {

        const value =
            Number(
                document
                .getElementById(key)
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
                `Điểm ${label} phải từ 0 đến 100.`
            );
        }

        result[key] = value;
    }

    return result;
}


function renderMetrics(data) {

    document
        .getElementById(
            "resultStudentId"
        )
        .textContent =
            data.student_id;


    document
        .getElementById(
            "resultCareer"
        )
        .textContent =
            data.career_goal_vi;


    const urgency =
        data.decision
            .skill_urgency;


    document
        .getElementById(
            "resultUrgency"
        )
        .textContent =
            valueMap[urgency]
            ?? urgency;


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
                ?? prioritySkill
            )
            :
            "Đã đạt yêu cầu";


    const largestGap =
        Math.max(
            ...data.skill_gaps.map(
                item =>
                    Number(item.gap)
            )
        );


    document
        .getElementById(
            "resultLargestGap"
        )
        .textContent =
            largestGap.toFixed(1);
}


function renderSkillTable(
    skillGaps
) {

    const body =
        document.getElementById(
            "skillGapBody"
        );

    body.innerHTML = "";

    skillGaps.forEach(
        (item, index) => {

            const row =
                document.createElement(
                    "tr"
                );

            row.innerHTML = `
                <td>${index + 1}</td>

                <td>
                    ${
                        skillNameMap[
                            item.skill
                        ]
                        ?? item.skill
                    }
                </td>

                <td>
                    ${Number(
                        item.current_score
                    ).toFixed(1)}
                </td>

                <td>
                    ${Number(
                        item.required_score
                    ).toFixed(1)}
                </td>

                <td>
                    ${Number(
                        item.gap
                    ).toFixed(1)}
                </td>

                <td>
                    ${
                        valueMap[
                            item.priority
                        ]
                        ?? item.priority
                    }
                </td>
            `;

            body.appendChild(row);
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


    if (!learningPath.length) {

        container.innerHTML = `
            <p>
                Sinh viên hiện đã đáp ứng
                các yêu cầu kỹ năng của
                mục tiêu nghề nghiệp.
            </p>
        `;

        return;
    }


    learningPath.forEach(item => {

        const div =
            document.createElement(
                "article"
            );

        div.className =
            "learning-item";


        div.innerHTML = `
            <h3>
                Bước ${item.learning_step}
                ·
                ${
                    skillNameMap[
                        item.skill
                    ]
                    ?? item.skill
                }
            </h3>

            <p>
                <strong>
                    Mức hiện tại:
                </strong>

                ${Number(
                    item.current_score
                ).toFixed(1)}

                ·

                <strong>
                    Mục tiêu:
                </strong>

                ${Number(
                    item.required_score
                ).toFixed(1)}
            </p>

            <p>
                <strong>
                    Trình độ đề xuất:
                </strong>

                ${
                    valueMap[
                        item.learning_level
                    ]
                    ?? item.learning_level
                }
            </p>

            <p>
                ${item.recommendation_vi}
            </p>
        `;

        container.appendChild(div);
    });
}


function renderCharts(
    skillGaps
) {

    const labels =
        skillGaps.map(
            item =>
                skillNameMap[
                    item.skill
                ]
                ?? item.skill
        );


    const currentScores =
        skillGaps.map(
            item =>
                Number(
                    item.current_score
                )
        );


    const requiredScores =
        skillGaps.map(
            item =>
                Number(
                    item.required_score
                )
        );


    const gaps =
        skillGaps.map(
            item =>
                Number(
                    item.gap
                )
        );


    if (radarChart) {
        radarChart.destroy();
    }

    if (gapChart) {
        gapChart.destroy();
    }


    radarChart =
        new Chart(
            document.getElementById(
                "radarChart"
            ),
            {
                type:
                    "radar",

                data: {
                    labels:
                        labels,

                    datasets: [
                        {
                            label:
                                "Hiện tại",

                            data:
                                currentScores,

                            borderWidth:
                                2
                        },

                        {
                            label:
                                "Yêu cầu nghề nghiệp",

                            data:
                                requiredScores,

                            borderWidth:
                                2
                        }
                    ]
                },

                options: {
                    responsive:
                        true,

                    maintainAspectRatio:
                        false,

                    scales: {
                        r: {
                            beginAtZero:
                                true,

                            min:
                                0,

                            max:
                                100
                        }
                    }
                }
            }
        );


    gapChart =
        new Chart(
            document.getElementById(
                "gapChart"
            ),
            {
                type:
                    "bar",

                data: {
                    labels:
                        labels,

                    datasets: [
                        {
                            label:
                                "Skill Gap",

                            data:
                                gaps,

                            borderWidth:
                                1
                        }
                    ]
                },

                options: {
                    responsive:
                        true,

                    maintainAspectRatio:
                        false,

                    scales: {
                        y: {
                            beginAtZero:
                                true
                        }
                    }
                }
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


    errorMessage.textContent = "";


    try {

        button.disabled = true;

        button.innerHTML =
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


        const payload = {

            student_id:
                studentId,

            career_goal:
                document
                .getElementById(
                    "careerGoal"
                )
                .value,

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


        renderMetrics(data);

        renderSkillTable(
            data.skill_gaps
        );

        renderLearningPath(
            data.learning_path
        );

        renderCharts(
            data.skill_gaps
        );


        document
            .getElementById(
                "resultsSection"
            )
            .classList
            .remove("hidden");


        document
            .getElementById(
                "resultsSection"
            )
            .scrollIntoView({
                behavior:
                    "smooth",
                block:
                    "start"
            });


    } catch (error) {

        errorMessage.textContent =
            error.message;

    } finally {

        button.disabled = false;

        button.innerHTML =
            "<span>✦</span> Phân tích với EduPath AI";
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


document
    .querySelectorAll(
        ".nav-item"
    )
    .forEach(button => {

        button.addEventListener(
            "click",
            () => {

                document
                    .querySelectorAll(
                        ".nav-item"
                    )
                    .forEach(item =>
                        item.classList
                            .remove(
                                "active"
                            )
                    );


                button.classList.add(
                    "active"
                );


                const target =
                    document
                    .getElementById(
                        button.dataset.target
                    );


                if (target) {

                    target.scrollIntoView({
                        behavior:
                            "smooth",
                        block:
                            "start"
                    });
                }
            }
        );
    });


createSkillInputs();
