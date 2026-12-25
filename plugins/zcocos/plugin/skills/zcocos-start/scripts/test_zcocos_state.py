"""Tests for zcocos_state.py design_overview field."""
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).parent / "zcocos_state.py"


def run_state(cwd: Path) -> dict:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--cwd", str(cwd)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def test_design_overview_all_missing(tmp_path):
    (tmp_path / "zcocos.json").write_text(
        json.dumps({"schema_version": 1, "project_name": "test"}),
        encoding="utf-8",
    )
    out = run_state(tmp_path)
    assert out["design_overview"] == {
        "engine_exists": False,
        "architecture_exists": False,
        "project_exists": False,
    }


def test_design_overview_partial(tmp_path):
    (tmp_path / "zcocos.json").write_text(
        json.dumps({"schema_version": 1, "project_name": "test"}),
        encoding="utf-8",
    )
    specs = tmp_path / "specs"
    specs.mkdir()
    (specs / "ENGINE.md").write_text("# Engine\n", encoding="utf-8")
    out = run_state(tmp_path)
    assert out["design_overview"]["engine_exists"] is True
    assert out["design_overview"]["architecture_exists"] is False
    assert out["design_overview"]["project_exists"] is False


def test_design_overview_all_present(tmp_path):
    (tmp_path / "zcocos.json").write_text(
        json.dumps({"schema_version": 1, "project_name": "test"}),
        encoding="utf-8",
    )
    specs = tmp_path / "specs"
    specs.mkdir()
    for name in ["ENGINE.md", "ARCHITECTURE.md", "PROJECT.md"]:
        (specs / name).write_text("# header\n", encoding="utf-8")
    out = run_state(tmp_path)
    assert out["design_overview"] == {
        "engine_exists": True,
        "architecture_exists": True,
        "project_exists": True,
    }


def _write_login_checklist(tmp_path) -> None:
    (tmp_path / "zcocos.json").write_text(
        json.dumps({"schema_version": 1, "project_name": "test"}),
        encoding="utf-8",
    )
    feat = tmp_path / "specs" / "login"
    feat.mkdir(parents=True)
    (feat / "checklist.yml").write_text(
        'feature: "login"\n'
        "\n"
        "design:\n"
        "  clarify: done          # done by gdd\n"
        "  gen: done\n"
        "  review: done           # design build review.md\n"
        "  grader: skipped        # design uses soft audit\n"
        "\n"
        "code:\n"
        "  spec: pending\n"
        "  plan: pending\n"
        "  review: pending\n"
        "  grader: pending\n"
        "\n"
        "effect:\n"
        "  detect: pending\n"
        "  apply: pending\n"
        "  showcase: pending\n"
        "  verify: pending\n",
        encoding="utf-8",
    )


def test_checklist_nested_no_phase_collision(tmp_path):
    """Repeated step names across phases must NOT overwrite last-wins.

    Regression: a flat parser collapsed design.review/code.review/effect.review
    into a single `review` key, masking design phase completion.
    """
    _write_login_checklist(tmp_path)
    out = run_state(tmp_path)
    steps = next(f["steps"] for f in out["features"] if f["feature"] == "login")

    # Phase namespace preserved via dotted keys
    assert steps["design.review"] == "done"
    assert steps["design.grader"] == "skipped"
    assert steps["code.review"] == "pending"
    assert steps["effect.detect"] == "pending"

    # Top-level scalar kept; phase headers not emitted as bare keys
    assert steps["feature"] == "login"
    assert "design" not in steps
    assert "review" not in steps  # bare collided key must not exist


def test_checklist_first_pending_is_code_spec(tmp_path):
    """Routing walks dotted keys in fixed order; design done → first pending = code.spec."""
    _write_login_checklist(tmp_path)
    out = run_state(tmp_path)
    steps = next(f["steps"] for f in out["features"] if f["feature"] == "login")
    order = [
        "design.clarify", "design.gen", "design.review", "design.grader",
        "code.spec", "code.plan", "code.review", "code.grader",
        "effect.detect", "effect.apply", "effect.showcase", "effect.verify",
    ]
    pending = next(k for k in order if steps.get(k) not in ("done", "skipped"))
    assert pending == "code.spec"


def test_parses_effect_phase_keys(tmp_path):
    """effect:* keys (detect/apply/showcase/verify) parse as dotted phase.step,
    and effect.showcase does not collide with a bare showcase key.

    Guards the effect phase keys added to the design checklist template (Task 13).
    """
    _write_login_checklist(tmp_path)
    out = run_state(tmp_path)
    steps = next(f["steps"] for f in out["features"] if f["feature"] == "login")
    assert steps["effect.detect"] == "pending"
    assert steps["effect.apply"] == "pending"
    assert steps["effect.showcase"] == "pending"
    assert steps["effect.verify"] == "pending"
    # bare collided key must not exist
    assert "showcase" not in steps


# ── pending_wiring scan ──────────────────────────────────

def _init_project(tmp_path) -> None:
    (tmp_path / "zcocos.json").write_text(
        json.dumps({"schema_version": 1, "project_name": "test"}),
        encoding="utf-8",
    )


def _write_gd(tmp_path, relpath: str, content: str) -> None:
    p = tmp_path / relpath
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def test_pending_wiring_empty_when_no_client(tmp_path):
    _init_project(tmp_path)
    out = run_state(tmp_path)
    assert out["pending_wiring"] == {"total": 0, "by_dep": {}}


def test_pending_wiring_extracts_dep_dynamically(tmp_path):
    """DEP is parsed from the TODO text (no hardcoded names); both
    'when {DEP} ported' and 'during {DEP} port' forms are recognized."""
    _init_project(tmp_path)
    _write_gd(
        tmp_path, "client/modules/player/player_module.gd",
        "func a():\n"
        "\t# TODO(wire when TIME service ported): sync server time from info.server_time\n"
        "\t# TODO(wire when BOARD ported): rejoin table\n"
        "\t# TODO(wire config during ResourcesMgr port): load level table\n"
        "\t# TODO(wire when FEATURES ported, DORMANT): hot news\n",
    )
    pw = run_state(tmp_path)["pending_wiring"]
    assert pw["total"] == 4
    assert set(pw["by_dep"]) == {"TIME SERVICE", "BOARD", "RESOURCESMGR", "FEATURES"}
    time_item = pw["by_dep"]["TIME SERVICE"][0]
    assert time_item["cite"] == "client/modules/player/player_module.gd:2"
    assert "sync server time" in time_item["note"]


def test_pending_wiring_groups_same_dep(tmp_path):
    _init_project(tmp_path)
    _write_gd(
        tmp_path, "client/modules/player/player_module.gd",
        "# TODO(wire when ANALYTICS ported): track login\n"
        "# TODO(wire when ANALYTICS ported): log purchase\n",
    )
    pw = run_state(tmp_path)["pending_wiring"]
    assert pw["total"] == 2
    assert len(pw["by_dep"]["ANALYTICS"]) == 2


def test_pending_wiring_excludes_addons(tmp_path):
    """Third-party code under addons/ must not pollute the scan."""
    _init_project(tmp_path)
    _write_gd(
        tmp_path, "client/addons/gut/x.gd",
        "# TODO(wire when TIME ported): noise from third-party\n",
    )
    assert run_state(tmp_path)["pending_wiring"]["total"] == 0


def test_pending_wiring_ignores_non_wire_todos(tmp_path):
    """Only deferred-wiring TODOs count; phase/deploy/plain TODOs are skipped."""
    _init_project(tmp_path)
    _write_gd(
        tmp_path, "client/modules/login/scene_login.gd",
        "# TODO(art-phase): build mockup\n"
        "# TODO(deploy): ipConfig.json per env\n"
        "# TODO: plain note\n",
    )
    assert run_state(tmp_path)["pending_wiring"]["total"] == 0


def test_pending_wiring_scans_outside_modules(tmp_path):
    """Root is client/ (not client/modules/) — autoloads/framework TODOs caught too."""
    _init_project(tmp_path)
    _write_gd(
        tmp_path, "client/autoload/time_service.gd",
        "# TODO(wire when LOBBY ported): notify lobby on tick\n",
    )
    pw = run_state(tmp_path)["pending_wiring"]
    assert pw["total"] == 1
    assert pw["by_dep"]["LOBBY"][0]["cite"] == "client/autoload/time_service.gd:1"
