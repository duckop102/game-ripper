# Symptom → fix

- `extract_audio.py` finds 0 AudioClips, `assets/yoo/<Package>/*.bundle` present, header not `UnityFS` (e.g. `15 2e 29 34`) → YooAsset XOR: XOR every byte with `first_byte ^ 0x55` (seen 0x40, Amaze Away). Write decrypted bundles into `<dir>/assets/` (the script only walks `assets/`).
- 0 AudioClips, `assets/BuildinFiles/*` start with 32 zero bytes, `UnityFS` at offset 32 → YooAsset offset encryption: drop the first 32 bytes (Arrows Mania). Files starting `CMB1` are Lua/other, skip.
- Cocos Creator build (`lib/*/libcocos.so`, audio at `assets/assets/<bundle>/native/xx/<uuid>.mp3`) → names are in `assets/assets/<bundle>/cc.config.*.json`: `uuids[i]` (prefix = `native/` folder) ↔ `paths[str(i)][0]`.
- AssetRipper API returns 415 → send form-urlencoded: `curl -X POST --data-urlencode "Path=<win path>"`; build the path with `cygpath -w` per game (a literal `\\$p` is not expanded).
- Cpp2IL "No entry in the Elf PHT contains virtual address 0x..." after "Accepting metadata reg as VA <small addr>" (`--verbose` shows several candidate metaregs) → it accepted a false hit in .text. On a copy of the `.so`, overwrite the type-def-count bytes at the wrong candidates (+0x30 from each rejected/early metareg) so only the .data candidate remains, rerun Cpp2IL on the copy; Ghidra still uses the original (Yarn Sort Craze, armv7).
- Ghidra decompile of a big IL2CPP ctor returns only the first lines ("Removing unreachable block" warnings) → decompile with `DecompileOptions.setEliminateUnreachable(false)` or dump asm with a tiny PrintAsm script (copies in Research/Yarn Sort Craze v1.1.0/tools).

## Cheat/dev-tool APK rip (2026-12-08)
- WSL2 down ("Virtual Machine Platform not enabled") → Ghidra path dead. Fallback: a pure-Python arm64 disassembler + numpy caller-scan reads IL2CPP method bodies well enough for gate logic (bl/cbz/mov-imm/ldr-literal). Scripts kept in scratchpad: dis.py (TSV-named disasm, resolves ldr-literal DAT values), callers.py (numpy BL/B xref).
- Signing splits: strip META-INF/*.SF/.RSA/MANIFEST.MF, zipalign -p 4, apksigner (build-tools 34 at D:\AndroidBuild\sdk, jdk17 at D:\AndroidBuild\jdk17). Keep a local debug keystore at Tools\cheat-debug.keystore. When rebuilding a zip with zipfile, do NOT use force_zip64 streaming copy — it corrupts alignment (zipalign -c shows "header mismatch"); use writestr.
- **PairIP (com.pairip.application.Application / LicenseClient / LicenseActivity)**: any resigned split APK is blocked at splash ("Local install check failed due to wrong installer" → pushes to Play Store). So a byte-patched libil2cpp.so won't run on non-root. For PairIP games the real-device path is root + Frida hooking the gate getter on the stock Play install (no file change), not a modded APK.
- Cpp2IL (and anything) chokes on paths with spaces for --force-binary-path/metadata ("filename syntax is incorrect"): copy the .so + global-metadata.dat to a space-free scratch dir first.
- LDPlayer local ADB: set "basicSettings.adbDebug":1 in vms/config/leidianN.config, relaunch; then `adb connect` works and it shows as emulator-5554.
- Dev-tool gating varies: Colony Flow chotluc compile via GameManager.get_BuildType()==Release(0); Food Hunt uses a runtime 10-tap gesture + password const ("Abcd@1234") → openable on the stock Play build with no patch. Always check for a runtime gesture before patching.

## Colony Flow (và clone cùng engine): level pixel ids là COLUMN-MAJOR
- CubeDataIds / pixel ids trong level JSON ánh xạ `cid = x*SizeY + y` (column-major), KHÔNG phải row-major `y*SizeX+x`. Render row-major làm ảnh bị shear chéo ở các level không vuông (level vuông thì chỉ bị transpose, nhìn như xoay 90°).
- Giải mã đúng: `x = cid // SizeY`, `y = cid % SizeY`, lưới rộng SizeX cao SizeY, y hướng xuống, KHÔNG cần lật. Kiểm nhanh bằng "coherence" (tỉ lệ 4-neighbor cùng màu): convention đúng cho điểm cao hơn hẳn ở level không vuông.

## WSL down
- `wsl` → "Virtual Machine Platform is not enabled" / `HCS_E_SERVICE_NOT_AVAILABLE` (seen 2026-12-09): Ghidra and the REA snapshot are unreachable. Use Zword for arm64 code ([zword.md](zword.md)); the user fixes WSL in an admin PowerShell with `dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart`, then reboots (CPU virtualisation must be on in BIOS). Older fallback without Zword: the Python disassembler in "Cheat/dev-tool APK rip" above.
- First `wsl` after re-enabling it hangs with no output (several `wsl.exe` waiting, `vmmem` up): run `wsl --shutdown`, then start ONE `wsl -d Ubuntu-24.04 -- echo ok`; it answered at once (2026-12-09). Ghidra path checked after: Colony Flow CheckLose in 8 s.
