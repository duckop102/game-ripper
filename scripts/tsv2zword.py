"""il2cpp-methods.tsv -> Zword annotate edits (function_name at ELF virtual address).

The TSV RVA column is Cpp2IL's file offset. Map it through the ELF PT_LOAD headers.
Usage: python -I tsv2zword.py <libil2cpp.so> <il2cpp-methods.tsv> <out.json>
"""
import json
import re
import struct
import sys


def load_segments(path):
    with open(path, "rb") as f:
        head = f.read(64)
        if head[:4] != b"\x7fELF":
            raise SystemExit("not an ELF file")
        is64 = head[4] == 2
        if is64:
            phoff, = struct.unpack_from("<Q", head, 0x20)
            phentsize, phnum = struct.unpack_from("<HH", head, 0x36)
        else:
            phoff, = struct.unpack_from("<I", head, 0x1C)
            phentsize, phnum = struct.unpack_from("<HH", head, 0x2A)
        f.seek(phoff)
        table = f.read(phentsize * phnum)
    segs = []
    for i in range(phnum):
        e = table[i * phentsize:(i + 1) * phentsize]
        if is64:
            p_type, _flags, off, vaddr, _pa, filesz = struct.unpack_from("<IIQQQQ", e)
        else:
            p_type, off, vaddr, _pa, filesz = struct.unpack_from("<IIIII", e)
        if p_type == 1 and filesz:
            segs.append((off, off + filesz, vaddr))
    return segs


def to_vaddr(segs, offset):
    for start, end, vaddr in segs:
        if start <= offset < end:
            return vaddr + offset - start
    return None


def clean(name):
    # Keep it readable and C-identifier-ish: Ns.Type$$Method -> Ns_Type__Method
    # Zword rules: 1-128 bytes, unique, and not shaped like its own generated names
    # (sub_<hex>, v<n>, stack_<hex>, unknown_, undefined_, leading __).
    name = name.replace("$$", "__")
    name = re.sub(r"[^0-9A-Za-z_]", "_", name).lstrip("_") or "anon"
    # Checked without the trailing "_" because overloads later get "_<addr>" appended.
    if re.match(r"(sub(_|$)|v\d|stack(_|$)|unknown|undefined|\d)", name):
        name = "il2cpp_" + name
    return name[:110]


def main():
    so, tsv, out = sys.argv[1:4]
    segs = load_segments(so)
    edits, seen, names, skipped = [], set(), set(), 0
    with open(tsv, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2:
                continue
            try:
                off = int(parts[0], 16)
            except ValueError:
                continue
            va = to_vaddr(segs, off)
            if va is None or va in seen:
                skipped += 1
                continue
            seen.add(va)
            name = clean(parts[1])
            if name in names:  # Zword names are unique per binary; overloads get the address
                name = f"{name}_{va:x}"
            names.add(name)
            edits.append({"kind": "function_name", "address": hex(va), "value": name})
    with open(out, "w", encoding="utf-8") as f:
        json.dump(edits, f)
    print(f"{len(edits)} names, {skipped} skipped (duplicate address or outside a segment)")


if __name__ == "__main__":
    main()
