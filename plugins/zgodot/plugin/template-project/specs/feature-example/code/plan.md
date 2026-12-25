# {Feature} — Code Plan

## Tasks (theo thứ tự)

- [ ] 1. Setup: tạo folder structure, empty files
- [ ] 2. Data model: `{FeatureName}Item` class, signals — không dep
- [ ] 3. Core logic: `{FeatureName}` class, state machine — dep: 2
- [ ] 4. Protocol: connect server events, send commands — dep: 3
- [ ] 5. UI controller: bind nodes → logic — dep: 3
- [ ] 6. Tests: unit tests cho core logic — parallelize với 4, 5

## Files sẽ tạo/sửa

| File | Action | Dep |
|------|--------|-----|
| `client/modules/{feature}/{feature}_data.gd` | tạo mới | — |
| `client/modules/{feature}/{feature}.gd` | tạo mới | task 2 |
| `client/modules/{feature}/{feature}_ui.gd` | tạo mới | task 3 |
| `client/tests/{feature}/unit/test_{feature}.gd` | tạo mới | task 3 |
