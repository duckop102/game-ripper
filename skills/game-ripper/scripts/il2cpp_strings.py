"""Dump IL2CPP string literals (metadata v24+). Log messages often state game rules.
usage: il2cpp_strings.py <global-metadata.dat> <out.txt>"""
import struct, sys
b = open(sys.argv[1], "rb").read()
magic, ver = struct.unpack_from("<Ii", b, 0)
off, size, doff, dsize = struct.unpack_from("<4i", b, 8)
out = []
for i in range(size // 8):
    ln, idx = struct.unpack_from("<Ii", b, off + i * 8)
    out.append(b[doff + idx: doff + idx + ln].decode("utf-8", "replace"))
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(out))
print(f"metadata v{ver}: {len(out)} literals")
