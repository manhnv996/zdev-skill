extends Node
## godot-sim in-game agent (Godot 4). harness.gd adds it under the root Window, so it outlives every
## scene change. Speaks newline-delimited JSON over TCP on 127.0.0.1:<--godot-sim-port>.
## Input goes in through Input.parse_input_event: the OS cursor never moves, the window needs no focus.

var _server := TCPServer.new()
var _clients: Array = []


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS  # keep answering while the game tree is paused
	var port := int(user_arg("godot-sim-port", "0"))
	var err := _server.listen(port, "127.0.0.1")
	if err != OK:
		push_error("godot-sim: cannot listen on port %d: %s" % [port, error_string(err)])
	else:
		print("godot-sim: listening on %d" % port)


static func user_arg(key: String, fallback: String) -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--" + key + "="):
			return a.substr(key.length() + 3)
	return fallback


func _process(_dt: float) -> void:
	while _server.is_connection_available():
		_clients.append({"peer": _server.take_connection(), "buf": PackedByteArray()})
	for c in _clients.duplicate():
		var peer: StreamPeerTCP = c["peer"]
		peer.poll()
		if peer.get_status() != StreamPeerTCP.STATUS_CONNECTED:
			_clients.erase(c)
			continue
		var n := peer.get_available_bytes()
		if n <= 0:
			continue
		var buf: PackedByteArray = c["buf"]
		buf.append_array(peer.get_data(n)[1])
		var nl := buf.find(10)
		if nl < 0:
			c["buf"] = buf
			continue
		c["buf"] = buf.slice(nl + 1)
		_serve(peer, buf.slice(0, nl).get_string_from_utf8())


func _serve(peer: StreamPeerTCP, line: String) -> void:
	var req: Variant = JSON.parse_string(line)
	var res: Variant = {"error": "bad request"}
	if typeof(req) == TYPE_DICTIONARY:
		res = await _handle(req)
	if res == null:  # a script error aborted the handler; the error text is in the log
		res = {"error": "agent failed mid-request; see newErrors / logs"}
	if peer.get_status() == StreamPeerTCP.STATUS_CONNECTED:
		# A binary payload (`_raw`) follows its JSON line; the line says how many bytes (`rawBytes`).
		var raw := PackedByteArray()
		if typeof(res) == TYPE_DICTIONARY and res.has("_raw"):
			raw = res["_raw"]
			res.erase("_raw")
			res["rawBytes"] = raw.size()
		peer.put_data((JSON.stringify(res) + "\n").to_utf8_buffer())
		if not raw.is_empty():
			peer.put_data(raw)


func _handle(req: Dictionary) -> Variant:
	match String(req.get("op", "")):
		"ping":
			var s := get_tree().current_scene
			return {"scene": s.scene_file_path if s else "", "frame": Engine.get_process_frames(),
					"fps": Engine.get_frames_per_second(), "viewport": _xy(get_viewport().get_visible_rect().size)}
		"eval":
			return await _eval(String(req.get("src", "")), int(req.get("depth", 3)))
		"tree":
			return _tree(req)
		"find":
			var hits := find(req.get("sel", {}))
			var out := []
			for n in hits.slice(0, 50):
				out.append(describe(n))
			return {"count": hits.size(), "nodes": out}
		"tap":
			return await _touch(req, false)
		"drag":
			return await _touch(req, true)
		"wait":
			return await _wait(req)
		"settext":
			var p := pick(req.get("sel", {}), req.get("nth"))
			if p.has("error"):
				return p
			var tn: Node = p["node"]
			if not "text" in tn:
				return {"error": "%s has no text property" % tn.get_class()}
			tn.text = String(req.get("text", ""))
			return {"node": describe(tn)}
		"shot":
			return await _shot(req)
	return {"error": "unknown op %s" % req.get("op")}


# ---------------------------------------------------------------- describing nodes

func cls(n: Node) -> String:
	var s: Script = n.get_script()
	var g := String(s.get_global_name()) if s else ""
	return n.get_class() + (":" + g if g != "" else "")


func text_of(n: Node) -> String:
	if n is Label or n is Button or n is LineEdit or n is TextEdit or n is RichTextLabel:
		return str(n.text)
	return ""


func visible_of(n: Node) -> bool:
	if n is CanvasItem:
		return (n as CanvasItem).is_visible_in_tree()
	if n is Node3D:
		return (n as Node3D).is_visible_in_tree()
	return true


## Centre of a node in root-viewport coordinates (origin top-left), or null when it has no place there.
func center(n: Node) -> Variant:
	if n.get_viewport() != get_viewport():
		return null  # inside a SubViewport: its coordinates are not the window's
	if n is Control:
		return (n as Control).get_global_transform_with_canvas() * ((n as Control).size / 2.0)
	if n is Node2D:
		return (n as Node2D).get_global_transform_with_canvas().origin
	if n is Node3D:
		var cam := get_viewport().get_camera_3d()
		if cam and not cam.is_position_behind((n as Node3D).global_position):
			return cam.unproject_position((n as Node3D).global_position)
	return null


## Bounding rect in root-viewport coordinates, for crops.
func rect_of(n: Node) -> Variant:
	var local := Rect2()
	if n is Control:
		local = Rect2(Vector2.ZERO, (n as Control).size)
	elif n is CanvasItem and n.has_method("get_rect"):
		local = n.call("get_rect")
	else:
		return null
	var xf: Transform2D = (n as CanvasItem).get_global_transform_with_canvas()
	var r := Rect2(xf * local.position, Vector2.ZERO)
	for corner in [local.position + Vector2(local.size.x, 0), local.position + Vector2(0, local.size.y), local.end]:
		r = r.expand(xf * corner)
	return r


func _xy(v: Vector2) -> Array:
	return [roundi(v.x), roundi(v.y)]


func describe(n: Node) -> Dictionary:
	var d := {"path": str(n.get_path()), "name": str(n.name), "cls": cls(n), "visible": visible_of(n)}
	var c: Variant = center(n)
	if c != null:
		d["at"] = _xy(c)
	var t := text_of(n)
	if t != "":
		d["text"] = t
	return d


func summ(v: Variant, depth: int) -> Variant:
	var t := typeof(v)
	if t in [TYPE_NIL, TYPE_BOOL, TYPE_INT, TYPE_FLOAT, TYPE_STRING]:
		return v
	if t == TYPE_OBJECT:
		if not is_instance_valid(v):
			return "<freed>"
		if v is Node:
			return {"node": describe(v)}
		return "<%s>" % (v as Object).get_class()
	if t == TYPE_DICTIONARY:
		if depth <= 0:
			return "<Dictionary(%d)>" % (v as Dictionary).size()
		var out := {}
		for k in (v as Dictionary).keys().slice(0, 50):
			out[str(k)] = summ(v[k], depth - 1)
		return out
	if t == TYPE_ARRAY or (t >= TYPE_PACKED_BYTE_ARRAY and t < TYPE_MAX):
		if depth <= 0:
			return "<Array(%d)>" % v.size()
		var arr := []
		for i in mini(v.size(), 50):
			arr.append(summ(v[i], depth - 1))
		return arr
	return str(v)  # Vector2, Color, Rect2, StringName, NodePath ...


# ---------------------------------------------------------------- finding nodes

func _walk(n: Node, out: Array) -> void:
	if n == self:
		return
	out.append(n)
	for ch in n.get_children():
		_walk(ch, out)


func _matches(n: Node, sel: Dictionary) -> bool:
	if sel.has("name") and str(n.name) != sel["name"]:
		return false
	if sel.has("path") and str(n.get_path()) != sel["path"]:
		return false
	if sel.has("cls"):
		var s: Script = n.get_script()
		if not (n.is_class(sel["cls"]) or (s and String(s.get_global_name()) == sel["cls"])):
			return false
	if sel.has("text") and text_of(n) != sel["text"]:
		return false
	if sel.has("textContains") and text_of(n).find(sel["textContains"]) < 0:
		return false
	if sel.get("visible", false) and not visible_of(n):
		return false
	return true


func find(sel: Dictionary) -> Array:
	var root: Node = get_tree().root
	if sel.has("under"):
		var anc := find({"name": sel["under"]})
		if anc.is_empty():
			return []
		root = anc[0]
	var all := []
	_walk(root, all)
	var hits := []
	for n in all:
		if n != root and _matches(n, sel):
			hits.append(n)
	return hits


func _no_match(sel: Dictionary) -> String:
	var msg := "nothing matches %s" % JSON.stringify(sel)
	if sel.get("visible", false):
		var loose := sel.duplicate()
		loose.erase("visible")
		var any := find(loose)
		if not any.is_empty():
			var hider: Node = any[0]
			while hider != get_tree().root and not ((hider is CanvasItem or hider is Node3D) and not hider.visible):
				hider = hider.get_parent()
			return msg + "; '%s' exists but is hidden by '%s' (--force to aim anyway)" % [any[0].get_path(), hider.get_path()]
	var q := String(sel.get("name", sel.get("text", sel.get("textContains", "")))).to_lower()
	var close := []
	if q != "":
		var all := []
		_walk(get_tree().root, all)
		for n in all:
			if str(n.name).to_lower().contains(q) or text_of(n).to_lower().contains(q):
				close.append(describe(n))
				if close.size() >= 5:
					break
	return msg + (". Close: %s" % JSON.stringify(close) if not close.is_empty() else "")


func pick(sel: Dictionary, nth: Variant) -> Dictionary:
	var hits := find(sel)
	if hits.is_empty():
		return {"error": _no_match(sel)}
	if hits.size() > 1 and nth == null:
		var ds := []
		for n in hits.slice(0, 10):
			ds.append(describe(n))
		return {"error": "%d nodes match; pass --nth. %s" % [hits.size(), JSON.stringify(ds)]}
	var i := int(nth) if nth != null else 0
	if i >= hits.size():
		return {"error": "--nth %d out of range, %d match" % [i, hits.size()]}
	return {"node": hits[i]}


func _tree(req: Dictionary) -> Dictionary:
	var root: Node = get_tree().current_scene if get_tree().current_scene else get_tree().root
	if req.get("all", false):
		root = get_tree().root
	if req.get("root") != null:
		var p := pick({"name": req["root"]}, 0)
		if p.has("error"):
			return p
		root = p["node"]
	var lines := []
	var max_lines := int(req.get("maxLines", 200))
	var cut := [0]
	_tree_rec(root, 0, int(req.get("depth", 4)), max_lines, lines, cut)
	if cut[0] > 0:
		lines.append("… %d more nodes cut (raise --max-lines or narrow with --root)" % cut[0])
	return {"tree": "\n".join(lines)}


func _tree_rec(n: Node, d: int, max_depth: int, max_lines: int, lines: Array, cut: Array) -> void:
	if n == self:
		return
	if lines.size() >= max_lines:
		cut[0] += 1
		return
	var line := "  ".repeat(d) + str(n.name) + " [" + cls(n) + "]"
	var t := text_of(n)
	if t != "":
		line += ' "%s"' % t.replace("\n", " ").left(60)
	var c: Variant = center(n)
	if c != null:
		line += " @%d,%d" % [roundi(c.x), roundi(c.y)]
	if (n is CanvasItem or n is Node3D) and not n.visible:
		line += " hidden"
	var kids := n.get_children()
	if d >= max_depth:
		if not kids.is_empty():
			line += " (+%d children)" % kids.size()
		lines.append(line)
		return
	lines.append(line)
	for ch in kids:
		_tree_rec(ch, d + 1, max_depth, max_lines, lines, cut)


# ---------------------------------------------------------------- input

func _target(req: Dictionary) -> Dictionary:
	if req.get("at") != null:
		return {"at": Vector2(req["at"][0], req["at"][1])}
	var p := pick(req.get("sel", {}), req.get("nth"))
	if p.has("error"):
		return p
	var c: Variant = center(p["node"])
	if c == null:
		return {"error": "%s has no position in the window (SubViewport or not a CanvasItem/Node3D)" % p["node"].get_path()}
	return {"at": c, "node": p["node"]}


func _send_motion(win: Vector2, last: Vector2, mask: int) -> void:
	var ev := InputEventMouseMotion.new()
	ev.position = win
	ev.global_position = win
	ev.relative = win - last
	ev.button_mask = mask
	Input.parse_input_event(ev)


func _send_button(win: Vector2, down: bool) -> void:
	var ev := InputEventMouseButton.new()
	ev.button_index = MOUSE_BUTTON_LEFT
	ev.pressed = down
	ev.position = win
	ev.global_position = win
	ev.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0
	Input.parse_input_event(ev)


func _related(a: Node, b: Node) -> bool:
	return a != null and b != null and (a == b or a.is_ancestor_of(b) or b.is_ancestor_of(a))


## tap / drag: inject the gesture, then report what the game's own hit test made of it.
func _touch(req: Dictionary, is_drag: bool) -> Dictionary:
	var t := _target(req)
	if t.has("error"):
		return t
	var at: Vector2 = t["at"]
	var node: Node = t.get("node")
	var aimed: Variant = describe(node) if node else _xy(at)  # now: the gesture may free the node
	var to: Vector2 = Vector2(req["to"][0], req["to"][1]) if is_drag else at
	var st := get_viewport().get_screen_transform()
	var a := st * at
	var b := st * to
	_send_motion(a, a, 0)
	await get_tree().process_frame
	var hovered := get_viewport().gui_get_hovered_control()
	var button: BaseButton = null  # the button a press on this node would trigger, if any
	var walker: Node = hovered if hovered else node
	while walker and button == null:
		if walker is BaseButton:
			button = walker
		walker = walker.get_parent() if not walker is Window else null
	var fired := [false]
	var on_pressed := func() -> void: fired[0] = true
	if button:
		button.pressed.connect(on_pressed, CONNECT_ONE_SHOT)
	_send_button(a, true)
	await get_tree().process_frame
	var reads := {"mouseAt": _xy(get_viewport().get_mouse_position()), "buttonDown": Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)}
	if is_drag:
		var steps := maxi(2, int(req.get("ms", 300)) / 16)
		var last := a
		for i in range(1, steps + 1):
			var p := a.lerp(b, float(i) / steps)
			_send_motion(p, last, MOUSE_BUTTON_MASK_LEFT)
			last = p
			await get_tree().process_frame
	_send_button(b, false)
	await get_tree().process_frame
	await get_tree().process_frame
	if button and is_instance_valid(button) and button.pressed.is_connected(on_pressed):
		button.pressed.disconnect(on_pressed)
	var r := {"aimed": aimed, "hovered": describe(hovered) if hovered else null, "whileDown": reads}
	if is_drag:
		r["to"] = _xy(to)
	if is_instance_valid(node):  # a world node (no Control in the way) or the Control the GUI hit test chose
		r["owned"] = (hovered == null and not (node is Control)) or _related(hovered, node)
	# Code that polls get_global_mouse_position() / get_viewport().get_mouse_position() reads the REAL
	# OS cursor on the root window, not injected events. Say so when the two disagree.
	var polled: Vector2 = get_viewport().get_mouse_position()
	if is_drag and polled.distance_to(to) > 4.0:
		r["cursorMismatch"] = "IF the game polls get_mouse_position()/get_global_mouse_position() it saw the real cursor at %s, not %s — check where the gesture's result landed before trusting it" % [_xy(polled), _xy(to)]
	if button:
		r["pressed"] = fired[0]
		r["button"] = str(button.get_path()) if is_instance_valid(button) else "<freed>"
	if hovered == null:
		r["note"] = "no Control under the point: the press went to the game world (_unhandled_input)"
	return r


func _wait(req: Dictionary) -> Dictionary:
	var sel: Dictionary = req.get("sel", {})
	var gone: bool = req.get("gone", false)
	var timeout := int(req.get("timeoutMs", 5000))
	var t0 := Time.get_ticks_msec()
	while true:
		var hits := find(sel)
		if (gone and hits.is_empty()) or (not gone and not hits.is_empty()):
			var r := {"met": true, "waitedMs": Time.get_ticks_msec() - t0}
			if not hits.is_empty():
				r["match"] = describe(hits[0])
			return r
		if Time.get_ticks_msec() - t0 >= timeout:
			return {"met": false, "waitedMs": Time.get_ticks_msec() - t0, "found": hits.size()}
		await get_tree().process_frame
	return {}


# ---------------------------------------------------------------- screenshots

func _shot(req: Dictionary) -> Dictionary:
	var area: Variant = null
	if req.get("sel") != null:
		var p := pick(req["sel"], req.get("nth"))
		if p.has("error"):
			return p
		area = rect_of(p["node"])
		if area == null:
			return {"error": "%s has no rect to crop to" % p["node"].get_path()}
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	if area != null:
		var st := get_viewport().get_screen_transform()
		var r: Rect2 = Rect2(st * (area as Rect2).position, Vector2.ZERO).expand(st * (area as Rect2).end)
		var ri := Rect2i(r.position.floor(), r.size.ceil()).intersection(Rect2i(Vector2i.ZERO, img.get_size()))
		if ri.size.x <= 0 or ri.size.y <= 0:
			return {"error": "that node is outside the window"}
		img = img.get_region(ri)
		area = [ri.position.x, ri.position.y, ri.size.x, ri.size.y]
	# Raw pixels to the CLI, which encodes the PNG. A 1280x720 encode is ~300 ms in Godot: on this thread it
	# froze the game (worst frame 290-370 ms vs 17 ms), on a worker it still held the command ~0.4 s.
	img.convert(Image.FORMAT_RGB8)  # the screen has no alpha; keep diffs about colour only
	return {"size": [img.get_width(), img.get_height()], "area": area, "_raw": img.get_data()}


# ---------------------------------------------------------------- eval

func _eval(src: String, depth: int) -> Dictionary:
	var body := src.strip_edges()
	var first := body.get_slice(" ", 0)
	if not "\n" in body and not first in ["return", "var", "for", "if", "while", "match", "pass"]:
		body = "return " + body
	var code := "extends Node\n\nvar scene: Node\nvar agent: Node\n\nfunc run():\n"
	for l in body.split("\n"):
		code += "\t" + l + "\n"
	var s := GDScript.new()
	s.source_code = code
	if s.reload() != OK:
		return {"error": "GDScript did not compile — the parse error is in newErrors / logs. Source was:\n" + code}
	var obj: Node = s.new()
	obj.scene = get_tree().current_scene
	obj.agent = self
	add_child(obj)
	var v: Variant = await obj.run()
	if is_instance_valid(obj):
		obj.queue_free()
	return {"value": summ(v, depth)}
