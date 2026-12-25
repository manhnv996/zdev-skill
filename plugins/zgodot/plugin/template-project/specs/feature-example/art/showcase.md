# {Feature} — Showcase

## Scene
`client/preview/{feature}/Showcase{Feature}.tscn`

## States covered

| State | Toolbar button | Visual check |
|-------|---------------|-------------|
| IDLE | BtnIdle | items grid visible, no spinner |
| LOADING | BtnLoading | spinner visible, body hidden |
| EMPTY | BtnEmpty | empty_state visible |
| ERROR | BtnError | error_label visible |

## Node states covered

| Node | States testable | How |
|------|----------------|-----|
| BtnClose | normal/hover/pressed | mouseover + click |
| ItemCard | normal/selected | tap card |
| EmptyState | visible/hidden | BtnEmpty toggle |
| Spinner | visible/hidden | BtnLoading toggle |
