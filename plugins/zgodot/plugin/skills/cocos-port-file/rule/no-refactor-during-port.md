# Rule: No Refactor During Port (Wave 1–4)

## Rule

**KHÔNG refactor, KHÔNG cleanup, KHÔNG rename idiomatic trong lúc port.**

Chỉ:
1. Convert syntax Cocos → GDScript
2. Giữ tên biến/method (chỉ camelCase → snake_case)
3. Giữ structure file 1:1
4. Giữ thứ tự method y hệt file gốc

## Những gì KHÔNG làm trong Wave 1–4

| Không làm | Làm ở Wave |
|---|---|
| Split file >300 lines | Wave 5 |
| Rename class theo Godot idiom | Wave 5 |
| Extract helper class | Wave 5 |
| Merge 2 class thành 1 | Wave 5 |
| Remove unused method | Wave 5 |
| Change algorithm/logic | Wave 5 |
| Add missing error handling | Wave 5 |
| Optimize performance | Wave 5 |

## Tại sao

1. **Dễ diff**: file .gd phải diff được 1:1 với file .js gốc
2. **Dễ verify**: reviewer check logic đúng bằng cách so sánh từng dòng
3. **Tránh double bug**: vừa port vừa refactor = 2 nguồn bug chồng nhau
4. **Rollback an toàn**: nếu sai, revert về Cocos gốc dễ hơn

## Khi phát hiện issue

Ghi `# REVIEW: <mô tả>` và tiếp tục port.

Ví dụ:
```gdscript
func _calculate_score(cards: Array) -> int:  # COCOS-REF: L245
    # REVIEW: logic này có thể wrong khi cards empty — check Wave 5
    var total: int = 0
    for c in cards:
        total += c.value
    return total
```

Tổng hợp tất cả REVIEW flag trong report cuối bước 7.
