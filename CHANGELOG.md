# Changelog

Versions follow [Semantic Versioning](https://semver.org): MAJOR = breaking change (renamed steps or scripts, changed inputs, dropped tool version), MINOR = new capability, recipe or script, PATCH = small fixes. Learning-only commits are not released.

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
