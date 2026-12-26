---
name: game-ripper
description: Rip a mobile Unity game (APK/XAPK) in C:\Claude\Asset Ripper — extract sounds (SFX/Music) by default, or do a full teardown of game logic, mechanics, configs and levels into an Artifact, decompiling IL2CPP method bodies with headless Ghidra when formulas are needed. Also finds and downloads the APK by game name. Use when the user says "đục/rip game", gives a game name or APK, or asks for sounds, logic, formulas, mechanics or levels from a game.
---

# Game Ripper

Root: `C:\Claude\Asset Ripper\`. Tools already installed there:
- `AssetRipper\AssetRipper.GUI.Free.exe` (2.0.0) — run `--headless --port 5123`; API `POST /LoadFolder` (form field `Path`), `/Export/PrimaryContent`, `/Export/UnityProject`, `/Reset`.
- `Tools\Cpp2IL.exe` — IL2CPP structure dump.
- `Tools\venv` — Python with UnityPy + pyyaml (create via `scripts\setup.ps1`, prints the python path).
- Ghidra 12.1.4 in WSL `Ubuntu-24.04` — decompiles IL2CPP method bodies in seconds through `scripts/ghidra_decomp.sh`, no MCP. Recipe: [references/code-deep-dive.md](references/code-deep-dive.md).
- `Tools\zword\zword.exe` (0.2.5) — Windows-native fallback when WSL is down: arm64 control flow, callers, constants, float formulas (literals as hex); no field names, no ARM32. Recipe: [references/zword.md](references/zword.md).
- Scripts in this skill's `scripts\`: `merge_xapk.py`, `extract_audio.py`, `il2cpp_strings.py`, `unity_yaml.py`, `il2cpp_symbols.py` (RVA → C# name map), `ghidra_decomp.sh` + `Il2cppDecomp.java` (WSL: decompile, callers, constants), `ghidra_types.sh` + `ParseIl2cppHeader.java` (WSL: one-time typed project via Il2CppInspectorRedux → field names in pseudocode), `ghidra_snapshot.sh` (optional REA full analysis), `tsv2zword.py` (method map → Zword names).

## Modes
Pick from the request. **Sound** is the default and always done. **Teardown** (logic, mechanics, levels, configs) only when asked ("logic", "mechanics", "chi tiết", "công thức"), and it also includes the sound. Teardown on an IL2CPP build includes the **code deep-dive** whenever a rule needs a method body (formula, reward, difficulty, ad timing).

## 0. Get the APK
- User dropped it in `Games need ripped\` → use it.
- Only a name given → find the package: `curl -sL -A "<browser UA>" "https://play.google.com/store/search?q=<name>&c=apps"`, grep `details?id=`, then confirm the exact title from the details page `og:title` (similar names exist; match the exact title/developer).
- Download: `curl -L -A "<browser UA>" -o "Games need ripped\<name>.xapk" "https://d.apkpure.com/b/XAPK/<package>?version=latest"`. PowerShell Invoke-WebRequest gets 403. Check the file is a zip and `manifest.json` has the right `package_name`/`name` (a Cloudflare HTML page can land in the file). If the user asked for a link, give the APKPure page `https://apkpure.com/<slug>/<package>`.

## 1. Merge
`python -I scripts\merge_xapk.py "<file>" "Games need ripped\_work\merged"` — merges base + config.* + asset packs (`UnityDataAssetPack`) into ONE folder (AssetRipper finds nothing in raw split APKs). Last output line is JSON with `package`, `name`, `version`. Folder/file names always use `<Game> v<version>` (strip `™:!` etc.).

## 2. Sounds
1. Try UnityPy first (fast): `<venv python> -I scripts\extract_audio.py "<merged>" "Sounds Ripped\<Game> v<ver>"` → writes `SFX\` and `Music\`, dedupes by SHA1, checks OggS/RIFF headers.
2. If it prints `FAIL ... FORMAT / INVALID PARAM` (seen on Unity 6000.0–6000.3 `data.unity3d`), the missing clips need AssetRipper: start headless, `/LoadFolder`, `/Export/PrimaryContent`, collect `Assets\AudioClip\*.ogg|wav`, then dedupe and sort the same way. Don't mix: clips already written stay; add only new hashes.
3. AssetRipper fails on Unity 6000.6+ ("Unsupported file generation 23") → UnityPy only.
4. Sorting: music-like names (music, bgm, bg_, loop, theme, ambient) or ogg >500 KB / wav >5 MB → `Music`; everything else `SFX`. Re-check names that look misplaced.
5. Sanity: compare the written count with the AudioClip count; confirm no FMOD/Wwise banks or remote audio (`.bank`, `Addressables` URLs). The user asks "only N sounds?" if the count is low — be ready to explain (duplicates, small games).
6. Report: clip counts per folder and where saved.

## 3. Teardown (only when asked)
1. AssetRipper `/Export/UnityProject` on the merged folder → ScriptableObjects, level assets, configs with real values (use `scripts\unity_yaml.py`: `load()` + `ints()`; Unity stores `List<int>` as hex little-endian strings like `000000000500000013000000` = [0,5,19]).
2. Code, if the build is IL2CPP (`lib\<abi>\libil2cpp.so` + `global-metadata.dat`; prefer `arm64-v8a` when present):
   Cpp2IL with `--use-processor attributeinjector` (command in code-deep-dive §1), then build `il2cpp-methods.tsv`. This gives structure (classes, fields, enums, consts, signatures, RVAs), never bodies. Mono builds: decompile `Assembly-CSharp.dll` instead and skip Ghidra.
3. Strings: `python -I scripts\il2cpp_strings.py global-metadata.dat strings.txt` — log messages and keys often state the rules outright.
4. Analyze: parse all levels/configs into JSON and compute progression (difficulty curve, first level each mechanic appears, counts). Validate each hypothesis against data before writing it down.
4b. Code deep-dive (IL2CPP): start `ghidra_types.sh` in the background as soon as step 2 has the `.so` and metadata (~9 min, code-deep-dive §1b), so the pseudocode reads with field names. For every open rule that data and strings can't settle, decompile the responsible methods with `ghidra_decomp.sh` per [references/code-deep-dive.md](references/code-deep-dive.md) §2–3 (whole class per call, `--both` for callers; the `// const` lines give the real numbers). Keep the `.c` files in `Research\<Game> v<ver>\decomp\`. WSL down → Zword per [references/zword.md](references/zword.md) for everything except ARM32-only builds; those stay in "Chưa biết" with "cần Ghidra (WSL)" until WSL works.
5. Output: a single HTML Artifact (load the `artifact-design` skill first). Every claim carries one badge: **Đo được** (read directly from data), **Từ code** (class/const/log string), **Lúc chạy** (from the running game via ld-lab), **Suy luận** (inferred). End with a "Chưa biết" section: remote-config values, ad frequency, formulas hidden in method bodies — with how to fill each gap. Artifacts are private until the user shares.
   - **Runtime gaps → ld-lab.** A "Chưa biết" item that needs the game *running* — encrypted `global-metadata.dat`, remote-config/Firebase values, ad frequency, asset-download URLs, PlayerPrefs/saves, or a hidden dev menu to exercise — is fillable: load the `ld-lab` skill and run it in the rooted LDPlayer sandbox, then re-badge the resolved items **Lúc chạy**. A value only a live C# hook could read stays "Chưa biết — cần máy ARM thật" (houdini blocks C# hooking on the emulator).
6. Keep a compact `Research\<Game> v<ver>\` (code dump, key configs, levels JSON, strings; a few MB). Mention the user can delete it.

## 4. Finish (always)
- Rename the source to `done - <Game> v<version>.xapk` (version from manifest `version_name`).
- Delete `Games need ripped\_work`. If deletion is blocked, a shell's cwd is inside it: `cd` out first, then `Remove-Item -Recurse -Force`. Verify with `Test-Path`.
- Stop any headless AssetRipper process you started (and `close_binary` if the optional REA path was used). Offer deleting `/root/targets/<slug>` in WSL.
- Don't touch loose files in the root (user's own `.ogg` files).
- Reply in Vietnamese: counts, folder paths, artifact link (if any), and honest limits.

## Suggest a stronger tool/skill (do this unprompted)
When a rip is blocked, or a "Chưa biết" item could be filled by a capability this skill
doesn't have, end the report with a short **Gợi ý thêm skill/tool** section: name the
skill or tool, why it helps this game, and its size. Look in three places, in order:
installed skills (the session's skill list — e.g. `ld-lab` for runtime, `leanrea` for
non-Unity code), the skill catalog (`SearchSkills`), then Awesome-REA for a tool. Only
install after the user agrees.

## When stuck (do this on your own, don't wait for the user)
Check [references/fixes.md](references/fixes.md) first (YooAsset XOR/offset, Cocos names, AssetRipper 415).
Not Unity, or code outside IL2CPP (Flutter `libapp.so`, React Native `index.android.bundle`/Hermes, Cocos/JS bundles, a native `.so` plugin, a Mono DLL) → load the `leanrea` skill and use its router row for that target; its rules (copy first, batch probes, slice don't `cat`, seen/inferred/unknown) apply here too.
Install tools only when a rip is blocked on them, never up front. Name the tool, why it's needed and its size, ask the user, then install with the source in the `leanrea` skill's Install section:
- Need Java-side APK data (ad/Firebase SDK setup, decoded `AndroidManifest.xml`, `res/xml`) → `jadx` + `apktool` (JDK 21 present).
- Unity **Mono** build where AssetRipper's DLL export isn't enough → `ilspycmd` (`dotnet tool install -g ilspycmd`).
- Flutter game (`libflutter.so` + `libapp.so`) → `blutter`. React Native (`libhermes.so`, `index.android.bundle`) → `pip install hermes-dec`.
- Archive that Python `zipfile` can't open (7z, split RAR, odd installer) → `7zip.7zip`.
- Not needed for game rips: LLVM, radare2, Go, cargo-audit, sigcheck, DIE, lessmsi, innounp, Procmon, x64dbg (Ghidra in WSL already covers native code).
After installing, add a one-line "symptom → tool" to `references/fixes.md`.
If a step fails twice with different approaches, or a tool errors on an unfamiliar format/engine/version (e.g. AssetRipper "Unsupported file generation", encrypted `global-metadata.dat`, FMOD/Wwise banks, non-Unity engine), stop guessing and consult Awesome-REA before trying a third time:
- Search `https://awesomerea.org/api/` (JSON) or `gh api repos/reacher-z/Awesome-REA/contents/...`, or the site search, by engine, Unity version or the exact error text. Prefer the Game section's cases over tool lists. Don't clone the repo and don't load `llms-full.txt` whole (too big).
- Check a candidate tool is still maintained (recent commits) and its licence before installing; download into its own new folder, not next to the scripts.
- When something works, add a one-line "symptom → fix/tool" to `references/` so the next rip skips the search. If nothing works, say so in "Chưa biết" with what was tried.

## Gotchas
- Wrong game by similar name: verify exact title and package before ripping.
- Never claim a mechanic's formula from a name alone; label it Suy luận.
- Work in `_work` or the scratchpad, not next to scripts; run Python with `-I` on untrusted downloaded content.
