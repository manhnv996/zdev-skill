import os
import yaml
import pytest
import verify_design as v

HERE = os.path.dirname(__file__)
DESIGN = os.path.join(HERE, "fixtures", "design")
GDD = os.path.join(HERE, "fixtures", "gdd")
SRC = [os.path.join(HERE, "fixtures", "src")]


def _load(d):
    return {n: v.load_yaml(os.path.join(d, f"{n}.yaml")) for n in v.DOCS}


def _write(tmp_path, docs):
    for name, data in docs.items():
        (tmp_path / f"{name}.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    return str(tmp_path)


def test_valid_design_loads():
    docs = v.load_feature(DESIGN)
    assert set(docs) == set(v.DOCS)


def test_valid_design_passes():
    assert v.verify(DESIGN, GDD, SRC) == []


def test_l1_missing_gdd_ref_fails(tmp_path):
    docs = _load(DESIGN)
    del docs["ui"]["surfaces"][0]["states"][0]["gdd_ref"]
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L1" in f and "gdd_ref" in f for f in fails)


def test_l1_extra_field_fails(tmp_path):
    docs = _load(DESIGN)
    docs["ui"]["surfaces"][0]["states"][0]["bogus"] = "x"
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L1" in f for f in fails)


def test_l2_dangling_wiring_target_fails(tmp_path):
    docs = _load(DESIGN)
    docs["wiring"]["connections"][1]["target"] = "SURFACEA.T.nonexistent"
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L2" in f and "nonexistent" in f for f in fails)


def test_l2_flow_cmd_ref_must_exist(tmp_path):
    docs = _load(DESIGN)
    docs["flows"]["procedures"][0]["cmd"] = "CMD.99.NOPE"
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L2" in f and "CMD.99.NOPE" in f for f in fails)


def test_l2_flow_reads_ref_must_exist(tmp_path):
    docs = _load(DESIGN)
    docs["flows"]["procedures"][0]["steps"][0]["reads"] = ["ENT.Nope"]
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L2" in f and "ENT.Nope" in f and "reads" in f for f in fails)


def test_l3_emit_needs_wiring_or_deferred(tmp_path):
    docs = _load(DESIGN)
    docs["wiring"]["connections"] = [c for c in docs["wiring"]["connections"] if c["id"] != "WIRE.act"]
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L3" in f and "SURFACEA.SIG.act_requested" in f for f in fails)


def test_l3_listen_trigger_needs_receive_wiring(tmp_path):
    docs = _load(DESIGN)
    docs["wiring"]["connections"] = [c for c in docs["wiring"]["connections"] if c["id"] != "WIRE.error_recv"]
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L3" in f and "SURFACEA.R.to_error" in f for f in fails)


def test_l4_coverage_missing_gdd_id_fails(tmp_path):
    # drop the design entity covering ENT.Thing, do NOT add to dropped -> uncovered
    docs = _load(DESIGN)
    docs["entities"]["entities"] = []
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L4" in f and "ENT.Thing" in f and "not covered" in f for f in fails)


def test_l4_dropped_satisfies_coverage(tmp_path):
    docs = _load(DESIGN)
    docs["entities"]["entities"] = []
    docs["entities"]["dropped"] = [
        {"gdd_ref": "ENT.Thing", "reason": "server-side", "cite": "client.js:14"}]
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert not any("L4" in f and "ENT.Thing" in f for f in fails)


def test_l4_fabricated_gdd_ref_fails(tmp_path):
    # do_reconnect class: design invents an element whose gdd_ref has no GDD source
    docs = _load(DESIGN)
    docs["flows"]["procedures"].append({
        "id": "PROC.do_reconnect", "gdd_ref": "PROC.do_reconnect", "owner": "ModA",
        "kind": "trigger_handler",
        "steps": [{"desc": "reconnect", "cite": "client.js:55"}], "cite": "client.js:54"})
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L4" in f and "PROC.do_reconnect" in f and "no GDD" in f for f in fails)


def test_l1_reaction_without_effect_fails(tmp_path):
    docs = _load(DESIGN)
    r = docs["ui"]["surfaces"][0]["reactions"][0]
    for k in ("emit", "to_state", "local", "animate"):
        r.pop(k, None)  # leave trigger+id+gdd_ref+cite, no effect -> anyOf unmet
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L1" in f and "ui" in f for f in fails)


def test_l1_reaction_bad_trigger_prefix_fails(tmp_path):
    docs = _load(DESIGN)
    docs["ui"]["surfaces"][0]["reactions"][0]["trigger"] = "server:foo"  # not allowed
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L1" in f and "ui" in f for f in fails)


def test_l1_element_bad_role_fails(tmp_path):
    docs = _load(DESIGN)
    docs["ui"]["surfaces"][0]["elements"][0]["role"] = "widgetx"  # not in enum
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L1" in f and "ui" in f for f in fails)


def test_l3_to_state_must_reference_real_state(tmp_path):
    docs = _load(DESIGN)
    docs["ui"]["surfaces"][0]["reactions"][1]["to_state"] = "SURFACEA.GHOST"
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L3" in f and "GHOST" in f for f in fails)


def test_l4_reaction_trigger_drift_fails(tmp_path):
    docs = _load(DESIGN)
    docs["ui"]["surfaces"][0]["reactions"][0]["trigger"] = "tap:btnOther"  # differs from GDD
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L4" in f and "SURFACEA.R.act" in f and "trigger" in f for f in fails)


def test_l4_reaction_effect_presence_drift_fails(tmp_path):
    # remove emit from design reaction — GDD has it, design doesn't → effect presence differs
    docs = _load(DESIGN)
    r = docs["ui"]["surfaces"][0]["reactions"][0]
    r.pop("emit", None)
    r["local"] = "tap local only"  # keep at least one effect so anyOf passes
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L4" in f and "SURFACEA.R.act" in f and "emit" in f for f in fails)


def test_l4_reaction_emit_value_drift_fails(tmp_path):
    docs = _load(DESIGN)
    docs["ui"]["surfaces"][0]["reactions"][0]["emit"] = "SURFACEA.SIG.other"  # differs from GDD
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L4" in f and "SURFACEA.R.act" in f and "emit" in f for f in fails)


def test_l4_protocol_byte_order_drift_fails(tmp_path):
    docs = _load(DESIGN)
    docs["protocol"]["commands"][0]["fields"].reverse()
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L4" in f and "CMD.1.ACT" in f and "field" in f for f in fails)


def test_l4_protocol_controller_drift_fails(tmp_path):
    # Case 7 regression: design must carry GDD controller byte-exact.
    docs = _load(DESIGN)
    docs["protocol"]["commands"][0]["controller"] = 0  # GDD says 1
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L4" in f and "CMD.1.ACT" in f and "controller" in f for f in fails)


def test_l4_reaction_case_drift_fails(tmp_path):
    # design recv reaction `case` must match GDD byte-exact (server-driven outcome anchor)
    docs = _load(DESIGN)
    r = next(x for x in docs["ui"]["surfaces"][0]["reactions"] if x["id"] == "SURFACEA.R.on_list")
    r["case"] = "GHOSTCASE"
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L4" in f and "SURFACEA.R.on_list" in f and "case" in f for f in fails)


def test_l5_citation_file_missing_fails(tmp_path):
    docs = _load(DESIGN)
    docs["protocol"]["commands"][0]["fields"][0]["cite"] = "ghost.js:5"
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L5" in f and "ghost.js" in f for f in fails)


def test_l5_citation_line_out_of_range_fails(tmp_path):
    docs = _load(DESIGN)
    docs["protocol"]["commands"][0]["fields"][0]["cite"] = "client.js:9999"
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L5" in f and "9999" in f for f in fails)


def test_main_returns_zero_on_valid(capsys):
    rc = v.main([DESIGN, "--gdd-dir", GDD, "--source-root", SRC[0]])
    out = capsys.readouterr().out
    assert rc == 0 and "PASS" in out


def test_main_returns_one_on_invalid(tmp_path, capsys):
    docs = _load(DESIGN)
    del docs["ui"]["surfaces"][0]["states"][0]["gdd_ref"]
    fdir = _write(tmp_path, docs)
    rc = v.main([fdir, "--gdd-dir", GDD, "--source-root", SRC[0]])
    out = capsys.readouterr().out
    assert rc == 1 and "L1" in out


def test_coverage_flag_prints(capsys):
    v.main([DESIGN, "--gdd-dir", GDD, "--source-root", SRC[0], "--coverage"])
    out = capsys.readouterr().out
    assert "Coverage" in out


def test_l4_deferred_seam_must_be_covered(tmp_path):
    # a GDD deferred seam dropped from design (no covering gdd_ref) -> coverage fail
    docs = _load(DESIGN)
    docs["wiring"]["deferred"] = []
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L4" in f and "WIRE.future" in f and "not covered" in f for f in fails)


def test_l1_design_deferred_requires_gdd_ref(tmp_path):
    docs = _load(DESIGN)
    del docs["wiring"]["deferred"][0]["gdd_ref"]
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L1" in f and "gdd_ref" in f for f in fails)


def test_l4_grouped_field_drift_fails(tmp_path):
    # tampering a group's repeat must break byte-fidelity vs GDD (nested loop / conditional packet)
    docs = _load(DESIGN)
    cmd = next(c for c in docs["protocol"]["commands"] if c["id"] == "CMD.2.LIST")
    grp = next(f for f in cmd["fields"] if "group" in f)
    grp["repeat"] = "tampered"
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L4" in f and "CMD.2.LIST" in f and "field" in f for f in fails)


def test_l1_float_double_type_allowed(tmp_path):
    # float/double are valid wire types — a float leaf must pass schema (no L1 on it)
    docs = _load(DESIGN)
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert not any("L1" in f and "protocol" in f for f in fails)


def test_l1_bridge_bad_platform_fails(tmp_path):
    docs = _load(DESIGN)
    docs["bridges"]["bridges"][0]["platform"] = "windows"
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L1" in f and "bridges" in f for f in fails)


# --- sfx + navigate effect key tests ---

def test_l1_sfx_only_reaction_passes(tmp_path):
    docs = _load(DESIGN)
    gdd_docs = _load(GDD)
    new_r = {"id": "SURFACEA.R.sfx_only", "gdd_ref": "SURFACEA.R.sfx_only",
              "trigger": "tap:btnSfx", "sfx": "win fanfare", "cite": "client.js:30"}
    docs["ui"]["surfaces"][0]["reactions"].append(new_r)
    gdd_docs["ui"]["surfaces"][0]["reactions"].append(
        {"id": "SURFACEA.R.sfx_only", "trigger": "tap:btnSfx", "sfx": "win fanfare", "cite": "client.js:30"})
    ddir_path = tmp_path / "design"
    gdir_path = tmp_path / "gdd"
    ddir_path.mkdir()
    gdir_path.mkdir()
    ddir = _write(ddir_path, docs)
    gdir = _write(gdir_path, gdd_docs)
    fails = v.verify(ddir, gdir, SRC)
    assert not any("L1" in f and "sfx_only" in f for f in fails)


def test_l1_navigate_push_passes(tmp_path):
    docs = _load(DESIGN)
    gdd_docs = _load(GDD)
    docs["ui"]["surfaces"][0]["reactions"].append(
        {"id": "SURFACEA.R.nav_push", "gdd_ref": "SURFACEA.R.nav_push",
         "trigger": "tap:btnGo", "navigate": "push:UI.X", "cite": "client.js:31"})
    gdd_docs["ui"]["surfaces"][0]["reactions"].append(
        {"id": "SURFACEA.R.nav_push", "trigger": "tap:btnGo", "navigate": "push:UI.X", "cite": "client.js:31"})
    ddir_path = tmp_path / "design"
    gdir_path = tmp_path / "gdd"
    ddir_path.mkdir()
    gdir_path.mkdir()
    ddir = _write(ddir_path, docs)
    gdir = _write(gdir_path, gdd_docs)
    fails = v.verify(ddir, gdir, SRC)
    assert not any("L1" in f and "nav_push" in f for f in fails)


def test_l1_navigate_replace_passes(tmp_path):
    docs = _load(DESIGN)
    gdd_docs = _load(GDD)
    docs["ui"]["surfaces"][0]["reactions"].append(
        {"id": "SURFACEA.R.nav_replace", "gdd_ref": "SURFACEA.R.nav_replace",
         "trigger": "tap:btnReplace", "navigate": "replace:UI.Y", "cite": "client.js:32"})
    gdd_docs["ui"]["surfaces"][0]["reactions"].append(
        {"id": "SURFACEA.R.nav_replace", "trigger": "tap:btnReplace", "navigate": "replace:UI.Y", "cite": "client.js:32"})
    ddir_path = tmp_path / "design"
    gdir_path = tmp_path / "gdd"
    ddir_path.mkdir()
    gdir_path.mkdir()
    ddir = _write(ddir_path, docs)
    gdir = _write(gdir_path, gdd_docs)
    fails = v.verify(ddir, gdir, SRC)
    assert not any("L1" in f and "nav_replace" in f for f in fails)


def test_l1_navigate_pop_passes(tmp_path):
    docs = _load(DESIGN)
    gdd_docs = _load(GDD)
    docs["ui"]["surfaces"][0]["reactions"].append(
        {"id": "SURFACEA.R.nav_pop", "gdd_ref": "SURFACEA.R.nav_pop",
         "trigger": "tap:btnBack", "navigate": "pop", "cite": "client.js:33"})
    gdd_docs["ui"]["surfaces"][0]["reactions"].append(
        {"id": "SURFACEA.R.nav_pop", "trigger": "tap:btnBack", "navigate": "pop", "cite": "client.js:33"})
    ddir_path = tmp_path / "design"
    gdir_path = tmp_path / "gdd"
    ddir_path.mkdir()
    gdir_path.mkdir()
    ddir = _write(ddir_path, docs)
    gdir = _write(gdir_path, gdd_docs)
    fails = v.verify(ddir, gdir, SRC)
    assert not any("L1" in f and "nav_pop" in f for f in fails)


def test_l1_navigate_bad_verb_fails(tmp_path):
    docs = _load(DESIGN)
    docs["ui"]["surfaces"][0]["reactions"].append(
        {"id": "SURFACEA.R.nav_bad", "gdd_ref": "SURFACEA.R.nav_bad",
         "trigger": "tap:btnBad", "navigate": "goto:UI.X", "cite": "client.js:34"})
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L1" in f and "ui" in f for f in fails)


def test_valid_fixture_with_sfx_navigate_passes():
    # the fixtures now include a reaction with sfx + navigate — must still pass
    assert v.verify(DESIGN, GDD, SRC) == []


def test_l4_navigate_value_drift_fails(tmp_path):
    # design reaction navigate differs from GDD → L4 fail
    docs = _load(DESIGN)
    r = docs["ui"]["surfaces"][0]["reactions"][2]  # SURFACEA.R.play
    r["navigate"] = "push:UI.Other2"  # GDD has "push:UI.Other"
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L4" in f and "SURFACEA.R.play" in f and "navigate" in f for f in fails)


def test_l4_sfx_presence_drift_fails(tmp_path):
    # remove sfx from design reaction while GDD still has it → presence differs → L4 fail
    docs = _load(DESIGN)
    r = docs["ui"]["surfaces"][0]["reactions"][2]  # SURFACEA.R.play
    r.pop("sfx", None)
    fdir = _write(tmp_path, docs)
    fails = v.verify(fdir, GDD, SRC)
    assert any("L4" in f and "SURFACEA.R.play" in f and "sfx" in f for f in fails)
