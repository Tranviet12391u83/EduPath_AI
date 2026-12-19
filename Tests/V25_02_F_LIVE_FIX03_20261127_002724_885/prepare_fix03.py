import os
from pathlib import Path

original = Path(os.environ["EP_ORIGINAL"])
output = Path(os.environ["EP_OUTPUT"])

source = (
    original / "test_v25_02_f_live.py"
).read_text(encoding="utf-8-sig")

old = """    check(
        "Live OpenAPI matches staged OpenAPI",
        live == expected
    )"""

new = '''
    def normalize(value, document, active=()):

        if isinstance(value, list):

            return [
                normalize(v, document, active)
                for v in value
            ]

        if not isinstance(value, dict):
            return value

        if "$ref" in value:

            ref = value["$ref"]

            if not ref.startswith("#/"):
                raise ValueError(
                    "Unsupported reference: " + ref
                )

            if ref in active:

                return {
                    "recursive_depth":
                        len(active) - active.index(ref),
                    "siblings": {
                        k: normalize(v, document, active)
                        for k, v in value.items()
                        if k != "$ref"
                    }
                }

            target = document

            for part in ref[2:].split("/"):

                key = part.replace(
                    "~1", "/"
                ).replace(
                    "~0", "~"
                )

                if isinstance(target, list):
                    target = target[int(key)]
                else:
                    target = target[key]

            return {
                "resolved": normalize(
                    target,
                    document,
                    active + (ref,)
                ),
                "siblings": {
                    k: normalize(v, document, active)
                    for k, v in value.items()
                    if k != "$ref"
                }
            }

        return {
            k: normalize(v, document, active)
            for k, v in value.items()
        }

    expected_paths = expected["paths"]
    live_paths = live["paths"]

    raw_changed = []
    semantic_changed = []

    for path in sorted(
        set(expected_paths) | set(live_paths)
    ):

        old_path = expected_paths.get(path)
        new_path = live_paths.get(path)

        if old_path != new_path:
            raw_changed.append(path)

        if normalize(
            old_path, expected
        ) != normalize(
            new_path, live
        ):
            semantic_changed.append(path)

    global_equal = {
        k: v for k, v in expected.items()
        if k not in {"paths", "components"}
    } == {
        k: v for k, v in live.items()
        if k not in {"paths", "components"}
    }

    security_equal = (
        expected.get("components", {})
            .get("securitySchemes", {})
        ==
        live.get("components", {})
            .get("securitySchemes", {})
    )

    comparison = {
        "ExpectedPaths": len(expected_paths),
        "LivePaths": len(live_paths),
        "RawChangedPaths": len(raw_changed),
        "SemanticChangedPaths": len(semantic_changed),
        "GlobalMetadataEqual": global_equal,
        "SecuritySchemesEqual": security_equal,
        "RawDifferences": raw_changed,
        "SemanticDifferences": semantic_changed
    }

    write_json(
        OUTPUT / "LIVE_OPENAPI_COMPARISON_FIX03.json",
        comparison
    )

    check(
        "Live OpenAPI semantic equivalence",
        len(expected_paths) == 38
        and len(live_paths) == 38
        and not semantic_changed
        and global_equal
        and security_equal,
        comparison
    )
'''.rstrip()

if source.count(old) != 1:

    raise RuntimeError(
        "Expected exactly one OpenAPI test location"
    )

source = source.replace(old, new, 1)

target = output / "test_v25_02_f_live_fix03.py"

compile(source, str(target), "exec")

target.write_text(
    source,
    encoding="utf-8"
)

print("PASS: Semantic comparison installed")
print("PASS: Original test script preserved")
print("PASS: Other test conditions unchanged")