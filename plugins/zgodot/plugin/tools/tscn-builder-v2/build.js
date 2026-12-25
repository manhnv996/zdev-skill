#!/usr/bin/env node
// tscn-builder-v2/build.js — Build Godot 4.x .tscn from JSONL + PNGs

const fs = require("fs");
const path = require("path");
const { parseJsonl } = require("./lib/jsonl-reader");
const { generateTscn } = require("./lib/tscn-emitter");

function main() {
  const args = process.argv.slice(2);
  if (args.length < 1) {
    console.error("Usage: node build.js <metadata.jsonl> [output_dir]");
    process.exit(1);
  }

  const jsonlPath = path.resolve(args[0]);
  if (!fs.existsSync(jsonlPath)) {
    console.error(`JSONL not found: ${jsonlPath}`);
    process.exit(1);
  }

  const outputDir = args[1] ? path.resolve(args[1]) : path.dirname(jsonlPath);

  console.log(`Reading: ${path.basename(jsonlPath)}`);
  const content = fs.readFileSync(jsonlPath, "utf-8");
  const { document, roots } = parseJsonl(content);
  console.log(`  ${document.name} (${document.width}x${document.height}), ${roots.length} root(s)`);

  const tscn = generateTscn(document, roots);

  fs.mkdirSync(outputDir, { recursive: true });
  const tscnPath = path.join(outputDir, document.name + ".tscn");
  fs.writeFileSync(tscnPath, tscn, "utf-8");
  console.log(`Written: ${tscnPath}`);
}

main();
