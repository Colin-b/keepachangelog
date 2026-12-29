import keepachangelog


def test_version_case(tmp_path):
    path = tmp_path / "CHANGELOG.md"
    path.write_text(
        """## [Unreleased]
## [2.1-PRELIM-03] - 2024-05-01
## [1.0.0-RC.1+Build] - 2024-04-01

[2.1-prelim-03]: https://example.org/2.1-PRELIM-03
[1.0.0-RC.1+Build]: https://example.org/RC
""",
        encoding="utf-8",
    )

    for parse in (keepachangelog.to_dict, keepachangelog.to_raw_dict):
        changes = parse(path)
        assert list(changes) == ["2.1-PRELIM-03", "1.0.0-RC.1+Build"]
        metadata = changes["2.1-PRELIM-03"]["metadata"]
        assert metadata["version"] == "2.1-PRELIM-03"
        assert metadata["url"] == "https://example.org/2.1-PRELIM-03"
        semantic = changes["1.0.0-RC.1+Build"]["metadata"]["semantic_version"]
        assert semantic["prerelease"] == "RC.1"
        assert semantic["buildmetadata"] == "Build"

    changes = keepachangelog.to_dict(path, show_unreleased=True)
    rendered = keepachangelog.from_dict(changes)
    assert "## [Unreleased]" in rendered
    assert "## [2.1-PRELIM-03]" in rendered
    assert "[1.0.0-RC.1+Build]: https://example.org/RC" in rendered
