---
name: zps-godot-build
description: Dùng khi một team cần build/ship game Godot ở ZPS — APK/AAB Godot thuần, IPA Godot lên TestFlight, hoặc APK/IPA portal cocos2d-x có game Godot nhúng sẵn. Hướng dẫn file config phải tạo, biến CI phải khai, luật chọn environment ↔ image zunner ↔ runner, yêu cầu của project.godot + export_presets.cfg, và các bẫy "build xanh nhưng hỏng". Kích hoạt khi người dùng nói "build godot", "build APK godot", "lên TestFlight", "portal embed", "portal iOS", "portal-ipa", "nhúng game godot vào portal", "zunner build-godot", "COCOS_ENV", "env godot", "environment nào", "image zunner nào", "zunner_godot".
---

# Build game Godot ở ZPS

Skill này nói **việc của team game**: tạo file gì, khai biến gì, CI viết ra sao.

Build tool (`zunner`) là **hộp đen**: đưa đúng config vào, nó trả APK/AAB/IPA ra.
Không cần biết bên trong nó làm gì, và **không sửa gì trong nó** — mọi thứ hỏng ở
dưới đây đều sửa được từ phía repo game.

## Các loại build

| Muốn ra cái gì | Lệnh | Đọc config ở | Chạy trên |
|---|---|---|---|
| **A.** APK/AAB game Godot thuần | `zunner build-godot -cf <tên>_android` | `build/<tên>_android/` | Docker, tag `shared` |
| **B.** APK portal cocos2d-x, game Godot nhúng sẵn | `zunner build -cf <đường-dẫn> -p android` | `build/<đường-dẫn>/` | Docker, tag `shared` |
| **B2.** IPA portal cocos2d-x, game Godot nhúng sẵn → TestFlight | `zunner build -cf <đường-dẫn> -p ios` | `build/<đường-dẫn>/` | macOS, tag `cocos_lib` |
| **C.** IPA game Godot thuần → TestFlight | `zunner build-godot -p ios -cf <tên>_ios` | `build/<tên>_ios/` | macOS, tag `cocos_lib` |

Phụ: `zunner pack-godot -cf <tên>` — đóng gói pck đẩy lên CDN, không ra app.

Mọi config nằm chung trong **`build/`**. Cây `.build/` cũ vẫn đọc được (A, C, D) nên
project cũ không phải đổi gì, nhưng project mới cứ dùng `build/`. Đổi lại phải
**commit một file rỗng `build/.gdignore`** — xem bẫy 6.

---

# Luật chung: environment ↔ image ↔ runner

Phần này áp dụng cho **mọi** build portal cocos2d-x (**B**, **B2**) — không riêng
Godot. Game nhúng là Godot, là ads, hay là gì khác thì luật vẫn thế.

**Environment (env) là tên một bộ lib cocos2d-x.** Repo `cocos2d-x` build lib theo
env rồi publish ra `package-<env>-android.zip` / `package-<env>-ios.zip`. Chọn env
tức là chọn bạn muốn vỏ portal dựng trên bộ lib nào. Build Godot thuần (A, C) không
đụng lib cocos2d-x nên không có khái niệm này.

## Luật

> **Env `xxx` (bất kỳ, khác `release`):**
> **Android** → job khai `image: zunner:zunner_xxx`, config ghi `"android": {"environment": "xxx"}`
> **iOS** → job khai `tags: [cocos_lib]` và **không** khai `image:`, config ghi **cả** `"environment": "xxx"` lẫn `"ios": {"environment": "xxx"}`
>
> **Env `release`:** cả hai dùng `zunner:latest`; config không cần khai `environment`.

| | Android (`-p android`) | iOS (`-p ios`) |
|---|---|---|
| Chạy ở đâu | Docker, tag `shared` | runner macOS, tag `cocos_lib` |
| Job khai `image:` | **có** | **không** |
| Image dùng | `zunner:zunner_<env>` (kéo từ registry) | `zunner:<env>` (có sẵn trên máy runner) |
| `release` → image | `zunner:latest` | `zunner:latest` |
| Ghi env ở đâu trong `config.json` | `android.environment` | `environment` **và** `ios.environment` |
| Ai chọn image | **bạn**, trong job | **zunner**, tự đọc env trong config |

Khác biệt đáng nhớ nhất: **ở Android bạn chọn image, ở iOS env chọn image hộ bạn.**
Nên ở iOS, ghi sai env không chỉ lấy nhầm lib mà còn lấy nhầm cả image.

Thứ tự zunner đọc env trong `config.json`: key của nền tảng
(`android.environment` / `ios.environment`) → `environment` cấp ngoài cùng → không có
gì thì `release`. Config iOS **ghi cả hai cùng giá trị** cho chắc: bản zunner trên
runner Mac đọc key cấp ngoài để chọn image, chỉ ghi mỗi `ios.environment` thì env bị
bỏ qua im lặng.

## Ba điều kiện để một env chạy được

Thiếu cái nào cũng hỏng, và hai cái đầu hỏng rất khó đoán:

1. **cocos-console biết tên env** — `envcfg.py check <env>` phải xanh. Không thì chết
   ở bước gen project với lỗi chẳng nhắc gì tới env.
2. **cocos2d-x đã publish lib cho env đó** — phải có `package-<env>-android.zip`
   (hoặc `-ios.zip`). Chưa publish thì zunner tải hụt.
3. **Image tồn tại**: Android cần `zunner:zunner_<env>` trên registry; iOS cần
   `zunner:<env>` **đã dựng sẵn trên runner Mac** (runner nằm sau proxy, không pull
   được từ registry).

Cả ba đều do team engine / team build tool lo. Cần env mới thì **báo họ**, đừng tự đặt
tên trong config — `envcfg.py check` sẽ chặn, mà chặn ở chỗ khó đọc.

## Env đang có (kiểm lại trước khi tin)

| Env | Dùng cho | Ghi chú |
|---|---|---|
| `godot` | **game Godot** — Android lẫn iOS | bộ lib có engine Godot đầy đủ. Game Godot cứ dùng env này |
| `qc` | lib test nội bộ | iOS chưa có Godot |
| `dev` | bản cũ | không còn cập nhật Godot |
| `release` | production | chưa có Godot |

Danh sách này đổi theo thời gian. Muốn chắc thì chạy `envcfg.py check <env>` trong
image định dùng, hoặc hỏi team engine.

> **`zunner:zunner_test` là ngoại lệ lịch sử**, không ứng với env nào. Nó (và
> `zunner:latest` đời cũ) nướng bản cocos-console cũ chỉ biết bốn env
> `dev/qc/staging/release` — đưa env khác vào là chết ở gen project, hoặc tệ hơn là
> lặng lẽ build nhầm lib. Gặp tag này trong CI cũ thì đổi sang đúng
> `zunner:zunner_<env>` của env bạn cần.

## Khai image thành biến, đừng hardcode

```yaml
variables:
  ZUNNER_IMAGE:
    value: "zcr-pub.zingplay.com/zps-user/zunner:zunner_godot"
    description: "Image zunner cho job Docker. Quy tac: env <xxx> -> zunner:zunner_<xxx>, release -> zunner:latest"
  COCOS_ENV:
    value: "godot"
    description: "Ghi de environment trong config.json luc chay. De trong = dung dung gia tri da commit"
```

`COCOS_ENV` để đổi env ngay trên Web UI, khỏi sửa `config.json` rồi commit lại. Job
mẫu ở B / B2 tự ghi đè đúng key. **Nhớ đổi `ZUNNER_IMAGE` cho khớp khi đổi
`COCOS_ENV`** — đây là chỗ hay quên nhất, và nó hỏng im lặng (bẫy 8).

---

# 0. Làm một lần cho cả repo

### `project.godot`

```ini
config/use_hidden_project_data_directory=false
```

Bắt buộc. Thiếu là build tool báo lỗi và dừng.

### `export_presets.cfg`

Phải có preset tên đúng như khai trong config (`"preset": "Android"` / `"iOS"`).

```ini
[preset.0]
name="Android"
platform="Android"

[preset.0.options]
gradle_build/use_gradle_build=true
architectures/arm64-v8a=true
architectures/armeabi-v7a=false
package/signed=true
```

- **Chỉ `arm64-v8a`.** Godot ở ZPS không ship 32-bit.
- **`package/signed=true`** — xem bẫy 3.
- File này **phải commit**. Nhiều repo lỡ cho vào `.gitignore` theo thói quen Godot,
  rồi CI build ra APK rỗng không hiểu vì sao.

---

# A. APK/AAB game Godot thuần

Bắt đầu từ đây nếu bạn chỉ ship game Godot độc lập, không dính portal.

### Cần tạo

```
build/dev_android/
├── config.json
├── cdn.json
└── keystore/
    ├── build.keystore
    └── keystore_info.json
```

**`config.json`**

```json
{
  "preset": "Android",
  "package_name": "com.cong.ty.game",
  "app_name": "Tên Game",
  "version_name": "2026.11.09",
  "version_code": 1,
  "country_code": "vn",
  "apk_name_tag": ""
}
```

`preset` phải khớp **đúng chữ** với `name=` trong `export_presets.cfg`. Đủ mọi key
xem **Phụ lục A**. Android **không** đọc `changelog`.

**`cdn.json`**

```json
{
  "remote": "https://zps-assets-cdn.service.zingplay.com/zpp/<ten_game>_dev",
  "project_cdn": "zpp",
  "godot": {
    "project_path": ".",
    "preset": "Android"
  }
}
```

`project_path: "."` nghĩa là project Godot nằm ngay gốc repo. File này **bắt buộc có**
kể cả khi bạn chưa dùng CDN.

**`keystore/keystore_info.json`** — ba khoá: `alias`, `alias_pass`, `store_pass`.
Cạnh nó là `build.keystore`. Build Godot ký bằng `store_pass` cho **cả** keystore lẫn
alias, nên mật khẩu alias trong keystore **phải trùng** `store_pass` — khác là bước ký
fail.

> Đây là bí mật ký app. Repo public hoặc nhiều người truy cập thì đừng commit thẳng —
> đẩy qua CI file variable rồi ghi ra đúng đường dẫn này lúc chạy.

### Job CI

```yaml
build-godot-android:
  stage: build
  image:
    name: $ZUNNER_IMAGE
    pull_policy: always
  tags:
    - shared
  script:
    - zunner build-godot -cf dev_android
  rules:
    - if: '$BUILD_PLATFORM == "android-apk"'
```

Muốn đẩy luôn lên Play Internal thì thêm `-u internal`. Để trống là chỉ đẩy APK/AAB
lên repo.zingplay.

### Kết quả

APK + AAB lên repo.zingplay, link bắn về Telegram.

---

# B. APK portal cocos2d-x có game Godot nhúng sẵn

App ra là **vỏ portal cocos2d-x**, bên trong có sẵn game Godot của bạn — người dùng
không phải tải thêm từ CDN ở lần mở đầu.

### Cần tạo

```
build/
├── build.keystore              # ký APK/AAB — ở đây (dùng chung) hoặc trong build/dev/<ten_game>/
├── keystore_info.json          # alias, alias_pass, store_pass — CÙNG thư mục với build.keystore
└── dev/<ten_game>/
    ├── config.json
    ├── cdn.json
    ├── version.json            # bắt buộc, thiếu là dừng ngay
    ├── google-services.json    # bắt buộc khi bật use_fcm / use_crashlytics
    └── icons/android/          # 48.png 72.png 96.png 144.png 192.png — đủ 5 file
```

**`config.json`**

```json
{
  "name": "Tên hiển thị",
  "android": {
    "package_name": "com.cong.ty.portal",
    "environment": "godot",
    "use_fcm": true,
    "use_crashlytics": true
  },
  "tracker": {
    "app_name": "<game_id>",
    "partner": "ZPS",
    "appsflyer_key": "<key>"
  },
  "portal": {
    "portal_dev": true
  },
  "godot": {
    "project_path": ".",
    "preset": "Android"
  },
  "social": {
    "facebook": { "id": "<facebook_app_id>", "token": "<facebook_client_token>" }
  },
  "country": "vn"
}
```

**`version.json`**

```json
{
  "android": { "version_code": 1, "version_name": "0.0.1" }
}
```

CI thường truyền `-vn`/`-vc` đè lên hai giá trị này, nhưng **file vẫn phải có**.

Năm thứ quyết định build này chạy đúng hay không (đủ mọi key xem **Phụ lục B**):

1. **`android.environment`** — bộ lib cocos2d-x. Game Godot đặt `"godot"`, và nhớ
   `image:` phải là `zunner:zunner_godot` cho khớp. Xem **Luật chung** ở đầu.
2. **`tracker.app_name`** phải **trùng tuyệt đối** `app_name` của game đó trên portal
   console. Lệch một ký tự là game nhúng không khớp, app vẫn đi tải CDN như chưa nhúng
   gì — build xanh, chạy vẫn "được", chỉ là vô nghĩa.
3. **khối `godot`** — thiếu thì build portal rỗng, không nhúng game. Khối này chỉ có
   tác dụng khi có **kèm khối `portal`**.
4. **`portal.portal_dev`** — **không khai = bản RELEASE** (content + danh sách game
   production, upload cả AAB, đăng ký lên portal production). Build dev nhớ đặt `true`.
5. **`social.facebook.id` + `social.facebook.token`** — bắt buộc, thiếu là gen project
   chết với `KeyError`. Dùng App ID thật: để rỗng thì cài chung máy với app khác cũng
   để rỗng sẽ lỗi `INSTALL_FAILED_CONFLICTING_PROVIDER`.

**`cdn.json`**

```json
{
  "remote": "https://zps-assets-cdn.service.zingplay.com/zpp/<ten_game>_dev"
}
```

Game Godot nhúng: build **chỉ đọc `remote`** — URL CDN nơi `pack-godot` (D) đẩy pck,
app tự cập nhật game từ đây. pck mã hoá bằng biến CI `SCRIPT_AES256_ENCRYPTION_KEY`,
không dùng `key` trong cdn.json.

Chỉ khi game nhúng là **cocos** (không có khối `godot`) mới cần thêm `assets` + `key`
(Phụ lục B) — khi đó `key` phải khớp `encrypt_key_part` của game trên portal console,
lệch là **đen màn hình** khi vào game.

### Biến CI phải khai

| Biến | Dùng làm gì |
|---|---|
| `SCRIPT_AES256_ENCRYPTION_KEY` | mã hoá script trong pck. Thiếu là build dừng |
| `PORTAL_CONFIG` | đường dẫn config dưới `build/`, vd `dev/<ten_game>` |

### Job CI

```yaml
build-portal-embed-android:
  stage: build
  image:
    name: $ZUNNER_IMAGE        # zunner:zunner_<env> — khop voi COCOS_ENV
    pull_policy: always
  tags:
    - shared
  script:
    - |
      CFG="build/$PORTAL_CONFIG/config.json"
      [ -f "$CFG" ] || { echo "(ERROR) khong thay $CFG" >&2; exit 1; }

      # Doi env ngay tren Web UI, khong phai sua config roi commit lai.
      if [ -n "$COCOS_ENV" ]; then
        if [ ! -f "$ZPS_RUNNER_ROOT/envcfg.py" ]; then
          echo "(ERROR) image zunner nay bake cocos-console cu, chi biet dev/qc/staging/release." >&2
          echo "        Doi ZUNNER_IMAGE sang zunner:zunner_$COCOS_ENV roi chay lai." >&2
          exit 1
        fi
        python3 "$ZPS_RUNNER_ROOT/envcfg.py" check "$COCOS_ENV" || exit 1
        python3 -c "import json,sys;p=sys.argv[1];c=json.load(open(p,encoding='utf-8'));c.setdefault('android',{})['environment']=sys.argv[2];json.dump(c,open(p,'w',encoding='utf-8'),indent=2,ensure_ascii=False)" "$CFG" "$COCOS_ENV"
      fi

      zunner build -cf $PORTAL_CONFIG -p android \
        -vn $(date +%Y.%m.%d) -vc $((10000 + CI_JOB_ID))
  rules:
    - if: '$BUILD_PLATFORM == "portal-apk"'
```

**Chép nguyên khối `if [ -n "$COCOS_ENV" ]`.** Nó làm hai việc đáng giá: chặn sớm khi
image sai (thay vì chết mãi sau ở bước gen project với lỗi khó hiểu), và hỏi chính
cocos-console xem tên env có hợp lệ không thay vì đoán.

---

# B2. IPA portal cocos2d-x có game Godot nhúng sẵn → TestFlight

Bản iOS của B. Phần lớn giống B — khác ở chỗ chạy trên **runner macOS**, config có
khối `ios`, và **env quyết định luôn image** (xem Luật chung).

### Cần tạo

```
build/dev/<ten_game>_ios/
├── config.json
├── cdn.json                   # chỉ cần "remote" (giống B)
├── version.json               # bắt buộc, thiếu là dừng ngay
├── GoogleService-Info.plist   # bắt buộc trên thực tế: vỏ portal iOS luôn cần Firebase
└── icons/ios/                 # đủ 13 file: 20 29 40 58 60 76 80 87 120 152 167 180 1024 (.png)
```

Icon: tên file = kích thước pixel; thiếu 1 file là gen project chết; `1024.png` không
được có kênh alpha (Apple từ chối). iOS không cấu hình splash qua config.

Config iOS để **thư mục riêng** (`<ten_game>_ios`), không dùng chung với config Android
của B.

**`config.json`**

```json
{
  "name": "Tên hiển thị",
  "environment": "godot",
  "ios": {
    "bundle_name": "com.cong.ty.portal",
    "apple_app_id": "1234567890",
    "team_id": "0",
    "environment": "godot",
    "use_fcm": true,
    "use_crashlytics": true
  },
  "tracker": {
    "app_name": "<game_id>",
    "partner": "ZPS",
    "appsflyer_key": "<key>"
  },
  "portal": {
    "portal_dev": true
  },
  "godot": {
    "project_path": ".",
    "preset": "iOS"
  },
  "social": {
    "facebook": { "id": "<facebook_app_id>", "client_token": "<facebook_client_token>" },
    "google": {
      "ios_url_scheme": "com.googleusercontent.apps.<...>",
      "ios_client_id": "<...>.apps.googleusercontent.com"
    }
  },
  "country": "vn"
}
```

- **`environment` + `ios.environment`** — ghi **cả hai**, cùng giá trị. Đây là chỗ
  quyết định cả lib lẫn image (Luật chung). Game Godot: `"godot"`.
- **`ios.bundle_name`** — bundle id, app phải có sẵn trên App Store Connect của đúng
  team ở `ios.team_id`. `apple_app_id` (Apple ID dạng số, trong ngoặc kép) bắt buộc khi
  có `tracker.appsflyer_key`.
- **`ios.team_id`** — **chỉ số** tài khoản Apple Developer đã cài trên runner, không
  phải Team ID 10 ký tự của Apple: `"0"` = ZINGPLAY INTERNATIONAL (RSUB2XWLVS),
  `"1"` = ZINGPLAY VIETNAM (585265GD5N), `"2"` = Trung Nguyen (V39V4JP338). Thiếu là
  build dừng — nhưng chỉ sau khi đã gen project xong.
- **`ios.use_crashlytics: true`** — vỏ portal iOS luôn khởi tạo Firebase, nên bật ít
  nhất cờ này (kèm `GoogleService-Info.plist`, `BUNDLE_ID` trong file khớp
  `ios.bundle_name`).
- **`social.facebook.*` + `social.google.*`** — bắt buộc cả 4 key, thiếu là gen chết
  với `KeyError`. iOS đọc `client_token` (Android đọc `token`).
- **`tracker.app_name`**, **khối `godot`**, **`cdn.json.remote`** — y như B.
  `godot.preset` mặc định là `"Android"` nên ở iOS **phải ghi `"iOS"`**.

**`version.json`** — **bắt buộc**:

```json
{
  "ios": { "version_code": 1, "version_name": "0.0.1" },
  "message": "Nội dung bản build, hiện trên TestFlight"
}
```

Thiếu file là chết ngay đầu lệnh. `message` hiện trên TestFlight (không chứa dấu `"`).
Số build TestFlight luôn = bản mới nhất + 1; `version_code` không quyết định số build
nhưng vẫn phải có.

### Biến CI phải khai

| Biến | Dùng làm gì |
|---|---|
| `SCRIPT_AES256_ENCRYPTION_KEY` | mã hoá script trong pck — giống B |
| `PORTAL_CONFIG_IOS` | đường dẫn config dưới `build/`, vd `dev/<ten_game>_ios` |
| `COCOS_ENV` *(tuỳ chọn)* | ghi đè env lúc chạy, vd `godot` |

### Job CI

```yaml
build-portal-embed-ios:
  stage: build-ios
  tags:
    - cocos_lib            # runner macOS, shell executor — KHÔNG khai image:
  timeout: 2h              # gen + archive + upload TestFlight vượt 1h mặc định
  script:
    - |
      CFG="build/$PORTAL_CONFIG_IOS/config.json"
      [ -f "$CFG" ] || { echo "(ERROR) khong thay $CFG" >&2; exit 1; }

      # Doi env tren Web UI: ghi CA environment cap ngoai LAN ios.environment.
      # Chi ghi ios.environment thi zunner tren runner bo qua im lang.
      if [ -n "$COCOS_ENV" ]; then
        python3 -c "import json,sys;p=sys.argv[1];c=json.load(open(p,encoding='utf-8'));c['environment']=sys.argv[2];c.setdefault('ios',{})['environment']=sys.argv[2];json.dump(c,open(p,'w',encoding='utf-8'),indent=2,ensure_ascii=False)" "$CFG" "$COCOS_ENV"
      fi

      # Env nao -> image nao: release -> zunner:latest, con lai -> zunner:<env>.
      IOS_ENV=$(python3 -c "import json,sys;c=json.load(open(sys.argv[1],encoding='utf-8'));g=lambda s:str(s.get('environment') or '').strip() if isinstance(s,dict) else '';print(g(c.get('ios')) or g(c) or 'release')" "$CFG") || exit 1
      if [ "$IOS_ENV" = "release" ]; then IMG="zunner:latest"; else IMG="zunner:$IOS_ENV"; fi
      echo "env: $IOS_ENV -> image $IMG"
      docker run --rm --pull never "$IMG" true || {
        echo "(ERROR) runner chua co image $IMG - bao team build tool dung san." >&2
        exit 1
      }
    - zunner build -cf $PORTAL_CONFIG_IOS -p ios -vn $(date +%Y.%m.%d)
  rules:
    - if: '$BUILD_PLATFORM == "portal-ipa"'
```

**Chép nguyên khối `script`.** Đoạn `docker run ... true` chỉ để kiểm image có sẵn trên
runner — runner Mac không kéo image từ registry, thiếu là phải nhờ dựng. Dùng
`docker run` chứ không `docker image inspect`: khi Docker Desktop cho VM ngủ,
`inspect` báo "No such image" dù image vẫn còn.

### Kết quả

IPA lên TestFlight, số build in ở cuối log (`Final build number: ...`).

### Ký app lỗi → không phải lỗi repo của bạn

Gặp `errSecInteractionNotAllowed` / `-25308` lúc ký: keychain của runner Mac đang khoá.
Báo người quản runner mở khoá rồi chạy lại — không sửa gì trong repo.

---

# C. IPA game Godot thuần → TestFlight

### Cần tạo

```
build/dev_ios/config.json
```

```json
{
  "preset": "iOS",
  "bundle_id": "com.cong.ty.game",
  "team_index": 0,
  "app_version": "2026.11.09",
  "testflight": true,
  "export_in_docker": true,
  "changelog": "Nội dung bản build"
}
```

### `export_in_docker` — bật, nếu không app tải lại cả trăm MB

pck xuất từ Godot macOS và từ Godot Linux **khác nhau ở mức byte**. Mặc định zunner
export bằng Godot macOS, còn job CDN (D) export bằng Godot Linux → md5 mọi `.scn` lệch
với manifest trên CDN → app coi như toàn bộ asset đã đổi và **tải lại từ đầu**
(showcase: ~144 MB).

`"export_in_docker": true` bắt zunner export bằng đúng binary mà job CDN dùng. Điều
kiện: runner Mac có sẵn image local `zunner-godot-ios-export:cdn` — thiếu thì zunner
báo thẳng, không chết âm thầm. Dựng image là việc của team build tool.

### Job CI

```yaml
build-godot-ios:
  stage: build-ios
  tags:
    - cocos_lib          # runner macOS, shell executor
  script:
    - zunner build-godot -p ios -cf dev_ios
  rules:
    - if: '$BUILD_PLATFORM == "ios"'
```

**Không có `image:`** — job chạy thẳng trên máy macOS. Ký và upload TestFlight do
runner lo.

---

# D. Đẩy pck lên CDN (tuỳ chọn)

```yaml
pack-godot:
  image:
    name: $ZUNNER_IMAGE
    pull_policy: always
  tags:
    - shared
  script:
    - zunner pack-godot -cf dev
```

Đọc `build/dev/`. Dùng khi muốn cập nhật nội dung game qua CDN mà không build lại app.

---

# Bẫy im lặng

Mấy lỗi này **build vẫn xanh**, chỉ hỏng lúc chạy. Đọc trước, đừng để mất buổi chiều.

### 1. Thiếu `plugins/<tên>=true` → Godot bỏ qua plugin, không báo gì

Có đưa plugin Android/iOS (Java/ObjC bridge) vào thì **phải** bật trong preset tương
ứng của `export_presets.cfg`:

```ini
plugins/GodotZpsPlatform=true
```

Thiếu dòng này: APK build xong, cài được, chạy được — chỉ là không có bridge. Gọi hàm
native thì im lặng không phản hồi.

### 2. `gradle_build/min_sdk` khi có plugin Java

Template Android của Godot mặc định `min_sdk` 24, AAR của ZPS yêu cầu 26 → manifest
merger fail. Bật plugin Java mà gặp lỗi merger thì đặt:

```ini
gradle_build/min_sdk="26"
```

### 3. `package/signed=false` → cài máy là nổ

APK không chữ ký. Build xanh, upload được, cài vào máy thì
`INSTALL_PARSE_FAILED_NO_CERTIFICATES`. Preset do editor Godot sinh ra luôn có
`package/signed=true`, nên lỗi này chỉ xảy ra với preset **viết tay**.

### 4. `tracker.app_name` lệch với portal (B, B2)

Game nhúng không khớp → app vẫn tải CDN như chưa nhúng. Không có thông báo lỗi nào.

### 5. `cdn.json.key` lệch với `encrypt_key_part` trên console (B/B2, game cocos)

Vào game là **đen màn hình**, giao diện portal vẫn bình thường. Game Godot nhúng không
dùng `key` — khoá của nó là biến CI `SCRIPT_AES256_ENCRYPTION_KEY`.

### 6. Quên commit `build/.gdignore`

`build/` chứa keystore ký app, `cdn.json`, `google-services.json`, icon launcher.
**Godot không có việc gì trong đó.**

Chỉ `pack-godot` (D) và build portal (B, B2) tự đặt `.gdignore` vào `build/` trước khi
export. **`build-godot` (A, C) thì không** — thiếu file này thì `config.json`,
`cdn.json`, `keystore_info.json` (chứa mật khẩu) bị đóng thẳng vào pck trong APK/IPA,
build vẫn xanh. Còn **Godot editor ở máy dev** thì quét `build/`, import mấy cái icon
Android thành texture rồi rải file `.import` vào đó, và đám rác ấy bị commit lên repo.

```bash
touch build/.gdignore && git add build/.gdignore
```

### 7. "compile C++ fails" thường KHÔNG phải lỗi C++

Build tool in câu này mỗi khi bước gradle trả exit code khác 0. Nhiều khi chẳng có file
cpp nào lỗi cả.

Cách đọc đúng: tìm ngược lên **trước** dòng đó. Hay gặp nhất là gradle wrapper không
tải nổi bản phân phối (`services.gradle.org` chuyển hướng sang GitHub, GitHub chập thì
cả build chết). Lỗi hạ tầng — chạy lại là xong, đừng đi sửa C++.

### 8. Env và image lệch nhau → portal lên, game Godot thì không (B, B2)

Build xanh, cài được, portal chạy bình thường — chỉ game Godot nhúng là không mở được,
hoặc portal coi nó như game thường rồi đi tải CDN.

Hai kiểu lệch, triệu chứng giống hệt nhau:

- **Env sai**: `environment` không phải `godot` → lấy bộ lib không có engine Godot.
- **Env đúng nhưng image sai (chỉ Android)**: config ghi `godot` mà `image:` vẫn là
  `zunner:zunner_test` / `latest` đời cũ. iOS không dính kiểu này vì env chọn image hộ.

Kiểm: `android.environment` (B) hoặc `environment` + `ios.environment` (B2), và
`ZUNNER_IMAGE` của job. Ở iOS, dòng `env: ... -> image zunner:...` đầu log cho biết env
thực sự đã dùng.

---

# Tra lỗi nhanh

| Triệu chứng | Nhìn vào đâu |
|---|---|
| `envcfg.py` không tồn tại | `ZUNNER_IMAGE` là tag đời cũ → đổi sang `zunner:zunner_<env>` |
| Chết ở bước gen project, than env lạ | env chưa khai phía cocos-console → báo team engine |
| `runner chua co image zunner:<env>` (B2) | image env đó chưa dựng trên runner Mac → báo team build tool |
| Game Godot nhúng không chạy, portal vẫn bình thường (B, B2) | env hoặc image lệch — xem Luật chung, bẫy 8 |
| `INSTALL_PARSE_FAILED_NO_CERTIFICATES` | `package/signed` trong `export_presets.cfg` |
| APK chạy nhưng không có bridge native | thiếu `plugins/<tên>=true` |
| Vào game đen màn hình (B/B2, game cocos) | `cdn.json.key` ⟷ `encrypt_key_part` trên portal console |
| App vẫn tải CDN dù đã nhúng (B) | `tracker.app_name` ⟷ `app_name` trên portal |
| manifest merger fail | `gradle_build/min_sdk="26"` |
| Build tool báo thiếu config | sai tên thư mục con dưới `build/`, hoặc truyền nhầm `-cf` |
| Repo tự mọc file `.import` trong `build/` | thiếu `build/.gdignore` — bẫy 6 |
| `PROJECT_CFG_NOT_FOUND` | zunner tự sinh `.cocos-project.json` khi thiếu; vẫn báo thì image zunner còn cũ |
| "compile C++ fails" | tìm NGƯỢC LÊN trước dòng đó — thường là gradle/mạng, bẫy 7 |
| `Chua config team_id` (B2) | thiếu `ios.team_id` |
| `FileNotFoundError ... version.json` (B, B2) | thiếu `version.json` cạnh `config.json` |
| `KeyError: '<tên key>'` rồi `gen project fails` | thiếu key bắt buộc — tra tên key trong Phụ lục |
| Ký app lỗi `errSecInteractionNotAllowed` / `-25308` (B2, C) | keychain runner Mac đang khoá → báo người quản runner |

# Trước khi báo lỗi cho team build tool

- [ ] Job Docker: `ZUNNER_IMAGE` = `zunner:zunner_<env>` khớp env trong config. Job iOS: **không** khai `image:`, tag `cocos_lib`
- [ ] Build portal: env đúng — Android `android.environment`, iOS **cả** `environment` lẫn `ios.environment`
- [ ] `export_presets.cfg` đã commit, tên preset khớp `config.json`
- [ ] `project.godot` có `config/use_hidden_project_data_directory=false`
- [ ] Config nằm dưới `build/<tên>/`, đã commit `build/.gdignore`
- [ ] B/B2: `tracker.app_name` khớp portal; có `version.json`, khối `social`; game cocos thì `cdn.json.key` khớp `encrypt_key_part`
- [ ] B/B2: đã khai `SCRIPT_AES256_ENCRYPTION_KEY`
- [ ] B2: có `version.json`, `ios.team_id`, `ios.bundle_name` (đã có trên App Store Connect)

Còn vướng thì gửi kèm **log job đầy đủ** và **nội dung `config.json`** (bỏ phần khoá bí
mật) — thiếu hai thứ đó thì không ai đoán được.

---

# Phụ lục — key trong `config.json` / `version.json` / `cdn.json`

Tra theo loại build. Key **không có trong bảng của loại build đó** thì hoặc build không
đọc, hoặc là key nội bộ của team build tool — **đừng khai**.

| Mức | Nghĩa |
|---|---|
| **Bắt buộc** | thiếu là build dừng (thường kèm `KeyError: '<key>'`) |
| **Bắt buộc ngầm** | thiếu build vẫn xanh, nhưng app hỏng |
| **Điều kiện** | bắt buộc khi rơi vào trường hợp ghi kèm |
| **Tuỳ chọn** | có mặc định |
| **Đừng khai** | khai vào là hỏng build |

**Luật chung:**

- JSON chuẩn, **không comment**. Bool ghi `true` / `false` — ở A/C chuỗi `"false"` bị
  hiểu là **bật**.
- A, C: key gõ sai chính tả bị **bỏ qua im lặng**. Giá trị chuỗi cấp ngoài cùng được
  thay biến môi trường, vd `"version_code": "$CI_PIPELINE_IID"`.
- B2: giá trị ghi vào Info.plist (`name`, `ios.bundle_name`, `ios.apple_app_id`,
  `social.*`, `tracker.*`) phải là **chuỗi**, không chứa `& < >`.
- `-cf` là đường dẫn **bên trong** `build/`, không ghi kèm `build/` (đúng: `-cf dev/x`).
- **Chạy B, B2, D ở máy local:** xong build, zunner chạy `git reset --hard` +
  `git clean -fdx` → **mất mọi thay đổi chưa commit**. Commit trước rồi hãy chạy.
- Đừng để bí mật trong `export_presets.cfg` / `config.json` của A, C: preset được gửi
  về Telegram, config được in ra log CI.

---

## Phụ lục A — `build-godot` Android

### `config.json` (JSON phẳng)

| Key | Mức | Mặc định | Ghi chú |
|---|---|---|---|
| `package_name` | **Bắt buộc** | — | applicationId. Đổi là ra app khác |
| `preset` | Tuỳ chọn | `"Android"` | khớp đúng chữ `name=` trong `export_presets.cfg` |
| `app_name` | Tuỳ chọn | `config/name` của `project.godot` | tên dưới icon |
| `version_name` | Tuỳ chọn | `"1.0"` | dòng lệnh là `--version-name`, **không** phải `-vn` |
| `version_code` | Điều kiện: phải tăng mỗi lần lên Play | `1` | số nguyên hoặc `"$CI_PIPELINE_IID"` |
| `country_code` | Tuỳ chọn | `"vn"` | chỉ là một đoạn trong tên file APK |
| `apk_name_tag` | Tuỳ chọn | `""` | hậu tố tên file. **Phải là chuỗi** — ghi số/null là job đỏ ở bước Telegram (sau khi APK đã lên repo) |
| `upload_google` | Tuỳ chọn | không upload | `"internal"` = đẩy AAB lên Play Internal (= cờ `-u internal`). Cần `GOOGLE_UPLOAD_API_KEY`; upload lỗi chỉ in WARN, job vẫn xanh |
| `use_asset_pack` | Tuỳ chọn | `false` | AAB > 200MB thì bật |
| `pck_name` | Tuỳ chọn | `"full"` | **đừng đổi** — lệch với CDN là app tải lại toàn bộ |
| `no_encrypt` | Tuỳ chọn | `false` | chỉ để debug. Không dùng cho bản phát hành |
| `version_script` | Tuỳ chọn | lấy theo CDN | nên để trống |
| `changelog` | Không đọc | — | Android không hiện trên Play Console |

### `cdn.json`

| Key | Mức | Ghi chú |
|---|---|---|
| `remote` | **Bắt buộc** (trừ khi có `sub_cdn`) | URL CDN nhúng vào APK. Phải **trùng từng ký tự** với `remote` của D (kể cả dấu `/` cuối). `%BRANCH%` được thay bằng tên nhánh khi chạy CI |
| `sub_cdn` | Tuỳ chọn | thay cho `remote`: URL thành `https://zps-assets-cdn.service.zingplay.com/<nhóm GitLab>/<sub_cdn>` |

### `version.json` — tuỳ chọn, **khuyên không tạo**

| Key | Mức | Mặc định | Ghi chú |
|---|---|---|---|
| `script_version` | Tuỳ chọn | version CDN hiện tại | ép version nội dung gói sẵn. Không tạo file thì APK tự khớp CDN mới nhất (chạy D trước A) |

### `keystore/keystore_info.json` — bắt buộc

| Key | Mức | Ghi chú |
|---|---|---|
| `alias` | **Bắt buộc** | alias khoá ký trong `build.keystore` |
| `store_pass` | **Bắt buộc** | dùng cho **cả** keystore lẫn alias |
| `alias_pass` | **Bắt buộc** (phải có mặt) | giá trị không được dùng → mật khẩu alias thật **phải trùng** `store_pass` |

### File khác

| File | Mức | Ghi chú |
|---|---|---|
| `build/<cf>/keystore/build.keystore` | **Bắt buộc** | đúng tên, đúng chỗ. `build/build.keystore` ở gốc **không** được A dùng |
| `build/.gdignore` | Bắt buộc ngầm | A không tự tạo — thiếu là config + mật khẩu keystore bị đóng vào pck |
| `project.godot` | **Bắt buộc** | `config/use_hidden_project_data_directory=false` |
| `export_presets.cfg` | **Bắt buộc** | zunner tự ghi package, version, keystore, cdn — team tự lo `package/signed=true`, `plugins/<tên>=true`, `gradle_build/min_sdk`, icon, permission |
| icons / google-services.json trong `build/<cf>/` | Không đọc | icon, Firebase của APK Godot thuần đặt trong project Godot |

Biến CI: `SCRIPT_AES256_ENCRYPTION_KEY` (64 ký tự hex, bắt buộc trừ khi `no_encrypt`),
`GOOGLE_UPLOAD_API_KEY` (khi upload Play).

---

## Phụ lục C — `build-godot -p ios`

### `config.json` (JSON phẳng)

| Key | Mức | Mặc định | Ghi chú |
|---|---|---|---|
| `bundle_id` | **Bắt buộc** | — | chỉ chữ, số, `.`, `-` (**không** có `_`). App ID phải đăng ký đúng team `team_index`, app đã tạo trên App Store Connect |
| `testflight` | Bắt buộc ngầm | `false` | `false` thì job **vẫn xanh** nhưng không có IPA |
| `team_index` | Tuỳ chọn (nên khai) | `0` | `0` = ZINGPLAY INTERNATIONAL (RSUB2XWLVS), `1` = ZINGPLAY VIETNAM (585265GD5N), `2` = Trung Nguyen (V39V4JP338) |
| `app_version` | Tuỳ chọn | `"1.0"` | **chuỗi**, tối đa 3 số. Phải cao hơn version Apple đã duyệt |
| `export_in_docker` | Điều kiện: game cập nhật nội dung qua CDN | `false` | xem mục C |
| `preset` | Tuỳ chọn | `"iOS"` | chỉ khai khi preset iOS tên khác |
| `changelog` | Tuỳ chọn | `""` | "What to Test" trên TestFlight. **Không** chứa `"`, `\`, `#{` |
| `pck_name` | Tuỳ chọn | `"full"` | **đừng đổi** |
| `version_script` | Tuỳ chọn | lấy theo CDN | chú ý tên: khác `script_version` của version.json |
| `build_version` | Không đọc | — | số build TestFlight luôn = bản mới nhất + 1 |
| `app_name` | Không đọc | — | tên dưới icon lấy từ `project.godot` → `application/config/name` |

### `cdn.json`

`remote` **bắt buộc** (hoặc `sub_cdn`) — như A. Game không dùng CDN **vẫn phải có**.

### `version.json` — tuỳ chọn, **khuyên không tạo**

Chỉ đọc `script_version`. `ios.version_code`, `message`… của B2 **không** có tác dụng ở
đây: version lấy từ `app_version`, ghi chú từ `changelog`.

### File khác

| File | Mức | Ghi chú |
|---|---|---|
| `project.godot` | **Bắt buộc** | `config/use_hidden_project_data_directory=false`; `application/config/name` = tên dưới icon |
| `export_presets.cfg` | **Bắt buộc** | preset iOS. Team tự lo icon, launch screen, `plugins/<tên>=true`, privacy, capabilities, `additional_plist_content` |
| `build/.gdignore` | Bắt buộc ngầm | C không tự tạo |
| `GoogleService-Info.plist` | Điều kiện: dùng plugin Firebase | đặt ở `res://ios/GoogleService-Info.plist` trong project Godot — **không** phải `build/<cf>/` |
| cert, provisioning, `.p8` | Không cần | runner tự lo theo `team_index` |

Biến CI: `SCRIPT_AES256_ENCRYPTION_KEY`.

---

## Phụ lục D — `pack-godot`

### `cdn.json`

| Key | Mức | Ghi chú |
|---|---|---|
| `remote` | **Bắt buộc** (trừ khi có `sub_cdn`) | `https://zps-assets-cdn.service.zingplay.com/<project_cdn>/<thư mục>` = CDN dev; URL khác = CDN live |
| `project_cdn` | Điều kiện: CDN dev, không dùng `sub_cdn` | phải **trùng** đoạn ngay sau domain trong `remote`. Thư mục phải được cấp quyền trước |
| `svn_folder` | Điều kiện: CDN live | thư mục SVN đích |
| `sub_cdn` | Tuỳ chọn | zunner tự tính `remote` + `project_cdn` (luôn ra CDN dev) |
| `godot.project_path` | **Bắt buộc** | thư mục chứa `project.godot`, thường `"."` |
| `godot.preset` | Tuỳ chọn | mặc định `"Android"`. Preset quyết định định dạng texture của pck |

### `version.json` — tuỳ chọn

| Key | Mức | Mặc định | Ghi chú |
|---|---|---|---|
| `script_version` | **Đừng khai** | tự tăng (lần đầu 1001) | khai cố định thì mọi lần pack cùng một số → app **không nhận** bản mới |
| `message` | Tuỳ chọn | `"upload from gitlab CICD"` | message commit. **Không** chứa `"` |

---

## Phụ lục B — portal Android (`zunner build -p android`)

### `config.json`

**Cấp ngoài cùng**

| Key | Mức | Mặc định | Ghi chú |
|---|---|---|---|
| `name` | **Bắt buộc** | — | tên dưới icon. Ký tự `' & <` phải escape kiểu Android (`\'`, `&amp;`, `&lt;`) |
| `country` | **Bắt buộc** | — | mã thị trường: chọn server tracker, content portal, danh sách game. Có content cho: ar br cl co es gl2 gl3 glcn glo id in kh la mea mm mx pe ph pk pt ru th tr tw us_mex vn |
| `environment` | Tuỳ chọn | `"release"` | dùng khi không khai `android.environment` |
| `is_landscape`, `is_sensor_landscape`, `asset_packs` | Không đọc | — | vỏ portal luôn màn hình dọc |

**`android.*`**

| Key | Mức | Mặc định | Ghi chú |
|---|---|---|---|
| `package_name` | **Bắt buộc** | — | applicationId. Có Firebase thì phải khớp client trong `google-services.json` |
| `environment` | Tuỳ chọn | `environment` ngoài → `"release"` | xem Luật chung. Game Godot: `"godot"` |
| `use_fcm` | Tuỳ chọn | `false` | push FCM. Cần `google-services.json` |
| `use_crashlytics` | Tuỳ chọn | `false` | Crashlytics + Analytics + Performance. Cần `google-services.json` |
| `use_firebase_analytics` | Tuỳ chọn | `false` | giống `use_crashlytics` |
| `admob_app_id` | Tuỳ chọn | — | có key là bật AdMob. Không dùng thì **xoá hẳn key**, đừng để `""` |
| `sentry_dsn` | Tuỳ chọn | — | báo lỗi native về Sentry |
| `uxcam_app_key` | Tuỳ chọn | — | UXCam |
| `google_license_key` | Tuỳ chọn | `""` | public key Google Play cho IAP |
| `permissions` | Tuỳ chọn | — | list chuỗi, mỗi phần tử thêm một `<uses-permission>` |
| `extra_data` | Tuỳ chọn | — | `{"tên": "giá trị"}` → `<meta-data>`. Giá trị **phải là chuỗi** |
| `deeplink` | Tuỳ chọn | — | `{"scheme": "...", "host": "..."}` — đủ cả hai |
| `use_image_picker` | Tuỳ chọn | `false` | chọn ảnh từ thư viện |
| `not_use_voice_message` | Tuỳ chọn | `false` | `true` = bỏ tin nhắn thoại |
| `use_voicevideo_sdk` | Tuỳ chọn | `false` | gọi thoại/video. Portal `vn` luôn bật |
| `is_external_source` | Tuỳ chọn | `false` | thêm meta `isExternalSource` |
| `app_abi` | Không đọc | — | luôn chỉ `arm64-v8a` |
| `use_zoom` | **Đừng khai** | — | bật là gradle không build được |

**`tracker.*`**

| Key | Mức | Mặc định | Ghi chú |
|---|---|---|---|
| `app_name` | **Bắt buộc** | — | **= `app_name` của game trên portal console**. Không được chứa `ZPPortal` |
| `partner` | Tuỳ chọn | `"GSN"` | nguồn cài / đối tác |
| `appsflyer_key` | Tuỳ chọn (cần nếu đo UA) | — | bật AppsFlyer |
| `mytracker_key` | Tuỳ chọn | — | MyTracker (thị trường Nga) |
| `version_mode` | Tuỳ chọn | — | meta `GSNTrackerVersionMode` |

**`portal.*`** — có khối `portal` (kể cả `{}`) mới là build vỏ portal

| Key | Mức | Mặc định | Ghi chú |
|---|---|---|---|
| `portal_dev` | Tuỳ chọn — **build dev nhớ đặt `true`** | `false` = **RELEASE** | dev: content + danh sách game dev, chỉ upload APK. release: production, upload cả AAB |
| `embedded_games` | Tuỳ chọn | `[]` | `app_name` các game **cocos** khác nhúng thêm. Id không tồn tại bị bỏ qua im lặng |
| `use_game_asset_pack` | Tuỳ chọn | `false` | mỗi game nhúng thành một Play Asset Pack (chỉ AAB) |
| `other_games_asset_pack` | Tuỳ chọn | — | `{"enable": true, "games": [], "include": [], "exclude": []}` — có object thì `enable` bắt buộc |
| `game_id` | Không đọc | — | game id thật lấy từ `tracker.app_name` |

**`godot.*`** — chỉ có tác dụng khi có **kèm** khối `portal`

| Key | Mức | Mặc định | Ghi chú |
|---|---|---|---|
| `project_path` | **Bắt buộc** (khi có khối `godot`) | — | thư mục chứa `project.godot`, thường `"."` |
| `preset` | Tuỳ chọn | `"Android"` | preset export pck |
| `cdn_base_url` | Tuỳ chọn | `remote` của cdn.json | khai khi `remote` có `%BRANCH%` hoặc pck host ở CDN khác |

**`social.*`**

| Key | Mức | Ghi chú |
|---|---|---|
| `facebook.id` | **Bắt buộc** | Facebook App ID (chuỗi). Dùng ID thật |
| `facebook.token` | **Bắt buộc** | Facebook client token. Android đọc `token`, **không** đọc `client_token` |
| `vk.app_id` / `okru.app_id` + `okru.app_key` / `line.id` | Tuỳ chọn | khai khối nào thì đủ key khối đó |
| `google` | Không đọc | chỉ iOS đọc |

**Không dùng cho game Godot:** `paymentLib`, `ztest` (chỉ game cocos JS). `ios.*`,
`show_fps`, `orientation`: Android bỏ qua.

### `version.json` — **file bắt buộc phải có**

| Key | Mức | Ghi chú |
|---|---|---|
| `android.version_code` | Điều kiện: khi không truyền `-vc` | số nguyên, Play yêu cầu tăng dần |
| `android.version_name` | Điều kiện: khi không truyền `-vn` | versionName |
| `script_version` | Tuỳ chọn — khuyên để trống | mặc định tự lấy theo CDN rồi +1 |

### `cdn.json`

| Key | Mức | Ghi chú |
|---|---|---|
| `remote` | **Bắt buộc** | URL CDN của game. Game Godot: chỉ cần key này |
| `sub_cdn` | Tuỳ chọn | như A |

Chỉ khi game nhúng là **cocos** (không có khối `godot`):

| Key | Mức | Ghi chú |
|---|---|---|
| `assets` | **Bắt buộc** | `[{"from": "...", "to": "...", "include": [regex], "exclude": [regex]}]`. `from`, `to` bắt buộc trong từng phần tử (`to` có thể `""`). `from` không tồn tại chỉ WARN, APK thiếu file |
| `key` | **Bắt buộc** | 4 chuỗi hex `"0x..."` — khớp `encrypt_key_part` trên portal console |
| `use_compress`, `compile_to_jsc`, `pack_js` | Tuỳ chọn (`false`) | nén / biên dịch .jsc / gộp js |
| `ignore` | Tuỳ chọn | regex file **không** mã hoá |
| `ignore_in_listing` | Tuỳ chọn | regex file bỏ khỏi APK, app tải sau từ CDN (tên `exclude_in_listing` **không** tồn tại) |
| `groups` | Tuỳ chọn | `[{"name": "...", "path": "regex"}]` chia nhóm tải |
| `force_versions` | Tuỳ chọn | ép cập nhật; **không được là `[]`** |
| `old_remote`, `new_remote_url` | Tuỳ chọn | dùng khi đổi CDN |
| `sentry_dsn` | Tuỳ chọn | Sentry phía JS |
| `enable_automation_test` | Tuỳ chọn | chèn script QC (game cocos, CDN dev) |

### File khác

| File | Mức | Ghi chú |
|---|---|---|
| `build.keystore` + `keystore_info.json` | **Bắt buộc** | tìm ở `build/<cf>/` trước, không có thì ở `build/`. Hai file **cùng thư mục** |
| `icons/android/48.png 72.png 96.png 144.png 192.png` | **Bắt buộc** | thiếu file nào là gen chết. `36.png` không dùng |
| `icons/android/background.png` + `foreground.png` | Tuỳ chọn | có đủ cả hai thì có adaptive icon |
| `google-services.json` | Điều kiện: bật `use_fcm` / `use_crashlytics` / `use_firebase_analytics` / `admob_app_id` | phải chứa client đúng `android.package_name` |
| `package.json`, `ovr_config.json` | **Đừng sửa** | zunner tự sinh, ghi đè mỗi lần build |
| `frameworks/runtime-src/proj.android-custom/` | Tuỳ chọn — cẩn thận | **có thư mục này thì phần Android của vỏ portal bị bỏ qua** |
| `.cocos-project.json` | Không cần | zunner tự sinh khi có khối `godot` |

Biến CI: `SCRIPT_AES256_ENCRYPTION_KEY` (khi có khối `godot`), `GOOGLE_UPLOAD_API_KEY`
(khi `-u internal`).

---

## Phụ lục B2 — portal iOS (`zunner build -p ios`)

### `config.json`

**Cấp ngoài cùng**

| Key | Mức | Mặc định | Ghi chú |
|---|---|---|---|
| `name` | **Bắt buộc** | — | tên dưới icon. Không dùng `& < >` |
| `short_name` | Tuỳ chọn | = `name` | `CFBundleName` |
| `name_vi` | Tuỳ chọn | — | tên dưới icon khi máy để tiếng Việt |
| `country` | **Bắt buộc** | — | như B |
| `environment` | **Nên khai cùng `ios.environment`** | `"release"` | quyết định cả lib lẫn image — xem Luật chung |
| `show_fps` | Tuỳ chọn | `false` | tắt cho bản người dùng |
| `cdn_portal_mode` | Tuỳ chọn | — | config iOS portal + Godot đang chạy thật đặt `"godot"` |
| `is_bco_game` | Tuỳ chọn | `false` | `true` thì cần `bg.png` cạnh config |
| `orientation`, `is_landscape`, `asset_packs`, `android.*` | Không đọc | — | |

**`ios.*`**

| Key | Mức | Mặc định | Ghi chú |
|---|---|---|---|
| `bundle_name` | **Bắt buộc** | — | bundle id. App phải có sẵn trên App Store Connect của team `team_id` |
| `team_id` | **Bắt buộc** | — | **chỉ số** `"0"` / `"1"` / `"2"`, không phải Team ID Apple |
| `environment` | **Nên khai** | `environment` ngoài → `"release"` | game Godot: `"godot"` |
| `use_crashlytics` | Bắt buộc ngầm: bật ít nhất 1 cờ Firebase | `false` | cần `GoogleService-Info.plist` |
| `use_fcm` | Tuỳ chọn | `false` | bật **cùng** bộ Firebase với `use_crashlytics` |
| `use_firebase_analytics` | Tuỳ chọn | `false` | thêm Firebase Analytics |
| `apple_app_id` | Điều kiện: khi có `tracker.appsflyer_key` | — | Apple ID dạng số, **trong ngoặc kép** |
| `localize` | Tuỳ chọn | `{}` | `{"th": "...", "zh-Hans": "..."}` — tên dưới icon theo ngôn ngữ máy |
| `ios_code_folder` | Tuỳ chọn | zunner tự xử lý | không cần khai |
| `ads` | Không đọc | — | bản iOS hiện tại chưa có quảng cáo |

**`tracker.*`**

| Key | Mức | Mặc định | Ghi chú |
|---|---|---|---|
| `app_name` | **Bắt buộc** | — | như B |
| `partner` | Tuỳ chọn | `"GSN"` | như B |
| `appsflyer_key` | Tuỳ chọn | — | bật AppsFlyer + popup xin quyền theo dõi (ATT). Kèm `ios.apple_app_id` |
| `version_mode` | Tuỳ chọn | `"release"` | `"beta"` = đánh dấu bản mới trên tracker |
| `sentry_dsn` | **Đừng khai** | — | iOS chưa có Sentry native → gen chết. Muốn Sentry phía JS thì dùng `cdn.json` |

**`portal.*`** — như B. `embedded_games` chỉ nhận game **cocos**, đưa id game Godot vào
là build chết.

**`godot.*`** — như B, trừ `preset`: mặc định `"Android"` nên **phải ghi `"iOS"`**.

**`social.*`** — **bắt buộc cả khối**

| Key | Mức | Ghi chú |
|---|---|---|
| `facebook.id` | **Bắt buộc** | Facebook App ID, **chuỗi** |
| `facebook.client_token` | **Bắt buộc** | (tên cũ `facebook.token` vẫn nhận) |
| `google.ios_url_scheme` | **Bắt buộc** | REVERSED_CLIENT_ID, vd `com.googleusercontent.apps.xxx` |
| `google.ios_client_id` | **Bắt buộc** | `xxx.apps.googleusercontent.com` |

### `version.json` — **file bắt buộc phải có**

| Key | Mức | Ghi chú |
|---|---|---|
| `ios.version_code` | **Bắt buộc** | số nguyên. Không quyết định số build TestFlight nhưng phải có |
| `ios.version_name` | Điều kiện: khi không truyền `-vn` | tối đa 3 số |
| `message` | Tuỳ chọn | ghi chú TestFlight. **Không** chứa `"` hoặc `#{` |

### `cdn.json`

Như B: game Godot chỉ cần `remote`. Game cocos mới cần `assets` + `key`.

### File khác

| File | Mức | Ghi chú |
|---|---|---|
| `GoogleService-Info.plist` | **Bắt buộc** (vì phải bật Firebase) | `BUNDLE_ID` trong file khớp `ios.bundle_name` |
| `icons/ios/` 13 file | **Bắt buộc** | `20 29 40 58 60 76 80 87 120 152 167 180 1024 .png`, đúng kích thước, `1024.png` không alpha |
| `bg.png` | Điều kiện: `is_bco_game: true` | |
| `package.json`, `ovr_config.json` | **Đừng sửa** | zunner tự sinh |
| `frameworks/runtime-src/proj.ios-custom/` | Tuỳ chọn | file đè thêm lên project Xcode |
| keystore, `google-services.json`, `icons/android/` | Không đọc | của Android |

Biến CI: `SCRIPT_AES256_ENCRYPTION_KEY` (khi có khối `godot`).
