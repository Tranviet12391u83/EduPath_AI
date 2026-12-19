import json
import hashlib

from pathlib import Path
from copy import deepcopy
from collections import Counter

VERSION = "25.01.I.2"

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = ROOT / "01_Data/unified_v25"


class RepositoryError(RuntimeError):
    pass


class UnifiedDataRepository:

    def __init__(self, directory=None):

        self.directory = Path(
            directory or REPOSITORY
        ).resolve()

        self._load()


    def _load(self):

        expected = {
            "UNIFIED_MAJOR_REGISTRY_V25.json",
            "UNIFIED_SKILL_RULES_V25.json",
            "UNIFIED_CAREER_REGISTRY_V25.json"
        }

        try:

            index = json.loads(
                (self.directory / "REPOSITORY_INDEX.json")
                .read_text(encoding="utf-8-sig")
            )

            entries = index["Files"]

            if (
                len(entries) != 3
                or {r["File"] for r in entries} != expected
                or index["SchemaVersion"] != "1.0"
                or index["SyntheticRoadmapsIncluded"] is not False
            ):
                raise RepositoryError(
                    "Invalid repository index"
                )

            documents = {}

            for row in entries:

                name = row["File"]
                raw = (self.directory / name).read_bytes()

                digest = hashlib.sha256(raw).hexdigest()

                if digest != row["SHA256"]:
                    raise RepositoryError(
                        "SHA256 mismatch: " + name
                    )

                documents[name] = json.loads(
                    raw.decode("utf-8-sig")
                )

            majors = documents[
                "UNIFIED_MAJOR_REGISTRY_V25.json"
            ]["Mapping"]

            skills = documents[
                "UNIFIED_SKILL_RULES_V25.json"
            ]["Rules"]

            careers = documents[
                "UNIFIED_CAREER_REGISTRY_V25.json"
            ]["Records"]

            major_map = {
                row["MajorId"]: row for row in majors
            }

            program_map = {
                row["ProgramCode"]: row["MajorId"]
                for row in majors
            }

            skill_map = {
                row["rule_uid"]: row for row in skills
            }

            if not (
                len(majors) == len(major_map)
                == len(program_map) == 20
                and len(skills) == len(skill_map) == 180
                and len(careers) == 34
                and len({
                    r["career_uid"] for r in careers
                }) == 34
            ):
                raise RepositoryError(
                    "Registry count or identity mismatch"
                )

            if Counter(
                r["major_id"] for r in skills
            ) != Counter({
                mid: 9 for mid in major_map
            }):
                raise RepositoryError(
                    "Invalid skill coverage"
                )

            for row in careers:

                mid = row["major_id"]

                if mid not in major_map:
                    raise RepositoryError(
                        "Invalid career major"
                    )

                for key in row["skill_rule_uids"]:

                    if (
                        key not in skill_map
                        or skill_map[key]["major_id"] != mid
                    ):
                        raise RepositoryError(
                            "Invalid career skill reference"
                        )

            if {
                r["major_id"] for r in careers
            } != {"IT", "THERMAL"}:
                raise RepositoryError(
                    "Unexpected career coverage"
                )

            self._majors = major_map
            self._programs = program_map
            self._skills = skills
            self._careers = careers

        except RepositoryError:
            raise

        except Exception as exc:
            raise RepositoryError(
                "Repository load failed"
            ) from exc


    def resolve_major(self, identifier):

        if not isinstance(identifier, str):
            raise ValueError("Invalid major identifier")

        key = identifier.strip().upper()

        if key in self._majors:
            return key

        if key in self._programs:
            return self._programs[key]

        raise ValueError("Unknown major identifier")


    def get_majors(self):

        return deepcopy(
            list(self._majors.values())
        )


    def get_major(self, identifier):

        mid = self.resolve_major(identifier)

        return deepcopy(self._majors[mid])


    def get_skills(self, identifier):

        mid = self.resolve_major(identifier)

        return deepcopy([
            row for row in self._skills
            if row["major_id"] == mid
        ])


    def get_career_options(self, identifier):

        mid = self.resolve_major(identifier)

        return deepcopy([
            row for row in self._careers
            if row["major_id"] == mid
        ])


    def get_major_bundle(self, identifier):

        mid = self.resolve_major(identifier)

        careers = self.get_career_options(mid)

        return {
            "schema_version": "1.0",
            "major": self.get_major(mid),
            "skills": self.get_skills(mid),
            "career_options": careers,
            "career_coverage": (
                "LEGACY_SOURCE_VERIFIED"
                if careers else "PENDING_SOURCE"
            )
        }


    def get_status(self):

        return {
            "version": VERSION,
            "status": "ready",
            "major_count": len(self._majors),
            "skill_rule_count": len(self._skills),
            "career_option_count": len(self._careers),
            "career_coverage_majors": sorted({
                r["major_id"] for r in self._careers
            }),
            "career_pending_majors": sorted(
                set(self._majors) - {
                    r["major_id"] for r in self._careers
                }
            ),
            "synthetic_roadmaps_included": False
        }
