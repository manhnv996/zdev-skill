"""Mechanical GDD<->design 1:1 verifier for zcocos-design YAML docs. Game-agnostic."""
from __future__ import annotations
import os, argparse, re
import yaml
import json
from jsonschema import Draft202012Validator

SCHEMA_DIR = os.path.join(os.path.dirname(__file__), "..", "schemas")
DOCS = ["protocol", "entities", "bridges", "ui", "flows", "usecases", "wiring"]


def _load_schema(name: str) -> dict:
    with open(os.path.join(SCHEMA_DIR, f"{name}.schema.json"), "r", encoding="utf-8") as f:
        return json.load(f)


def load_yaml(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_feature(feature_dir: str) -> dict[str, dict]:
    docs: dict[str, dict] = {}
    for name in DOCS:
        path = os.path.join(feature_dir, f"{name}.yaml")
        if not os.path.isfile(path):
            raise FileNotFoundError(f"missing {name}.yaml in {feature_dir}")
        docs[name] = load_yaml(path)
    return docs


def _l1_schema(docs: dict) -> list[str]:
    out: list[str] = []
    for name in DOCS:
        validator = Draft202012Validator(_load_schema(name))
        for err in sorted(validator.iter_errors(docs[name]), key=str):
            loc = "/".join(str(p) for p in err.absolute_path)
            out.append(f"L1 {name}.yaml [{loc}]: {err.message}")
    return out


def _collect_ids(docs: dict) -> set[str]:
    ids: set[str] = set()
    for cmd in docs["protocol"].get("commands", []):
        ids.add(cmd["id"])
    for ent in docs["entities"].get("entities", []):
        ids.add(ent["id"])
    for br in docs["bridges"].get("bridges", []):
        ids.add(br["id"])
        for sig in br.get("signals", []):
            ids.add(f"{br['id']}.{sig['name']}")
    for s in docs["ui"].get("surfaces", []):
        ids.add(s["id"])
        for st in s.get("states", []):
            ids.add(st["id"])
        for r in s.get("reactions", []):
            ids.add(r["id"])
            if r.get("emit"):
                ids.add(r["emit"])
    for p in docs["flows"].get("procedures", []):
        ids.add(p["id"])
    for uc in docs["usecases"].get("usecases", []):
        ids.add(uc["id"])
    return ids


def _module_names(docs: dict) -> set[str]:
    names: set[str] = set()
    for s in docs["ui"].get("surfaces", []):
        names.add(s["controller"].upper())
    for p in docs["flows"].get("procedures", []):
        names.add(p["owner"].upper())
    return names


def _ref_ok(ref: str, ids: set[str], modules: set[str]) -> bool:
    if ref in ids:
        return True
    head = ref.split(".", 1)[0]
    return head in modules


def _entity_ref_ok(ref: str, ent_ids: set[str]) -> bool:
    return any(ref == e or ref.startswith(e + ".") for e in ent_ids)


def _l2_crossref(docs: dict) -> list[str]:
    out: list[str] = []
    ids = _collect_ids(docs)
    modules = _module_names(docs)
    cmd_ids = {c["id"] for c in docs["protocol"].get("commands", [])}
    ent_ids = {e["id"] for e in docs["entities"].get("entities", [])}

    def _check_holder(label: str, holder: dict) -> None:
        for c in holder.get("cmds", []):
            if c not in cmd_ids:
                out.append(f"L2 flows [{label}]: cmd ref '{c}' not in protocol")
        for key in ("reads", "writes"):
            for r in holder.get(key, []):
                if not _entity_ref_ok(r, ent_ids):
                    out.append(f"L2 flows [{label}]: {key} ref '{r}' not in entities")

    for p in docs["flows"].get("procedures", []):
        if p.get("cmd") and p["cmd"] not in cmd_ids:
            out.append(f"L2 flows [{p['id']}]: cmd ref '{p['cmd']}' not in protocol")
        _check_holder(p["id"], p)
        for st in p.get("steps", []):
            _check_holder(p["id"], st)
        for br in p.get("branches", []):
            for st in br.get("steps", []):
                _check_holder(p["id"], st)

    for conn in docs["wiring"].get("connections", []):
        for key in ("emitter", "handler", "source", "target"):
            ref = conn.get(key)
            if ref and not _ref_ok(ref, ids, modules):
                out.append(f"L2 wiring [{conn['id']}]: {key} '{ref}' resolves to no id")
    return out


def _l3_seam_closure(docs: dict) -> list[str]:
    out: list[str] = []
    conns = docs["wiring"].get("connections", [])
    deferred_ids = {d["id"] for d in docs["wiring"].get("deferred", [])}
    emitters = {c["emitter"] for c in conns if c.get("emitter")}
    targets = {c["target"] for c in conns if c.get("target")}

    for s in docs["ui"].get("surfaces", []):
        state_ids = {st["id"] for st in s.get("states", [])}
        for r in s.get("reactions", []):
            # emit seam: outward signal must be wired or deferred
            sig = r.get("emit")
            if sig and sig not in emitters and sig not in deferred_ids:
                out.append(f"L3 ui [{r['id']}]: emit signal '{sig}' has no wiring connection or deferred")
            # receive seam: a listen:/async: trigger means the surface subscribes to an
            # external client-side event → must have a receive wiring connection or deferred
            trig = r.get("trigger", "")
            if trig.startswith(("listen:", "async:")):
                if r["id"] not in targets and r["id"] not in deferred_ids:
                    out.append(f"L3 ui [{r['id']}]: external trigger '{trig}' but no receive wiring/deferred")
            # to_state must reference a real state on this surface
            ts = r.get("to_state")
            if ts and ts not in state_ids:
                out.append(f"L3 ui [{r['id']}]: to_state '{ts}' is not a state of this surface")
    return out


def _gdd_id_universe(gdd: dict) -> set[str]:
    ids = _collect_ids(gdd)
    # emit signal values are implicit in their owning reaction — exclude from coverage universe
    # so design only needs gdd_ref on the reaction itself, not a separate entry for the signal id
    emit_vals = {r.get("emit") for s in gdd["ui"].get("surfaces", [])
                 for r in s.get("reactions", []) if r.get("emit")}
    ids -= emit_vals
    for conn in gdd["wiring"].get("connections", []):
        ids.add(conn["id"])
    for d in gdd["wiring"].get("deferred", []):
        ids.add(d["id"])
    return ids


def _iter_gdd_refs(docs: dict):
    """Yield (location_label, gdd_ref) for every gdd_ref in every design doc."""
    def walk(node, label):
        if isinstance(node, dict):
            for k, val in node.items():
                if k == "gdd_ref" and isinstance(val, str):
                    yield (label, val)
                else:
                    yield from walk(val, label)
        elif isinstance(node, list):
            for item in node:
                yield from walk(item, label)
    for name in DOCS:
        yield from walk(docs[name], name)


def _dropped_refs(docs: dict) -> set[str]:
    out: set[str] = set()
    for name in DOCS:
        for d in docs[name].get("dropped", []):
            out.add(d["gdd_ref"])
    return out


def _field_struct(items: list) -> list:
    """Normalized comparable wire structure: leaf -> (name, type);
    group -> ('group', name, repeat, when, (children...)). Recurses into nested
    groups. Design-only keys (gd_type) and prose (note/cite) are ignored so only
    the byte contract is compared."""
    out = []
    for f in items:
        if "group" in f:
            out.append(("group", f["group"], f.get("repeat", ""), f.get("when", ""),
                        tuple(_field_struct(f.get("fields", [])))))
        else:
            out.append((f["name"], f["type"]))
    return out


def _fields_pairs(cmd: dict) -> list:
    if "fields" in cmd:
        return _field_struct(cmd["fields"])
    return _field_struct(cmd.get("fields_c2s", [])) + _field_struct(cmd.get("fields_s2c", []))


def _l4_gdd_fidelity(docs: dict, gdd: dict) -> list[str]:
    out: list[str] = []
    gdd_ids = _gdd_id_universe(gdd)
    refs = list(_iter_gdd_refs(docs))
    ref_set = {r for _, r in refs}
    dropped = _dropped_refs(docs)

    # (a) coverage
    for gid in sorted(gdd_ids):
        if gid not in ref_set and gid not in dropped:
            out.append(f"L4 coverage: GDD id '{gid}' not covered by any design gdd_ref or dropped")
    # (b) no-fabrication
    for label, ref in refs:
        if ref not in gdd_ids:
            out.append(f"L4 {label}: gdd_ref '{ref}' resolves to no GDD id (fabricated)")

    # (c) fidelity — protocol byte order/types
    gcmd = {c["id"]: c for c in gdd["protocol"].get("commands", [])}
    for c in docs["protocol"].get("commands", []):
        g = gcmd.get(c.get("gdd_ref", ""))
        if g and _fields_pairs(c) != _fields_pairs(g):
            out.append(f"L4 protocol [{c['id']}]: field name/type/order differs from GDD {c['gdd_ref']}")
        if g and c.get("controller") != g.get("controller"):
            out.append(f"L4 protocol [{c['id']}]: controller '{c.get('controller')}' != GDD controller '{g.get('controller')}'")
    # (c) fidelity — ui reactions (trigger + effect must match GDD)
    greact = {}
    for s in gdd["ui"].get("surfaces", []):
        for r in s.get("reactions", []):
            greact[r["id"]] = r
    EFFECT_KEYS = ("emit", "to_state", "local", "animate", "sfx", "navigate")
    for s in docs["ui"].get("surfaces", []):
        for r in s.get("reactions", []):
            g = greact.get(r.get("gdd_ref", ""))
            if not g:
                continue
            if r.get("trigger") != g.get("trigger"):
                out.append(f"L4 ui [{r['id']}]: trigger '{r.get('trigger')}' != GDD '{g.get('trigger')}'")
            if r.get("case") != g.get("case"):
                out.append(f"L4 ui [{r['id']}]: case '{r.get('case')}' != GDD '{g.get('case')}'")
            for k in EFFECT_KEYS:
                if (k in r) != (k in g):
                    out.append(f"L4 ui [{r['id']}]: effect '{k}' presence differs from GDD")
                elif k in r and k in ("emit", "to_state", "navigate") and r[k] != g[k]:
                    out.append(f"L4 ui [{r['id']}]: {k} '{r[k]}' != GDD '{g[k]}'")
    # (c) fidelity — bridge signal names
    gbr = {b["id"]: b for b in gdd["bridges"].get("bridges", [])}
    for b in docs["bridges"].get("bridges", []):
        g = gbr.get(b.get("gdd_ref", ""))
        if g:
            dn = {s["name"] for s in b.get("signals", [])}
            gn = {s["name"] for s in g.get("signals", [])}
            if dn != gn:
                out.append(f"L4 bridges [{b['id']}]: signal names {sorted(dn)} != GDD {sorted(gn)}")
    return out


_CITE_RE = re.compile(r"^(?P<file>[^:]+):(?P<lo>\d+)(?:-(?P<hi>\d+))?$")


def _iter_cites(docs: dict):
    def walk(node, label):
        if isinstance(node, dict):
            for k, val in node.items():
                if k == "cite" and isinstance(val, str):
                    yield (label, val)
                else:
                    yield from walk(val, label)
        elif isinstance(node, list):
            for item in node:
                yield from walk(item, label)
    for name in DOCS:
        yield from walk(docs[name], name)


def _file_lines(path: str) -> int:
    with open(path, "r", encoding="utf-8") as f:
        return sum(1 for _ in f)


def _l5_citations(docs: dict, source_roots: list[str]) -> list[str]:
    out: list[str] = []
    for label, cite in _iter_cites(docs):
        m = _CITE_RE.match(cite.strip())
        if not m:
            out.append(f"L5 {label}: malformed cite '{cite}' (want file:line)")
            continue
        fname = m.group("file")
        line = int(m.group("hi") or m.group("lo"))
        found = None
        for root in source_roots:
            cand = os.path.join(root, fname)
            if os.path.isfile(cand):
                found = cand
                break
        if found is None:
            out.append(f"L5 {label}: cite file '{fname}' not found under source roots")
            continue
        if line > _file_lines(found):
            out.append(f"L5 {label}: cite '{cite}' line {line} exceeds {fname} length")
    return out


def coverage_report(docs: dict, gdd: dict) -> dict:
    refs = {r for _, r in _iter_gdd_refs(docs)} | _dropped_refs(docs)
    gdd_ids = sorted(_gdd_id_universe(gdd))
    hit = [g for g in gdd_ids if g in refs]
    miss = [g for g in gdd_ids if g not in refs]
    return {"hit": len(hit), "total": len(gdd_ids), "missing": miss}


def verify(design_dir: str, gdd_dir: str, source_roots: list[str]) -> list[str]:
    """Return list of failure strings; empty == pass."""
    docs = load_feature(design_dir)
    gdd = load_feature(gdd_dir)
    failures: list[str] = []
    failures += _l1_schema(docs)
    failures += _l2_crossref(docs)
    failures += _l3_seam_closure(docs)
    failures += _l4_gdd_fidelity(docs, gdd)
    failures += _l5_citations(docs, source_roots)
    return failures


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Verify zcocos-design YAML docs vs GDD (1:1 mechanical).")
    ap.add_argument("design_dir", help="folder containing the 7 design yaml files")
    ap.add_argument("--gdd-dir", required=True, help="docs/gdd/<feature> dir for 1:1 comparison")
    ap.add_argument("--source-root", action="append", default=[],
                    help="cocos source root for citation passthrough checks (repeatable)")
    ap.add_argument("--coverage", action="store_true",
                    help="also print informational GDD->design coverage (non-failing)")
    args = ap.parse_args(argv)
    try:
        failures = verify(args.design_dir, args.gdd_dir, args.source_root)
        if args.coverage:
            rep = coverage_report(load_feature(args.design_dir), load_feature(args.gdd_dir))
            tail = "" if not rep["missing"] else "  missing: " + ", ".join(rep["missing"])
            print(f"Coverage (GDD->design): {rep['hit']}/{rep['total']}{tail}")
    except FileNotFoundError as e:
        print(f"FAIL: {e}")
        return 1
    if failures:
        print(f"FAIL - {len(failures)} issue(s):")
        for f in failures:
            print(f"  {f}")
        return 1
    print("PASS - all layers clean.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
