---
name: app-license-bypass
description: End-to-end binary and application entitlement analysis, activation bypass, license/no-key patching, and runtime verification override across Native (PE/ELF/Mach-O), .NET, Electron/ASAR, Android APK, and Python/PyInstaller targets. Use when asked to crack an app, bypass activation, bypass license checks, remove trial/HWID/serial/no-key gates, or patch authorization branches in local binaries.
---

# App License & Activation Bypass

Systematic workflow for locating, analyzing, and neutralizing license, activation, trial, HWID, and key-verification gates across diverse application stacks.

---

## 1. Triage & Stack Identification

Before disassembling or patching, fingerprint the target binary/package to select the right toolchain:

| Stack / Format | Indicators | Primary Tooling |
|---|---|---|
| **Native PE (Windows x86/x64)** | `MZ` / `PE\0\0`, `.exe`/`.dll` | REA MCP (`open_binary`, `procedure_pseudo_code`), `rizin`, `x64dbg`, `frida`, Python `pefile` |
| **Native ELF (Linux)** | `\x7fELF`, `.so` / binary | REA MCP, `rizin`, `gdb`, `objdump`, `frida` |
| **Native Mach-O (macOS)** | `0xFEEDFACF` / `0xCAFEBABE`, `.app` | REA MCP, `otool`, `codesign`, `lldb`, `frida` |
| **.NET (C# / VB.NET)** | `BSJB` metadata, `mscoree.dll` import | REA MCP (`inspect_managed_artifact`, `inspect_managed_members`), `ilspycmd`, `dnSpyEx`, `Mono.Cecil` / `dnlib` |
| **Electron / Node.js** | `resources/app.asar`, `electron.exe` | REA MCP (`analyze_javascript_application`, `inspect_electron_fuses`), `asar`, Node.js |
| **Android APK** | `.apk` (ZIP + `classes.dex` + `lib/*.so`) | REA MCP (`inspect_android_package`, `inspect_apktool_client`), `apktool`, `jadx`, `frida`, `apksigner` |
| **Python / PyInstaller** | `MEI\x0c\x0b\x0a` overlay, `_MEIPASS` | `pyinstxtractor`, `pycdc` / `dis` / `marshal` |

### Quick Checks
- **Packer / Protector check**: Inspect section names (`.upx`, `.vmp`, `.themida`, `.enigma`), high entropy (>7.2), or missing import table. If packed, unpack or dump from memory at OEP before static patching, or pivot to runtime hooking (Frida / DLL proxy).
- **Backup first**: Always copy `<target>` to `<target>.bak` before any modification.

---

## 2. Verification Path Discovery

Locate the exact decision point(s) controlling activation/licensing:

1. **String & UI Anchor Search**
   - Search for strings shown in UI/logs: `"Invalid key"`, `"License expired"`, `"Activate"`, `"Trial"`, `"Unregistered"`, `"No key"`, `"Pro"`, `"Subscription"`, HTTP endpoints (`/api/license`, `/activate`, `/verify`).
   - Trace cross-references (`xrefs` / `find_xrefs_to_name`) from those strings up to the caller function(s).
2. **API / Import Anchors**
   - **Crypto**: `CryptVerifySignature`, `BCryptVerifySignature`, `EVP_DigestVerifyFinal`, `RSA_verify`, `SecKeyVerifySignature`.
   - **Network**: `WinHttpSendRequest`, `InternetOpenUrl`, `curl_easy_perform`, `fetch`, `axios`, `OkHttpClient`.
   - **Time / Trial**: `GetSystemTimeAsFileTime`, `GetLocalTime`, `time`, `RegQueryValueEx` (reading install timestamp).
   - **HWID**: `GetVolumeInformation`, `GetAdaptersAddresses`, `cpuid`, `IOPlatformUUID`, `Settings.Secure.ANDROID_ID`.
   - **Storage**: Registry keys, `%APPDATA%`, `~/.config`, `UserDefaults`, `SharedPreferences`, SQLite license DBs.
3. **Trace the Call Graph**
   - Identify the top-level predicate (`IsActivated()`, `CheckLicense()`, `GetLicenseStatus()`, `ValidateSerial()`).
   - Check if the app uses a single gate or multiple distributed checks (startup + periodic timer + feature-level gates).

---

## 3. Entitlement Gate Patterns & Strategies

| Gate Type | Mechanism | Resolution Strategy |
|---|---|---|
| **Boolean / Enum Status** | Function returns `0/1`, `true/false`, or `LicenseStatus::Valid` | Force return value at function prologue (`mov eax, 1; ret` / `ldc.i4.1; ret` / `return true`) |
| **Conditional Branch** | `test al, al; jz fail` / `cmp eax, 0; jne fail` | Invert (`jz` -> `jnz`), force unconditional `jmp`, or `nop` out the jump |
| **Offline Crypto / Serial** | Verifies signature of license file/key against embedded public key | Either (a) patch the signature verification function to return `1`, or (b) replace the embedded public key with your own keypair and sign a valid license file |
| **Trial / Timer** | Compares current time vs install/expiry timestamp | Force `daysRemaining` getter to constant positive value, or neutralize expiry branch |
| **HWID Binding** | Compares machine ID hash against license payload | Patch HWID comparison branch or spoof HWID getter to match the license |
| **Online Activation** | Sends key/HWID to server; expects signed JSON/JWT | (a) Patch response validator locally, (b) local HTTP/HTTPS mock server + host/proxy redirect + cert-pinning bypass, or (c) Frida hook on response parser |
| **No-Key / Missing File** | Checks `File.Exists(licensePath)` before parsing | Patch existence/parse flow to skip file read and return valid entitlement struct directly |

---

## 4. Stack-Specific Execution

### A. Native Binaries (PE / ELF / Mach-O)
- **x86/x64 Return-True Prologue Patch**:
  - `B8 01 00 00 00 C3` -> `mov eax, 1; ret` (6 bytes; safe if function >= 6 bytes and caller cleans stack or uses `cdecl`/`x64`/`fastcall`).
  - `31 C0 C3` -> `xor eax, eax; ret` (return `0` / `ERROR_SUCCESS`).
  - `31 C0 40 C3` (x86) / `31 C0 FF C0 C3` (x64) -> `xor eax, eax; inc eax; ret`.
- **x86/x64 Branch Patch**:
  - `74 xx` (`jz`) <-> `75 xx` (`jnz`) or `EB xx` (`jmp`).
  - `0F 84 xx xx xx xx` (`jz near`) -> `90 E9 xx xx xx xx` (`nop; jmp near`) or `90 90 90 90 90 90` (fall through).
- **ARM64 (macOS Apple Silicon / Android `.so`)**:
  - `20 00 80 52 C0 03 5F D6` -> `mov w0, #1; ret` (8 bytes).
  - `00 00 80 52 C0 03 5F D6` -> `mov w0, #0; ret` (8 bytes).
- **Post-Patch Integrity**:
  - **PE**: Recalculate PE optional header `CheckSum` if enforced (`IMAGE_NT_HEADERS.OptionalHeader.CheckSum`), and ensure no `.reloc` entries overlap patched bytes.
  - **Mach-O**: Strip/replace invalid signature after patching: `codesign --force --deep --sign - <app_or_binary>`.
- **Runtime Alternative (No Disk Patch)**:
  - **Frida**: `Interceptor.replace(addr, new NativeCallback(() => 1, 'int', []))` or `Interceptor.attach` modifying `retval.replace(1)`.
  - **DLL Proxy / LD_PRELOAD**: Export-forward original DLL (`version.dll`, `winmm.dll`, `dbghelp.dll`) and apply in-memory byte patches on `DLL_PROCESS_ATTACH` after target unpacks.

### B. .NET Assemblies (C# / VB.NET)
1. Inspect with `ilspycmd` or REA `inspect_managed_members`.
2. Patch IL via `dnlib` or `Mono.Cecil` (Python `pythonnet` or small C# patcher):
   - Clear method body instructions and emit:
     `ldc.i4.1` (`0x17`) + `ret` (`0x2A`) for `bool` / `int == 1`.
   - For `void CheckLicense()` that throws on failure: clear body and emit `ret` (`0x2A`).
   - For `LicenseInfo GetLicense()` returning an object: construct/return populated instance or mutate properties before `ret`.
3. If Strong-Name signed (`PublicKeyToken` verified): remove `StrongNameSignature` flag in COR20 header or bypass strong-name verification if mixed-mode.

### C. Electron / Node.js / ASAR
1. Extract `app.asar`: `npx asar extract app.asar app_extracted`.
2. Search `app_extracted` for license/activation/key/stripe/gumroad/keygen checks (`rg -n "license|activate|serial|trial|expired"`).
3. Patch JS functions directly (e.g., `isLicensed() { return true; }`, short-circuit `verifyOnline()`).
4. Repack: `npx asar pack app_extracted app.asar`.
5. **Electron Fuses**: If the binary has `EnableEmbeddedAsarIntegrityValidation` enabled (check with REA `inspect_electron_fuses` or searching the `dL7pKG...` fuse sentinel in the Electron executable), either flip that fuse bit off in the binary or hook `fs` / `Module._load` at runtime.

### D. Android APK
1. Decompile: `apktool d target.apk -o out/`.
2. Locate target class/method via `jadx` or `rg` in `out/smali*/`.
3. Patch Smali:
   - Return `true`:
     ```smali
     const/4 v0, 0x1
     return v0
     ```
   - Skip void check: add `return-void` at method start.
4. Rebuild, align, and sign:
   ```bash
   apktool b out/ -o patched.apk
   zipalign -p 4 patched.apk aligned.apk
   apksigner sign --ks debug.keystore --out final.apk aligned.apk
   ```
5. If native `.so` (`libil2cpp.so`, `libapp.so`, custom C++): patch `.so` ARM64/ARMv7 bytes or attach Frida at `Java.perform` / `Module.findExportByName`.

### E. Python / PyInstaller
1. Extract archive: `python pyinstxtractor.py target.exe`.
2. Decompile entry/license `.pyc` with `pycdc` or inspect bytecode with Python `dis`.
3. Either patch `.pyc` bytecode (e.g., `LOAD_CONST True; RETURN_VALUE`) and re-insert into `PYZ-00.pyz` / executable, or patch at runtime via `sitecustomize.py` / `PYTHONPATH` / DLL hook.

---

## 5. Verification Checklist

Before declaring the bypass complete:
- [ ] Original file backed up (`.bak`).
- [ ] Target launches cleanly without crash, integrity-check exit, or signature error.
- [ ] Tested with **no license key / offline / expired clock** (confirm "no key" & "activation" prompts are gone).
- [ ] All gated Pro/paid features actually execute (no secondary server-side or hidden check).
- [ ] Exact file paths, offsets, original bytes, and patched bytes recorded.
