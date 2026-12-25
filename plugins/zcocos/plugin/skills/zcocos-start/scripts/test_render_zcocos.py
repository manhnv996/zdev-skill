"""Tests for render_zcocos.py — ZCOCOS.md context-map renderer."""
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).parent / "render_zcocos.py"


def run_render(cwd: Path) -> dict:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--cwd", str(cwd)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def _write_marker(cwd: Path, name: str = "demo") -> None:
    (cwd / "zcocos.json").write_text(
        json.dumps({"schema_version": 1, "project_name": name}),
        encoding="utf-8",
    )


def test_render_fresh(tmp_path):
    _write_marker(tmp_path, "myproj")
    out = run_render(tmp_path)
    assert out["status"] == "rendered"
    body = (tmp_path / "ZCOCOS.md").read_text(encoding="utf-8")
    assert body.startswith("<!-- zcocos:auto")
    assert "# myproj — Port Cocos2d-x → Godot" in body
    assert "gdd → design → code → art → effect" in body
    assert "polish" not in body


def test_idempotent_unchanged(tmp_path):
    _write_marker(tmp_path, "myproj")
    run_render(tmp_path)            # first render
    out = run_render(tmp_path)      # second render
    assert out["status"] == "unchanged"


def test_respect_user_edit(tmp_path):
    _write_marker(tmp_path, "myproj")
    (tmp_path / "ZCOCOS.md").write_text("# Hand-written, no marker\n", encoding="utf-8")
    out = run_render(tmp_path)
    assert out["status"] == "skipped_user_edited"
    assert (tmp_path / "ZCOCOS.md").read_text(encoding="utf-8") == "# Hand-written, no marker\n"


def test_project_name_fallback_to_dirname(tmp_path):
    # no zcocos.json → name falls back to cwd dir name
    out = run_render(tmp_path)
    assert out["status"] == "rendered"
    body = (tmp_path / "ZCOCOS.md").read_text(encoding="utf-8")
    assert f"# {tmp_path.name} — Port Cocos2d-x → Godot" in body


def test_missing_template_exits_2(tmp_path, monkeypatch):
    import importlib.util
    spec = importlib.util.spec_from_file_location("render_zcocos", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _write_marker(tmp_path, "myproj")
    monkeypatch.setattr(mod, "TEMPLATE", tmp_path / "does_not_exist.md")
    import pytest
    with pytest.raises(SystemExit) as exc:
        mod.render(tmp_path)
    assert exc.value.code == 2
