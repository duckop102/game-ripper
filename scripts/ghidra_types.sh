#!/usr/bin/env bash
# One-time per game: build a typed Ghidra project with Il2CppInspectorRedux, so ghidra_decomp.sh prints
# this->field names, typed parameters and named methods instead of *(param_1 + 0x44).
# ~9 min for a 116 MB .so (header parse ~2 min, naming ~6.5 min), 6 GB heap. Run in the background.
# Run as root in WSL Ubuntu-24.04:
#   wsl -d Ubuntu-24.04 -u root --exec bash <skill>/scripts/ghidra_types.sh <slug> <libil2cpp.so> <global-metadata.dat> [unity version]
set -euo pipefail
slug=$1 so=$2 meta=$3 unity=${4:-}
dir=/root/targets/$slug; w=$dir/iir
here=$(cd "$(dirname "$0")" && pwd)
G=$(ls -d /opt/ghidra_*_PUBLIC | sort -V | tail -1)
I=/opt/il2cppinspector/legacy/Il2CppInspectorRedux.Legacy.CLI-linux-x64/Il2CppInspector
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64 GHIDRA_INSTALL_DIR=$G DOTNET_ROOT=/opt/dotnet

# Tools (first use only): .NET 10 runtime, Il2CppInspectorRedux legacy CLI 2026.2, PyGhidra from Ghidra's own wheels.
if [[ ! -x /opt/dotnet/dotnet ]]; then
  curl -sSL -o /tmp/dotnet-install.sh https://dot.net/v1/dotnet-install.sh
  bash /tmp/dotnet-install.sh --runtime dotnet --channel 10.0 --install-dir /opt/dotnet > /dev/null
fi
if [[ ! -x $I ]]; then
  mkdir -p /opt/il2cppinspector/legacy && cd /opt/il2cppinspector
  curl -sSL -o l.zip https://github.com/LukeFZ/Il2CppInspectorRedux/releases/download/2026.2/Il2CppInspectorRedux.Legacy.CLI-linux-x64.zip
  python3 -c "import zipfile;zipfile.ZipFile('l.zip').extractall('legacy')" && rm l.zip && chmod +x "$I"
fi
if [[ ! -x /opt/pyghidra-venv/bin/python ]] || ! /opt/pyghidra-venv/bin/python -c 'import pyghidra' 2>/dev/null; then
  python3 -m venv /opt/pyghidra-venv
  /opt/pyghidra-venv/bin/pip install -q --no-index --find-links "$G/Ghidra/Features/PyGhidra/pypkg/dist" pyghidra
fi

mkdir -p "$w/in"
[[ -f $dir/libil2cpp.so ]] || cp "$so" "$dir/libil2cpp.so"
[[ "$meta" -ef "$w/in/global-metadata.dat" ]] || cp "$meta" "$w/in/global-metadata.dat"
cd "$w"
start=$(date +%s)
"$I" -i "$dir/libil2cpp.so" -m in/global-metadata.dat -t Ghidra -p il2cpp.py -h cpp -o metadata.json --select-outputs \
  ${unity:+--unity-version "$unity"} > inspector.log 2>&1 || { tail -20 inspector.log; exit 1; }
grep -E 'binary version|Selected Unity' -A1 inspector.log | head -4
rm -rf typed && mkdir typed
/opt/pyghidra-venv/bin/python -m pyghidra.ghidra_launch -X mx6g --install-dir "$G" ghidra.app.util.headless.AnalyzeHeadless \
  "$w/typed" il2cpp -import "$dir/libil2cpp.so" -noanalysis -loader ElfLoader -loader-imagebase 0 \
  -scriptPath "$here;$w" -postScript ParseIl2cppHeader.java "$w/cpp/appdata/il2cpp-types.h" -postScript il2cpp.py > typed.log 2>&1
grep -q 'Script execution complete' typed.log || { echo "typed project failed, see $w/typed.log"; grep -E 'ERROR|STOP|Traceback' typed.log | head; exit 1; }
grep -h 'ParseIl2cppHeader:' typed.log
rm -rf cpp/framework cpp/user cpp/*.vcxproj* cpp/*.sln  # keep appdata/il2cpp-types.h and metadata.json for reference
echo "typed project ready in $(( $(date +%s) - start )) s: $w/typed (ghidra_decomp.sh uses it automatically)"
