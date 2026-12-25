"""Tests for render_project_md.py.

Each test builds a tmp_path filesystem layout, runs `render(cwd)`,
then asserts on the resulting specs/PROJECT.md text.
"""
import json
from pathlib import Path

import pytest

from render_project_md import render


def write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def setup_project(tmp_path: Path) -> None:
    """Minimal valid zcocos project layout.

    `client_path` in .zcocos.local.json points at the Cocos source (unused by
    render_project_md). The Godot port target lives at `<cwd>/client/` by
    convention — tests that exercise module-presence logic create that folder
    directly.
    """
    write(tmp_path / ".zcocos.local.json", json.dumps({
        "godot_path": "/path/to/godot",
        "client_path": str(tmp_path / "cocos_source"),
        "server_path": str(tmp_path / "server"),
    }))
    (tmp_path / "server").mkdir(exist_ok=True)


def test_renders_empty_catalog_when_no_features(tmp_path):
    setup_project(tmp_path)
    write(tmp_path / "docs" / "gdd" / "PROJECT.md", "# Cocos PROJECT\n")

    render(tmp_path)

    out = (tmp_path / "specs" / "PROJECT.md").read_text(encoding="utf-8")
    assert "# PROJECT.md" in out
    assert "## Feature catalog" in out
    assert "## Decisions log" in out
    assert "<!-- BEGIN DECISIONS -->" in out
    assert "<!-- END DECISIONS -->" in out


def test_lists_feature_from_gdd_with_no_module(tmp_path):
    setup_project(tmp_path)
    write(tmp_path / "docs" / "gdd" / "PROJECT.md", "# Cocos\n")
    write(tmp_path / "docs" / "gdd" / "payment" / "README.md", "# payment\n")

    render(tmp_path)

    out = (tmp_path / "specs" / "PROJECT.md").read_text(encoding="utf-8")
    assert "| payment |" in out
    assert "(not started)" in out


def test_lists_feature_with_godot_module_and_design_status(tmp_path):
    setup_project(tmp_path)
    (tmp_path / "client" / "modules" / "payment").mkdir(parents=True)
    write(tmp_path / "docs" / "gdd" / "PROJECT.md", "# Cocos\n")
    write(tmp_path / "docs" / "gdd" / "payment" / "README.md", "# payment\n")
    write(tmp_path / "specs" / "payment" / "checklist.yml",
          "design.clarify: done\ndesign.gen: done\ncode.impl: pending\n")

    render(tmp_path)

    out = (tmp_path / "specs" / "PROJECT.md").read_text(encoding="utf-8")
    assert "client/modules/payment/" in out
    assert "design ✓" in out
    assert "code ⋯" in out


def test_preserves_decisions_block_across_runs(tmp_path):
    setup_project(tmp_path)
    write(tmp_path / "docs" / "gdd" / "PROJECT.md", "# Cocos\n")

    render(tmp_path)

    existing = (tmp_path / "specs" / "PROJECT.md").read_text(encoding="utf-8")
    injected = existing.replace(
        "<!-- END DECISIONS -->",
        "- [2026-05-19] payment: OS.shell_open over WebView\n<!-- END DECISIONS -->",
    )
    (tmp_path / "specs" / "PROJECT.md").write_text(injected, encoding="utf-8")

    write(tmp_path / "docs" / "gdd" / "lobby" / "README.md", "# lobby\n")
    render(tmp_path)

    out = (tmp_path / "specs" / "PROJECT.md").read_text(encoding="utf-8")
    assert "OS.shell_open over WebView" in out
    assert "| lobby |" in out


def test_aborts_when_local_json_missing(tmp_path, capsys):
    write(tmp_path / "docs" / "gdd" / "PROJECT.md", "# Cocos\n")

    with pytest.raises(SystemExit) as exc:
        render(tmp_path)

    assert exc.value.code != 0
    err = capsys.readouterr().err
    assert ".zcocos.local.json" in err
