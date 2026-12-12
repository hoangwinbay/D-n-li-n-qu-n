import os
import shutil
import subprocess
import tempfile
import zipfile

ROOT = r"D:\Dự án Liên Quân"
BASE_APK = os.path.join(ROOT, "androidfreev5.apk")
JAVA_SRC = os.path.join(ROOT, "build", "mod_v5_work", "java_src")
DEX_OUT = os.path.join(ROOT, "build", "mod_v5_work", "dex_out", "classes7.dex")
OUT_APK = os.path.join(ROOT, "build", "LienQuan_CleanMod.apk")
ANDROID_JAR = os.path.join(ROOT, "tools", "android-34", "android-34", "android.jar")
BUILD_TOOLS = r"D:\AndroidSDK\build-tools\34.0.0"
KEYSTORE = os.path.join(ROOT, "tools", "vortex_debug.jks")
STOREPASS = "vortex123"
ALIAS = "vortex"


def compile_dex() -> str:
    os.makedirs(os.path.dirname(DEX_OUT), exist_ok=True)
    java_files = []
    for r, _, files in os.walk(JAVA_SRC):
        for fn in files:
            if fn.endswith(".java"):
                java_files.append(os.path.relpath(os.path.join(r, fn), JAVA_SRC))
    with tempfile.TemporaryDirectory() as tmp:
        tmp_src = os.path.join(tmp, "src")
        classes_dir = os.path.join(tmp, "classes")
        dex_tmp = os.path.join(tmp, "dex")
        tmp_jar = os.path.join(tmp, "android.jar")
        shutil.copytree(JAVA_SRC, tmp_src)
        shutil.copy2(ANDROID_JAR, tmp_jar)
        os.makedirs(classes_dir, exist_ok=True)
        os.makedirs(dex_tmp, exist_ok=True)

        # Compile-only stub for NGameApplication
        stub_dir = os.path.join(tmp_src, "com", "garena", "game", "kgtw")
        os.makedirs(stub_dir, exist_ok=True)
        stub_rel = os.path.join("com", "garena", "game", "kgtw", "NGameApplication.java")
        with open(os.path.join(tmp_src, stub_rel), "w", encoding="utf-8") as sf:
            sf.write(
                "package com.garena.game.kgtw;\n"
                "import android.app.Application;\n"
                "public class NGameApplication extends Application {}\n"
            )
        java_files.append(stub_rel)

        subprocess.check_call(
            ["javac", "--release", "11", "-g:none", "-encoding", "UTF-8", "-cp", tmp_jar, "-d", classes_dir, *java_files],
            cwd=tmp_src,
        )
        class_files = []
        for r, _, files in os.walk(classes_dir):
            for fn in files:
                if fn.endswith(".class"):
                    rel = os.path.relpath(os.path.join(r, fn), classes_dir)
                    if rel.replace("\\", "/") == "com/garena/game/kgtw/NGameApplication.class":
                        continue
                    class_files.append(rel)

        subprocess.check_call(
            [
                os.path.join(BUILD_TOOLS, "d8.bat"),
                "--release",
                "--min-api", "21",
                "--lib", tmp_jar,
                "--output", dex_tmp,
                *class_files,
            ],
            cwd=classes_dir,
        )
        shutil.copy2(os.path.join(dex_tmp, "classes.dex"), DEX_OUT)
    print(f"[OK] Compiled clean classes7.dex ({os.path.getsize(DEX_OUT)} bytes)")
    return DEX_OUT


def patch_arsc_label(arsc_bytes: bytes, old_label: str, new_label: str) -> bytes:
    old_utf8 = old_label.encode("utf-8")
    new_utf8 = new_label.encode("utf-8")
    assert len(new_utf8) <= len(old_utf8), "new_label UTF-8 must be <= old_label UTF-8"
    # In Android ResStringPool UTF-8 format: [utf16_len (1 byte if <128)][utf8_len (1 byte if <128)][utf8_bytes][0x00]
    old_entry = bytes([len(old_label), len(old_utf8)]) + old_utf8 + b"\x00"
    idx = arsc_bytes.find(old_entry)
    if idx == -1:
        print("[WARN] Exact ResStringPool UTF-8 header not found; leaving resources.arsc unchanged")
        return arsc_bytes
    pad = len(old_utf8) - len(new_utf8)
    new_entry = bytes([len(new_label), len(new_utf8)]) + new_utf8 + b"\x00" * (1 + pad)
    assert len(new_entry) == len(old_entry)
    patched = arsc_bytes[:idx] + new_entry + arsc_bytes[idx + len(old_entry):]
    print(f"[OK] Patched app_name in resources.arsc at offset 0x{idx:x}: '{old_label}' -> '{new_label}'")
    return patched


def patch_mylib_for_bridge(so_bytes: bytes) -> bytes:
    # 0xd8b68: mov w9, #0x5 (0x528000a9) -> mov w9, #0x1 (0x52800029)
    # Allows V4_ANTI executable-identity check to accept PROT_READ mappings under ARM64-on-x86_64 native bridge (libnb.so)
    off = 0xD8B68
    orig = b"\xa9\x00\x80\x52"
    patched_insn = b"\x29\x00\x80\x52"
    if so_bytes[off : off + 4] == orig:
        print(f"[OK] Patched libMyLibName.so at 0x{off:x}: mov w9, #5 -> mov w9, #1 (native-bridge compat)")
        return so_bytes[:off] + patched_insn + so_bytes[off + 4 :]
    print("[WARN] Expected instruction at 0xd8b68 not found; leaving libMyLibName.so unchanged")
    return so_bytes


def build_apk(dex_path: str) -> None:
    os.makedirs(os.path.dirname(OUT_APK), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        unsigned_apk = os.path.join(tmp, "unsigned.apk")
        aligned_apk = os.path.join(tmp, "aligned.apk")
        signed_apk = os.path.join(tmp, "signed.apk")
        tmp_ks = os.path.join(tmp, "debug.jks")
        shutil.copy2(KEYSTORE, tmp_ks)

        with open(dex_path, "rb") as f:
            new_dex_bytes = f.read()

        with zipfile.ZipFile(BASE_APK, "r") as zin, zipfile.ZipFile(unsigned_apk, "w") as zout:
            for item in zin.infolist():
                fn = item.filename
                if fn.startswith("META-INF/") and (
                    fn.endswith(".SF") or fn.endswith(".RSA") or fn.endswith(".DSA") or fn == "META-INF/MANIFEST.MF"
                ):
                    continue
                if fn == "classes7.dex":
                    zout.writestr(fn, new_dex_bytes, compress_type=zipfile.ZIP_DEFLATED)
                    continue
                data = zin.read(fn)
                if fn == "resources.arsc":
                    data = patch_arsc_label(data, "Map Sáng Android V5", "Liên Quân Mobile")
                elif fn == "lib/arm64-v8a/libMyLibName.so":
                    data = patch_mylib_for_bridge(data)
                # Preserve original compression (STORED for .so, resources.arsc, etc.)
                compress = zipfile.ZIP_STORED if item.compress_type == zipfile.ZIP_STORED else zipfile.ZIP_DEFLATED
                zout.writestr(fn, data, compress_type=compress)

        subprocess.check_call([os.path.join(BUILD_TOOLS, "zipalign.exe"), "-p", "-f", "4", unsigned_apk, aligned_apk])
        subprocess.check_call([
            os.path.join(BUILD_TOOLS, "apksigner.bat"),
            "sign",
            "--ks", tmp_ks,
            "--ks-pass", f"pass:{STOREPASS}",
            "--ks-key-alias", ALIAS,
            "--key-pass", f"pass:{STOREPASS}",
            "--out", signed_apk,
            aligned_apk,
        ])
        subprocess.check_call([os.path.join(BUILD_TOOLS, "apksigner.bat"), "verify", "--print-certs", signed_apk])
        shutil.copy2(signed_apk, OUT_APK)
    print(f"[OK] Signed APK ready: {OUT_APK} ({os.path.getsize(OUT_APK)} bytes)")


if __name__ == "__main__":
    dex = compile_dex()
    build_apk(dex)
