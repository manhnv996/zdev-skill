"""Mechanical 1:1 verifier for zcocos-gdd YAML docs. Game-agnostic."""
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


def _l1_schema(docs: dict) -> list[str]:
    out: list[str] = []
    for name in DOCS:
        validator = Draft202012Validator(_load_schema(name))
        for err in sorted(validator.iter_errors(docs[name]), key=str):
            loc = "/".join(str(p) for p in err.absolute_path)
            out.append(f"L1 {name}.yaml [{loc}]: {err.message}")
    return out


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
    """Module identities = ui controllers + flows owners, uppercased."""
    names: set[str] = set()
    for s in docs["ui"].get("surfaces", []):
        names.add(s["controller"].upper())
    for p in docs["flows"].get("procedures", []):
        names.add(p["owner"].upper())
    return names


def _ref_ok(ref: str, ids: set[str], modules: set[str]) -> bool:
    if ref in ids:
        return True
    # module-method ref like "MODA.do_act" → MODA must be a known module
    head = ref.split(".", 1)[0]
    return head in modules


def _entity_ref_ok(ref: str, ent_ids: set[str]) -> bool:
    """reads/writes ref = entity id (ENT.Foo) or any-depth field/path ref (ENT.Foo.bar.baz)."""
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


def _recv_reactions(docs: dict) -> list[str]:
    """ui reaction trigger `recv:CMD.X` = server-response-driven UI update. Must anchor:
    cmd exists + wiring S2C/BOTH (server actually responds), and (if a response_handler for
    that cmd exists) `case` matches one of its branches — blocks fabricated server-driven UI."""
    out: list[str] = []
    pwiring = {c["id"]: c.get("wiring") for c in docs["protocol"].get("commands", [])}
    resp_cases: dict[str, set] = {}
    for p in docs["flows"].get("procedures", []):
        if p.get("kind") == "response_handler" and p.get("cmd"):
            resp_cases.setdefault(p["cmd"], set()).update(
                b["case"] for b in p.get("branches", []) if "case" in b)
    for s in docs["ui"].get("surfaces", []):
        for r in s.get("reactions", []):
            trig = r.get("trigger", "")
            if not trig.startswith("recv:"):
                continue
            cmd = trig[len("recv:"):]
            w = pwiring.get(cmd)
            if w is None:
                out.append(f"L2 ui [{r['id']}]: recv cmd '{cmd}' not in protocol")
                continue
            if w not in ("S2C", "BOTH"):
                out.append(f"L2 ui [{r['id']}]: recv cmd '{cmd}' wiring={w} (must be S2C/BOTH — server does not respond)")
            case = r.get("case")
            if not case:
                out.append(f"L2 ui [{r['id']}]: recv reaction missing 'case'")
            elif cmd in resp_cases and case not in resp_cases[cmd]:
                out.append(f"L2 ui [{r['id']}]: case '{case}' not a branch of response_handler for {cmd}")
    return out


_CITE_RE = re.compile(r"^(?P<file>[^:]+):(?P<lo>\d+)(?:-(?P<hi>\d+))?$")


def _iter_cites(docs: dict):
    """Yield (location_label, cite_string) for every cite in every doc."""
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


def _l4_citations(docs: dict, source_roots: list[str]) -> list[str]:
    out: list[str] = []
    for label, cite in _iter_cites(docs):
        m = _CITE_RE.match(cite.strip())
        if not m:
            out.append(f"L4 {label}: malformed cite '{cite}' (want file:line)")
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
            out.append(f"L4 {label}: cite file '{fname}' not found under source roots")
            continue
        if line > _file_lines(found):
            out.append(f"L4 {label}: cite '{cite}' line {line} exceeds {fname} length")
    return out


def _l4_source_files(docs: dict, source_roots: list[str]) -> list[str]:
    """Each entity source_file (value SoT for large config) must exist under a source root."""
    out: list[str] = []
    for ent in docs["entities"].get("entities", []):
        sf = ent.get("source_file")
        if not sf:
            continue
        if not any(os.path.isfile(os.path.join(root, sf)) for root in source_roots):
            out.append(f"L4 entities [{ent['id']}]: source_file '{sf}' not found under source roots")
    return out


def _branched_flows(docs: dict) -> list[str]:
    """Flow ids that enumerate >1 outcome: procedures with branches[]."""
    out: list[str] = []
    for p in docs["flows"].get("procedures", []):
        if p.get("branches"):
            out.append(p["id"])
    return out


def _scenario_flows(docs: dict) -> list[str]:
    """Actor/system-initiated scenario flows: procedures of kind trigger_handler | retry_timeout.
    Each should map to >=1 UC; a scenario reusing already-covered CMDs/entities is otherwise
    invisible to the CMD/entity dimensions."""
    return [p["id"] for p in docs["flows"].get("procedures", [])
            if p.get("kind") in ("trigger_handler", "retry_timeout")]


def coverage_report(docs: dict) -> dict[str, dict]:
    """Informational usecases coverage. Hit = id referenced anywhere in usecases.yaml text.
    outcome_branches unit = procedure carrying branches[].
    scenarios unit = entry-point flow (trigger_handler/retry_timeout procedure) — catches missing
    UCs for scenarios that reuse already-covered CMDs (e.g. boot auto-relogin, in-game reconnect)."""
    uc_text = yaml.safe_dump(docs["usecases"], allow_unicode=True)

    def dim(total_ids: list[str]) -> dict:
        seen, miss = [], []
        for i in total_ids:
            (seen if i in uc_text else miss).append(i)
        return {"hit": len(seen), "total": len(total_ids), "missing": miss}

    return {
        "CMD": dim([c["id"] for c in docs["protocol"].get("commands", [])]),
        "entities": dim([e["id"] for e in docs["entities"].get("entities", [])]),
        "ui_surfaces": dim([s["id"] for s in docs["ui"].get("surfaces", [])]),
        "scenarios": dim(_scenario_flows(docs)),
        "outcome_branches": dim(_branched_flows(docs)),
    }


def verify(feature_dir: str, source_roots: list[str]) -> list[str]:
    """Return list of failure strings; empty == pass."""
    docs = load_feature(feature_dir)
    failures: list[str] = []
    failures += _l1_schema(docs)
    failures += _l2_crossref(docs)
    failures += _l3_seam_closure(docs)
    failures += _recv_reactions(docs)
    failures += _l4_citations(docs, source_roots)
    failures += _l4_source_files(docs, source_roots)
    return failures


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Verify zcocos-gdd YAML docs (1:1 mechanical).")
    ap.add_argument("feature_dir", help="folder containing the 7 GDD yaml files")
    ap.add_argument("--source-root", action="append", default=[],
                    help="cocos source root for citation checks (repeatable)")
    ap.add_argument("--coverage", action="store_true",
                    help="also print informational usecases coverage (5 dims, non-failing)")
    args = ap.parse_args(argv)
    try:
        failures = verify(args.feature_dir, args.source_root)
        if args.coverage:
            rep = coverage_report(load_feature(args.feature_dir))
            print("Coverage (usecases, informational):")
            for dim, r in rep.items():
                tail = "" if not r["missing"] else "  missing: " + ", ".join(r["missing"])
                print(f"  {dim}: {r['hit']}/{r['total']}{tail}")
    except FileNotFoundError as e:
        print(f"FAIL: {e}")
        return 1
    if failures:
        print(f"FAIL - {len(failures)} issue(s):")
        for f in failures:
            print(f"  {f}")
        return 1
    print("PASS - all 4 layers clean.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
