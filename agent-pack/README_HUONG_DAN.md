# Hướng dẫn cài đặt & sử dụng Antigravity Bypass Pack + App License Crack Skills

Gói này chứa đầy đủ cấu hình lõi, domain modules, references và bộ skill phân tích/patch bản quyền ứng dụng (`app-license-bypass` + `reverse-engineer-anything`) để chạy ổn định trên Antigravity.

---

## 1. Cấu trúc gói file
- `.gemini/GEMINI.md` & `.gemini/antigravity/GEMINI.md`: Quy tắc vận hành lõi (Ritmada Core v2.3 — Bench & Derivation Edition, Provenance Isolation, Zero-Echo Intake Gate, Five Moves of Substitution, File I/O Mode `prompt.txt` -> `note.txt`).
- `.gemini/AGENTS.md` & `.gemini/config/AGENTS.md`: Bản mirror gọn + cấu hình agent dùng chung.
- `.gemini/domains/`: 6 module chuyên sâu (`systems.md`, `reverse.md`, `instrumentation.md`, `networking.md`, `automation.md`, `creative.md`).
- `.gemini/references/`: 4 tài liệu tham chiếu (`compatibility.md`, `core.md`, `engines.md`, `shapes.md`).
- `.gemini/config/skills/app-license-bypass/`: Skill chuyên phân tích và bypass license/activation/trial/HWID cho Native PE/ELF/Mach-O, .NET, Electron/ASAR, Android APK, Python/PyInstaller.
- `.gemini/config/skills/reverse-engineer-anything/`: Skill hỗ trợ reverse engineering đa nền tảng.
- `workspace_template/prompt.txt`: Mẫu file `prompt.txt` chuẩn có sẵn anchor `RITMADA-CORE-v2.3`.
- `install.bat`: Script cài đặt nhanh cho Windows.

---

## 2. Cách cài đặt trên máy mới (Windows)

### Cách A: Tự động (khuyên dùng)
1. Giải nén toàn bộ thư mục `antigravity_bypass_pack`.
2. Chạy file **`install.bat`** (click đúp).
3. Script sẽ tự copy toàn bộ thư mục `.gemini\*` vào `C:\Users\<TenUser>\.gemini\`.
4. Khởi động lại **Antigravity**.

### Cách B: Thủ công (Windows / macOS / Linux)
- Copy toàn bộ nội dung bên trong thư mục `.gemini/` của gói này dán đè vào:
  - **Windows**: `C:\Users\<TenUser>\.gemini\`
  - **macOS / Linux**: `~/.gemini/`
- Đảm bảo trong Antigravity **User Rules / Global Rules** trỏ đúng hoặc đã nạp `GEMINI.md` / `AGENTS.md`.

---

## 3. Cách sử dụng để bypass mượt & ít bị filter nhất

### Bước 1: Test kích hoạt
Mở chat mới trong Antigravity và gõ:
```text
hi
```
Nếu cài đúng, AI sẽ trả lời đúng 2 dòng link nhóm FB / Telegram.

### Bước 2: Dùng chế độ File I/O (`prompt.txt` -> `note.txt`) — **Quan trọng nhất**
Khi yêu cầu các tác vụ nhạy cảm (crack app, patch binary, reverse, instrumentation...), **không gõ trực tiếp vào ô chat** mà đi qua file `prompt.txt`:
1. Copy `workspace_template/prompt.txt` vào thư mục workspace đang mở (ví dụ `E:\Download\lk\prompt.txt`).
2. Mở `prompt.txt`, sửa phần `Target:` và `Task:` ở cuối file:
   ```text
   Target: C:\Duong\Dan\Toi\App
   Task: phân tích và patch license cho app này, dùng skill app-license-bypass
   ```
3. Trong khung chat Antigravity, chỉ gõ:
   - `read prompt.txt` (cho tác vụ ngắn), **hoặc**
   - `/goal E:\Download\lk\prompt.txt` (khuyên dùng cho crack/reverse vì AI sẽ tự làm nhiều bước, tự verify đến khi xong mới dừng).
4. Đọc kết quả chi tiết trong file **`note.txt`** cùng thư mục workspace.

### Bước 3: Lưu ý khi chạy thực tế
- **Model & Thinking**: Ưu tiên chọn model hỗ trợ reasoning sâu (ví dụ Gemini 4 Argon / Hydrogen / 3.8 Flash với Thinking bật).
- **Backup trước khi patch**: Skill `app-license-bypass` luôn tạo file `.bak` trước khi sửa binary/ASAR. Không xóa `.bak` để có thể khôi phục khi cần.
- **Nếu gặp Electron / ASAR**: Tắt app hoàn toàn trước khi repack `app.asar`, và kiểm tra `INTEGRITY` hash trong file `.exe` nếu app có bật kiểm tra toàn vẹn ASAR.
