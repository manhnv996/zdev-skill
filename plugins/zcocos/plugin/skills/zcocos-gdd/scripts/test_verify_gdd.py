import os
import yaml
import pytest
import verify_gdd as v

HERE = os.path.dirname(__file__)
VALID = os.path.join(HERE, "fixtures", "valid")
SRC = [os.path.join(HERE, "fixtures", "src")]


def test_valid_fixture_loads():
    docs = v.load_feature(VALID)
    assert set(docs) == set(v.DOCS)


def test_valid_fixture_passes():
    assert v.verify(VALID, SRC) == []


def _write_feature(tmp_path, docs):
    for name, data in docs.items():
        (tmp_path / f"{name}.yaml").write_text(
            yaml.safe_dump(data), encoding="utf-8")
    return str(tmp_path)


def test_l1_extra_field_on_surface_fails(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["ui"]["surfaces"][0]["bogus_surface_field"] = "x"
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L1" in f and "bogus" in f for f in fails)


def test_l1_extra_field_fails(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["ui"]["surfaces"][0]["states"][0]["bogus"] = "x"  # fabricated field
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L1" in f for f in fails)


def test_l2_dangling_wiring_target_fails(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["wiring"]["connections"][1]["target"] = "SURFACEA.T.nonexistent"
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L2" in f and "nonexistent" in f for f in fails)


def test_l2_flow_cmd_ref_must_exist(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["flows"]["procedures"][1]["cmd"] = "CMD.99.NOPE"
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L2" in f and "CMD.99.NOPE" in f for f in fails)


def test_l2_flow_reads_ref_must_exist(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["flows"]["procedures"][0]["branches"][0]["steps"][0]["reads"] = ["ENT.Nope"]
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L2" in f and "ENT.Nope" in f and "reads" in f for f in fails)


def test_l2_procedure_step_writes_ref_must_exist(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["flows"]["procedures"][0]["branches"][0]["steps"][1]["writes"] = ["ENT.Ghost"]
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L2" in f and "ENT.Ghost" in f and "writes" in f for f in fails)


def test_l2_procedure_cmd_ref_must_exist(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["flows"]["procedures"][0]["cmd"] = "CMD.99.NOPE"
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L2" in f and "CMD.99.NOPE" in f for f in fails)


def test_field_level_entity_ref_resolves(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    # ENT.Thing.amount (field ref) must resolve to entity ENT.Thing, no failure
    docs["flows"]["procedures"][0]["branches"][0]["steps"][1]["writes"] = ["ENT.Thing.amount"]
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert not any("L2" in f and "ENT.Thing.amount" in f for f in fails)


def test_config_entity_source_file_only_passes(tmp_path):
    # ENT.OfferCatalog uses source_file, no fields[] — must satisfy anyOf
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    fdir = _write_feature(tmp_path, docs)
    assert v.verify(fdir, SRC) == []


def test_l1_entity_without_fields_or_source_file_fails(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    ent = docs["entities"]["entities"][1]  # ENT.OfferCatalog
    ent.pop("source_file", None)
    ent.pop("fields", None)
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L1" in f and "entities" in f for f in fails)


def test_l4_source_file_missing_fails(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["entities"]["entities"][1]["source_file"] = "no_such_config.json"
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L4" in f and "source_file" in f for f in fails)


def test_l2_deep_path_entity_ref_resolves(tmp_path):
    # flows reads "ENT.OfferCatalog.<id>.price" must resolve to entity ENT.OfferCatalog
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert not any("OfferCatalog" in f for f in fails)


def test_ui_elements_passes(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    fdir = _write_feature(tmp_path, docs)
    assert v.verify(fdir, SRC) == []


def test_coverage_report_dims_and_outcome_branch_unit():
    docs = v.load_feature(VALID)
    rep = v.coverage_report(docs)
    assert set(rep) == {"CMD", "entities", "ui_surfaces", "scenarios", "outcome_branches"}
    # outcome-bearing flows = PROCA + CLIENT.HandleListResp (both carry branches[])
    assert rep["outcome_branches"]["total"] == 2
    # scenario unit = entry-point procedure (PROCA is kind trigger_handler)
    assert rep["scenarios"]["total"] == 1


def test_coverage_main_flag_prints(capsys):
    v.main([VALID, "--source-root", SRC[0], "--coverage"])
    out = capsys.readouterr().out
    assert "Coverage" in out and "outcome_branches" in out


def test_l3_deferred_satisfies_emit_closure(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["wiring"]["connections"] = [
        c for c in docs["wiring"]["connections"] if c["id"] != "WIRE.act"]
    docs["wiring"]["deferred"] = [
        {"id": "SURFACEA.SIG.act_requested", "cite": "client.js:42"}]
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert not any("L3" in f and "act_requested" in f for f in fails)


def test_l4_missing_file_fails(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["protocol"]["commands"][0]["fields"][0]["cite"] = "ghost.js:5"
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L4" in f and "ghost.js" in f for f in fails)


def test_l4_line_out_of_range_fails(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["protocol"]["commands"][0]["fields"][0]["cite"] = "client.js:9999"
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L4" in f and "9999" in f for f in fails)


def test_main_returns_zero_on_valid(capsys):
    rc = v.main([VALID, "--source-root", SRC[0]])
    out = capsys.readouterr().out
    assert rc == 0
    assert "PASS" in out


def test_l1_cross_feature_missing_target_fails(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    tr = docs["flows"]["procedures"][1]
    del tr["cross_feature"][0]["target"]  # drop required field of a cross_feature item
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L1" in f and "target" in f for f in fails)


def test_protocol_both_legs_passes(tmp_path):
    # CMD.11.BAR wiring BOTH uses fields_c2s + fields_s2c (no `fields`) — must validate
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    fdir = _write_feature(tmp_path, docs)
    assert v.verify(fdir, SRC) == []


def test_protocol_field_note_allowed(tmp_path):
    # `note` is an optional field-level slot (loop/conditional/encoding metadata)
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["protocol"]["commands"][0]["fields"][0]["note"] = "extra encoding info"
    fdir = _write_feature(tmp_path, docs)
    assert v.verify(fdir, SRC) == []


def test_protocol_command_without_any_fields_fails(tmp_path):
    # a live single-channel CMD (CMD.10.FOO is C2S) requires fields[] → dropping it fails L1
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    cmd = docs["protocol"]["commands"][0]
    for k in ("fields", "fields_c2s", "fields_s2c"):
        cmd.pop(k, None)
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L1" in f and "protocol" in f for f in fails)


def test_protocol_c2s_without_controller_fails(tmp_path):
    # Case 7 regression: controller is required for client-sent CMDs (C2S/BOTH).
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    c2s = next(c for c in docs["protocol"]["commands"] if c["wiring"] == "C2S")
    del c2s["controller"]
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L1" in f and "protocol" in f for f in fails)


def test_protocol_s2c_without_controller_ok(tmp_path):
    # S2C-only push needs no controller (client never sends it) → still valid.
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    assert v.verify(_write_feature(tmp_path, docs), SRC) == []
    assert all("controller" not in c
               for c in docs["protocol"]["commands"] if c["wiring"] == "S2C")


def test_bridges_platform_lifecycle_fields_allowed(tmp_path):
    # platform/lifecycle/purpose + invoke.returns_via are porter-critical native-bridge slots
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    br = docs["bridges"]["bridges"][0]
    assert br["platform"] == "both" and "returns_via" in br["invoke"][0]
    fdir = _write_feature(tmp_path, docs)
    assert v.verify(fdir, SRC) == []


def test_bridges_bad_platform_enum_fails(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["bridges"]["bridges"][0]["platform"] = "windows"  # not in enum
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L1" in f and "bridges" in f for f in fails)


def _leaf_types(items):
    """Recursively collect leaf field types, descending into groups."""
    out = set()
    for it in items or []:
        if "group" in it:
            out |= _leaf_types(it.get("fields"))
        elif "type" in it:
            out.add(it["type"])
    return out


def test_protocol_float_double_types_allowed(tmp_path):
    # putFloat/putDouble are real wire widths (4B/8B) — enum must accept float + double
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    types = set()
    for c in docs["protocol"]["commands"]:
        types |= _leaf_types(c.get("fields"))
    assert {"float", "double"} <= types  # fixture exercises both (nested in groups)
    fdir = _write_feature(tmp_path, docs)
    assert v.verify(fdir, SRC) == []


def test_protocol_unknown_type_fails(tmp_path):
    # a non-enum wire type (e.g. object/list) must be rejected by L1
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["protocol"]["commands"][0]["fields"][0]["type"] = "object"
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L1" in f and "protocol" in f for f in fails)


def test_protocol_nested_group_passes(tmp_path):
    # CMD.12.LIST uses group{repeat} → group{repeat} (nested loop) + group{when} (conditional)
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    listcmd = next(c for c in docs["protocol"]["commands"] if c["id"] == "CMD.12.LIST")
    inner = listcmd["fields"][1]["fields"][3]   # group "items" nested in group "offers"
    assert inner["group"] == "items" and inner["repeat"] == "items_count"
    fdir = _write_feature(tmp_path, docs)
    assert v.verify(fdir, SRC) == []


def test_protocol_group_without_fields_fails(tmp_path):
    # a group must carry fields[] — empty/absent fails L1 (oneOf group branch unmet)
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    grp = docs["protocol"]["commands"][2]["fields"][1]
    del grp["fields"]
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L1" in f and "protocol" in f for f in fails)


def test_protocol_ambiguous_leaf_group_mix_fails(tmp_path):
    # an item with BOTH leaf keys and group key matches neither oneOf branch → L1 fail
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["protocol"]["commands"][0]["fields"][0]["group"] = "x"  # leaf + group key
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L1" in f and "protocol" in f for f in fails)


def test_protocol_both_missing_one_leg_fails(tmp_path):
    # wiring BOTH with only fields_c2s (s2c dropped) fails L1 — both legs required together
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    bar = next(c for c in docs["protocol"]["commands"] if c["id"] == "CMD.11.BAR")
    del bar["fields_s2c"]
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L1" in f and "protocol" in f for f in fails)


def test_protocol_dead_passes(tmp_path):
    # a DEAD cmd (0 live channels) carries note, no fields/controller → valid
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    dead = next(c for c in docs["protocol"]["commands"] if c["wiring"] == "DEAD")
    assert "fields" not in dead and "controller" not in dead and dead.get("note")
    assert v.verify(_write_feature(tmp_path, docs), SRC) == []


def test_protocol_dead_without_note_fails(tmp_path):
    # DEAD must explain itself — no note → L1 fail (so it is never silently usable)
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    dead = next(c for c in docs["protocol"]["commands"] if c["wiring"] == "DEAD")
    del dead["note"]
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("L1" in f and "protocol" in f for f in fails)


def test_protocol_dead_with_payload_fails(tmp_path):
    # DEAD = 0 live channels → carrying fields contradicts the verdict → L1 fail
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    dead = next(c for c in docs["protocol"]["commands"] if c["wiring"] == "DEAD")
    dead["fields"] = [{"name": "x", "type": "int", "cite": "client.js:5"}]
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("L1" in f and "protocol" in f for f in fails)


def test_protocol_note_required_on_every_cmd(tmp_path):
    # every CMD must carry a note (purpose/meaning) so downstream context is never too thin
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    del docs["protocol"]["commands"][0]["note"]
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("L1" in f and "protocol" in f for f in fails)


def test_protocol_empty_note_fails(tmp_path):
    # an empty note is as bad as no note → minLength rejects it
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["protocol"]["commands"][0]["note"] = ""
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("L1" in f and "protocol" in f for f in fails)


def test_protocol_wiring_must_be_uppercase(tmp_path):
    # enum is case-sensitive HOA — lowercase 'c2s' rejected (loud, LLM can't drift)
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["protocol"]["commands"][0]["wiring"] = "c2s"
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("L1" in f and "protocol" in f for f in fails)


def test_l1_reaction_without_effect_fails(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    r = docs["ui"]["surfaces"][0]["reactions"][0]
    for k in ("emit", "to_state", "local", "animate"):
        r.pop(k, None)  # leave trigger+id+cite, no effect → anyOf unmet
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("L1" in f and "ui" in f for f in fails)


def test_l1_reaction_bad_trigger_prefix_fails(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["ui"]["surfaces"][0]["reactions"][0]["trigger"] = "server:foo"  # not allowed
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("L1" in f and "ui" in f for f in fails)


def test_l1_element_bad_role_fails(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["ui"]["surfaces"][0]["elements"][0]["role"] = "widgetx"  # not in enum
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("L1" in f and "ui" in f for f in fails)


def test_l3_emit_needs_wiring_or_deferred(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["wiring"]["connections"] = [c for c in docs["wiring"]["connections"] if c["id"] != "WIRE.act"]
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("L3" in f and "SURFACEA.SIG.act_requested" in f for f in fails)


def test_l3_listen_trigger_needs_receive_wiring(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["wiring"]["connections"] = [c for c in docs["wiring"]["connections"] if c["id"] != "WIRE.error_recv"]
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("L3" in f and "SURFACEA.R.to_error" in f for f in fails)


def test_l3_to_state_must_reference_real_state(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["ui"]["surfaces"][0]["reactions"][1]["to_state"] = "SURFACEA.GHOST"
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("L3" in f and "GHOST" in f for f in fails)


def test_l4_reaction_cite_checked(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["ui"]["surfaces"][0]["reactions"][0]["cite"] = "client.js:9999"
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("L4" in f and "9999" in f for f in fails)


def test_main_returns_one_on_invalid(tmp_path, capsys):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["ui"]["surfaces"][0]["reactions"][0].pop("emit", None)  # effectless → L1 fail
    rc = v.main([_write_feature(tmp_path, docs), "--source-root", SRC[0]])
    assert rc == 1 and "L1" in capsys.readouterr().out


# --- sfx + navigate effect key tests ---

def test_l1_sfx_only_reaction_passes(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["ui"]["surfaces"][0]["reactions"].append(
        {"id": "SURFACEA.R.sfx_only", "trigger": "tap:btnSfx", "sfx": "win fanfare", "cite": "client.js:30"})
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert not any("L1" in f and "sfx_only" in f for f in fails)


def test_l1_navigate_push_passes(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["ui"]["surfaces"][0]["reactions"].append(
        {"id": "SURFACEA.R.nav_push", "trigger": "tap:btnGo", "navigate": "push:UI.X", "cite": "client.js:31"})
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert not any("L1" in f and "nav_push" in f for f in fails)


def test_l1_navigate_replace_passes(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["ui"]["surfaces"][0]["reactions"].append(
        {"id": "SURFACEA.R.nav_replace", "trigger": "tap:btnReplace", "navigate": "replace:UI.Y", "cite": "client.js:32"})
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert not any("L1" in f and "nav_replace" in f for f in fails)


def test_l1_navigate_pop_passes(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["ui"]["surfaces"][0]["reactions"].append(
        {"id": "SURFACEA.R.nav_pop", "trigger": "tap:btnBack", "navigate": "pop", "cite": "client.js:33"})
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert not any("L1" in f and "nav_pop" in f for f in fails)


def test_l1_navigate_bad_verb_fails(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["ui"]["surfaces"][0]["reactions"].append(
        {"id": "SURFACEA.R.nav_bad", "trigger": "tap:btnBad", "navigate": "goto:UI.X", "cite": "client.js:34"})
    fdir = _write_feature(tmp_path, docs)
    fails = v.verify(fdir, SRC)
    assert any("L1" in f and "ui" in f for f in fails)


def test_valid_fixture_with_sfx_navigate_passes():
    # the fixture now includes a reaction with sfx + navigate — must still pass
    assert v.verify(VALID, SRC) == []


# --- server-driven UI: recv:CMD reaction anchoring ---

def test_recv_unknown_cmd_fails(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["ui"]["surfaces"][0]["reactions"][3]["trigger"] = "recv:CMD.99.NOPE"
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("ui" in f and "CMD.99.NOPE" in f and "not in protocol" in f for f in fails)


def test_recv_on_c2s_cmd_fails(tmp_path):
    # recv on a client-sent (C2S) cmd is wrong — server doesn't respond to it
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["ui"]["surfaces"][0]["reactions"][3]["trigger"] = "recv:CMD.10.FOO"
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("ui" in f and "CMD.10.FOO" in f and "wiring" in f for f in fails)


def test_recv_case_not_in_flows_fails(tmp_path):
    # case must match a branch of the response_handler for that cmd → blocks fabricated outcome
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    docs["ui"]["surfaces"][0]["reactions"][3]["case"] = "GHOSTCASE"
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("ui" in f and "GHOSTCASE" in f for f in fails)


def test_recv_missing_case_fails(tmp_path):
    docs = {n: v.load_yaml(os.path.join(VALID, f"{n}.yaml")) for n in v.DOCS}
    del docs["ui"]["surfaces"][0]["reactions"][3]["case"]
    fails = v.verify(_write_feature(tmp_path, docs), SRC)
    assert any("ui" in f and "case" in f for f in fails)
