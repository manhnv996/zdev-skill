# Architecture

> File này do **user viết**, mô tả kiến trúc tổng thể của project.  
> `zgodot-setup` sẽ gợi ý nội dung dựa trên codebase. Sửa trực tiếp khi cần.  
> Đọc bởi: `zgodot:design`, `zgodot:code` — để hiểu constraints và patterns bắt buộc.

## Project

```
Game type:   [mobile / desktop / browser]
Genre:       [casual / RPG / puzzle / idle / v.v.]
Godot:       [4.x]
Platform:    [iOS + Android / PC / Web]
Team:        [solo / 2-5 / > 5]
```

## Key systems

> Chỉ liệt kê systems thực sự có trong project. Bỏ dòng không áp dụng.

- **Networking**: [TCP/WebSocket + custom packet — ghi rõ transport layer]
- **i18n**: [TranslationServer / LocaleService custom]
- **Audio**: [SFX bus: "SFX", Music bus: "Music"]
- **Autoloads**: [danh sách tên autoload + vai trò ngắn]
- **Scene navigation**: [SceneManager / built-in SceneTree]
- **Save/Load**: [ConfigFile / ResourceSaver / cloud]
- **State**: [singleton / EventBus / direct signal]

## Architectural decisions

> Mỗi decision là 1 rule bắt buộc — vi phạm → review FAIL.  
> Chỉ ghi những gì project thực sự enforce, không ghi quy tắc chung chung.

---

### [Tên decision ngắn gọn]

**Rule:** [Quy tắc bắt buộc — câu 1 dòng]  
**Lý do:** [Tại sao — incident, constraint, hoặc team decision]  
**Ví dụ:**
```gdscript
# ĐÚNG
...

# SAI
...
```

---

<!-- Thêm decisions theo format trên. Ví dụ phổ biến:

### i18n — mọi string UI phải qua tr()
**Rule:** Không hardcode string hiển thị trong code — luôn dùng `tr("KEY")`.
**Lý do:** Project hỗ trợ đa ngôn ngữ, hardcode gây miss translation khi release.

### Networking — handler trong Service, không trong UI
**Rule:** Packet recv được xử lý trong `*Service` autoload, không trong scene/UI script.
**Lý do:** UI không nên biết về protocol detail, decoupled để test dễ hơn.

### Autoload access — tên trực tiếp, không get_node
**Rule:** Dùng `NetworkService.foo()` không dùng `get_node("/root/NetworkService").foo()`.
**Lý do:** get_node path dễ typo, không được compile-time check.

-->

## Ghi chú thêm
<!-- Decisions riêng, context lịch sử, links tài liệu nội bộ -->
