# Mass Effect Legendary Edition: launch without EA App

A small command-line patcher for Steam's `appinfo.vdf`. It changes the launch entry for **Mass Effect Legendary Edition** (Steam AppID `1328670`) from the EA protocol handler to the game's launcher executable.

The patch sets:

```text
Executable:        Game/Launcher/MassEffectLauncher.exe
Working Directory: Game/Launcher
```

## Why a command-line tool for DroidDeck?

In the DroidDeck setup tested for this project, SteamEdit from https://steamedit.tg-software.com/ and other GUI metadata editors did not work reliably. In particular, the Steam Metadata Editor GUI closed the entire application when a secondary window was closed. This describes our tested environment, not a claim that every version of these tools fails on every device.

**This command-line approach was tested and worked in DroidDeck.** Run it from Konsole in DroidDeck desktop mode using the **system Python 3 already built into the DroidDeck environment**:

```bash
python3 patch_mass_effect.py --index 0 --apply
```

Do not run it through Wine/Proton or a Windows Python installation. No Tkinter GUI or separate Python installation is needed in the tested environment.

## Prepare the game files first

For the no-EA method described here, the launcher EXE and the game EXEs need to be replaced with compatible unofficial versions that do not require EA App/Origin. Changing Steam metadata alone does not remove the EA requirement from the original executables. Back up your originals first and use a legitimately owned copy of the game.

See gdomo's Steam Community guide, [Disable EA/Origin Requirement](https://steamcommunity.com/sharedfiles/filedetails/?id=3507950031), for the game-file preparation and the background of this method. The guide may not be accessible to everyone.

**This repository does not contain replacement executables or direct download links to them.** The script only performs the Steam launch-metadata step; it does not download, replace, or patch any game files.

Keep the game directory structure intact. `Game/Launcher/MassEffectLauncher.exe` must exist relative to the Steam game installation directory, not just anywhere inside the Proton prefix.

## What this changes

Steam normally stores the launch entry as something like:

```text
steam2ea://launchgame/1328670?platform=steam&theme=met
```

The patch changes only the `config/launch/0` entry in Steam's `appinfo.vdf` for AppID `1328670`. It does not patch the game executable and does not install or remove EA App.

The script creates a timestamped backup next to `appinfo.vdf` before writing:

```text
appinfo.vdf.backup-me-YYYYMMDD-HHMMSS-microseconds
```

## Requirements

- Linux, SteamOS, or DroidDeck desktop mode
- Python 3
- Steam must be fully closed before applying the patch
- The game must have this relative path inside its Steam library/prefix:

  ```text
  Game/Launcher/MassEffectLauncher.exe
  ```

The script uses the Steam Metadata Editor `appinfo.py` parser included in this repository. `appinfo.py` is kept as a separate file so the patcher can run without Tkinter or the editor GUI.

## Installation

Clone or download this repository, then open a terminal in its directory:

```bash
git clone https://github.com/72PikaChu72/MassEffect-No-EA-Steam-Patch.git
cd MassEffect-No-EA-Steam-Patch
```

On DroidDeck, for example:

```bash
cd ~/Downloads/MassEffect-No-EA-Steam-Patch
```

## 1. Inspect the current launch entry

Run the script without `--apply`:

```bash
python3 patch_mass_effect.py
```

It should show the Steam metadata path, AppID, and available launch entries. For the normal Mass Effect Legendary Edition entry, the launch entry is usually `0`.

This mode is read-only.

## 2. Apply the patch

Close Steam completely first. Close the Steam client and make sure no Steam, Proton, Wine, or game process is still running.

Then run:

```bash
python3 patch_mass_effect.py --index 0 --apply
```

The script does not ask for an interactive confirmation when `--apply` is present. It will:

1. read `appinfo.vdf`;
2. create a backup;
3. set `executable` and `workingdir`;
4. update the AppID header, checksums, and string table;
5. write the file atomically through a temporary file;
6. read the result back;
7. verify the two requested fields;
8. restore the backup automatically if post-write verification fails.

A successful run ends with:

```text
Saved and verified entry 0
```

It also prints the backup path.

Start Steam after the script finishes and launch Mass Effect Legendary Edition normally.

## Finding `appinfo.vdf`

The script checks these locations automatically:

```text
~/.local/share/Steam/appcache/appinfo.vdf
~/.steam/steam/appcache/appinfo.vdf
```

If Steam is installed somewhere else, pass the path explicitly:

```bash
python3 patch_mass_effect.py \
  --vdf /path/to/Steam/appcache/appinfo.vdf \
  --index 0 \
  --apply
```

On DroidDeck, the path used by the working setup was:

```text
/root/.local/share/Steam/appcache/appinfo.vdf
```

## Troubleshooting

### Steam still opens EA App or shows `steam2ea://`

Steam can overwrite `appinfo.vdf` after an update or when it refreshes app metadata. Close Steam again and run the patcher again.

Check the current entry with:

```bash
python3 patch_mass_effect.py
```

The output should contain:

```text
executable = Game/Launcher/MassEffectLauncher.exe
workingdir = Game/Launcher
```

### The script cannot find the AppID

Make sure the script is reading the same Steam installation that launches the game. Use `--vdf` to specify the correct `appinfo.vdf` explicitly.

### The launcher path is wrong for your installation

Edit these constants near the top of `patch_mass_effect.py`:

```python
APPID = 1328670
EXE = 'Game/Launcher/MassEffectLauncher.exe'
WORKDIR = 'Game/Launcher'
```

The values are Steam-relative paths, not absolute Linux paths.

### Steam is running

Do not patch a live `appinfo.vdf`. Close Steam completely before using `--apply`; otherwise Steam can overwrite the change or the script can refuse to replace the file safely.

### Roll back the change

Close Steam and copy the timestamped backup back over `appinfo.vdf`, for example:

```bash
cp appinfo.vdf.backup-me-YYYYMMDD-HHMMSS-microseconds \
   ~/.local/share/Steam/appcache/appinfo.vdf
```

Use the exact backup filename printed by the script.

## Important limitations

- This does not bypass Steam DRM.
- This does not provide Steam achievements or EA services. The EA launcher is normally used for achievement communication; removing it may prevent achievements from being recorded.
- Steam may restore the original launch metadata later.
- The game must actually contain `Game/Launcher/MassEffectLauncher.exe` in the selected Steam library/prefix.
- The patcher changes Steam metadata only. It does not create a Proton prefix, install dependencies, or configure Wine.

## Files

- `patch_mass_effect.py` — command-line patcher and verifier
- `appinfo.py` — binary `appinfo.vdf` parser/writer used by the patcher

## License and attribution

`appinfo.py` is derived from the `Steam-Metadata-Editor` project by Tomás Ralph and retains the GPLv3 licensing header from that project. See `appinfo.py` and the upstream project for licensing details.

This repository contains a small command-line adaptation for one Steam app and does not include the Steam client, Mass Effect files, EA software, or any proprietary game content.
