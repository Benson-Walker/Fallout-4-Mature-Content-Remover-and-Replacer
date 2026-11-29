# 9. PC setup guide: from new PC to a ready Teen profile

For the new Windows PC (decision 5). **The game is never started**: not Play in Steam,
not `Fallout4.exe`, not `Fallout4Launcher.exe` (no-play rule). Download tools only from
the official sources listed. Each step says what to send back. Steps marked 🔌 get
easier once the remote tunnel (step 7) is up, because I can run them myself.

## 0. Before installing anything

1. Windows updates, then restart.
2. **OneDrive:** Windows often backs up *Documents* to OneDrive. The game keeps its saves
   and settings there, so turn that off: OneDrive → Settings → *Manage back up* → switch
   **Documents** off. (Inspection warns if it's still on.)
3. Make the folders (outside Program Files, outside OneDrive):
   ```
   C:\Modding\fo4-teen-conversion   ← this project
   C:\Modding\MO2                   ← Mod Organizer 2 (portable)
   C:\Modding\Tools\FO4Edit
   C:\Modding\Tools\RADVideoTools
   C:\Games\SteamLibrary            ← where the game gets installed
   ```
4. Clone or copy this repository to `C:\Modding\fo4-teen-conversion`.

## 1. Steam and the game (without starting it)

1. Install Steam from **store.steampowered.com**. Sign in.
2. Steam → Settings → **Storage** → add the library folder `C:\Games\SteamLibrary` and make it the default.
   (Mod tools work best outside `Program Files`.)
3. Buy **Fallout 4: Game of the Year Edition** (decision 6). Click **Install**, choose `C:\Games\SteamLibrary`.
4. Before or while it downloads: right-click Fallout 4 → **Properties**:
   - **Updates** → *Automatic updates*: **Only update this game when I launch it**.
   - **DLC** (or *Installed Content*): **untick** *Automatron*, *Far Harbor*, *Nuka-World*
     (version 1, decision 13), and the *High Resolution Texture Pack*. The game always
     loads any add-on whose files are present, so for v1 they mustn't be installed.
     They get ticked again for v2/v3. (If Steam doesn't offer these checkboxes, stop
     there and tell me. The fallback renames files, which needs your OK.)
5. When the download finishes, **don't press Play.** Close the window if Steam offers it.

## 2. Gate 0: inspection (read-only) 🔌

PowerShell (no admin):
```powershell
cd C:\Modding\fo4-teen-conversion\scripts\windows
powershell -ExecutionPolicy Bypass -File .\Inspect-Fallout4.ps1
```
Send me the `.md` report from `environment\`. It confirms the version, which add-ons
are present, the 9 Creation Club items, and that nothing is modded yet.

## 3. Gate 1: backup + baseline (read-only on the game) 🔌

```powershell
.\Backup-Fallout4UserData.ps1
.\Baseline-Manifest.ps1 -Mode Create -IncludeArchives
```
(The backup may find nothing yet, since the game hasn't created its settings and saves.
That's fine. The baseline takes a while.)

## 4. Mod Organizer 2 (portable instance)

1. Install the **Microsoft Visual C++ Redistributable (x64)** from Microsoft
   (`https://aka.ms/vs/17/release/vc_redist.x64.exe`). MO2 needs it.
2. Download MO2 from **github.com/ModOrganizer2/modorganizer/releases** (latest stable,
   2.5.2 or newer: the `.7z` archive, not a fork). Unpack into `C:\Modding\MO2`.
3. Start `ModOrganizer.exe` → **Create a portable instance** → game **Fallout 4** →
   point it at `C:\Games\SteamLibrary\steamapps\common\Fallout 4`.
4. Profiles (the ID-card icon) → **Create** `Teen Conversion`, ticking:
   - **Use profile-specific Save Games**
   - **Use profile-specific Game INI Files**
   - **Automatic Archive Invalidation**
   Select it as the active profile.
5. If MO2 says the game's INI files are missing (the launcher never ran), tell me: the
   profile's INIs can be made from the game's own `Fallout4_Default.ini` without starting anything.
6. Don't press MO2's **Run** button with Fallout 4 selected. That starts the game.

## 5. Tools (registered in MO2, so they see the Teen profile)

| Tool | Official source | Into |
|---|---|---|
| **FO4Edit** | nexusmods.com/fallout4/mods/2737 (Files tab; the program also links its GitHub) | `C:\Modding\Tools\FO4Edit` |
| **LOOT** | github.com/loot/loot/releases (installer) | default |
| **RAD Video Tools** (video frames) | radgametools.com → Bink → download `radtools.7z` (password `RAD`, as the site says) | `C:\Modding\Tools\RADVideoTools` |

In MO2: the gears icon → *Modify Executables* → add `FO4Edit.exe` and `LOOT.exe`. From
now on, **start FO4Edit and LOOT only from MO2**, with `Teen Conversion` selected.
Copy the files in `scripts\fo4edit\` (the `.pas` and `.txt`) into FO4Edit's `Edit Scripts` folder.

## 6. Profile settings 🔌

```powershell
.\Set-TeenProfileGore.ps1 -ProfilePath 'C:\Modding\MO2\profiles\Teen Conversion'
```

## 7. Remote tunnel (so I can run the read-only steps myself)

`docs/remote-access.md` (kept locally, not in the public repo): Windows' SSH server, `cloudflared`, my key, and the tunnel
shortcut. You open it when you want me connected, and close it to cut me off.

## 8. First read-only runs in FO4Edit 🔌

With the Teen profile: `TeenPatch_Survey`, `TeenPatch_ListAlcoholTobacco`,
`TeenPatch_ExportText`. Their detail files go to `spoilers\scans\` unopened. You can
read `TeenSurvey_summary.txt`.

## 9. Check nothing original changed 🔌

```powershell
.\Baseline-Manifest.ps1 -Mode Verify
```
Should say **UNCHANGED**. Then Gate 2 is done and we start version 1's reviews and installs.

## 10. The only way in (after Final gate B, decision 17)

- Steam: right-click Fallout 4 → **Manage → Hide this game**.
- Desktop shortcut, target:
  `powershell -ExecutionPolicy Bypass -File C:\Modding\fo4-teen-conversion\scripts\windows\Start-TeenFallout4.ps1 -Launch`
- It checks everything against the audited state first and refuses to start on any
  difference. Red **BLOCKED** = don't play; tell me what it listed.

## Never, during set-up

- Press **Play** in Steam, or **Run** on Fallout 4 in MO2, or open `Fallout4.exe` / `Fallout4Launcher.exe`.
- Let FO4Edit "Quick Auto Clean" the game's own files.
- Download a tool from anywhere other than the sources above.
