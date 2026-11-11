# Code deep-dive: IL2CPP method bodies with REA + Ghidra

Cpp2IL gives structure only (classes, fields, signatures, RVAs); the bodies, i.e. the formulas, live as ARM machine code in `libil2cpp.so`. REA decompiles them through Ghidra, which runs inside WSL `Ubuntu-24.04` (Windows Ghidra cannot load an ARM ELF). The `rea` MCP server is already registered against WSL, so every path you pass it is a Linux path: `/root/targets/...` or `/mnt/c/...`.

If REA tools are missing or a call fails on registration/provider, read the `reverse-engineer-anything` skill's `references/connection-and-recovery.md`; the WSL launch line is in memory note `rea-wsl-setup`.

## 1. Snapshot (start first, it is the long pole)

Slug = lowercase game name with dashes (`buzzy-bus`). Check: `wsl -d Ubuntu-24.04 -u root test -s /root/targets/<slug>/libil2cpp.rea-snapshot && echo ok`.

Missing → at the very start of teardown, hand the user this command for **their own terminal**, then carry on with configs and levels while it runs:

```
wsl -d Ubuntu-24.04 -u root bash /mnt/c/Users/<user>/.claude/skills/game-ripper/scripts/ghidra_snapshot.sh <slug> "/mnt/c/Claude/Asset Ripper/Games need ripped/_work/merged/lib/<abi>/libil2cpp.so"
```

Replace `<user>` with the Windows user name (`echo $USERNAME`) before handing the command over.

Launching it from a Claude Code shell gets it reaped under host memory pressure (16 GB host, Unity/Figma/Chrome open; it died at 36 min once). The script copies the `.so` into `/root/targets/<slug>/`, so deleting `_work` afterwards is safe. Done = the user's terminal prints `exit=0` and the snapshot file exists.

## 2. Name map

Cpp2IL with RVAs (about 20 s):
`Tools\Cpp2IL.exe --force-binary-path <so> --force-metadata-path <global-metadata.dat> --force-unity-version <ver> --use-processor attributeinjector --output-as diffable-cs --output-to <scratch>\cpp2il`
then `python -I scripts\il2cpp_symbols.py build <scratch>\cpp2il\DiffableCs "Research\<Game> v<ver>\il2cpp-methods.tsv"`.
Each row: `RVA<TAB>Namespace.Type$$Method<TAB>Assembly`. Find targets by grepping the TSV (`CoinProvider\$\$Get`). Field offsets come from `[FieldOffset(Offset = "0x8")]` in the same DiffableCs file, which turns `*(param_1 + 8)` into `_service`.

## 3. Open and pin the image base

`open_binary` with path `/root/targets/<slug>/libil2cpp.so`, `snapshot_path` `/root/targets/<slug>/libil2cpp.rea-snapshot`, provider `ghidra`.
Address in Ghidra = image base + RVA. The base is not yet verified for this setup (Ghidra commonly rebases ELF `.so` to `0x10000` for 32-bit, `0x100000` for 64-bit): read it from `list_segments`, then decompile one short known method (an 8-byte `.ctor` or a getter) at base + RVA and confirm the function starts there with matching size. Write the confirmed base into `Research\<Game> v<ver>\notes.md` and into memory note `rea-wsl-setup` the first time.

## 4. Read the logic

- Decompile with `procedure_pseudo_code` (one method) or `batch_decompile` (a whole class's RVAs). Then rename calls offline: save the pseudocode and run `python -I scripts\il2cpp_symbols.py annotate <tsv> <base hex> < in.c > out.c`. REA renames (`set_address_name`) block snapshot saves, so names stay in the text only.
- Who triggers it: `procedure_callers` / `xrefs` on the address, then map callers back through the TSV.
- Follow each "Chưa biết" item from its entry method to the value it produces. A formula counts as found when you can write it with its real constants and the method + address it came from.
- Badge: **Từ code**, citing `Type$$Method @ address`. A value still read from remote config at runtime stays in "Chưa biết".

## 5. Close

`close_binary` when done. Snapshot + `.so` stay in `/root/targets/<slug>/` (hundreds of MB to a few GB); offer the user deletion with `wsl -d Ubuntu-24.04 -u root rm -rf /root/targets/<slug>`.
