#!/usr/bin/env bash
# Decompile IL2CPP methods (and list their direct callers) with plain Ghidra headless in WSL. No REA, no snapshot.
# First call imports the .so without auto-analysis (~1 min); later calls reuse the saved project.
# Run as root in WSL Ubuntu-24.04:
#   wsl -d Ubuntu-24.04 -u root bash <skill>/scripts/ghidra_decomp.sh <slug> <libil2cpp.so|-> <il2cpp-methods.tsv|-> <out.c> [--callers|--both] <target>...
# target: 0xRVA, or an extended regex matched against the method names in the TSV (e.g. 'BoardRules\$\$', 'LevelData\$\$get_').
# All paths are Linux paths (/mnt/c/...). <libil2cpp.so> may be '-' once /root/targets/<slug>/libil2cpp.so exists.
set -euo pipefail
slug=$1 src=$2 tsv=$3 out=$4; shift 4
mode=decomp
case ${1:-} in --callers) mode=callers; shift ;; --both) mode=both; shift ;; esac
[[ $# -gt 0 ]] || { echo "no targets"; exit 2; }
dir=/root/targets/$slug
mkdir -p "$dir/proj"
[[ -f $dir/libil2cpp.so ]] || cp "$src" "$dir/libil2cpp.so"

targets=$dir/targets.tsv; : > "$targets"
for t in "$@"; do
  if [[ $t =~ ^0[xX][0-9a-fA-F]+$ ]]; then
    hex=$(printf '%08X' "$t")
    name=$([[ $tsv != - ]] && R=$hex awk -F'\t' '$1==ENVIRON["R"]{print $2; exit}' "$tsv" || true)
    printf '%s\t%s\n' "$hex" "${name:-rva_$hex}" >> "$targets"
  else
    [[ $tsv != - ]] || { echo "regex target '$t' needs the TSV"; exit 2; }
    RE=$t awk -F'\t' '$2 ~ ENVIRON["RE"] {print $1 "\t" $2}' "$tsv" >> "$targets"
  fi
done
n=$(wc -l < "$targets")
echo "$n targets"; [[ $n -gt 0 ]] || exit 3
[[ $n -le 300 ]] || { echo "too many targets ($n): narrow the regex"; exit 3; }

export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64 MAXMEM=${MAXMEM:-4G}
G=$(ls -d /opt/ghidra_*_PUBLIC | sort -V | tail -1)
here=$(cd "$(dirname "$0")" && pwd)
proj=$dir/proj
if [[ -f $dir/iir/typed/il2cpp.gpr ]]; then proj=$dir/iir/typed; echo "typed project (ghidra_types.sh)"; fi
if [[ -f $proj/il2cpp.gpr ]]; then src_args=(-process libil2cpp.so); else src_args=(-import "$dir/libil2cpp.so"); fi
start=$(date +%s)
"$G/support/analyzeHeadless" "$proj" il2cpp "${src_args[@]}" -noanalysis \
  -scriptPath "$here" -postScript Il2cppDecomp.java "$out" "$targets" "$tsv" "$mode" > "$dir/headless.log" 2>&1 || {
  echo "Ghidra failed, see $dir/headless.log"; tail -25 "$dir/headless.log"; exit 1; }
grep -h 'Il2cppDecomp:' "$dir/headless.log" | tail -1
echo "done in $(( $(date +%s) - start )) s -> $out"
