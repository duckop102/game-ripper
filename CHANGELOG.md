# Changelog

Versions follow [Semantic Versioning](https://semver.org): MAJOR = breaking change (renamed steps or scripts, changed inputs, dropped tool version), MINOR = new capability, recipe or script, PATCH = small fixes. Learning-only commits are not released.

## v1.1.0 — 2026-11-11

- 🆘 **When stuck** step: after two failed approaches, look up Awesome-REA by engine, Unity version or exact error, and record the symptom → fix in `references/`.
- 📁 Flat layout: clone the repo straight into `~/.claude/skills/game-ripper`.
- 🔒 The WSL snapshot command no longer hard-codes a Windows user name.

## v1.0.0 — 2026-11-03

- 🎉 First version: sound mode and teardown mode, XAPK merge, UnityPy audio export with AssetRipper fallback, Unity YAML reader, IL2CPP strings and symbols, headless Ghidra snapshot, one-time venv setup.
