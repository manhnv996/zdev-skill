// tscn-builder-v2/lib/jsonl-reader.js — Parse JSONL into document + tree

function parseJsonl(content) {
  const lines = content.split("\n").filter(line => line.trim().length > 0);

  const document = JSON.parse(lines[0]);
  const nodeMap = new Map();
  const roots = [];
  const nodes = [];

  for (let i = 1; i < lines.length; i++) {
    const node = JSON.parse(lines[i]);
    node.children = [];
    nodeMap.set(node.id, node);
    nodes.push(node);

    if (node.parentId == null) {
      roots.push(node);
    } else {
      const parent = nodeMap.get(node.parentId);
      if (parent) parent.children.push(node);
    }
  }

  return { document, nodes, roots };
}

if (typeof module !== "undefined") module.exports = { parseJsonl };
