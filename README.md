# The Run Story Co-op

**Turn the road trip into a shared run.** An experimental LAN co-op project for
Need for Speed: The Run, with a bilingual launcher, a personal garage, music mods
and a cleaner HUD.

![The Run Story Co-op mod collection](docs/showcase/collection.svg)

[Download Setup.exe — recommended / empfohlen](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.21-TEST/TheRun-Coop-v0.7.21-TEST-Setup.exe)
· [ZIP with Setup.exe](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.21-TEST/TheRun-Coop-v0.7.21-TEST-Setup.zip) · [Release notes](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/tag/v0.7.21-TEST)
· [English setup](README-EN.md) · [Deutsche Anleitung](README-DE.md)
· [All mods / Alle Mods](docs/MODS.md)

> **v0.7.21-TEST.** Tidy package (folders `app`, `docs`, `licenses`, `diagnostics`; no build or test files, no more
> .cmd files), diagnostics as launcher buttons, launcher shortcuts switched over by the update. Game part
> unchanged from v0.7.18-TEST. Tested on 2026-12-14 on one PC (update from v0.7.20-TEST, start as host), not
> yet with two players.

## Our mods and tools

| Project | What it adds | Status |
|---|---|---|
| **Story Co-op** | LAN story races, restored NPC competition, team results, Battle/Eliminator fixes and improved human starting positions | Included in test builds; individual story scenes still have known issues |
| **Launcher + Solo with mods** | Host / Join / Solo, saved host IP, host difficulty, personal graphics and music settings, GitHub updates, German / English | Included in v0.7.21-TEST; newest combination requires gameplay testing |
| **Garage car changer** | Choose your own car, style pack and paint; host relays guest choices; keep the selected car for later events | Included; avoid the native gas-station car selector |
| **Film Experience slider mix** | Adjust the race music/car balance with the game's slider; checked reversible patching | Only slider mix included; no global +25 dB boost |
| **Speedometer background mod** | Original, 15% opacity or removed backgrounds; preview in the launcher | Included in v0.7.21-TEST; asset patch locally applied |
| **QTE / cutscene work** | Local actor selection and host-owned story milestones; work on scene control and shared QTEs | Host QTE input passed local10.4; new remote transport and cutscene protection are experimental |

### Garage and launcher

![Garage development preview](docs/showcase/garage.png)

*Preview before a game is connected. Favorites and named presets are included;
the newest garage/launcher combination has been tested offline.*

![Launcher development preview](docs/showcase/launcher.png)

*German and English interfaces. Opt-in diagnostics, session overview and repair
are included in v0.7.21-TEST. These controls do not imply that every native gameplay fix is complete.*

### HUD background choices

| Original | Dim / 15% | Clear |
|---|---|---|
| ![Original](docs/showcase/hud-original.png) | ![Dim](docs/showcase/hud-dim.png) | ![Clear](docs/showcase/hud-clear.png) |

The HUD mod changes the speedometer backgrounds. QTE button prompts remain visible.
It is a visual preference, not a guarantee against OLED image retention.

### Music

![Music mod overview](docs/showcase/music.svg)

Only the **Film Experience slider mix** is included. Global
music gain stays unchanged. The slider changes the race music/car balance; the
film side uses race music +6 dB and cars −4 dB. Premixed scenes use +8 dB and also
contain dialogue/effects. The old fixed +25 dB version has been retired.
No commercial music or game audio is redistributed here.

## Guided installation

![Guided setup / Geführte Installation](docs/showcase/setup.png)

Download [**TheRun-Coop-v0.7.21-TEST-Setup.exe**](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.21-TEST/TheRun-Coop-v0.7.21-TEST-Setup.exe) and run it.
It includes the mod package and prepares the verified LAN base and PowerShell7.
Updates come through the launcher (“Check for updates”) or a new Setup.exe.

## Start playing

1. Install your own supported PC game (The Run1.1.0.0).
2. Run the linked Setup.exe and select the game folder. The setup obtains/verifies the LAN base and freshly rebuilds the managed mod files. **Use the release installer, not Code → Download ZIP.**
3. Start **The Run Co-op** (desktop, Start menu, package folder or game folder); choose Host, Join or Solo. Other files in the package folder are hidden (Explorer: View → Show → Hidden items).
4. For remote LAN play, follow [Radmin English](docs/RADMIN-EN.md) / [Radmin Deutsch](docs/RADMIN-DE.md).
5. Keep the garage open to retain your car choice. Back up your save before testing.

## Aktueller Stand auf Deutsch

Unser Projekt verbindet Koop-Rennfixes mit Launcher, Garage, Musik-Mix und optional reduziertem Tacho-Hintergrund.
Die veröffentlichten Downloads sind Testversionen. v0.7.21-TEST baut auf v0.7.20-TEST auf und räumt nur das Paket auf:
Die Programmteile liegen in den Ordnern `app`, `docs`, `licenses` und `diagnostics`, Bau- und Testdateien sind
nicht mehr dabei, es gibt keine .cmd-Dateien mehr, und die Diagnose startet über Knöpfe im Launcher. Alle
Funktionen bleiben. Am Spiel gilt der Stand von v0.7.18-TEST. Offen sind unter anderem die Scheinwerfer des Hosts
beim Gast, kurze Hänger im Vollbild und das Intro von 1.51 beim Gast. Details stehen in den Release-Notes.

Autosound-Fixes stammen aus der Definitive Edition.

## Credits

- Project and testing: DogeDuck, with development assistance from Codex/ChatGPT and Claude.
- **Definitive Edition** is by [BadassBaboon](https://github.com/BadassBaboon/NFS-TheRun-DE), not our original mod. Its license/source and pinned build are included with the package.
- Research: [mRally2's The Run Tools & Research](https://github.com/mRally2/The-Run-Tools-Research) and the original LAN mod authors credited in the package.
- Game, names and original artwork belong to their respective owners. No game executable, complete game archive, save or crash dump is supplied by this showcase.

[Changes / Änderungen](docs/CHANGELOG.md) · [Updates and difficulty](docs/UPDATES-DIFFICULTY.md)
