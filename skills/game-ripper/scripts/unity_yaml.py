"""Load AssetRipper-exported Unity YAML (ScriptableObjects / level assets) safely.
usage (import): from unity_yaml import load, ints
 - load(path)   -> the MonoBehaviour dict
 - ints(value)  -> decode Unity's hex little-endian List<int> strings
                   e.g. '000000000500000013000000' -> [0, 5, 19]"""
import re, struct, yaml

class _L(yaml.SafeLoader):
    pass
_L.add_multi_constructor("tag:unity3d.com,2011:", lambda l, s, n: l.construct_mapping(n, deep=True) if isinstance(n, yaml.MappingNode) else None)

def _hexfix(txt):  # quote long hex values so YAML doesn't read them as numbers
    return re.sub(r'^(\s*\w+: )([0-9a-f]{8,})$', r'\1"\2"', txt, flags=re.M)

def load(path):
    with open(path, encoding="utf-8") as f:
        doc = yaml.load(_hexfix(f.read()), Loader=_L)
    return doc.get("MonoBehaviour", doc) if isinstance(doc, dict) else doc

def ints(v):
    if isinstance(v, str) and v and len(v) % 8 == 0:
        b = bytes.fromhex(v)
        return list(struct.unpack("<%di" % (len(b) // 4), b))
    return v if isinstance(v, list) else []
