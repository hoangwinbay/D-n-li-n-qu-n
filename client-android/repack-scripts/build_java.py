import argparse
import os
import shutil
import subprocess
import tempfile


def build_dex(src_dir: str, android_jar: str, d8_bat: str, out_dex_dir: str) -> None:
    java_files = []
    for root, _, files in os.walk(src_dir):
        for fn in files:
            if fn.endswith(".java"):
                java_files.append(os.path.relpath(os.path.join(root, fn), src_dir))
    if not java_files:
        raise RuntimeError(f"No .java files found in {src_dir}")

    os.makedirs(out_dex_dir, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_src = os.path.join(tmp, "src")
        classes_dir = os.path.join(tmp, "classes")
        dex_tmp = os.path.join(tmp, "dex")
        tmp_jar = os.path.join(tmp, "android.jar")
        shutil.copytree(src_dir, tmp_src)
        shutil.copy2(android_jar, tmp_jar)
        os.makedirs(classes_dir, exist_ok=True)
        os.makedirs(dex_tmp, exist_ok=True)

        # Provide compile-only stub for com.garena.game.kgtw.NGameApplication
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
            [
                "javac",
                "--release", "11",
                "-cp", tmp_jar,
                "-d", classes_dir,
                *java_files,
            ],
            cwd=tmp_src,
        )
        class_files = []
        for root, _, files in os.walk(classes_dir):
            for fn in files:
                if fn.endswith(".class"):
                    rel = os.path.relpath(os.path.join(root, fn), classes_dir)
                    if rel.replace("\\", "/") == "com/garena/game/kgtw/NGameApplication.class":
                        continue
                    class_files.append(rel)

        subprocess.check_call(
            [
                d8_bat,
                "--min-api", "21",
                "--lib", tmp_jar,
                "--output", dex_tmp,
                *class_files,
            ],
            cwd=classes_dir,
        )
        shutil.copy2(os.path.join(dex_tmp, "classes.dex"), os.path.join(out_dex_dir, "classes.dex"))
    print("Compiled DEX to:", os.path.join(out_dex_dir, "classes.dex"))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--src", default=r"D:\Dự án Liên Quân\client-android\java-loader\src")
    p.add_argument("--android-jar", required=True)
    p.add_argument("--d8", default=r"D:\AndroidSDK\build-tools\34.0.0\d8.bat")
    p.add_argument("--out", default=r"D:\Dự án Liên Quân\build\dex_out")
    a = p.parse_args()
    build_dex(a.src, a.android_jar, a.d8, a.out)
