import os
from pathlib import Path

PREVIOUS = Path(os.environ["EP_PREVIOUS"])
OUTPUT = Path(os.environ["EP_OUTPUT"])

original = PREVIOUS / "test_v25_02_f.py"

source = original.read_text(
    encoding="utf-8-sig"
)

old_before = 'before = app.openapi()["paths"]'

new_before = '''
from copy import deepcopy

before_document = deepcopy(app.openapi())
before = before_document["paths"]
'''.strip()

old_after = 'after = app.openapi()["paths"]'

new_after = '''
after_document = deepcopy(app.openapi())
after = after_document["paths"]
'''.strip()

old_check = """check(
    "Existing API contracts preserved",
    all(
        after.get(path) == contract
        for path, contract in old_paths.items()
    )
)"""

new_check = '''
print("\\n[FIX02] SEMANTIC OPENAPI COMPARISON")


def resolve_pointer(document, reference):

    if not reference.startswith("#/"):
        raise ValueError(
            "Unsupported external reference: "
            + reference
        )

    value = document

    for part in reference[2:].split("/"):

        key = part.replace(
            "~1", "/"
        ).replace(
            "~0", "~"
        )

        if isinstance(value, list):
            value = value[int(key)]
        else:
            value = value[key]

    return value


def normalize_schema(
    value,
    document,
    active_refs=()
):

    if isinstance(value, list):

        return [
            normalize_schema(
                item,
                document,
                active_refs
            )
            for item in value
        ]

    if not isinstance(value, dict):
        return value

    if "$ref" in value:

        reference = value["$ref"]

        if reference in active_refs:

            return {
                "__recursive_ref_depth__": (
                    len(active_refs)
                    - active_refs.index(reference)
                ),
                "__siblings__": {
                    key: normalize_schema(
                        item,
                        document,
                        active_refs
                    )
                    for key, item in value.items()
                    if key != "$ref"
                }
            }

        resolved = resolve_pointer(
            document,
            reference
        )

        normalized = normalize_schema(
            resolved,
            document,
            active_refs + (reference,)
        )

        siblings = {
            key: normalize_schema(
                item,
                document,
                active_refs
            )
            for key, item in value.items()
            if key != "$ref"
        }

        return {
            "__resolved_reference__": normalized,
            "__siblings__": siblings
        }

    return {
        key: normalize_schema(
            item,
            document,
            active_refs
        )
        for key, item in value.items()
    }


def collect_differences(
    old,
    new,
    location="",
    result=None
):

    if result is None:
        result = []

    if type(old) is not type(new):

        result.append({
            "Location": location,
            "Before": old,
            "After": new
        })

        return result

    if isinstance(old, dict):

        keys = sorted(
            set(old) | set(new)
        )

        for key in keys:

            child = location + "/" + key

            if key not in old:

                result.append({
                    "Location": child,
                    "Change": "ADDED",
                    "After": new[key]
                })

            elif key not in new:

                result.append({
                    "Location": child,
                    "Change": "REMOVED",
                    "Before": old[key]
                })

            else:

                collect_differences(
                    old[key],
                    new[key],
                    child,
                    result
                )

    elif isinstance(old, list):

        if len(old) != len(new):

            result.append({
                "Location": location,
                "BeforeLength": len(old),
                "AfterLength": len(new)
            })

        for index, pair in enumerate(
            zip(old, new)
        ):

            collect_differences(
                pair[0],
                pair[1],
                location + "/" + str(index),
                result
            )

    elif old != new:

        result.append({
            "Location": location,
            "Before": old,
            "After": new
        })

    return result


comparison = []

raw_changed = 0
semantic_changed = 0

for path, old_contract in old_paths.items():

    new_contract = after.get(path)

    if new_contract is None:

        semantic_changed += 1

        comparison.append({
            "Path": path,
            "Status": "FAIL",
            "Reason": "API path removed"
        })

        continue

    raw_equal = (
        old_contract == new_contract
    )

    if not raw_equal:
        raw_changed += 1

    try:

        old_normalized = normalize_schema(
            old_contract,
            before_document
        )

        new_normalized = normalize_schema(
            new_contract,
            after_document
        )

        differences = collect_differences(
            old_normalized,
            new_normalized
        )

        semantic_equal = not differences

        if not semantic_equal:
            semantic_changed += 1

        comparison.append({
            "Path": path,
            "RawEqual": raw_equal,
            "SemanticEqual": semantic_equal,
            "Status": (
                "PASS"
                if semantic_equal
                else "FAIL"
            ),
            "Differences": differences
        })

        if not semantic_equal:

            print(
                "FAIL: Contract changed:",
                path
            )

            for item in differences[:10]:

                print(
                    json.dumps(
                        item,
                        ensure_ascii=False
                    )
                )

        elif not raw_equal:

            print(
                "PASS: Equivalent resolved schema:",
                path
            )

    except Exception as error:

        semantic_changed += 1

        comparison.append({
            "Path": path,
            "Status": "FAIL",
            "Reason": repr(error)
        })


# Preserve global OpenAPI metadata and security
# configuration as well.
global_keys = (
    set(before_document)
    | set(after_document)
) - {"paths", "components"}

global_before = {
    key: before_document[key]
    for key in global_keys
    if key in before_document
}

global_after = {
    key: after_document[key]
    for key in global_keys
    if key in after_document
}

global_differences = collect_differences(
    global_before,
    global_after
)

old_security = before_document.get(
    "components", {}
).get("securitySchemes", {})

new_security = after_document.get(
    "components", {}
).get("securitySchemes", {})

security_differences = collect_differences(
    old_security,
    new_security
)

write_json(
    OUTPUT / "OPENAPI_BEFORE.json",
    before_document
)

write_json(
    OUTPUT / "OPENAPI_AFTER.json",
    after_document
)

write_json(
    OUTPUT / "API_CONTRACT_COMPARISON_FIX02.json",
    {
        "ExistingPaths": len(old_paths),
        "RawChangedPaths": raw_changed,
        "SemanticChangedPaths": semantic_changed,
        "GlobalDifferences": global_differences,
        "SecurityDifferences": security_differences,
        "Comparisons": comparison
    }
)

print("Existing API paths:", len(old_paths))
print("Raw changed paths:", raw_changed)
print("Semantic changed paths:", semantic_changed)
print("Global differences:", len(global_differences))
print("Security differences:", len(security_differences))

check(
    "Existing API contracts preserved",
    semantic_changed == 0
    and len(old_paths) == 32
    and not global_differences
    and not security_differences,
    (
        f"RawChanged={raw_changed}; "
        f"SemanticChanged={semantic_changed}; "
        f"GlobalChanged={len(global_differences)}; "
        f"SecurityChanged={len(security_differences)}"
    )
)
'''.strip()

replacements = [
    (old_before, new_before),
    (old_after, new_after),
    (old_check, new_check)
]

for old, new in replacements:

    count = source.count(old)

    if count != 1:

        raise RuntimeError(
            "Expected exactly one patch location; "
            f"found {count}: {old[:80]}"
        )

    source = source.replace(
        old,
        new,
        1
    )

target = OUTPUT / "test_v25_02_f_fix02.py"

compile(
    source,
    str(target),
    "exec"
)

target.write_text(
    source,
    encoding="utf-8"
)

print("PASS: FIX02 test script generated")
print("PASS: Original test script preserved")
print("PASS: Installation gate preserved")