<div align="center">

**English** | [Polski](README.pl.md)

<img src="docs/img/logo.png" width="120" alt="LEGO Harry Potter Save Converter logo: a yellow brick with an arrow">

# LEGO Harry Potter Save Converter

**Move your save from the original LEGO Harry Potter PC games (GOG) to LEGO Harry Potter Collection on Steam.**<br>
Works with Years 1–4 and Years 5–7. No installation, no command line, automatic backups.

[![Version](https://img.shields.io/github/v/release/arielkuzminski/lego-harry-potter-save-converter?label=version&color=F6BC25)](https://github.com/arielkuzminski/lego-harry-potter-save-converter/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/arielkuzminski/lego-harry-potter-save-converter/total?label=downloads&color=2B7549)](https://github.com/arielkuzminski/lego-harry-potter-save-converter/releases)
![Windows 10 and 11](https://img.shields.io/badge/Windows-10%20and%2011-234A86)
![Size: about 105 KB](https://img.shields.io/badge/size-about%20105%20KB-8E1F2F)

<a href="https://github.com/arielkuzminski/lego-harry-potter-save-converter/releases/latest/download/LHP-Save-Converter.exe"><img src="docs/img/en/download.png" width="400" alt="Download for Windows 10 and 11, .exe file, no installation"></a>

Click the yellow brick and `LHP-Save-Converter.exe` starts downloading.

</div>

## 🚀 How to transfer LEGO Harry Potter saves from GOG to Steam

1. **Download** the program with the yellow button above.
2. **Close the game** if it's running.
3. **Double-click** the downloaded `LHP-Save-Converter.exe`.
4. **Click your save**, choose a slot and you're done. Start the game on Steam and load it.

> [!NOTE]
> **Windows shows a blue “Windows protected your PC” window?**
> Click **More info**, then **Run anyway**. It appears because the program has no paid digital signature. You can read all of the source code in this repository.

## 🧱 Three steps

| 1. Choose a save | 2. Change what you like | 3. Pick a slot in the game |
|:---:|:---:|:---:|
| <img src="docs/img/en/step-1.png" alt="LEGO Harry Potter saves found on the computer, shown as bricks"> | <img src="docs/img/en/step-2.png" alt="LEGO Harry Potter save editor: setting studs and unlocking characters"> | <img src="docs/img/en/step-3.png" alt="Choosing one of four save slots in LEGO Harry Potter Collection"> |
| The program finds your saves by itself. You can also drop a file or folder on the window. | Studs and characters are optional. If you only want to convert the save, click “Next”. | You can see what's in every slot, so you won't overwrite anything by mistake. |

## ✨ Save converter and save editor

| | Years 1–4 | Years 5–7 |
|---|:---:|:---:|
| Convert a save to LEGO Harry Potter Collection | ✅ | ✅ |
| Change the number of studs | 🧪 | ✅ |
| Unlock characters: the ones you pick, or all 223 | ➖ | ✅ |
| Backup before every change to the game's saves | ✅ | ✅ |
| Undo a change with one click | ✅ | ✅ |

✅ works, 🧪 ready but not yet tested in the game, ➖ not available yet

Converting Years 1–4 was tested on a computer that already had a Collection save. It should also work if you have none, but nobody has tested that in the game yet.

> [!WARNING]
> **Unlocking characters can grant Steam achievements right away.** Undoing the change or deleting the save won't take them back. If you want to earn them yourself, leave the characters unchanged.

## 📁 LEGO Harry Potter save file location

Paste the path into the File Explorer address bar:

| Game | Save folder | Files |
|---|---|---|
| Original Years 1–4 and Years 5–7 (GOG) | `%APPDATA%\WB Games` | `SavedGames\Slot1\GAME1…` in the folder of each game |
| LEGO Harry Potter Collection, Years 1–4 (Steam) | `%APPDATA%\LegoHarry1-4` | `HP1Slot0` to `HP1Slot3`, `LHP1MetaData` |
| LEGO Harry Potter Collection, Years 5–7 (Steam) | `%APPDATA%\LegoHarry5-7` | `HP2Slot0` to `HP2Slot3`, `LHP2MetaData` |

Copying an old save straight into the Collection folder doesn't work: the two versions use different file formats. This program converts between them.

## ❓ Questions and answers

<details>
<summary><b>Can I lose my save?</b></summary>

Before every change to the game, the program copies all of its saves to `Documents\LEGO Harry Potter - save backups`. The original save you convert from is never modified.

To go back, click “Undo this change” or copy the files from the backup to the game's folder.
</details>

<details>
<summary><b>The program didn't find my save. What now?</b></summary>

Drop the file or the whole folder on the program's window, or click “Choose folder…”. The usual folders are listed [above](#-lego-harry-potter-save-file-location).
</details>

<details>
<summary><b>I set my studs, but the game shows fewer</b></summary>

During a level the game only shows the studs collected in that level. Your total is kept separately and isn't lost.
</details>

<details>
<summary><b>Steam reports a cloud save conflict</b></summary>

Choose the files on this computer. The cloud version is older and would overwrite the converted save.
</details>

<details>
<summary><b>The program says the game is running</b></summary>

Close the game completely and try again. A running game could overwrite the new save.
</details>

<details>
<summary><b>Which versions of the original games are supported?</b></summary>

The GOG versions are tested. Other PC releases (disc, the older Steam versions) may use the same save format, but nobody has tested them. The program checks every file first and rejects the ones it doesn't recognise.

Console saves, other LEGO games and converting from the Collection back to the original games aren't supported.
</details>

<details>
<summary><b>What language is the program in?</b></summary>

English and Polish. It starts in Polish on Polish Windows and in English everywhere else. You can switch in the top right corner.
</details>

<details>
<summary><b>Something doesn't work</b></summary>

[Open an issue](https://github.com/arielkuzminski/lego-harry-potter-save-converter/issues/new). Say which game it is (Years 1–4 or 5–7), which step failed and what the program said. A screenshot helps a lot.
</details>

## 🛠️ For developers

<details>
<summary><b>What's in the repository</b></summary>

| Folder | Contents |
|---|---|
| `app/` | the Windows program: C#, WPF, .NET Framework 4.7.2 (built into Windows 10 since version 1803 and Windows 11) |
| `tools/` | converter and editor in Python, no extra libraries |
| `tests/` | tests, including a check that both converters give identical output |
| `docs/format.md` | notes on the save file format, with facts and guesses kept apart (in Polish) |

`tools/explore/` contains one-off scripts used to analyse the format. Code comments are in Polish.
</details>

<details>
<summary><b>Build and test</b></summary>

You need the .NET SDK and Python 3.10 or newer.

```
dotnet build app -c Release
python -m unittest discover -s tests
```

The program is created in `app/bin/Release/net472`. Most tests need private saves in `saves/`, which aren't in the repository. Without them those tests are skipped.
</details>

<details>
<summary><b>Command line</b></summary>

```
python tools/convert.py saves/gog-hp1.sav --template saves/steam-HP1Slot0 --meta saves/steam-LHP1MetaData --slot 1
python tools/convert.py saves/gog-hp2.sav --slot 0
python tools/edit.py copy/HP2Slot0 --list
python tools/edit.py copy/HP2Slot0 --coins 1000000 --unlock DRACOMALFOY Dobby --meta copy/LHP2MetaData --slot 0
```

- `--slot` counts from 0, so 1 is Slot 2 in the game.
- `--meta` is a copy of the game's current save list. Without it, the descriptions of your other slots disappear from the list.
- `--template` is any Steam save of the same game. Options and (in Years 1–4) achievement counters come from it.
- `edit.py` only works with Years 5–7. `--unlock all` unlocks every character.
- These tools never write to the game's folders. The output goes to `out/`.
</details>

---

<div align="center">
<sub>Code released under the <a href="LICENSE">MIT License</a>.<br>
An unofficial fan project, not affiliated with the LEGO Group, Warner Bros. Games or TT Games.<br>
LEGO and Harry Potter are trademarks of their respective owners. This repository contains no game files.</sub>
</div>
