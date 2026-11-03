"""Extract every AudioClip (UnityPy) from a merged Unity Android folder, dedupe by SHA1,
verify headers, and sort into SFX/ and Music/.
usage: python -I extract_audio.py <merged_dir> <out_dir>
Exit text ends with counts; any FAIL lines mean: fall back to AssetRipper (see SKILL.md)."""
import sys, os, hashlib
import UnityPy

root, out = sys.argv[1], sys.argv[2]
sfx_dir, music_dir = os.path.join(out, "SFX"), os.path.join(out, "Music")
os.makedirs(sfx_dir, exist_ok=True); os.makedirs(music_dir, exist_ok=True)
MUSIC_WORDS = ("music", "bgm", "bg_", "bg-", "theme", "loop", "ambient", "soundtrack")
seen = set()
found = written = failed = bad = 0

def is_music(name, data, ext):
    n = name.lower()
    if any(w in n for w in MUSIC_WORDS):
        return True
    return len(data) > (500_000 if ext == ".ogg" else 5_000_000)

paths = []
for dp, _, fs in os.walk(os.path.join(root, "assets")):
    for f in fs:
        paths.append(os.path.join(dp, f))

for p in paths:
    if ".split" in p and not p.endswith(".split0"):
        continue  # UnityPy merges splits when loading split0
    try:
        env = UnityPy.load(p)
    except Exception:
        continue
    for obj in env.objects:
        if obj.type.name != "AudioClip":
            continue
        found += 1
        try:
            clip = obj.read()
            samples = clip.samples
        except Exception as e:
            failed += 1
            print("FAIL", os.path.relpath(p, root), e)
            continue
        for name, data in samples.items():
            h = hashlib.sha1(data).hexdigest()
            if h in seen:
                continue
            seen.add(h)
            base, ext = os.path.splitext(name)
            head = data[:4]
            if (ext == ".ogg" and head != b"OggS") or (ext == ".wav" and head != b"RIFF"):
                bad += 1
                print("BADHEADER", name)
                continue
            d = music_dir if is_music(name, data, ext) else sfx_dir
            dest = os.path.join(d, name); i = 1
            while os.path.exists(dest):
                dest = os.path.join(d, f"{base}_{i}{ext}"); i += 1
            with open(dest, "wb") as fh:
                fh.write(data)
            written += 1

print(f"AudioClip objects: {found}  unique files written: {written}  failed: {failed}  bad headers: {bad}")
