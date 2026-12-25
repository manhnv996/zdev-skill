# COCOS-REF: client-cocos/src/{module}/{FileName}.js
# Port: {YYYY-MM-DD} by cocos-port-file skill
# Wave: {1/2/3/4}

class_name {ClassName}
extends {GodotBase}

# ============================================================
# SIGNALS (từ eventManager.addListener trong Cocos)
# ============================================================
# signal {event_name}({params})

# ============================================================
# EXPORTS / DEPS
# ============================================================
# @export var {dep}: {Type}  # inject từ parent

# ============================================================
# CONST (từ top-level const trong Cocos)
# ============================================================
# const {NAME}: {Type} = {value}  # COCOS-REF: L{n}

# ============================================================
# MEMBERS (từ ctor assignments)
# ============================================================
# var _{field}: {Type} = {default}

# ============================================================
# ONREADY (node refs — chỉ cho scene node)
# ============================================================
# @onready var _{node}: {NodeType} = $"{NodePath}"

# ============================================================
# LIFECYCLE
# ============================================================

func _init() -> void:  # COCOS-REF: L{n} ctor()
	# PORT BODY ĐẦY ĐỦ Ở ĐÂY — không để pass


func _ready() -> void:  # COCOS-REF: L{n} onEnter()
	# PORT BODY ĐẦY ĐỦ Ở ĐÂY
	ShowcaseOverlay.attach_if_standalone(self)


func _exit_tree() -> void:  # COCOS-REF: L{n} onExit()
	# PORT BODY ĐẦY ĐỦ Ở ĐÂY

# ============================================================
# PUBLIC
# ============================================================

# func {method_name}({params}) -> {ReturnType}:  # COCOS-REF: L{n}
# 	# PORT BODY ĐẦY ĐỦ Ở ĐÂY

# ============================================================
# PRIVATE
# ============================================================

# func _{method_name}({params}) -> {ReturnType}:  # COCOS-REF: L{n}
# 	# PORT BODY ĐẦY ĐỦ Ở ĐÂY

# ============================================================
# EVENT HANDLERS
# ============================================================

# func _on_{EventName}({data}: {Type}) -> void:  # COCOS-REF: L{n}
# 	# PORT BODY ĐẦY ĐỦ Ở ĐÂY

# ============================================================
# NESTED CLASS: {HelperClassName}  (nếu có)
# ============================================================

# class {HelperClassName}:
# 	extends RefCounted
# 	# COCOS-REF: L{n}–L{n}
# 	# PORT BODY ĐẦY ĐỦ Ở ĐÂY
