# Zword: Windows-native fallback for IL2CPP code

Zword 0.2.0 (`C:\Claude\Asset Ripper\Tools\zword\zword.exe`, built from `sai2fast/zword` tag v0.2.0) decompiles `libil2cpp.so` on Windows with no WSL. It is the **fallback** for the code deep-dive, not the default: Ghidra stays the formula reader.

## When to reach for it

| Situation | Tool |
| --- | --- |
| WSL is down (`HCS_E_SERVICE_NOT_AVAILABLE`, "Virtual Machine Platform is not enabled") | Zword |
| Control flow, which methods a rule calls, integer constants, null/ad/reward branches | Zword is enough |
| Who calls a method (`callers`, includes tail jumps) | Zword (about 3 s) |
| A **float formula** (speeds, curves, multipliers, `* 0.5`) | Ghidra. Zword prints float math as `__aarch64_float_bits32_multiply(...)` intrinsics and drops the literal |
| `armeabi-v7a`-only build (32-bit) | Ghidra. Zword stops with `has no verified ARM32 code mode` on stripped ARM32 |

Measured on Colony Flow v1.0.78 (arm64, 138 MB `.so`, 2026-12-09): first call 4.5 s including import, then about 0.75 s per method; output 2-3x shorter than Ghidra's with no `DAT_`/`undefined`/`unaff_` names.

## Recipe (Git Bash)

```sh
export ZWORD_TRUST_WINDOWS_SIDS=S-1-15-2-3557520199-3666692283-3112367039-3524159787-2791857073-3163583606-3692855932
Z="/c/Claude/Asset Ripper/Tools/zword/zword.exe"; ST="C:/Users/$USERNAME/AppData/Local/zword/store"
SO=".../_work/merged/lib/arm64-v8a/libil2cpp.so"   # or a copy in Research\<Game> v<ver>\
```

The SID is the Claude desktop app's own sandbox container: without it every call warns that the store folder has a public ACL.

1. **Names, once per game** (about 25 s): `python -I scripts/tsv2zword.py "$SO" "Research/<Game> v<ver>/il2cpp-methods.tsv" edits.json`, split into chunks of at most 4096, and load each with `"$Z" annotate "$SO" --store "$ST" --edits @chunkNNN.json --budget-ms 120000`. Every chunk must print `"status":"applied"` (or `unchanged` on a rerun); a batch is all-or-nothing, so read the first `errors[].message` of a `rejected` one. The script already enforces Zword's name rules: unique (overloads get `_<addr>`), at most 128 bytes, no leading `__`, nothing shaped like `sub_<hex>`, `v<n>`, `stack_`, `unknown`, `undefined`. Check with `"$Z" annotations "$SO" --store "$ST"`: `kinds.function_name` equals the script's count.
2. **Address**: the TSV RVA column is a file offset; the ELF virtual address = offset + (PT_LOAD vaddr - offset). On the Unity arm64 builds seen so far that delta is `+0x4000`, and Ghidra's address = vaddr + 0x100000. `tsv2zword.py` does the mapping.
3. **Decompile**: `"$Z" decompile "$SO" 0x<vaddr> --assume-entry --store "$ST"`; the JSON field `pseudocode` holds the C. `--assume-entry` is required: Zword's function index never reaches IL2CPP methods (they are called only through metadata pointer tables), so without it the address reads as data.
4. **Callers**: `"$Z" callers "$SO" 0x<vaddr> --store "$ST" --budget-ms 300000` → `callers[]` with annotated names and `via` (`call`, `tail_jump`).
5. Save output as `Research\<Game> v<ver>\decomp\zword\<topic>.c`, cite `Type$$Method @ RVA` as with Ghidra.

## Reading its output

- `sub_3ab6798(g_...)` blocks guarded by a one-byte flag are IL2CPP method-metadata initialisation; skip them. `sub_3ab6a44` (address varies per game) throws NullReferenceException.
- Zword does not know IL2CPP throw helpers never return, and `_Noreturn` signatures are ignored. A short method (a getter that tail-jumps) runs on into the next method's code: stop reading at the next TSV address after the target.
- Virtual calls show as `(*v->field_388)(...)`: the field offset is the vtable slot, resolve it from the Cpp2IL DiffableCs like Ghidra's `*(param_1 + 0x388)`.
- `inferred` / `partial` in the JSON is expected for IL2CPP; badge claims from it **Từ code** only after checking one value against data.

## Clean up

The store (`%LOCALAPPDATA%\zword\store`) grows by the `.so` size per game; delete a game's binary with the store folder when the rip is done, or the whole folder. To rebuild or upgrade (no prebuilt release exists yet): `git clone --depth 1 --branch <tag> https://github.com/sai2fast/zword.git` into a new folder, `cargo +stable build --release --locked --bin zword --bin zword-mcp` (8 min, 1.2 GB with build output; `+stable` skips downloading the pinned toolchain), copy the two `.exe` from `target\release\` to `Tools\zword\`, then delete the clone.
