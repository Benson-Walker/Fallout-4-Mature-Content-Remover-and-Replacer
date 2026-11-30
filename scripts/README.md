# Scripts

All of them **only read** the game folder, the registry/prefix and your saves/INIs.
They write only inside this project: `environment/` and `backups/`.

| Job | Windows (PowerShell 5.1+) | Linux (Python 3.8+) |
|---|---|---|
| Inspect the install (Gate 0) | `Inspect-Fallout4.ps1 [-GamePath D] [-NoHash] [-Redact]` | `inspect_fallout4.py [--game-path D --prefix P] [--no-hash] [--redact]` |
| Baseline manifest of the game folder | `Baseline-Manifest.ps1 -Mode Create [-IncludeArchives]` | `baseline_manifest.py create [--include-archives]` |
| Check the original is unchanged | `Baseline-Manifest.ps1 -Mode Verify` (exit 1 = changed) | `baseline_manifest.py verify` (exit 1 = changed) |
| Gore + screen blood off, stat videos never at startup, in the **Teen profile's** INI (`-Undo` reverses) | `Set-TeenProfileGore.ps1 -ProfilePath P [-Undo]` | — |
| **Pre-launch check, the only way to start the game** (`-Record` after the audit; `-Launch` to play, after approval) | `Start-TeenFallout4.ps1 [-Record \| -Launch]` | — |
| Back up the Teen Patch, other Teen mods and the profile (before each build session) | `Backup-TeenMods.ps1` | — |
| Back up saves/INIs/load order (+ folders) | `Backup-Fallout4UserData.ps1 [-ExtraPath P] [-Label L] [-SkipUserData]` | `backup_userdata.py [--extra P] [--label L] [--prefix P] [--skip-userdata]` |

Windows: run from PowerShell with `powershell -ExecutionPolicy Bypass -File .\<script>.ps1 …`
(it changes the policy for that one run only). No admin rights needed.

`-Redact` / `--redact` replaces your user name and profile path in the report, if you'd
rather not send them.

Testing status (2026-11-28): the Linux scripts were run against a mock Steam/Proton
layout (version reading, DLC/Creations detection, existing-mod warnings, baseline
create/verify with tampering, backup + `sha256sum -c`). The Windows scripts were
checked by review only. They haven't been run on Windows yet, so the first run at
Gate 0 is also their test.
