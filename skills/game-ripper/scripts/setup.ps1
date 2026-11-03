# One-time setup: Python venv with UnityPy + pyyaml at C:\Claude\Asset Ripper\Tools\venv
$v = "C:\Claude\Asset Ripper\Tools\venv"
if (-not (Test-Path "$v\Scripts\python.exe")) {
  python -m venv $v
  & "$v\Scripts\pip.exe" install UnityPy pyyaml
}
"$v\Scripts\python.exe"
