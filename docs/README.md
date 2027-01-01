# The Run Story Co-op

**Work in Progress** · [Watch the two-player race on YouTube · Stage 3.3 · 1:58](https://www.youtube.com/watch?v=EXEYiyDLvJo)

McLaren MP4-12C (host, left) · Lamborghini Sesto Elemento (guest, right)

**Turn the road trip into a shared run.** An experimental LAN co-op project for
Need for Speed: The Run, with a multilingual launcher, a personal garage, music mods
and a cleaner HUD.

![The Run Story Co-op mod collection](showcase/collection.svg)

[Download Setup.exe — recommended / empfohlen](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.24-TEST/TheRun-Coop-v0.7.24-TEST-Setup.exe)
· [ZIP with Setup.exe](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.24-TEST/TheRun-Coop-v0.7.24-TEST-Setup.zip) · [Release notes](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/tag/v0.7.24-TEST)
· [English setup](../README-EN.md) · [Deutsche Anleitung](../README-DE.md)
· [All mods / Alle Mods](MODS.md)

> **v0.7.24-TEST.** Optional Italian Pack support, lobby checks, cutscene adjustments and police lights. Everyone needs the same version. Community Patch files are a separate download.

## Our mods and tools

| Project | What it adds | Status |
|---|---|---|
| **Story Co-op** | LAN story races, restored NPC competition, team results, Battle/Eliminator fixes and improved human starting positions | Included in test builds; individual story scenes still have known issues |
| **Launcher + Solo with mods** | Host / Join / Solo, saved host IP, host difficulty, personal graphics and music settings, GitHub updates, five languages | Included in v0.7.24-TEST; newest combination requires gameplay testing |
| **Garage car changer** | Choose your own car, style pack and paint; host relays guest choices; keep the selected car for later events | Included; avoid the native gas-station car selector |
| **Film Experience slider mix** | Adjust the race music/car balance with the game's slider; checked reversible patching | Only slider mix included; no global +25 dB boost |
| **Speedometer background mod** | Original, 15% opacity or removed backgrounds; preview in the launcher | Included in v0.7.24-TEST; asset patch locally applied |
| **QTE / cutscene work** | Local actor selection and host-owned story milestones; work on scene control and shared QTEs | Host QTE input passed local 10.4; new remote transport and cutscene protection are experimental |

### Optional Italian Pack

Open **Help and repair → Italian Pack** to import [Community Patch v1.2.0 by D3M1EN and ShifterSc](https://github.com/D3M1EN/DLC-ITALIAN-PACK/releases/tag/v1.2.0). The pack files are a separate download. The seven stock cars stay grey until the launcher lobby confirms everyone’s installation and the names of all players match in the game. [Garage guide](GARAGE-EN.md)

### Garage and launcher

![Garage development preview](showcase/garage.png)

*Preview before a game is connected. Favorites and named presets are included;
the newest garage/launcher combination has been tested offline.*

![Launcher development preview](showcase/launcher.png)

*Five interface languages. Opt-in diagnostics, session overview and repair
are included in v0.7.24-TEST. These controls do not imply that every native gameplay fix is complete.*

### HUD background choices

| Original | Dim / 15% | Clear |
|---|---|---|
| ![Original](showcase/hud-original.png) | ![Dim](showcase/hud-dim.png) | ![Clear](showcase/hud-clear.png) |

The HUD mod changes the speedometer backgrounds. QTE button prompts remain visible.
It is a visual preference, not a guarantee against OLED image retention.

### Music

![Music mod overview](showcase/music.svg)

Only the **Film Experience slider mix** is included. Global
music gain stays unchanged. The slider changes the race music/car balance; the
film side uses race music +6 dB and cars −4 dB. Premixed scenes use +8 dB and also
contain dialogue/effects. The old fixed +25 dB version has been retired.
No commercial music or game audio is redistributed here.

While the Italian Pack is active, setup and the launcher pause changes to the Film Experience audio mix. Previous changes can remain audible.

## Guided installation

![Guided setup / Geführte Installation](showcase/setup.png)

Download [**TheRun-Coop-v0.7.24-TEST-Setup.exe**](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.24-TEST/TheRun-Coop-v0.7.24-TEST-Setup.exe) and run it.
Setup checks local files first, including the game folder, installation backups and the cache. Only the two MIT-licensed LAN components `dinput8.dll` and `NFSTR_LANOnlineHelper.asi` are bundled. If files are missing, select your own LAN v1 archive or its extracted folder. Setup downloads missing LAN files from MEGA only if you explicitly allow it.

Das Setup sucht die LAN-Dateien zuerst lokal im Spielordner, in Installationssicherungen und im Cache. Von der LAN-Basis sind nur die beiden MIT-Komponenten `dinput8.dll` und `NFSTR_LANOnlineHelper.asi` enthalten. Fehlen Dateien, wähle dein eigenes LAN-v1-Archiv oder den entpackten Ordner. Das Setup lädt nur mit deiner ausdrücklichen Zustimmung fehlende LAN-Dateien von MEGA.
Updates come through the launcher (“Check for updates”) or a new Setup.exe.

## Start playing

1. Install your own supported PC game (The Run 1.1.0.0). Back up your save before testing.
2. Run the linked Setup.exe and select the game folder. **Use the release installer.** The source archive lacks the installer.
3. Start **The Run Co-op** (desktop, Start menu, package folder or game folder); choose Host, Join or Solo. Other files in the package folder are hidden (Explorer: View → Show → Hidden items).
4. For remote LAN play, follow [Radmin English](RADMIN-EN.md) / [Radmin Deutsch](RADMIN-DE.md).
5. As host, set the actual player count including yourself, so **2** for two people. Start the session in the lobby only after the full group has stayed the same for **12 seconds**. Only the host selects **THE RUN → Continue**.
6. Host and guest each choose a car and both click **Apply for the next race**. Keep both garage windows open. If you have changed cars several times, the host starts a normal stage or selects **Restart Event**.

## Aktueller Stand auf Deutsch

In v0.7.24-TEST könnt ihr den separat erhältlichen Community Patch 1.2.0 im Launcher installieren. Die Lobby vergleicht den Stand aller Spieler. Neue Versuche betreffen Rennstarts, Zwischensequenzen und das Polizeilicht. Autosound-Fixes stammen aus der Definitive Edition.

Unter **Hilfe und Reparatur → Italian Pack** könnt ihr den [Community Patch v1.2.0 von D3M1EN und ShifterSc](https://github.com/D3M1EN/DLC-ITALIAN-PACK/releases/tag/v1.2.0) importieren. Die Inhalte müsst ihr separat herunterladen. Die sieben Serienwagen bleiben grau, bis die Launcher-Lobby alle Installationen bestätigt und die Namen aller Mitspieler im Spiel übereinstimmen. [Garage](GARAGE-DE.md)

## Credits

- [D3M1EN and ShifterSc · Italian Pack / Community Patch 1.2.0](https://github.com/D3M1EN/DLC-ITALIAN-PACK/releases/tag/v1.2.0) · Separate download from the authors.
- [battlerudolf · NFSTR Beacon Fix](https://github.com/battlerudolf/NFSTR-Beacon-Fix) inspired the police light colours. The co-op mod uses its own shaders.

- Project and testing: DogeDuck, with development assistance from Codex/ChatGPT and Claude.
- **Definitive Edition** is by [BadassBaboon](https://github.com/BadassBaboon/NFS-TheRun-DE), not our original mod. Its license/source and pinned build are included with the package.
- Research: [mRally2's The Run Tools & Research](https://github.com/mRally2/The-Run-Tools-Research) and the original LAN mod authors credited in the package.
- Game, names and original artwork belong to their respective owners. No game executable, complete game archive, save or crash dump is supplied by this showcase.

[Changes / Änderungen](CHANGELOG.md) · [Updates and difficulty](UPDATES-DIFFICULTY.md)
