# Art wire gap report — {feature}

## Wired
<!-- 1 row mỗi scene đã wire -->
| Scene | scene_path (wrapper) | ported asset (.tscn) | controller .gd |
|-------|----------------------|----------------------|----------------|

## Gaps
<!-- 1 row mỗi gap: scene · gap · class (wire-blocking/showcase-blocking/visual-polish/dead-UI/chrome) · status -->
| Scene | Gap | Class | Status |
|-------|-----|-------|--------|

## Dead UI
<!-- nodes có trong ported .tscn nhưng Cocos source (cocos_src) không ref → skip showcase test -->
| Scene | Node | Confirm (grep cocos_src) |
|-------|------|--------------------------|

## Ported resources
<!-- từ step 04 manifest (tracker ported_res): images/fonts/plists đã port + missing[] không port được -->
| Scene | #images | #fonts | #plists | missing[] |
|-------|---------|--------|---------|-----------|

## Showcase
<!-- scene · số _test_* · map tới ui.yaml states[] -->
| Scene | #_test_* | ui.yaml states covered |
|-------|----------|------------------------|

## Verify
<!-- scene · editor-run status (CHỈ user confirm) -->
| Scene | verify status |
|-------|---------------|
