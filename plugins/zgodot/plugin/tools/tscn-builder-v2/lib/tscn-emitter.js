// tscn-builder-v2/lib/tscn-emitter.js — Generate Godot 4.x .tscn from parsed JSONL tree

function generateUid() {
  const chars = "abcdefghijklmnopqrstuvwxyz0123456789";
  let uid = "";
  for (let i = 0; i < 12; i++) uid += chars[Math.floor(Math.random() * chars.length)];
  return `uid://${uid}`;
}

function sanitizeName(name) {
  return name.replace(/[^a-zA-Z0-9_ -]/g, "").trim() || "Node";
}

function colorToGodot(r, g, b, a) {
  return `Color(${(r / 255).toFixed(4)}, ${(g / 255).toFixed(4)}, ${(b / 255).toFixed(4)}, ${(a != null ? a : 1).toFixed(4)})`;
}

function emitEffects(effects, props, isLabel) {
  if (!effects) return;

  const ds = effects.dropShadow;
  if (ds && isLabel) {
    props.push(`theme_override_colors/font_shadow_color = ${colorToGodot(ds.color[0], ds.color[1], ds.color[2], ds.opacity)}`);
    const angle = (ds.angle * Math.PI) / 180;
    props.push(`theme_override_constants/shadow_offset_x = ${Math.round(Math.cos(angle) * ds.distance)}`);
    props.push(`theme_override_constants/shadow_offset_y = ${Math.round(Math.sin(angle) * ds.distance)}`);
  }

  const stroke = effects.stroke;
  if (stroke && isLabel) {
    props.push(`theme_override_colors/font_outline_color = ${colorToGodot(stroke.color[0], stroke.color[1], stroke.color[2], stroke.opacity)}`);
    props.push(`theme_override_constants/outline_size = ${stroke.size}`);
  }

  const fill = effects.solidFill;
  if (fill) {
    if (isLabel) {
      props.push(`theme_override_colors/font_color = ${colorToGodot(fill.color[0], fill.color[1], fill.color[2], fill.opacity)}`);
    } else {
      props.push(`modulate = ${colorToGodot(fill.color[0], fill.color[1], fill.color[2], fill.opacity)}`);
    }
  }
}

function emitAnchors(anchor, props) {
  if (!anchor) return;
  if (anchor.left != null) props.push(`anchor_left = ${anchor.left}`);
  if (anchor.right != null) props.push(`anchor_right = ${anchor.right}`);
  if (anchor.top != null) props.push(`anchor_top = ${anchor.top}`);
  if (anchor.bottom != null) props.push(`anchor_bottom = ${anchor.bottom}`);
  if (anchor.offsetLeft != null) props.push(`offset_left = ${anchor.offsetLeft}`);
  if (anchor.offsetRight != null) props.push(`offset_right = ${anchor.offsetRight}`);
  if (anchor.offsetTop != null) props.push(`offset_top = ${anchor.offsetTop}`);
  if (anchor.offsetBottom != null) props.push(`offset_bottom = ${anchor.offsetBottom}`);
}

function generateTscn(document, roots) {
  const extResources = [];
  const nodeLines = [];
  let extId = 1;
  const extIdMap = new Map();

  // Pass 1: collect textures
  function collectTextures(node) {
    if (node.png) {
      const resPath = `res://${node.png}`;
      if (!extIdMap.has(resPath)) {
        extIdMap.set(resPath, `${extId}_${node.id}`);
        extResources.push(`[ext_resource type="Texture2D" uid="${generateUid()}" path="${resPath}" id="${extId}_${node.id}"]`);
        extId++;
      }
    }
    for (const child of (node.children || [])) collectTextures(child);
  }

  // Pass 2: emit nodes
  function emitNode(node, parentPath, parentBounds) {
    const name = sanitizeName(node.name);
    const nodePath = parentPath ? `${parentPath}/${name}` : name;
    const b = node.bounds;
    const relX = b.x - parentBounds.x;
    const relY = b.y - parentBounds.y;
    const isRoot = !parentPath;
    const type = node.nodeType;
    let godotType;
    if (type === "Button") godotType = "TextureButton";
    else if (type === "TextureRect") godotType = "TextureRect";
    else if (type === "Control") godotType = "Control";
    else godotType = type;

    const header = isRoot
      ? `[node name="${name}" type="${godotType}"]`
      : `[node name="${name}" type="${godotType}" parent="${parentPath || "."}"]`;

    const props = [];
    const isLabel = type === "Label";

    if (type === "Sprite2D") {
      props.push(`position = Vector2(${relX + b.w / 2}, ${relY + b.h / 2})`);
      const resPath = `res://${node.png}`;
      const id = extIdMap.get(resPath);
      if (id) props.push(`texture = ExtResource("${id}")`);
      emitEffects(node.effects, props, false);

    } else if (type === "TextureRect") {
      props.push("layout_mode = 3");
      emitAnchors(node.anchor, props);
      const resPath = `res://${node.png}`;
      const id = extIdMap.get(resPath);
      if (id) props.push(`texture = ExtResource("${id}")`);
      emitEffects(node.effects, props, false);

    } else if (isLabel) {
      const fontSize = node.text?.fontSize || 16;
      if (node.anchor) {
        props.push("layout_mode = 3");
        emitAnchors(node.anchor, props);
      } else {
        const ly = node.text?.baseline != null
          ? (node.text.baseline - fontSize - parentBounds.y)
          : relY;
        props.push(`position = Vector2(${relX}, ${ly})`);
        props.push(`size = Vector2(${b.w}, ${fontSize})`);
      }
      if (node.text) {
        props.push(`text = "${node.text.contents.replace(/"/g, '\\"')}"`);
        props.push(`theme_override_font_sizes/font_size = ${fontSize}`);
      }
      emitEffects(node.effects, props, true);

    } else if (type === "Button") {
      if (node.anchor) {
        props.push("layout_mode = 3");
        emitAnchors(node.anchor, props);
      } else {
        props.push(`position = Vector2(${relX}, ${relY})`);
        props.push(`size = Vector2(${b.w}, ${b.h})`);
      }
      const resPath = `res://${node.png}`;
      const id = extIdMap.get(resPath);
      if (id) props.push(`texture_normal = ExtResource("${id}")`);
      emitEffects(node.effects, props, false);

    } else if (type === "ColorRect") {
      if (node.anchor) {
        props.push("layout_mode = 3");
        emitAnchors(node.anchor, props);
      } else {
        props.push(`position = Vector2(${relX}, ${relY})`);
        props.push(`size = Vector2(${b.w}, ${b.h})`);
      }
      emitEffects(node.effects, props, false);

    } else if (type === "Control") {
      props.push("layout_mode = 3");
      emitAnchors(node.anchor, props);
      emitEffects(node.effects, props, false);
    } else {
      // Node2D or other container
      if (relX !== 0 || relY !== 0) {
        props.push(`position = Vector2(${relX}, ${relY})`);
      }
      emitEffects(node.effects, props, false);
    }

    nodeLines.push(header);
    for (const p of props) nodeLines.push(p);
    nodeLines.push("");

    for (const child of (node.children || [])) {
      emitNode(child, isRoot ? "." : nodePath, b);
    }
  }

  for (const root of roots) collectTextures(root);

  const lines = [];
  lines.push(`[gd_scene load_steps=${extResources.length + 1} format=3 uid="${generateUid()}"]`);
  lines.push("");
  for (const r of extResources) lines.push(r);
  if (extResources.length > 0) lines.push("");

  for (const root of roots) {
    emitNode(root, null, { x: 0, y: 0 });
  }

  lines.push(...nodeLines);
  return lines.join("\n");
}

if (typeof module !== "undefined") module.exports = { generateTscn };
