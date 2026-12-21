# Code deep-dive: IL2CPP method bodies with plain Ghidra

Cpp2IL gives structure only (classes, fields, signatures, RVAs); the bodies, i.e. the formulas, live as ARM machine code in `libil2cpp.so`. Linux Ghidra in WSL `Ubuntu-24.04` (`/opt/ghidra_12.1.4_PUBLIC`, JDK 21) decompiles them; Windows Ghidra cannot load an ARM ELF.

Default path (leanrea style): `scripts/ghidra_decomp.sh` drives Ghidra headless directly. No MCP, no auto-analysis, no snapshot to wait for. First call per game imports the `.so` in about 45 s (116 MB Tangle Fest `.so`); later calls reuse the saved project and take about 5 s.

## 1. Name map (needed first)

Cpp2IL with RVAs (about 20 s):
`Tools\Cpp2IL.exe --force-binary-path <so> --force-metadata-path <global-metadata.dat> --force-unity-version <ver> --use-processor attributeinjector --output-as diffable-cs --output-to <scratch>\cpp2il`
then `python -I scripts\il2cpp_symbols.py build <scratch>\cpp2il\DiffableCs "Research\<Game> v<ver>\il2cpp-methods.tsv"`.
Each row: `RVA<TAB>Namespace.Type$$Method<TAB>Assembly`. Cpp2IL's "RVA" is the file offset in the `.so`; the script maps it through the ELF load headers, so no image base is needed. Field offsets come from `[FieldOffset(Offset = "0x8")]` in the same DiffableCs file, which turns `*(param_1 + 8)` into `_service`.

## 1b. Typed project (recommended for any real deep-dive)

`scripts/ghidra_types.sh` runs [Il2CppInspectorRedux](https://github.com/LukeFZ/Il2CppInspectorRedux) 2026.2 (metadata v29–v39 and newer) and applies its names and C types to a separate Ghidra project. Afterwards `ghidra_decomp.sh` picks it up on its own and prints `5 < (this->target).layers` instead of `5 < *(int *)(param_1 + 0x44)`: field names, typed parameters (`IReadOnlyList<StrandPath> paths, float blockRadius`), C# signature comments, named methods. No Cpp2IL field-offset lookups by hand.

```sh
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*' wsl -d Ubuntu-24.04 -u root --exec bash \
  /mnt/c/Users/$USERNAME/.claude/skills/game-ripper/scripts/ghidra_types.sh <slug> \
  "/mnt/c/Claude/Asset Ripper/Games need ripped/_work/merged/lib/arm64-v8a/libil2cpp.so" \
  "/mnt/c/Claude/Asset Ripper/Games need ripped/_work/merged/assets/bin/Data/Managed/Metadata/global-metadata.dat" [unity version]
```

- One-time per game, ~9 min on Tangle Fest (116 MB `.so`, metadata v39): Inspector 22 s, C header parse 2 min, naming 6.5 min. Run it with `run_in_background` right after the merge and do configs/levels meanwhile. It uses a 6 GB heap.
- First use installs, into WSL `/opt`, the .NET 10 runtime (`/opt/dotnet`), the Inspector legacy CLI (`/opt/il2cppinspector`) and PyGhidra from Ghidra's own wheels (`/opt/pyghidra-venv`).
- Decompile calls on the typed project take ~55 s instead of ~5 s (it carries ~400k types). Batch targets into fewer calls.
- Encrypted or obfuscated `global-metadata.dat` → Inspector fails: get the decrypted file with `ld-lab`, or stay on the untyped project.
- Without the typed project everything below still works, just with raw offsets.

## 2. Decompile

From Git Bash (slug = lowercase game name with dashes, e.g. `tangle-fest`; every path is a Linux path):

```sh
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*' wsl -d Ubuntu-24.04 -u root --exec bash \
  /mnt/c/Users/$USERNAME/.claude/skills/game-ripper/scripts/ghidra_decomp.sh <slug> \
  "/mnt/c/Claude/Asset Ripper/Games need ripped/_work/merged/lib/arm64-v8a/libil2cpp.so" \
  "/mnt/c/Claude/Asset Ripper/Research/<Game> v<ver>/il2cpp-methods.tsv" \
  "/mnt/c/Claude/Asset Ripper/Research/<Game> v<ver>/decomp/<topic>.c" \
  [--callers|--both] 'BoardRules\$\$' 'LevelData\$\$get_' 0x6496894
```

- `--exec` is required: plain `wsl ... bash` re-joins the arguments through a shell and breaks regexes with `$`, `(`, `|`.
- Targets: `0xRVA`, or an extended regex on the TSV names (a whole class: `'Type\$\$'`). Up to 300 per call. Create the `decomp\` folder first.
- `<so>` may be `-` once `/root/targets/<slug>/libil2cpp.so` exists (the script copies it there, so deleting `_work` is safe).
- Output per method: the C# name, RVA, address and size, the pseudocode with direct callees already named from the TSV, then `// const` lines giving the value behind each `DAT_`/`UNK_` global (i32, f32, i64, f64). Constants in `.rodata` are the formula numbers (read the f32 for float fields); `writable` ones are runtime state.
- `--callers` lists direct `BL`/`B` call sites of each target, named by the nearest TSV method at or before the call site (arm64 only). Virtual, interface, delegate and coroutine (`MoveNext`) calls go through tables and are not found; the name can belong to a neighbouring compiler-generated method that the TSV lacks.
- 32-bit `armeabi-v7a` only: decompiling still works; `--callers` does not.
- Failure → `/root/targets/<slug>/headless.log`.

## 3. Read the logic

- Follow each "Chưa biết" item from its entry method to the value it produces: decompile the entry, then the callees it names, then `--callers` to see who triggers it. A formula counts as found when you can write it with its real constants and the method + RVA it came from.
- Cross-check one value against data (a ScriptableObject or level asset) before trusting a chain of reads.
- Badge: **Từ code**, citing `Type$$Method @ RVA`. A value still read from remote config at runtime stays in "Chưa biết".

## 4. When the quick path is not enough (rare)

Without auto-analysis, Ghidra has no global cross-references, no virtual-call resolution and little type propagation. If you need data xrefs ("who reads this global or field everywhere"), a full analysis is needed: `scripts/ghidra_snapshot.sh` runs REA's 1–2 h analysis in the user's own terminal (launched from Claude Code it gets reaped under host memory pressure), then the `rea` MCP tools work on `/root/targets/<slug>/libil2cpp.rea-snapshot` (there, Ghidra address = file offset + 0x104000 on the builds seen so far; check one getter). Most rips never need this.

## 5. Clean up

`/root/targets/<slug>/` holds the `.so` copy and the Ghidra projects (a few hundred MB; the typed one in `iir/` adds about 1 GB with `metadata.json` and the header). Offer deletion: `wsl -d Ubuntu-24.04 -u root rm -rf /root/targets/<slug>`.
