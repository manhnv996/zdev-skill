# Login — Art Plan

## Tasks (theo thứ tự)

- [ ] 1. Chuẩn bị assets: verify đủ states, rename đúng convention, đặt vào `client/assets/login/`
- [ ] 2. Setup root scene: LoginPanel Control, anchor full rect, thêm BgDim (ColorRect)
- [ ] 3. Panel body: PanelBody NinePatchRect với `panel_login_body.png`, đo patch margins
- [ ] 4. Header: HBoxContainer, LblTitle (font override), BtnClose (3 texture states)
- [ ] 5. Form body: VBoxContainer, LblUsername, InputUsername, LblPassword, InputPassword (secret=true)
- [ ] 6. BtnLogin: Button với 4 texture states (normal/pressed/hover/disabled), text "Đăng nhập"
- [ ] 7. LblError: Label color #e94560, visible=false mặc định
- [ ] 8. Spinner: AnimatedSprite2D với SpriteFrames, visible=false mặc định
- [ ] 9. SfxPlayer: AudioStreamPlayer, bus="SFX"
- [ ] 10. Wire signals → visual: `_update_visibility()`, `_show_error_message()`, input_changed
- [ ] 11. Showcase scene: `ShowcaseLogin.tscn`

## Node chi tiết

| Node | Type | Parent | Asset | Ghi chú |
|------|------|--------|-------|---------|
| LoginPanel | Control | — | — | anchor full rect |
| BgDim | ColorRect | LoginPanel | — | color #000000 a=0.6, mouse_filter=STOP |
| PanelBody | NinePatchRect | LoginPanel | panel_login_body.png | patch 24px all sides |
| VBoxContainer | VBoxContainer | PanelBody | — | separation=8, padding=16 |
| Header | HBoxContainer | VBoxContainer | — | separation=8 |
| LblTitle | Label | Header | — | text "Đăng nhập", font accent |
| BtnClose | TextureButton | Header | btn_close_*.png | 3 states, size 32x32 |
| Body | VBoxContainer | VBoxContainer | — | separation=12 |
| LblUsername | Label | Body | — | text "Tên đăng nhập" |
| InputUsername | LineEdit | Body | — | placeholder "Tên đăng nhập", max=32 |
| LblPassword | Label | Body | — | text "Mật khẩu" |
| InputPassword | LineEdit | Body | — | placeholder "Mật khẩu", secret=true, max=64 |
| BtnLogin | Button | Body | btn_login_*.png | 4 states, text "Đăng nhập" |
| LblError | Label | Body | — | color #e94560, visible=false |
| Spinner | AnimatedSprite2D | PanelBody | spinner.png | visible=false |
| SfxPlayer | AudioStreamPlayer | LoginPanel | — | bus="SFX" |

## Asset checklist

| File | Convention name | State | Status |
|------|----------------|-------|--------|
| panel_login_body.png | panel_login_body.png | — | pending |
| btn_login_normal.png | btn_login_normal.png | normal | pending |
| btn_login_pressed.png | btn_login_pressed.png | pressed | pending |
| btn_login_hover.png | btn_login_hover.png | hover | pending |
| btn_login_disabled.png | btn_login_disabled.png | disabled | pending |
| btn_close_normal.png | btn_close_normal.png | normal | pending |
| btn_close_pressed.png | btn_close_pressed.png | pressed | pending |
| btn_close_hover.png | btn_close_hover.png | hover | pending |
| spinner.png | spinner.png | animated | pending |
| icon_username.png | icon_username.png | — | pending (optional) |
| icon_password.png | icon_password.png | — | pending (optional) |

## Test checklist (cho art-showcase)

- [ ] State IDLE: form visible, Spinner ẩn, LblError ẩn, BtnLogin enabled nếu input valid
- [ ] State LOADING: Spinner visible, BtnLogin disabled, form dim
- [ ] State ERROR: LblError visible với text lỗi, shake animation chạy
- [ ] State SUCCESS: flash green brief, rồi close animation
- [ ] BtnClose: normal/hover/pressed textures đều đúng
- [ ] BtnLogin: 4 states textures đều đúng
- [ ] InputPassword: ký tự hiện dấu •
- [ ] BgDim click: đóng panel (nếu close_on_bg_click=true)
