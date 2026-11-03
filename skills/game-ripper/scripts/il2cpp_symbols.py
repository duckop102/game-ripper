"""Build an RVA -> method-name map from Cpp2IL diffable-cs output (run with --use-processor attributeinjector).

Usage:
  python il2cpp_symbols.py build <DiffableCs dir> <out.tsv>
  python il2cpp_symbols.py annotate <map.tsv> <image_base hex> < pseudocode.c   # rewrites FUN_xxx / DAT calls to names
"""
import os
import re
import sys

TYPE_RE = re.compile(r'^\s*(?:\[[^\]]*\]\s*)*(?:(?:public|private|protected|internal|static|sealed|abstract|partial|readonly|ref|unsafe|new)\s+)*(class|struct|interface|enum|record)\s+([A-Za-z_][\w`<>,\s]*?)(?:\s*:|\s*where|\s*$|\s*\{)')
ADDR_RE = re.compile(r'\[Address\(RVA = "0x([0-9A-Fa-f]+)"')
METHOD_RE = re.compile(r'([A-Za-z_.][\w.]*|\.ctor|\.cctor|operator\s*\S+)\s*(?:<[^()]*>)?\s*\(')


def build(root, out_path):
    rows = []
    for dirpath, _, files in os.walk(root):
        for name in files:
            if not name.endswith('.cs'):
                continue
            path = os.path.join(dirpath, name)
            assembly = os.path.relpath(path, root).split(os.sep)[0]
            namespace = ''
            stack = []  # (type name, brace depth at which it was opened)
            depth = 0
            pending_type = None
            pending_rva = None
            with open(path, encoding='utf-8', errors='replace') as f:
                for line in f:
                    s = line.strip()
                    if s.startswith('namespace '):
                        namespace = s[len('namespace '):].rstrip('{; ').strip()
                    m = TYPE_RE.match(line)
                    if m and not s.startswith('//'):
                        pending_type = re.sub(r'\s+', '', m.group(2))
                    a = ADDR_RE.search(line)
                    if a:
                        pending_rva = int(a.group(1), 16)
                    elif pending_rva is not None and '(' in s and not s.startswith('['):
                        mm = METHOD_RE.search(s.split('(')[0] + '(')
                        meth = mm.group(1).split('.')[-1] if mm else 'unknown'
                        if stack and meth == stack[-1][0].split('<')[0].split('`')[0]:
                            meth = '.cctor' if re.match(r'(\w+\s+)*static\s', s) else '.ctor'
                        type_path = '.'.join(t for t, _ in stack) or '?'
                        full = (namespace + '.' if namespace else '') + type_path + '$$' + meth
                        rows.append((pending_rva, full, assembly))
                        pending_rva = None
                    opens, closes = line.count('{'), line.count('}')
                    if pending_type and opens:
                        stack.append((pending_type, depth + 1))
                        pending_type = None
                    depth += opens - closes
                    while stack and depth < stack[-1][1]:
                        stack.pop()
    rows.sort()
    with open(out_path, 'w', encoding='utf-8') as f:
        for rva, full, assembly in rows:
            f.write(f'{rva:08X}\t{full}\t{assembly}\n')
    print(f'{len(rows)} methods -> {out_path}')


def annotate(map_path, base_hex):
    base = int(base_hex, 16)
    names = {}
    with open(map_path, encoding='utf-8') as f:
        for line in f:
            rva, full, _ = line.rstrip('\n').split('\t')
            names.setdefault(int(rva, 16) + base, full)

    def sub(m):
        addr = int(m.group(2), 16)
        return names.get(addr, m.group(0))

    text = sys.stdin.read()
    sys.stdout.write(re.sub(r'\b(FUN|thunk_FUN|LAB|SUB)_([0-9a-fA-F]{6,})\b', sub, text))


if __name__ == '__main__':
    if sys.argv[1] == 'build':
        build(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'annotate':
        annotate(sys.argv[2], sys.argv[3])
