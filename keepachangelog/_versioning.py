import re
from functools import cmp_to_key
from typing import Optional, Iterable

initial_semantic_version = {
    "major": 0,
    "minor": 0,
    "patch": 0,
    "prerelease": None,
    "buildmetadata": None,
}


class InvalidSemanticVersion(Exception):
    def __init__(self, version: str):
        super().__init__(
            f"{version} is not following semantic versioning. Check https://semver.org for more information."
        )


class VersionAlreadyReleasedError(Exception):
    def __init__(self, version: str):
        super().__init__(f"Version {version} already released.")


def _bump_level(
    unreleased: dict, bump_categories: Optional[dict[str, list[str]]]
) -> str:
    levels = {"removed": "major", "changed": "major", "fixed": "patch"}
    overrides = {}
    for level, categories in (bump_categories or {}).items():
        if level not in ("major", "minor", "patch"):
            raise ValueError(f"Unknown version bump: {level}")
        if not isinstance(categories, list):
            raise ValueError(f"Expected a list of category names for {level}")
        for category in categories:
            if not isinstance(category, str) or not category.strip():
                raise ValueError(f"Expected a non-empty category name for {level}")
            name = category.lower().strip()
            if name in overrides and overrides[name] != level:
                raise ValueError(f"Conflicting version bumps for {category}")
            overrides[name] = level
    levels.update(overrides)

    requested = {
        levels.get(name, "minor") for name in unreleased if name != "uncategorized"
    }
    if "major" in requested:
        return "major"
    if requested == {"patch"}:
        return "patch"
    return "minor"


def bump_major(semantic_version: dict) -> None:
    semantic_version["major"] += 1
    semantic_version["minor"] = 0
    semantic_version["patch"] = 0
    semantic_version["prerelease"] = None
    semantic_version["buildmetadata"] = None


def bump_minor(semantic_version: dict) -> None:
    semantic_version["minor"] += 1
    semantic_version["patch"] = 0
    semantic_version["prerelease"] = None
    semantic_version["buildmetadata"] = None


def bump_patch(semantic_version: dict) -> None:
    semantic_version["patch"] += 1
    semantic_version["prerelease"] = None
    semantic_version["buildmetadata"] = None


def bump(
    unreleased: dict,
    semantic_version: dict,
    bump_categories: Optional[dict[str, list[str]]] = None,
) -> dict:
    if semantic_version["prerelease"]:
        semantic_version["prerelease"] = None
        semantic_version["buildmetadata"] = None
    else:
        level = _bump_level(unreleased, bump_categories)
        if level == "major":
            bump_major(semantic_version)
        elif level == "patch":
            bump_patch(semantic_version)
        else:
            bump_minor(semantic_version)
    return semantic_version


def _compare(first_version: str, second_version: str) -> int:
    if first_version > second_version:
        return 1

    if first_version < second_version:
        return -1

    return 0


def semantic_order(
    first_version: tuple[str, dict], second_version: tuple[str, dict]
) -> int:
    _, semantic_first_version = first_version
    _, semantic_second_version = second_version

    major_difference = _compare(
        semantic_first_version["major"], semantic_second_version["major"]
    )
    if major_difference:
        return major_difference

    minor_difference = _compare(
        semantic_first_version["minor"], semantic_second_version["minor"]
    )
    if minor_difference:
        return minor_difference

    patch_difference = _compare(
        semantic_first_version["patch"], semantic_second_version["patch"]
    )
    if patch_difference:
        return patch_difference

    # Ensure release is "bigger than" pre-release
    pre_release_difference = _compare(
        (
            f"0{semantic_first_version['prerelease']}"
            if semantic_first_version["prerelease"]
            else "1"
        ),
        (
            f"0{semantic_second_version['prerelease']}"
            if semantic_second_version["prerelease"]
            else "1"
        ),
    )

    return pre_release_difference


def actual_version(changelog: dict) -> tuple[Optional[str], dict]:
    versions = to_sorted_semantic(changelog.keys())
    return versions.pop() if versions else (None, initial_semantic_version.copy())


def to_sorted_semantic(versions: Iterable[str]) -> list[tuple[str, dict]]:
    """
    Convert a list of string semantic versions to a sorted list of semantic versions.
    Note: unreleased is not considered as a semantic version and will thus be removed from the resulting versions.

    :param versions: un-ordered list of semantic versions (as string). Can contains unreleased.
    :return: An ordered (first element is the oldest version, last element is the newest (highest)) list of versions.
    Each version is represented as a 2-tuple: first one is the string version, second one is a dictionary containing:
    'major', 'minor', 'patch', 'prerelease', 'buildmetadata' keys.
    """
    return sorted(
        [
            (version, to_semantic(version))
            for version in versions
            if version != "unreleased"
        ],
        key=cmp_to_key(semantic_order),
    )


def guess_unreleased_version(
    changelog: dict,
    current_semantic_version: dict,
    bump_categories: Optional[dict[str, list[str]]] = None,
) -> Optional[str]:
    unreleased = changelog.get("unreleased", {})
    # Only keep user provided entries
    unreleased = unreleased.copy()
    unreleased.pop("metadata", None)
    if unreleased:
        return from_semantic(
            bump(unreleased, current_semantic_version, bump_categories)
        )


semantic_versioning = re.compile(
    r"^(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\.(?P<patch>0|[1-9]\d*)(?:[-\.]?(?P<prerelease>(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?(?:\+(?P<buildmetadata>[0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)


def to_semantic(version: Optional[str]) -> dict:
    if not version:
        return initial_semantic_version.copy()

    match = semantic_versioning.fullmatch(version)
    if match:
        return {
            key: int(value) if key in ("major", "minor", "patch") else value
            for key, value in match.groupdict().items()
        }

    raise InvalidSemanticVersion(version)


def from_semantic(semantic_version: dict) -> str:
    return f"{semantic_version['major']}.{semantic_version['minor']}.{semantic_version['patch']}"
