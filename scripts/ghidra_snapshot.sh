#!/usr/bin/env bash
# One-time Ghidra analysis of a game's libil2cpp.so into a snapshot REA reloads in seconds.
# Run as root in WSL Ubuntu-24.04, from the user's own terminal (takes 1-2 h, several GB RAM):
#   wsl -d Ubuntu-24.04 -u root bash /mnt/c/Users/<user>/.claude/skills/game-ripper/scripts/ghidra_snapshot.sh <slug> <libil2cpp.so as /mnt/c/... path>
set -euo pipefail
slug=$1 src=$2
dir=/root/targets/$slug
snap=$dir/libil2cpp.rea-snapshot
mkdir -p "$dir"
if [[ -s $snap ]]; then echo "Snapshot already exists: $snap"; exit 0; fi
[[ -f $dir/libil2cpp.so ]] || cp "$src" "$dir/libil2cpp.so"
export GHIDRA_INSTALL_DIR=/opt/ghidra_12.1.4_PUBLIC JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
export GHIDRA_HEADLESS_MAXMEM=6G REA_GHIDRA_STARTUP_TIMEOUT_MS=14400000
cd "$dir"
echo "Started $(date) on $dir/libil2cpp.so. Takes 1-2 h; keep this window open."
set +e
time rea analyze "$dir/libil2cpp.so" --provider ghidra --snapshot "$snap" --format json > analyze.json 2> analyze.err
code=$?
echo "exit=$code finished $(date)"
ls -la "$dir"
[[ $code -ne 0 ]] && tail -20 analyze.err
exit $code
