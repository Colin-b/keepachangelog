import pytest

import keepachangelog


@pytest.mark.parametrize(
    "categories, expected",
    [
        (["Breaking changes", "Features", "Bug fixes"], "2.0.0"),
        (["Features", "Bug fixes"], "1.3.0"),
        (["BUG FIXES", "Maintenance"], "1.2.4"),
        (["Changed"], "1.3.0"),
        (["Other", "Maintenance"], "1.3.0"),
        (["Removed"], "2.0.0"),
        (["Fixed"], "1.2.4"),
    ],
)
def test_release_with_custom_categories(tmp_path, categories, expected):
    path = tmp_path / "CHANGELOG.md"
    sections = "".join(f"### {name}\n- Change\n" for name in categories)
    path.write_text(
        f"## [Unreleased]\nA comment\n{sections}\n## [1.2.3] - 2024-01-01\n",
        encoding="utf-8",
    )

    version = keepachangelog.release(
        str(path),
        bump_categories={
            "major": ["Breaking changes"],
            "minor": ["Features", "Changed"],
            "patch": ["Bug fixes", "Maintenance"],
        },
    )

    assert version == expected
    assert f"## [{expected}] - " in path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "rules",
    [
        {"majro": ["Breaking changes"]},
        {"patch": "Fixed"},
        {"patch": [" "]},
        {"major": ["Changed"], "minor": ["CHANGED"]},
    ],
)
def test_invalid_categories_leave_changelog_untouched(tmp_path, rules):
    path = tmp_path / "CHANGELOG.md"
    original = "## [Unreleased]\n### Changed\n- Change\n"
    path.write_text(original, encoding="utf-8")

    with pytest.raises(ValueError):
        keepachangelog.release(str(path), bump_categories=rules)

    assert path.read_text(encoding="utf-8") == original
