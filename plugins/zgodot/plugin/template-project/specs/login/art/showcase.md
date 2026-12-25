# Login — Showcase

## Scene

`client/preview/login/ShowcaseLogin.tscn`

## States covered

| State | Toolbar button | Visual check |
|-------|---------------|-------------|
| IDLE | BtnIdle | Form visible, BtnLogin enabled, Spinner ẩn, LblError ẩn |
| LOADING | BtnLoading | Spinner visible, BtnLogin disabled, form dim |
| ERROR | BtnError | LblError hiện "Tên đăng nhập hoặc mật khẩu không đúng", shake animation |
| SUCCESS | BtnSuccess | Flash green rồi close animation (panel tái hiện sau 1s để test lại) |

## Node states covered

| Node | States testable | How |
|------|----------------|-----|
| BtnClose | normal/hover/pressed | Hover chuột + click |
| BtnLogin | normal/hover/pressed/disabled | Hover + click; BtnIdle toggle |
| InputUsername | focused/unfocused | Click vào field |
| InputPassword | focused/unfocused, secret | Click vào field |
| LblError | visible/hidden | BtnError toggle |
| Spinner | visible/hidden | BtnLoading toggle |
| BgDim | click to close | Click vùng tối ngoài panel |
