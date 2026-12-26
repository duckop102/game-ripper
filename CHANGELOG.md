# Changelog

Versions follow [Semantic Versioning](https://semver.org): MAJOR = breaking change (renamed steps or scripts, changed inputs, dropped tool version), MINOR = new capability, recipe or script, PATCH = small fixes. Learning-only commits are not released.

## v1.5.0 — 2026-12-26

- 🪟 **Zword 0.2.5** replaces 0.2.0: float formulas on arm64 are now readable without WSL (literals stay, as hex bits; checked against Ghidra on Tangle Fest), and `SetupCamera` no longer runs on into the next methods. Slower: ~2.3 s per short method instead of ~0.8 s.
- 32-bit Unity builds still need Ghidra: Zword refuses images that mix ARM and Thumb code.
- Upgrades now use the prebuilt, checksummed release instead of an 8 min source build.

## v1.4.0 — 2026-12-21

- 🧬 **Typed pseudocode**: `ghidra_types.sh` runs [Il2CppInspectorRedux](https://github.com/LukeFZ/Il2CppInspectorRedux) 2026.2 (metadata v29–v39+) and applies its names and C types to a separate Ghidra project; `ParseIl2cppHeader.java` imports the header headless. `ghidra_decomp.sh` uses it automatically: `5 < (this->target).layers` instead of `5 < *(int *)(param_1 + 0x44)`.
- ⏱ One-time ~9 min per game (Tangle Fest, 116 MB `.so`); decompile calls on it take ~55 s instead of ~5 s. First use installs .NET 10, the Inspector CLI and PyGhidra under WSL `/opt`.
- 🩹 `Il2cppDecomp.java` disassembles functions that were created with a 1-byte body, so sizes and callee naming stay right.
- REA checked (7.2.0): its IL2CPP reader covers only metadata 24/27, so no upgrade.

## v1.3.0 — 2026-12-09

- 🪟 **Zword fallback** (`references/zword.md`): when WSL is down, [Zword](https://github.com/sai2fast/zword) 0.2.0 decompiles arm64 `libil2cpp.so` natively on Windows (first call ~4.5 s, ~0.75 s per method) and finds callers, tail jumps included.
- 🏷 `scripts/tsv2zword.py` loads `il2cpp-methods.tsv` as Zword names (~160k in ~25 s), following its naming rules.
- ⚖️ Ghidra stays the formula reader: Zword drops float literals and cannot decode stripped ARM32 builds; those rules stay in "Chưa biết" until WSL works.
- 🩹 Fix notes: Cpp2IL false metareg, Ghidra unreachable-block ctor, cheat-APK signing and PairIP, LDPlayer ADB, column-major level pixel ids, WSL "Virtual Machine Platform" error.

## v1.2.0 — 2026-12-05

- ⚡ **Quick decompile, no MCP**: `ghidra_decomp.sh` + `Il2cppDecomp.java` drive Ghidra headless in WSL directly (idea from [leanrea](https://github.com/aicodeking/leanrea)). No auto-analysis and no 1–2 h snapshot: first call ~45 s, later calls ~5 s. Targets by RVA or by regex on the method map; RVA → address through the ELF headers, so no image-base guessing.
- 🏷 Callees in the pseudocode are named from `il2cpp-methods.tsv`; `// const` lines give the value behind each `DAT_`/`UNK_` global (the real formula numbers).
- 📞 `--callers` finds direct call sites by scanning arm64 `BL`/`B` instructions.
- 🧭 Non-Unity or non-IL2CPP code routes through the `leanrea` skill.
- REA + snapshot kept only as the optional full-analysis path.

## v1.1.0 — 2026-11-11

- 🆘 **When stuck** step: after two failed approaches, look up Awesome-REA by engine, Unity version or exact error, and record the symptom → fix in `references/`.
- 📁 Flat layout: clone the repo straight into `~/.claude/skills/game-ripper`.
- 🔒 The WSL snapshot command no longer hard-codes a Windows user name.

## v1.0.0 — 2026-11-03

- 🎉 First version: sound mode and teardown mode, XAPK merge, UnityPy audio export with AssetRipper fallback, Unity YAML reader, IL2CPP strings and symbols, headless Ghidra snapshot, one-time venv setup.
