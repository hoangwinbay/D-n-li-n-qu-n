import argparse
import os
import zipfile


def extract_xapk(xapk_path: str, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    with zipfile.ZipFile(xapk_path, "r") as xapk:
        xapk.extractall(out_dir)

    config_arm64 = os.path.join(out_dir, "config.arm64_v8a.apk")
    if os.path.exists(config_arm64):
        libs_out = os.path.join(out_dir, "arm64_libs")
        os.makedirs(libs_out, exist_ok=True)
        with zipfile.ZipFile(config_arm64, "r") as z:
            for name in z.namelist():
                if name.endswith(".so"):
                    z.extract(name, libs_out)
        print(f"Extracted arm64 .so libs to: {libs_out}")
    else:
        print("Warning: config.arm64_v8a.apk not found in XAPK.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract XAPK split APKs and arm64 native libs")
    parser.add_argument("--xapk", required=True, help="Path to input .xapk file")
    parser.add_argument("--out", required=True, help="Output directory")
    args = parser.parse_args()
    extract_xapk(args.xapk, args.out)
