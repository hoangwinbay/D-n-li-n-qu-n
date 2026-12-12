# Dự án Liên Quân — Hệ Thống Mod & Phân Phối Độc Lập

Cấu trúc dự án trong `D:\Dự án Liên Quân\`:

```text
├── api-server/          # FastAPI Auth & Key Server (HMAC + Device Binding + 2-Step Get Key)
├── web-hub/             # Bio-link Hub & Trang Get Key
├── client-android/
│   ├── java-loader/     # LoaderInit, AuthClient, AuthDialog, KeyStorage
│   ├── native-so/       # C++17 (IL2CPP dynamic resolver, Dobby hooks, ImGui 3-tab / Lite mode)
│   └── repack-scripts/  # extract_xapk.py, build_java.py, repack_apk.py
├── tools/               # APKEditor.jar, Il2CppDumper, 7zr.exe, vortex_debug.jks
└── build/
    ├── base_extract/    # Kết quả giải nén XAPK arm64-v8a
    ├── base-merged.apk  # APK hợp nhất từ XAPK (APKEditor)
    └── re/              # libil2cpp.so & global-metadata.dat từ MuMu
```

## 1. Chạy Auth Server & Web Hub
```powershell
cd "D:\Dự án Liên Quân\api-server"
python -m unittest discover -s tests -v
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Mở `D:\Dự án Liên Quân\web-hub\index.html` (hoặc serve qua `python -m http.server 8080` trong `web-hub/`).

## 2. Biên dịch Java Loader -> `classes.dex`
```powershell
python "D:\Dự án Liên Quân\client-android\repack-scripts\build_java.py" --android-jar "<path-to-android.jar>"
```

## 3. Biên dịch Native `.so` (`arm64-v8a`, cần Android NDK + Dobby + ImGui)
```powershell
cmake -S "D:\Dự án Liên Quân\client-android\native-so" -B "D:\Dự án Liên Quân\build\native_arm64" `
  -DCMAKE_TOOLCHAIN_FILE="<NDK>\build\cmake\android.toolchain.cmake" `
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-21 -DVORTEX_LITE_NO_MENU=OFF
cmake --build "D:\Dự án Liên Quân\build\native_arm64" -j
```

## 4. Đóng gói & Ký APK
```powershell
python "D:\Dự án Liên Quân\client-android\repack-scripts\repack_apk.py" `
  --base "D:\Dự án Liên Quân\build\base-merged.apk" `
  --out "D:\Dự án Liên Quân\build\DuAnLienQuan_1.64.1.14_arm64.apk" `
  --dex "D:\Dự án Liên Quân\build\dex_out\classes.dex" `
  --so "D:\Dự án Liên Quân\build\native_arm64\libvortexcore.so"
```
