from .academic_router import router as academic_router
from .eaut_thermal_router import router as thermal_router
from .eaut_it_router import router as it_router
from .eaut_cluster_router import router as eaut_cluster_router
import sys
from pathlib import Path

from fastapi.middleware.cors import CORSMiddleware

from fastapi import (
    FastAPI,
    HTTPException
)


PROJECT_ROOT = (
    Path(__file__)
    .resolve()
    .parents[1]
)

SRC_PATH = (
    PROJECT_ROOT
    / "03_Src"
)

if str(SRC_PATH) not in sys.path:

    sys.path.insert(
        0,
        str(SRC_PATH)
    )


from pipeline import (
    run_edupath_pipeline
)

from config import (
    CAREER_SKILL_REQUIREMENTS
)

from localization import (
    VI_VALUE_MAP,
    get_vi_recommendation
)

from .schemas import (
    StudentAnalysisRequest
)


app = FastAPI(
    title="EduPath AI API",
    description=(
        "API phân tích khoảng cách kỹ năng "
        "và hỗ trợ xây dựng lộ trình học tập."
    ),
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5501",
        "http://localhost:5501",
        "http://127.0.0.1:8765",
        "http://localhost:8765"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)



@app.get("/")
def root():

    return {
        "application":
            "EduPath AI",

        "version":
            "1.0.0",

        "status":
            "running"
    }


@app.get("/health")
def health():

    return {
        "status":
            "healthy",

        "core":
            "EduPath Core V1"
    }


@app.get("/careers")
def careers():

    results = []

    for career in (
        CAREER_SKILL_REQUIREMENTS
        .keys()
    ):

        results.append({
            "value":
                career,

            "label":
                VI_VALUE_MAP.get(
                    career,
                    career
                )
        })

    return {
        "careers":
            results
    }


@app.post("/analyze")
def analyze(
    request:
        StudentAnalysisRequest
):

    try:

        result = (
            run_edupath_pipeline(
                student_id=
                    request.student_id,

                career_goal=
                    request.career_goal,

                current_skills=
                    request.current_skills
            )
        )

        skill_gaps = (
            result[
                "skill_gaps"
            ]
            .to_dict(
                orient="records"
            )
        )

        learning_path_df = (
            result[
                "learning_path"
            ]
        )

        learning_path = []

        for _, row in (
            learning_path_df
            .iterrows()
        ):

            item = (
                row.to_dict()
            )

            item[
                "recommendation_vi"
            ] = (
                get_vi_recommendation(
                    row[
                        "skill"
                    ],
                    row[
                        "learning_level"
                    ]
                )
            )

            learning_path.append(
                item
            )

        return {
            "success":
                True,

            "student_id":
                request.student_id,

            "career_goal":
                request.career_goal,

            "career_goal_vi":
                VI_VALUE_MAP.get(
                    request.career_goal,
                    request.career_goal
                ),

            "skill_gaps":
                skill_gaps,

            "learning_path":
                learning_path,

            "decision":
                result[
                    "decision"
                ]
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


app.include_router(academic_router)
app.include_router(thermal_router)
app.include_router(it_router)
app.include_router(eaut_cluster_router)