# Symptom → fix

- `extract_audio.py` finds 0 AudioClips, `assets/yoo/<Package>/*.bundle` present, header not `UnityFS` (e.g. `15 2e 29 34`) → YooAsset XOR: XOR every byte with `first_byte ^ 0x55` (seen 0x40, Amaze Away). Write decrypted bundles into `<dir>/assets/` (the script only walks `assets/`).
- 0 AudioClips, `assets/BuildinFiles/*` start with 32 zero bytes, `UnityFS` at offset 32 → YooAsset offset encryption: drop the first 32 bytes (Arrows Mania). Files starting `CMB1` are Lua/other, skip.
- Cocos Creator build (`lib/*/libcocos.so`, audio at `assets/assets/<bundle>/native/xx/<uuid>.mp3`) → names are in `assets/assets/<bundle>/cc.config.*.json`: `uuids[i]` (prefix = `native/` folder) ↔ `paths[str(i)][0]`.
- AssetRipper API returns 415 → send form-urlencoded: `curl -X POST --data-urlencode "Path=<win path>"`; build the path with `cygpath -w` per game (a literal `\\$p` is not expanded).
