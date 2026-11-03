"""Merge an .xapk/.apk (and every split .apk inside it) into one folder Unity tools can read.
usage: merge_xapk.py <file.xapk> <out_dir>
Prints manifest info (package, name, version) as JSON on the last line."""
import sys, os, io, json, zipfile

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
info = {}

def extract_apk(z):
    for n in z.namelist():
        if n.endswith("/"):
            continue
        dest = os.path.join(out, n)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with z.open(n) as r, open(dest, "wb") as w:
            w.write(r.read())

with zipfile.ZipFile(src) as z:
    names = z.namelist()
    if "manifest.json" in names:
        m = json.loads(z.read("manifest.json").decode("utf-8-sig"))
        info = {"package": m.get("package_name"), "name": m.get("name"), "version": m.get("version_name")}
    apks = [n for n in names if n.lower().endswith(".apk")]
    if apks:
        for a in apks:
            with zipfile.ZipFile(io.BytesIO(z.read(a))) as inner:
                extract_apk(inner)
            print("merged", a)
    else:
        extract_apk(z)  # plain .apk
print(json.dumps(info, ensure_ascii=False))
