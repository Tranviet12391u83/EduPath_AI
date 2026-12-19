from copy import deepcopy
from collections import defaultdict

from eaut_roadmap_duration_v25 import (
    PersonalizedRoadmapEngine,
    fingerprint
)

VERSION = "25.02.E"


def priority_level(score):

    return {
        1: "VERY_HIGH",
        2: "HIGH",
        3: "MEDIUM",
        4: "LOW",
        5: "MAINTENANCE"
    }[score]


def priority_key(task):

    return (
        task["self_rating"],
        str(task.get("skill_id", "")),
        str(task["task_id"])
    )


def collect_tasks(weeks):

    active = []
    deferred = []

    for week in weeks:

        active.extend(week["tasks"])

        deferred.extend(
            week.get("deferred_tasks", [])
        )

    return active, deferred


def redistribute_deferred(weeks, weekly_hours):

    result = deepcopy(weeks)

    budget_units = int(weekly_hours * 2)

    queue = []

    for week in result:

        for task in week.get(
            "deferred_tasks", []
        ):

            queue.append((
                week["week"],
                task
            ))

        week["deferred_tasks"] = []

    queue.sort(
        key=lambda item: (
            priority_key(item[1]),
            item[0]
        )
    )

    moved = 0

    for original_week, task in queue:

        destination = None

        for week in result:

            if week["week"] < original_week:
                continue

            used = sum(
                int(t["hours"] * 2)
                for t in week["tasks"]
            )

            if budget_units - used >= 1:
                destination = week
                break

        if destination is None:

            source = next(
                w for w in result
                if w["week"] == original_week
            )

            source["deferred_tasks"].append(task)

            continue

        task["hours"] = 0.5

        task["original_week"] = original_week

        task["scheduled_week"] = (
            destination["week"]
        )

        task["allocation_status"] = (
            "RESCHEDULED"
        )

        task["allocation_method"] = (
            "AVAILABLE_CAPACITY"
        )

        destination["tasks"].append(task)

        moved += 1

    for week in result:

        week["total_hours"] = sum(
            t["hours"]
            for t in week["tasks"]
        )

        if week["total_hours"] > weekly_hours:
            raise RuntimeError(
                "Weekly budget exceeded"
            )

    return result, moved


def build_skill_summary(active, deferred):

    summary = {}

    for status, tasks in [
        ("ACTIVE", active),
        ("DEFERRED", deferred)
    ]:

        for task in tasks:

            skill_id = task["skill_id"]

            score = task["self_rating"]

            if skill_id not in summary:

                summary[skill_id] = {
                    "skill_id": skill_id,
                    "skill_name": task.get(
                        "skill_name"
                    ),
                    "self_rating": score,
                    "gap_score": 5 - score,
                    "priority_weight": 6 - score,
                    "priority_level": (
                        priority_level(score)
                    ),
                    "active_tasks": 0,
                    "deferred_tasks": 0,
                    "total_tasks": 0,
                    "allocated_hours": 0
                }

            item = summary[skill_id]

            if item["self_rating"] != score:
                raise RuntimeError(
                    "Inconsistent skill rating"
                )

            item["total_tasks"] += 1

            if status == "ACTIVE":

                item["active_tasks"] += 1

                item["allocated_hours"] += (
                    task["hours"]
                )

            else:

                item["deferred_tasks"] += 1

    return sorted(
        summary.values(),
        key=lambda item: (
            item["self_rating"],
            item["skill_id"]
        )
    )


class SkillTaskAllocationEngine:

    def __init__(self, repository=None):

        self.engine = PersonalizedRoadmapEngine(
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

        legacy = result["major_id"] in {
            "IT", "THERMAL"
        }

        base_active, base_deferred = collect_tasks(
            base["weeks"]
        )

        source_ids = [
            t["task_id"]
            for t in base_active + base_deferred
        ]

        if len(source_ids) != len(set(source_ids)):
            raise RuntimeError(
                "Duplicate source task IDs"
            )

        moved = 0

        if not legacy:

            weeks, moved = redistribute_deferred(
                result["weeks"],
                weekly_hours
            )

            result["weeks"] = weeks

        active, deferred = collect_tasks(
            result["weeks"]
        )

        final_ids = [
            t["task_id"]
            for t in active + deferred
        ]

        if sorted(source_ids) != sorted(final_ids):
            raise RuntimeError(
                "Task conservation failed"
            )

        if len(final_ids) != len(set(final_ids)):
            raise RuntimeError(
                "Duplicate task IDs"
            )

        if not legacy:

            for week in result["weeks"]:

                for task in week["tasks"]:

                    task["scheduled_week"] = (
                        week["week"]
                    )

                    task["priority_level"] = (
                        priority_level(
                            task["self_rating"]
                        )
                    )

                    task.setdefault(
                        "allocation_status",
                        "SCHEDULED"
                    )

        total_hours = sum(
            t["hours"] for t in active
        )

        if total_hours > (
            duration_weeks * weekly_hours
        ):
            raise RuntimeError(
                "Total budget exceeded"
            )

        skills = build_skill_summary(
            active,
            deferred
        )

        if sum(
            s["total_tasks"] for s in skills
        ) != len(final_ids):
            raise RuntimeError(
                "Skill summary count mismatch"
            )

        result.update({
            "skill_task_engine_version": VERSION,
            "duration_roadmap_fingerprint": (
                base["roadmap_fingerprint"]
            ),
            "total_tasks": len(active),
            "deferred_task_count": len(deferred),
            "total_hours": total_hours,
            "skill_allocation_summary": skills,
            "allocation_summary": {
                "active_tasks": len(active),
                "deferred_tasks": len(deferred),
                "source_tasks": len(final_ids),
                "rescheduled_tasks": moved,
                "allocated_hours": total_hours,
                "requested_hours": (
                    duration_weeks * weekly_hours
                ),
                "unused_hours": (
                    duration_weeks * weekly_hours
                    - total_hours
                ),
                "legacy_preserved": legacy,
                "status": (
                    "CAPACITY_LIMITED"
                    if deferred
                    else "FULLY_ALLOCATED"
                )
            },
            "deferred_task_queue": sorted(
                [
                    {
                        "task_id": t["task_id"],
                        "task_uid": t.get(
                            "task_uid"
                        ),
                        "skill_id": t["skill_id"],
                        "skill_name": t.get(
                            "skill_name"
                        ),
                        "title": t.get("title"),
                        "self_rating": (
                            t["self_rating"]
                        ),
                        "priority_level": (
                            priority_level(
                                t["self_rating"]
                            )
                        ),
                        "minimum_hours": 0.5,
                        "reason": (
                            "INSUFFICIENT_CAPACITY"
                        )
                    }
                    for t in deferred
                ],
                key=priority_key
            )
        })

        if not legacy:

            result["roadmap_fingerprint"] = (
                fingerprint({
                    "version": VERSION,
                    "base": (
                        base["roadmap_fingerprint"]
                    ),
                    "weeks": result["weeks"]
                })
            )

        return result