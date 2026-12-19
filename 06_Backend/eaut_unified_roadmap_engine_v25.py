import sys
import json
import hashlib

from pathlib import Path
from copy import deepcopy

from eaut_unified_data_v25 import UnifiedDataRepository

from eaut_roadmap_input_v25 import (
    RoadmapInputValidator,
    RoadmapInputError
)

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "01_Data/config"

if str(CONFIG) not in sys.path:
    sys.path.insert(0, str(CONFIG))

from it_plan_generator import generate_it_plan
from thermal_plan_generator import generate_thermal_plan

from eaut_multimajor_engine import (
    generate_roadmap as generate_multi_roadmap
)

VERSION = "25.02.C"


class RoadmapEngineError(RuntimeError):
    pass


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def fingerprint(value):
    return hashlib.sha256(
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            allow_nan=False
        ).encode("utf-8")
    ).hexdigest()


class UnifiedRoadmapEngine:

    def __init__(self, repository=None):

        self.repository = (
            repository
            if repository is not None
            else UnifiedDataRepository()
        )

        self.validator = RoadmapInputValidator(
            self.repository
        )

    def get_goal_options(self, identifier):

        mid = self.repository.resolve_major(identifier)

        if mid not in {"IT", "THERMAL"}:
            return {}

        mapping = read_json(
            CONFIG /
            f"eaut_{mid.lower()}_goal_mapping.json"
        )

        keys = (
            ("IT10", "IT11", "IT12")
            if mid == "IT"
            else ("T10", "T11", "T12")
        )

        return {
            key: list(mapping[key].keys())
            for key in keys
        }

    def generate(
        self,
        major_id,
        scores,
        duration_weeks=8,
        weekly_hours=5,
        goal_choices=None
    ):

        request = self.validator.validate(
            major_id=major_id,
            scores=scores,
            duration_weeks=duration_weeks,
            weekly_hours=weekly_hours,
            goal_choices=goal_choices
        )

        mid = request["major_id"]
        duration = request["duration_weeks"]
        hours = request["weekly_hours"]
        scores = request["scores"]
        goals = request["goal_choices"]

        legacy = request["engine"] == "LEGACY"

        if legacy:

            options = self.get_goal_options(mid)

            for key, value in goals.items():

                if value not in options.get(key, []):
                    raise RoadmapInputError(
                        "Unrecognized goal choice: " + key
                    )

        try:

            if mid == "IT":

                raw = generate_it_plan(
                    scores,
                    goals["IT10"],
                    goals["IT11"],
                    goals["IT12"],
                    hours,
                    duration
                )

            elif mid == "THERMAL":

                raw = generate_thermal_plan(
                    scores,
                    goals["T10"],
                    goals["T11"],
                    goals["T12"],
                    hours,
                    duration
                )

            else:

                raw = generate_multi_roadmap(
                    mid,
                    scores,
                    duration
                )

        except ValueError as exc:
            raise RoadmapInputError(str(exc)) from exc

        return self.normalize(request, raw)

    def normalize(self, request, raw):

        mid = request["major_id"]
        legacy = request["engine"] == "LEGACY"
        duration = request["duration_weeks"]

        if raw["major_id"] != mid:
            raise RoadmapEngineError("Major mismatch")

        if raw["duration_weeks"] != duration:
            raise RoadmapEngineError("Duration mismatch")

        if len(raw["weeks"]) != duration:
            raise RoadmapEngineError("Week count mismatch")

        rules = self.repository.get_skills(mid)

        by_id = {
            row["question_id"]: row
            for row in rules
        }

        by_name = {}

        for row in rules:
            by_name.setdefault(
                row["skill_name"], []
            ).append(row)

        plan_fingerprint = fingerprint({
            "version": VERSION,
            "request": request,
            "source": raw
        })

        weeks = []
        task_ids = set()

        for number, week in enumerate(
            raw["weeks"], start=1
        ):

            if week["week"] != number:
                raise RoadmapEngineError(
                    "Invalid week sequence"
                )

            tasks = []

            source_tasks = week[
                "activities" if legacy else "tasks"
            ]

            if not source_tasks:
                raise RoadmapEngineError(
                    "Empty learning week"
                )

            for index, item in enumerate(
                source_tasks, start=1
            ):

                if legacy:

                    rule = by_id[item["skill_id"]]

                    title = item["activity"]

                    description = item[
                        "learning_activity"
                    ]

                    source_task_id = None

                else:

                    matches = by_name.get(
                        item["skill"], []
                    )

                    if len(matches) != 1:
                        raise RoadmapEngineError(
                            "Ambiguous skill mapping"
                        )

                    rule = matches[0]
                    title = item["title"]
                    description = item["description"]
                    source_task_id = item["task_id"]

                task_id = (
                    f"{mid}-W{number:02d}-T{index:02d}"
                )

                if task_id in task_ids:
                    raise RoadmapEngineError(
                        "Duplicate task identifier"
                    )

                task_ids.add(task_id)

                task = {
                    "task_id": task_id,
                    "task_uid": fingerprint([
                        plan_fingerprint,
                        number,
                        index
                    ]),
                    "source_task_id": source_task_id,
                    "major_id": mid,
                    "skill_id": rule["question_id"],
                    "skill_rule_uid": rule["rule_uid"],
                    "skill_name": rule["skill_name"],
                    "title": title,
                    "description": description,
                    "hours": (
                        item["hours"] if legacy else None
                    ),
                    "topic": item.get("topic"),
                    "learning_objective": item.get(
                        "learning_objective"
                    ),
                    "deliverable": item.get(
                        "deliverable"
                    ),
                    "assessment_deliverable": item.get(
                        "assessment_deliverable"
                    ),
                    "assessment_criteria": item.get(
                        "assessment_criteria"
                    ),
                    "self_rating": request["scores"][
                        rule["question_id"]
                    ],
                    "priority_score": item.get(
                        "priority_score"
                    ),
                    "completed": False
                }

                for field in (
                    "title", "description", "skill_name"
                ):

                    if (
                        not isinstance(task[field], str)
                        or not task[field].strip()
                    ):
                        raise RoadmapEngineError(
                            "Invalid task field: " + field
                        )

                tasks.append(task)

            total_hours = (
                sum(task["hours"] for task in tasks)
                if legacy else None
            )

            if legacy:

                if total_hours != request["weekly_hours"]:
                    raise RoadmapEngineError(
                        "Weekly hours mismatch"
                    )

            weeks.append({
                "week": number,
                "total_hours": total_hours,
                "tasks": tasks
            })

        total_tasks = sum(
            len(week["tasks"]) for week in weeks
        )

        if not legacy:

            if total_tasks != raw["total_tasks"]:
                raise RoadmapEngineError(
                    "Task count mismatch"
                )

        return {
            "schema_version": "1.0",
            "engine_version": VERSION,
            "roadmap_fingerprint": plan_fingerprint,
            "major_id": mid,
            "program_code": request["program_code"],
            "source_engine": request["engine"],
            "analysis_method": "rule_based",
            "assessment_type": "self_rating",
            "duration_weeks": duration,
            "requested_weekly_hours": request["weekly_hours"],
            "weekly_hours": (
                request["weekly_hours"] if legacy else None
            ),
            "total_hours": (
                duration * request["weekly_hours"]
                if legacy else None
            ),
            "time_allocation_status": (
                "LEGACY_ALLOCATED"
                if legacy else "PENDING_V25_02_D"
            ),
            "goal_choices_verified": legacy,
            "total_tasks": total_tasks,
            "status": "generated",
            "source_status": raw.get("status"),
            "weeks": weeks,
            "source_record": deepcopy(raw)
        }
