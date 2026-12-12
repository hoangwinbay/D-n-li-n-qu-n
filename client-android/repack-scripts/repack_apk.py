import argparse
import os
import shutil
import subprocess
import tempfile
import zipfile


def run(cmd: list[str]) -> None:
    print(">", " ".join(cmd))
    subprocess.check_call(cmd)


def repack(
    base_apk: str,
    out_apk: str,
    dex_files: list[str],
    so_path: str | None,
    build_tools_dir: str,
    keystore: str,
    storepass: str,
    alias: str,
) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(out_apk)), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        unsigned_apk = os.path.join(tmp, "unsigned.apk")
        aligned_apk = os.path.join(tmp, "aligned.apk")

        # Determine next classesN.dex index
        existing_dex = set()
        with zipfile.ZipFile(base_apk, "r") as zin:
            for name in zin.namelist():
                if name.startswith("classes") and name.endswith(".dex"):
                    existing_dex.add(name)

            with zipfile.ZipFile(unsigned_apk, "w") as zout:
                for item in zin.infolist():
                    if item.filename.startswith("META-INF/") and (
                        item.filename.endswith(".SF")
                        or item.filename.endswith(".RSA")
                        or item.filename.endswith(".DSA")
                        or item.filename == "META-INF/MANIFEST.MF"
                    ):
                        continue
                    # Store resources.arsc and .so uncompressed for alignment
                    compress = (
                        zipfile.ZIP_STORED
                        if item.filename == "resources.arsc" or item.filename.endswith(".so")
                        else zipfile.ZIP_DEFLATED
                    )
                    data = zin.read(item.filename)
                    zout.writestr(item.filename, data, compress_type=compress)

                idx = 2
                while f"classes{idx}.dex" in existing_dex:
                    idx += 1
                for dex in dex_files:
                    dex_name = f"classes{idx}.dex"
                    with open(dex, "rb") as f:
                        zout.writestr(dex_name, f.read(), compress_type=zipfile.ZIP_DEFLATED)
                    print(f"Injected {dex} -> {dex_name}")
                    idx += 1

                if so_path and os.path.exists(so_path):
                    target_so = "lib/arm64-v8a/" + os.path.basename(so_path)
                    with open(so_path, "rb") as f:
                        zout.writestr(target_so, f.read(), compress_type=zipfile.ZIP_STORED)
                    print(f"Injected {so_path} -> {target_so}")

        zipalign = os.path.join(build_tools_dir, "zipalign.exe")
        apksigner = os.path.join(build_tools_dir, "apksigner.bat")
        tmp_ks = os.path.join(tmp, "debug.jks")
        signed_apk = os.path.join(tmp, "signed.apk")
        shutil.copy2(keystore, tmp_ks)
        run([zipalign, "-p", "-f", "4", unsigned_apk, aligned_apk])
        run([
            apksigner,
            "sign",
            "--ks", tmp_ks,
            "--ks-pass", f"pass:{storepass}",
            "--ks-key-alias", alias,
            "--key-pass", f"pass:{storepass}",
            "--out", signed_apk,
            aligned_apk,
        ])
        shutil.copy2(signed_apk, out_apk)
        idsig = signed_apk + ".idsig"
        if os.path.exists(idsig):
            shutil.copy2(idsig, out_apk + ".idsig")
        print("Signed APK ready:", out_apk)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Inject DEX + SO into merged APK and sign")
    p.add_argument("--base", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--dex", nargs="+", required=True)
    p.add_argument("--so", default=None)
    p.add_argument("--build-tools", default=r"D:\AndroidSDK\build-tools\34.0.0")
    p.add_argument("--keystore", default=r"D:\Dự án Liên Quân\tools\vortex_debug.jks")
    p.add_argument("--storepass", default="vortex123")
    p.add_argument("--alias", default="vortex")
    a = p.parse_args()
    repack(a.base, a.out, a.dex, a.so, a.build_tools, a.keystore, a.storepass, a.alias)
