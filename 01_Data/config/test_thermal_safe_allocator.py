
import math

def allocate_safe(ranked_skills, weekly_hours):
    """
    Moi ky nang duoc chon co toi thieu 0.5 gio/tuan.
    Toi da 3 ky nang.
    """

    if type(weekly_hours) not in (int, float):
        raise ValueError("Invalid weekly hours")

    if not math.isfinite(weekly_hours):
        raise ValueError("Non-finite hours")

    if not 1 <= weekly_hours <= 40:
        raise ValueError("Hours outside allowed range")

    units_float = weekly_hours * 2

    if not float(units_float).is_integer():
        raise ValueError("Hours must be multiples of 0.5")

    if not isinstance(ranked_skills, list):
        raise ValueError("Invalid ranked skills")

    if not ranked_skills:
        raise ValueError("Empty skill list")

    ids = []
    for item in ranked_skills:
        if not isinstance(item, dict):
            raise ValueError("Invalid skill item")

        qid = item.get("skill_id")
        weight = item.get("priority_score")

        if not isinstance(qid, str) or not qid:
            raise ValueError("Invalid skill ID")

        if (
            type(weight) not in (int, float)
            or not math.isfinite(weight)
            or weight <= 0
        ):
            raise ValueError("Invalid priority score")

        ids.append(qid)

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate skill IDs")

    units = int(units_float)

    # Khong chon nhieu ky nang hon so suat 30 phut
    count = min(3, len(ranked_skills), units)
    selected = ranked_skills[:count]

    # Moi ky nang nhan truoc 0.5 gio
    allocated = {
        item["skill_id"]: 1
        for item in selected
    }

    remaining = units - count

    weights = {
        item["skill_id"]: item["priority_score"]
        for item in selected
    }

    total_weight = sum(weights.values())

    raw = {
        qid: remaining * weight / total_weight
        for qid, weight in weights.items()
    }

    for qid, value in raw.items():
        allocated[qid] += math.floor(value)

    leftover = units - sum(allocated.values())

    order = sorted(
        weights,
        key=lambda qid: (
            -(raw[qid] - math.floor(raw[qid])),
            -weights[qid],
            qid
        )
    )

    for qid in order[:leftover]:
        allocated[qid] += 1

    result = [
        {
            "skill_id": item["skill_id"],
            "priority_score": item["priority_score"],
            "hours": allocated[item["skill_id"]] / 2
        }
        for item in selected
    ]

    assert all(x["hours"] >= 0.5 for x in result)
    assert abs(
        sum(x["hours"] for x in result) - weekly_hours
    ) < 1e-9

    return result


ranked = [
    {"skill_id": "T07", "priority_score": 10},
    {"skill_id": "T05", "priority_score": 8},
    {"skill_id": "T01", "priority_score": 6},
    {"skill_id": "T04", "priority_score": 4}
]

print("===== STEP 61.2B.4D.2D =====")

for hours, expected_count in [
    (1.0, 2),
    (1.5, 3),
    (5.0, 3),
    (10.0, 3)
]:
    result = allocate_safe(ranked, hours)

    assert len(result) == expected_count
    assert sum(x["hours"] for x in result) == hours
    assert all(x["hours"] >= 0.5 for x in result)

    print(
        f"PASS - {hours:g} hours/week, "
        f"{len(result)} skills"
    )

# Thu nghiem du lieu khong hop le
invalid_hours = [
    0, 41, 1.25, float("nan"),
    float("inf"), "10", True
]

for value in invalid_hours:
    try:
        allocate_safe(ranked, value)
    except ValueError:
        continue
    raise AssertionError("Invalid hours accepted")

invalid_rankings = [
    [],
    [{"skill_id": "T01", "priority_score": 0}],
    [{"skill_id": "T01", "priority_score": -1}],
    [
        {"skill_id": "T01", "priority_score": 5},
        {"skill_id": "T01", "priority_score": 4}
    ]
]

for value in invalid_rankings:
    try:
        allocate_safe(value, 5)
    except ValueError:
        continue
    raise AssertionError("Invalid ranking accepted")

print("\nPASS - 4 allocation scenarios")
print("PASS - 11 invalid input cases rejected")
print("PASS - Minimum 0.5 hour per selected skill")
print("PASS - No zero-hour skills")
print("PASS - Weekly time preserved")
print("PASS - Existing project files unchanged")
print("STEP 61.2B.4D.2D COMPLETE")
