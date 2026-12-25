# Vai trò nhận bug QC

Skill `dev-qc-bug` đọc bảng này để assign bug trên ZTask. Nhân sự đổi thì sửa bảng này.

Cột "Tài khoản" là tên tài khoản trên ZTask (phần trước `@` của email), cột "Tên trên ZTask" là tên hiển thị. Đối chiếu và lấy user id bằng:

```sh
python -B <skill>/scripts/ztask_bugs.py members BIDA/<số cycle>
```

Tài khoản để trống, hoặc không có trong kết quả lệnh trên, nghĩa là chưa có người: skill không assign mà hỏi lại người đang chạy skill.

| Vai trò | Nhận bug khi | Tài khoản | Tên trên ZTask | Dự phòng |
|---|---|---|---|---|
| client | Bug sửa ở client Cocos. Là người đang chạy skill, không cần assign | manhnv2 | Mạnh. Nguyễn Văn (2) | |
| server | Nguyên nhân ở server hoặc config server | anhbv | Anh. Bùi Văn | |
| design | QC đề xuất đổi, tài liệu không nói tới hoặc mâu thuẫn nhau, muốn sửa thì phải khác thiết kế | minhhn4 | Minh. Hồ Ngọc (4) | |
| art | Thiếu hoặc sai asset | trangtt | Trang. Trần Thu | |
| qc | Cần thêm thông tin để tái hiện | người báo bug (skill tự lấy từ issue; hiện là vyhn) | Vỹ. Huỳnh Nguyễn | |
| chốt | Lỗi có sẵn trên master, lỗi native, không rõ ai nhận, sửa vượt phạm vi build | người đang chạy skill (hỏi trong chat) | | |

Cập nhật lần cuối: 2026-11-18 (user xác nhận vai trò giống bảng của repo Godot; đã đối chiếu với thành viên project BIDA trên ZTask).
