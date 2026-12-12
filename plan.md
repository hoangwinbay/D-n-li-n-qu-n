# KẾ HOẠCH XÂY DỰNG HỆ THỐNG MOD & PHÂN PHỐI LIÊN QUÂN MOBILE (iOS & ANDROID)

Tài liệu này tổng hợp kết quả phân tích từ **Video hệ thống (`16nKh38dR6M`)** và **APK Mod thực tế (`D:\Dự án Liên Quân\androidfreev5.apk`)** để làm bản thiết kế kỹ thuật xây dựng hệ thống tương đương.

---

## PHẦN 1: KẾT QUẢ PHÂN TÍCH KỸ THUẬT `androidfreev5.apk`

Qua kiểm tra trực tiếp cấu trúc ZIP, `classes*.dex` và thư viện native `libMyLibName.so` trong `androidfreev5.apk`:

### 1.1. Cơ chế Bypass Chữ ký & Đóng gói APK
- **`classes6.dex`**: Sử dụng **`ApkSignatureKillerEx`** (`L-JINBIN/ApkSignatureKillerEx`) kết hợp **`HiddenApiBypass`** (`setHiddenApiExemptions`) để hook `PackageManager` ở tầng Java, giúp APK đã sửa chữ ký (`META-INF/ANDROIDF.RSA`) vượt qua kiểm tra chữ ký gốc của `com.garena.game.kgvn` mà không cần root.
- **`classes5.dex` & `classes7.dex`**: Đóng vai trò loader khởi chạy mod (`com.android.support.Launcher`, `Main`, `Menu`) song song với `com.garena.game.kgtw.NGameApplication`.

### 1.2. Hệ thống Auth, Maintenance & Menu Java (`classes7.dex`)
- **Kiểm tra trạng thái / Bảo trì:** Gọi HTTP tới `status.php` kèm `app_id=map-sang-v5-20261113&package=...`.
- **Xác thực Key:** Gọi `auth-login-java.php` (trên iOS dùng `APIServer` / `authexi.app` kèm Cloudflare Turnstile + vượt link 2 chặng `layma.net`).
- **Lưu trữ Key cục bộ:** Dùng `AndroidKeyStore` (có fallback sang lưu trữ mã hóa riêng của app nếu thiết bị lỗi Keystore).
- **Menu UI:** Kết hợp Java Floating Menu (`Menu.java`, `MenuBitmapDecoder` giải mã icon PNG nhúng sẵn) + WebView/HTML (`__menuTrackClickHandler`) + trình phát nhạc SoundCloud nhúng (`w.soundcloud.com/player/api.js`).

### 1.3. Core Native C++ (`lib/arm64-v8a/libMyLibName.so` — 1.77 MB)
- **Hook Engine:** Tích hợp **Dobby** (`DobbyHook`, `DobbySymbolResolver`, `DobbyDestroy`).
- **IL2CPP Resolver động:** Đọc trực tiếp `/libil2cpp.so` và `/storage/emulated/0/Android/data/<package>/files/il2cpp/Metadata/global-metadata.dat` (hỗ trợ đa server `kgvn`, `kgtw`, `kgvo`) để tự động tìm địa chỉ class/method theo tên thay vì hardcode offset chết.
- **Đồ họa Overlay:** **ImGui** trên **OpenGL ES 3** (`libEGL.so`, `libGLESv3.so`) để vẽ tia Aim (`[LQ-AIM] ray renderer`) và HUD.
- **Các Class & Method IL2CPP mục tiêu đã xác định:**
  - **Entity / Map:** `Kyrios.Actor`, `LGameActorMgr` (`UpdateLogic`), `LActorRoot`, `ActorLinker`, `LVActorLinker`, `ActorManager`, `AllActorList`, `HeroActors`, `BulletActors`, `GetHostPlayerActorRoot`, `ActorCamp`, `ActorType`.
  - **Skill / Ulti / Aim / Auto:** `LSkillComponent`, `CSkillButtonManager`, `BaseSkill`, `BuffSkill`, `GetSkillSlot`, `GetCurSkillSlotType`, `GetEquipActiveSkillCD`, `GetSkillLevel`, `GetSkillAttackRange`, `GetSkillAttackGuideRange`, `CanRequestSkill`, `ReadyUseSkill`, `CancelUseSkill`, `GetUseSkillDirection`, `GetUseSkillPosition`, `IsEnableSkillSlot`.
  - **Skin & Nút bấm:** `SkinResourceHelper`, `GetHeroSkinId`, `GetHeroWearSkinId`, `GetActorSkinID`, `IsHaveHeroSkin`, `IsCanUseSkin`, `HeroSkinOverwrite`, `HeroSelect_OnSkinSelect`, `OnClickSelectHeroSkin`, `PersonalButtonID`, `usingSoldierSkinID`.
  - **Lua Hook (`libxlua.so`):** Chèn script Lua đọc/can thiệp dữ liệu hiển thị rank (`system.GetGradeDataByShowGrade`, `ladder.curSeasonShowId`, `role.m_rankShowGrade`).

---

## PHẦN 2: KIẾN TRÚC TỔNG THỂ HỆ THỐNG CẦN XÂY DỰNG

Hệ thống gồm **5 thành phần độc lập** liên kết với nhau:

1. **Client Mod Android (`.so` + `.dex` Loader):**
   - `ApkSignatureKillerEx` + `HiddenApiBypass` để chạy không cần root.
   - Native `.so` (C++ + Dobby + IL2CppResolver + ImGui GLES3).
   - Java Floating Menu / ImGui Menu (hỗ trợ 2 chế độ: Có Menu & Không Menu).
2. **Client Mod iOS (`.dylib` + Repack `.ipa`):**
   - `Dobby` / `ElleKit` + `IL2CppResolver` (trên `UnityFramework`).
   - ImGui Metal backend + cử chỉ **3 ngón tay chạm 2 lần** ẩn/hiện menu.
   - Đóng gói dưới dạng app TestFlight (`testflight.apple.com`, giới hạn 90 ngày/build, 10.000 tester) + bản `.ipa` dự phòng cho AltStore/ESign.
   - Lưu ý: Trên iOS repack chỉ giữ được login Garena & Facebook (Apple/Google Sign-In lỗi do lệch Bundle ID/Entitlements).
3. **Auth Server (`APIServer`):**
   - Backend (FastAPI hoặc Go) + PostgreSQL + Redis.
   - API: `status` (kiểm tra bảo trì/version), `auth-login` (xác thực key + bind UDID/AndroidID + trả config/feature flags mã hóa AES-GCM), `get-key` (tạo session vượt link), cronjob **00:00 hằng ngày** xóa key free cũ.
   - Bảo mật: HTTPS + SSL Pinning + HMAC anti-replay.
4. **Phễu Get Key & Thanh toán:**
   - Tích hợp **Cloudflare Turnstile** chống bot -> chuyển qua dịch vụ rút gọn link 2 chặng (`layma.net` / `link4m`) -> cấp key theo ngày (`PREFIX-day-xxxx`).
   - Cổng mua key VIP tự động qua VietQR/SePay webhook (bỏ qua vượt link).
5. **Web Hub & Điều phối:**
   - Trang Bio-Link trung tâm chứa link tải iOS (Có Menu / Không Menu), Android APK, link Get Key, video hướng dẫn cài đặt, kênh hỗ trợ Zalo/Telegram.

---

## PHẦN 3: CẤU TRÚC THƯ MỤC DỰ ÁN

```text
D:\Dự án Liên Quân\
├── plan.md                      # Tài liệu kế hoạch tổng thể này
├── client-android/              # Mod Android
│   ├── native-so/               # C++ (Dobby, IL2CppResolver, ImGui OpenGL3, Features)
│   ├── java-loader/             # Launcher, Menu UI, Auth Client, AndroidKeyStore
│   └── repack-scripts/          # ApkSignatureKillerEx + apksigner + inject classes.dex
├── client-ios/                  # Mod iOS
│   ├── dylib/                   # C++ / ObjC++ (Dobby, Metal ImGui, 3-finger gesture)
│   └── ipa-scripts/             # insert_dylib / optool + zsign + TestFlight packaging
├── api-server/                  # Backend APIServer (FastAPI/Go + Postgres + Redis)
│   ├── routes/                  # /status, /auth/verify, /key/init, /key/callback, /admin
│   ├── services/                # Turnstile, Link-shortener, AES-GCM/HMAC, Cron 00:00
│   └── admin-panel/             # Quản lý Key, UDID, Version, Maintenance
└── web-hub/                     # Bio-link landing page, trang tải & trang Get Key
```

---

## PHẦN 4: LỘ TRÌNH THỰC HIỆN CHI TIẾT (4 TUẦN)

| Giai đoạn | Thời gian | Công việc cụ thể | Đầu ra (Deliverable) |
|---|---|---|---|
| **Giai đoạn 1: Chuẩn bị & RE Base Game** | Tuần 1 | Tải APK gốc mới nhất (`com.garena.game.kgvn` **v1.64.1.14**), trích xuất `libil2cpp.so` / `libResources.so` & `global-metadata.dat`, dùng `Il2CppDumper` kiểm chứng lại toàn bộ class (`LGameActorMgr`, `LSkillComponent`, `SkinResourceHelper`...). | `dump.cs`, bảng mapping symbol/offset cho bản v1.64.1.14 |
| **Giai đoạn 2: Backend `APIServer` & Web Hub** | Tuần 2 | Code `APIServer` (verify key, bind UDID, AES-GCM), tích hợp Cloudflare Turnstile + 2-step link shortener, cronjob reset key 00:00, dựng Web Hub tải app & trang Get Key. | Backend API chạy live, Web Hub & Admin Panel |
| **Giai đoạn 3: Core Native & Menu UI** | Tuần 3 | Code `IL2CppResolver` + Dobby hooks (MapHack, Ulti/Skill CD HUD, Camera slider, Auto Bộc Phá/Băng Sương/Trừng Trị, Aimbot ray, Mod Full Skin/Nút bấm, Đổi tên/Lưu config), làm Auth modal & 2 biến thể Có Menu / Không Menu. | `libMyLibName.so` (Android) & `.dylib` (iOS) hoàn chỉnh |
| **Giai đoạn 4: Đóng gói, Bypass & Phát hành** | Tuần 4 | Tích hợp `ApkSignatureKillerEx` + `HiddenApiBypass` vào APK gốc v1.64.1.14, ký APK; repack IPA + setup TestFlight/IPA dự phòng; test login Garena/FB & test thực chiến. | File APK mod & IPA mod chạy ổn định trên thiết bị thật |
