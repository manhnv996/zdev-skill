# tscn-builder-v2 (vendored)

Vendored from [`psd-plugins/tscn-builder-v2`](https://gitlab.zingplay.com/gd/psd-plugins).

- Upstream commit: `7bd5603971769f200c20da10409023219d3d7ef3`
- Vendored on: 2026-04-20

Pure Node.js CLI that turns a rich metadata.jsonl (the kind produced by `zgodot-art-importer`) into a Godot 4.x `.tscn` scene file.

Invoked by the `zgodot-art-preview` skill. See that skill for usage context. Upstream is the source of truth — file bug reports and fixes there, then re-vendor.

## Runtime deps

**Zero.** No `npm install` required at runtime. Only a `jest` devDep for the test suite.

## Re-vendoring

To update this vendored copy:

1. Pull latest in `psd-plugins`.
2. Copy `build.js`, `lib/`, `tests/`, `package.json`, `package-lock.json` into this folder, overwriting existing files.
3. Update the `Upstream commit` line above with the new SHA.
4. Optionally run `npm install && npm test` to verify tests pass.
5. Commit with message `chore: re-vendor tscn-builder-v2 from <SHA>`.

## Usage

    node build.js <metadata.jsonl> [output_dir]

- `<metadata.jsonl>` — rich schema with `{type:"document"}` header + node records
- `[output_dir]` — where to write `{document.name}.tscn` (default: dirname of jsonl)
