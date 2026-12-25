import detect_effects as de


def test_detects_live_moveto_with_easing():
    src = (
        "onEnter: function () {\n"
        "    this.imgBgRight.runAction(cc.moveTo(0.5, this.imgBgRight.originPos).easing(cc.easeSineIn()));\n"
        "}\n"
    )
    hits = de.scan(src)
    assert len(hits) == 1
    h = hits[0]
    assert h.kind == "runAction"
    assert h.tier == "PORT"
    assert h.live is True
    assert h.target == "this.imgBgRight"
    assert "moveTo" in h.raw
    assert h.line == 2


def test_skips_line_commented_action():
    src = (
        "    //this.imgLogo.runAction(cc.moveTo(1, this.imgLogo.originPos.x, this.imgLogo.y));\n"
        "    this.imgBgRight.runAction(cc.fadeIn(0.3));\n"
    )
    hits = de.scan(src)
    assert len(hits) == 1
    assert hits[0].live is True
    skipped = de.scan(src, include_commented=True)
    assert len(skipped) == 2
    assert [h.live for h in skipped] == [False, True]


def test_skips_block_commented_action():
    src = (
        "/*\n"
        "this.nodeFacebook.runAction(cc.scaleTo(0.27, 1));\n"
        "*/\n"
        "this.btn.runAction(cc.rotateTo(0.2, 90));\n"
    )
    hits = de.scan(src)
    assert len(hits) == 1
    assert hits[0].kind == "runAction"
    assert hits[0].live is True


def test_classifies_property_swaps():
    src = (
        "this.icon.setSpriteFrame(frame);\n"
        "this.bg.setTexture('res/x.png');\n"
        "this.lb.setFontName('arial');\n"
        "this.bar.setPercentage(50);\n"
        "this.node.setColor(cc.color(255,0,0));\n"
    )
    hits = de.scan(src)
    kinds = sorted(h.kind for h in hits)
    assert kinds == ["setColor", "setFontName", "setPercentage", "setSpriteFrame", "setTexture"]
    assert all(h.tier == "PORT" for h in hits)


def test_classifies_spawn_and_remove():
    src = (
        "this.list.addChild(cell);\n"
        "this.old.removeFromParent();\n"
    )
    hits = de.scan(src)
    kinds = sorted(h.kind for h in hits)
    assert kinds == ["addChild", "removeFromParent"]
    assert all(h.tier == "PORT" for h in hits)


def test_classifies_spine_as_conditional():
    src = "this.fx.play('appear', false, 0);\n"
    hits = de.scan(src)
    assert len(hits) == 1
    assert hits[0].kind == "play"
    assert hits[0].tier == "PORT_CONDITIONAL"


def test_classifies_shader_as_defer():
    src = "this.node.setShaderProgram(myShader);\n"
    hits = de.scan(src)
    assert len(hits) == 1
    assert hits[0].kind == "setShaderProgram"
    assert hits[0].tier == "DEFER"


def test_empty_source_returns_no_hits():
    assert de.scan("var x = 1;\nfoo();\n") == []


def test_play_does_not_match_replay_or_gridplay():
    src = "this.x.replay(1);\nthis.y.gridplay(2);\n"
    assert de.scan(src) == []


def test_classifies_remaining_port_kinds():
    src = (
        "this.a.loadTexture('x.png');\n"
        "this.b.setSystemFontName('arial');\n"
        "this.c.setTTFConfig(cfg);\n"
        "this.d.removeChild(child);\n"
    )
    hits = de.scan(src)
    kinds = sorted(h.kind for h in hits)
    assert kinds == ["loadTexture", "removeChild", "setSystemFontName", "setTTFConfig"]
    assert all(h.tier == "PORT" for h in hits)
