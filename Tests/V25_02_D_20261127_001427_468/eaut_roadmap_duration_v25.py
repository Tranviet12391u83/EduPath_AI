from copy import deepcopy
import hashlib
import json
import math

from eaut_unified_roadmap_engine_v25 import (
    UnifiedRoadmapEngine
)

from eaut_roadmap_input_v25 import (
    RoadmapInputError
)

VERSION = "25.02.D"


def fingerprint(value):
    raw = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        allow_nan=False,
        separators=(",", ":")
    ).encode("utf-8")

    return hashlib.sha256(raw).hexdigest()


def allocate_week(tasks, weekly_hours):

    if (
        type(weekly_hours) not in (int, float)
        or not math.isfinite(weekly_hours)
        or not 1 <= weekly_hours <= 40
        or weekly_hours * 2 != int(weekly_hours * 2)
    ):
        raise RoadmapInputError(
            "weekly_hours must be 1-40, step 0.5"
        )

    if not isinstance(tasks, list) or not tasks:
        raise RoadmapInputError(
            "tasks must be a non-empty list"
        )

    units = int(weekly_hours * 2)

    ranked = deepcopy(tasks)

    for task in ranked:
        score = task.get("self_rating")

        if type(score) is not int or not 1 <= score <= 5:
            raise RoadmapInputError(
                "Invalid self_rating"
            )

        if not task.get("task_id"):
            raise RoadmapInputError(
                "Missing task_id"
            )

    if len({
        t["task_id"] for t in ranked
    }) != len(ranked):
        raise RoadmapInputError(
            "Duplicate task_id"
        )

    ranked.sort(
        key=lambda t: (
            t["self_rating"],
            str(t.get("skill_id", "")),
            str(t["task_id"])
        )
    )

    count = min(len(ranked), units)

    selected = ranked[:count]
    deferred = ranked[count:]

    weights = [
        6 - t["self_rating"]
        for t in selected
    ]

    weight_sum = sum(weights)

    remaining = units - count

    allocations = [
        1 + remaining * w // weight_sum
        for w in weights
    ]

    remainder_order = sorted(
        range(count),
        key=lambda i: (
            -(remaining * weights[i] % weight_sum),
            -weights[i],
            str(selected[i].get("skill_id", "")),
            str(selected[i]["task_id"])
        )
    )

    leftover = units - sum(allocations)

    for i in remainder_order[:leftover]:
        allocations[i] += 1

    for i, task in enumerate(selected):
        task["hours"] = allocations[i] / 2
        task["allocation_weight"] = weights[i]
        task["allocation_method"] = (
            "SKILL_GAP_WEIGHTED"
        )

    for task in deferred:
        task["hours"] = 0
        task["allocation_status"] = (
            "DEFERRED_INSUFFICIENT_TIME"
        )

    total = sum(
        task["hours"] for task in selected
    )

    if total != float(weekly_hours):
        raise RuntimeError(
            "Weekly allocation mismatch"
        )

    return {
        "tasks": selected,
        "deferred_tasks": deferred,
        "total_hours": total
    }


class PersonalizedRoadmapEngine:

    def __init__(self, repository=None):
        self.engine = UnifiedRoadmapEngine(
            repository
        )

        self.repository = self.engine.repository
        self.validator = self.engine.validator

    def get_goal_options(self, identifier):
        return self.engine.get_goal_options(
            identifier
        )

    def generate(
        self,
        major_id,
        scores,
        duration_weeks=8,
        weekly_hours=5,
        goal_choices=None
    ):

        base = self.engine.generate(
            major_id,
            scores,
            duration_weeks,
            weekly_hours,
            goal_choices
        )

        result = deepcopy(base)

        result["duration_engine_version"] = VERSION

        result["base_roadmap_fingerprint"] = (
            base["roadmap_fingerprint"]
        )

        if result["major_id"] in {
            "IT", "THERMAL"
        }:
            result["allocation_method"] = (
                "LEGACY_ENGINE_PRESERVED"
            )

            result["deferred_task_count"] = 0

            return result

        weeks = []

        for week in base["weeks"]:

            allocated = allocate_week(
                week["tasks"],
                weekly_hours
            )

            weeks.append({
                "week": week["week"],
                "total_hours": allocated["total_hours"],
                "tasks": allocated["tasks"],
                "deferred_tasks": (
                    allocated["deferred_tasks"]
                )
            })

        active_count = sum(
            len(w["tasks"]) for w in weeks
        )

        deferred_count = sum(
            len(w["deferred_tasks"])
            for w in weeks
        )

        if (
            active_count + deferred_count
            != base["total_tasks"]
        ):
            raise RuntimeError(
                "Task conservation failed"
            )

        total_hours = sum(
            w["total_hours"] for w in weeks
        )

        if total_hours != duration_weeks * weekly_hours:
            raise RuntimeError(
                "Total duration mismatch"
            )

        plan_hash = fingerprint({
            "version": VERSION,
            "base": base["roadmap_fingerprint"],
            "weekly_hours": weekly_hours,
            "weeks": weeks
        })

        for week in weeks:
            for index, task in enumerate(
                week["tasks"], start=1
            ):
                task["base_task_uid"] = (
                    task.get("task_uid")
                )

                task["task_uid"] = fingerprint([
                    plan_hash,
                    week["week"],
                    index
                ])

        result.update({
            "weeks": weeks,
            "weekly_hours": float(weekly_hours),
            "total_hours": total_hours,
            "total_tasks": active_count,
            "deferred_task_count": deferred_count,
            "roadmap_fingerprint": plan_hash,
            "time_allocation_status": (
                "PERSONALIZED_ALLOCATED"
            ),
            "allocation_method": (
                "SKILL_GAP_WEIGHTED"
            )
        })

        return result