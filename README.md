<div align="center">

<img src="assets/banner.gif" alt="Game Ripper: a pixel-art synthwave sunset, a striped sun setting between neon-rimmed mountains and two skylines that pump like an equalizer, over a neon grid running toward the viewer, under the title and the line: sounds, levels and formulas, pulled out of Unity builds" width="100%"/>

<br/>

![Claude Code](https://img.shields.io/badge/Claude%20Code-skill-e8481c?style=flat-square)
![Version](https://img.shields.io/badge/release-v1.4.0-161616?style=flat-square)
![Platform](https://img.shields.io/badge/Windows-%2B%20WSL2-161616?style=flat-square)
![Engine](https://img.shields.io/badge/Unity-Mono%20%7C%20IL2CPP-161616?style=flat-square)
![Python](https://img.shields.io/badge/Python-UnityPy-161616?style=flat-square)

**Give Claude a game name or an APK. Get the sounds, and when you ask for more, the rules, levels and formulas.**

[Quick start](#-quick-start) · [Modes](#-two-modes) · [Pipeline](#-how-it-works) · [Evidence labels](#-evidence-labels) · [Layout](#-repository-layout) · [Legal](#%EF%B8%8F-legal-notice)

</div>

<br/>

## ✨ What it does

| | |
|---|---|
| 🔎 **Finds the game** | Give a name, it locates the exact Play Store package and verifies title and developer so a look-alike never gets ripped by mistake. |
| 📦 **Merges split builds** | Combines base APK, `config.*` splits and asset packs into one folder that tools can actually read. |
| 🎧 **Extracts every sound** | SFX and music, de-duplicated by SHA-1, header-checked, sorted into `SFX/` and `Music/`. |
| 🧩 **Rebuilds the project** | Exports ScriptableObjects, level data and configs with their real values. |
| 🧠 **Reads the code** | On IL2CPP builds, dumps the class structure and decompiles method bodies when a formula or reward rule matters. |
| 🆘 **Unblocks itself** | After two failed approaches it searches Awesome-REA by engine, version or exact error, then records the fix for next time. |
| 📊 **Reports with proof** | A single HTML artifact where every claim carries an evidence label, ending with an honest "unknown" section. |

<br/>

## 🎛 Two modes

| Mode | When | Output |
|---|---|---|
| 🎵 **Sound** *(default)* | "rip this game", "get me the sounds" | `Sounds Ripped/<Game> v<ver>/SFX` and `Music`, plus clip counts |
| 🔬 **Teardown** | "logic", "mechanics", "levels", "formulas" | Everything above, plus level data, configs, strings and a report artifact |

<br/>

## 🧭 How it works

```mermaid
flowchart LR
    A[Game name<br/>or APK/XAPK] --> B[Find and verify<br/>package]
    B --> C[Merge splits<br/>into one folder]
    C --> D{Mode}
    D -->|Sound| E[Extract audio<br/>UnityPy]
    E -->|Unity 6 format error| F[AssetRipper<br/>headless]
    F --> G[SFX / Music folders]
    E --> G
    D -->|Teardown| H[Export Unity project<br/>levels and configs]
    H --> I{IL2CPP?}
    I -->|Yes| J[Cpp2IL structure<br/>+ Ghidra bodies]
    I -->|No| K[Decompile<br/>Assembly-CSharp]
    J --> L[Analyse and label evidence]
    K --> L
    L --> M[HTML report]
    G --> N[Done: rename source,<br/>clean temp files]
    M --> N
```

<br/>

## 🚀 Quick start

### 1. Install the skill

```bash
gh auth login && gh auth setup-git          # private repo
git clone https://github.com/duckop102/game-ripper-skill.git ~/.claude/skills/game-ripper
```

### 2. Prepare the toolbox (one time)

The skill expects a working folder, `C:\Claude\Asset Ripper\` by default (edit the paths in `SKILL.md` to relocate it):

| Tool | Purpose | Needed for |
|---|---|---|
| [AssetRipper](https://github.com/AssetRipper/AssetRipper) (headless) | Export clips and projects when UnityPy cannot parse a build | Sound fallback, Teardown |
| [Cpp2IL](https://github.com/SamboyCoding/Cpp2IL) | IL2CPP class, field and enum structure | Teardown on IL2CPP |
| Python venv with UnityPy and PyYAML | Fast audio extraction, YAML parsing | Always |
| [Ghidra](https://github.com/NationalSecurityAgency/ghidra) 12 + JDK 21 inside WSL2 (no MCP needed) | Decompile method bodies, find callers, read constants | Formulas and rules from code |
| [Il2CppInspectorRedux](https://github.com/LukeFZ/Il2CppInspectorRedux) + .NET 10 + PyGhidra in WSL (installed on first use) | Field names and types in the pseudocode | Readable formulas |

Create the Python venv with the bundled script:

```powershell
powershell -File "$HOME\.claude\skills\game-ripper\scripts\setup.ps1"
```

### 3. Ask Claude

```text
rip game "<game name>"                       # sounds only
rip this apk, I want the level logic         # full teardown
how are rewards calculated in <game>?        # code deep-dive on the relevant methods
```

<br/>

## 🏷 Evidence labels

Teardown reports never state a rule without saying how it is known:

| Label | Meaning |
|---|---|
| 🟢 **Measured** | Read directly from data (levels, configs, counts) |
| 🔵 **From code** | Backed by a class, constant or log string |
| 🟡 **Inferred** | A reasoned guess, never presented as fact |

Every report closes with an **Unknowns** section: remote-config values, ad frequency, formulas hidden in method bodies, and how to fill each gap.

<br/>

## 📁 Repository layout

```text
game-ripper/
├── SKILL.md                    # the skill Claude loads
├── references/
│   ├── code-deep-dive.md       # IL2CPP decompile recipe
│   └── fixes.md                # symptom → fix notes
├── scripts/
│   ├── merge_xapk.py           # base + splits + asset packs → one folder
│   ├── extract_audio.py        # UnityPy audio export, dedupe, sort
│   ├── unity_yaml.py           # read Unity YAML and packed int lists
│   ├── il2cpp_strings.py       # strings from global-metadata.dat
│   ├── il2cpp_symbols.py       # RVA → C# method name map
│   ├── ghidra_decomp.sh        # quick headless Ghidra decompile (WSL)
│   ├── Il2cppDecomp.java       # Ghidra script: RVA → pseudocode, callers, constants
│   ├── ghidra_types.sh         # one-time typed project (Il2CppInspectorRedux names + types)
│   ├── ParseIl2cppHeader.java  # headless C header import for it
│   ├── ghidra_snapshot.sh      # optional full analysis for REA (WSL)
│   └── setup.ps1               # one-time Python venv
├── assets/
│   └── banner.gif
└── CHANGELOG.md
```

<br/>

## ⚠️ Known limits

- UnityPy cannot read some Unity 6000.x builds; the skill falls back to AssetRipper automatically.
- AssetRipper does not support Unity 6000.6 and newer; those builds are UnityPy only.
- Games that stream audio from a server, or ship FMOD/Wwise banks, will yield fewer clips than the game plays.
- Quick decompilation skips Ghidra's auto-analysis: callers are direct calls only (no virtual or delegate calls) and there are no data cross-references. The optional full analysis covers those but takes an hour or more; run it in your own terminal.

<br/>

## 📝 Changelog

Versions follow [SemVer](https://semver.org); see [CHANGELOG.md](CHANGELOG.md). Personal toolkit, not licensed for reuse.

<br/>

## ⚖️ Legal notice

This is a research and learning tool. Game assets, code and audio belong to their respective owners. Use it only on games you own or are licensed to analyse, follow the laws and terms of service that apply to you, and do not redistribute extracted material or ship it in your own products without permission. The authors take no responsibility for misuse.

<div align="center">
<br/>
<sub>Built for <a href="https://claude.com/claude-code">Claude Code</a> · Banner: original generated pixel art; text in <a href="https://fonts.google.com/specimen/Workbench">Workbench</a> and <a href="https://fonts.google.com/specimen/Jersey+10">Jersey 10</a> (OFL)</sub>
</div>
