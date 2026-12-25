# {Feature} — Code Plan
# Template flat (≤10 tasks, ≤6 files). Nếu lớn hơn → xem large-feature-split.md

## Tasks (theo thứ tự)

- [ ] 1. Setup: tạo folder structure, empty files — không dep
- [ ] 2. Data model: {FeatureName}Data Resource class — không dep
- [ ] 3. Core logic: {FeatureName} class, state machine, signals — dep: 2
- [ ] 4. Protocol handlers: connect server events, send commands — dep: 3
- [ ] 5. UI controller: bind @onready nodes → logic — dep: 3
- [ ] 6. Tests: unit tests cover scenarios.yaml — parallelize với 4, 5

## Files sẽ tạo/sửa

| File | Action | Dep task |
|------|--------|----------|
| `client/modules/{feature}/` | tạo folder | — |
| `client/modules/{feature}/{feature}_data.gd` | tạo mới | — |
| `client/modules/{feature}/{feature}.gd` | tạo mới | 2 |
| `client/modules/{feature}/{feature}_ui.gd` | tạo mới | 3 |
| `client/tests/{feature}/unit/test_{feature}.gd` | tạo mới | 3 |

## Parallelize

- Task 4 (protocol) và Task 5 (UI) độc lập nhau → có thể chạy song song sau task 3
- Task 6 (tests) có thể bắt đầu sau task 3, không cần chờ 4 và 5
