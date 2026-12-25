---
name: zps-ai
description: Dùng các service AI nội bộ của ZPS qua CLI zps-ai (portal https://zps-ai-console.zingplay.com) - tạo và sửa ảnh, game asset, nhạc nền, bài hát, hiệu ứng âm thanh (SFX), giọng đọc tiếng Việt (TTS, lồng tiếng), ảnh thành model 3D, gắn xương (auto-rig), video, và mọi service admin thêm sau này. Dùng khi người dùng muốn gen / tạo / vẽ / sửa ảnh, làm nhạc, SFX, đọc văn bản, model 3D, rig, video, kể cả khi họ không nhắc tên ZPS hay zps-ai. Use it for any image, music, sound, voice, 3D, rigging or video generation request at ZPS.
---

# zps-ai: các service AI của ZPS

Mọi service (image, music, sfx, voice, 3d, autorig, video...) gọi qua một CLI, `zps-ai`, bằng token cá nhân của người
dùng. Danh sách service, tham số và cách dùng tốt **luôn lấy từ portal lúc làm việc**: admin cập nhật chúng ở đó. Đừng
dựa vào trí nhớ, tài liệu cũ, hay URL LiteLLM.

## 0. Sẵn sàng chưa

```bash
zps-ai doctor --json
```

- Không có lệnh `zps-ai`: cài (cần Python 3.8+), rồi mở terminal mới hoặc dùng đường dẫn lệnh cài in ra.
  - Windows (PowerShell): `irm https://zps-ai-console.zingplay.com/cli/install.ps1 | iex`
  - macOS / Linux: `curl -fsSL https://zps-ai-console.zingplay.com/cli/install.sh | sh`
- Chưa đăng nhập: nhờ người dùng tự chạy `zps-ai login` (họ phải bấm Approve trong trình duyệt, bạn không làm thay
  được), hoặc đặt biến `ZPS_AI_TOKEN` bằng một token tạo ở trang Tokens. Không bao giờ in token ra.
- `doctor` báo có bản mới hoặc bản quá cũ: `zps-ai update`.

## 1. Chọn service

```bash
zps-ai docs --json
```

Mỗi service có `service` (id dùng trong mọi lệnh), `label`, `description`, `guide` (có hướng dẫn hay không), `endpoints`
(method, path, tóm tắt, field bắt buộc) và `error` nếu service đang lỗi.

## 2. Đọc guide và docs trước khi gọi

```bash
zps-ai guide <service>                      # cách dùng: endpoint nào, tham số nên đặt, viết prompt, thời gian, lỗi hay gặp
zps-ai docs <service> <path>                # field, kiểu, mặc định, giới hạn của một endpoint
zps-ai docs <service> <path> --template     # body JSON mẫu (để sửa rồi gửi bằng -d @body.json)
```

Guide do admin viết và giữ cập nhật: làm theo guide khi nó khác với điều bạn nghĩ. Không đoán tên field.

Để ý stderr của mọi lệnh:
- `warning: the <service> guide changed ...` (hoặc nhắc một guide chưa đọc): đọc lại `zps-ai guide <service>` trước khi
  gọi tiếp, kể cả khi đã đọc trong phiên này; guide vừa đổi thì bỏ những gì nhớ từ bản cũ.
- `warning: zps-ai X is out ... Run zps-ai update now` (hoặc guide mở đầu bằng dòng báo có zps-ai mới): chạy
  `zps-ai update` ngay, không cần hỏi người dùng, rồi làm tiếp việc đang làm. Nếu nó in ra một lệnh khác (cài bằng
  pip / uv) thì chạy lệnh đó.

## 3. Gọi

```bash
zps-ai call <service> <path> key=value ... --wait -o <thư mục hoặc file> --json
```

- `key=text` chuỗi · `key:=json` số, true/false, list · `key@=file` nội dung file dạng base64 (ảnh, mesh) ·
  `key=@file` nội dung file text (lời bài hát, văn bản dài) · `key[]=...` thêm vào list · `a.b=...` field lồng nhau ·
  `key==value` query string · `-d @body.json` cả body · `-F file=@x.glb` multipart.
- `--wait` chờ job (`uid` hoặc `task_id`) xong rồi tải kết quả vào `-o`. Kết quả `--json`: `result` (trạng thái cuối:
  seed, thời gian...) và `files[].path`.
- Endpoint trả thẳng file (vd giọng đọc): file được lưu vào `-o`.
- Job lâu (3D, video, nhạc dài) vẫn dùng `--wait`. Nếu bị ngắt, job vẫn chạy: xem lại bằng `zps-ai jobs`.
- Không đưa base64 hay nội dung file nhị phân vào hội thoại; luôn làm việc với đường dẫn file.

## 4. Sau khi xong

- Báo người dùng đường dẫn file và các giá trị để làm lại (seed, prompt, tham số chính).
- `zps-ai jobs` (job gần đây) · `zps-ai jobs show <uid hoặc số job>` (chi tiết, link trang job: xem ảnh, nghe audio, xoay
  model 3D, xem xương) · `zps-ai jobs download <job>` · `zps-ai jobs share <job> --everyone` (link cho người khác xem).
- Người dùng đổi ý khi job còn trong hàng đợi (gửi nhầm, sai tham số): `zps-ai jobs cancel <job>`. Chỉ huỷ được job chưa
  chạy, và chỉ job của chính họ.

## Lỗi

| Lỗi | Làm gì |
|---|---|
| `not signed in`, 401 | Nhờ người dùng chạy `zps-ai login` |
| 422 | Sai field: đọc lại `zps-ai docs <service> <path>` |
| 404 endpoint | Xem `zps-ai docs <service>` |
| 502 / 503 | Service lỗi hoặc đang khởi động: `zps-ai status <service>`, thử lại sau |
| 504 | Service chạy lâu hơn portal chờ: dùng endpoint bất đồng bộ (thường là `/send...`) với `--wait` |
| 429 | Hàng đợi đầy: chờ một lúc rồi thử lại |

## Quy tắc

- GPU dùng chung: hỏi người dùng trước khi chạy việc nặng hoặc nhiều (video, 3D, nhiều biến thể, nhạc dài).
- Chỉ đặt các tham số người dùng cần; còn lại để mặc định.
- Lưu kết quả vào thư mục người dùng chỉ định, đặt tên file có nghĩa.
