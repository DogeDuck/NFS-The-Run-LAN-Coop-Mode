<div align="center">

![The Run Story Co-op — cover artwork](docs/showcase/cover-coop.png)

# The Run · Story Co-op

**One road trip. Your friends. Your own cars.**

Play Need for Speed: The Run's story together over LAN or VPN, with a shared launcher, personal garage and optional visual and audio extras.

**[Download Setup.exe · v0.7.21-TEST](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.21-TEST/TheRun-Coop-v0.7.21-TEST-Setup.exe)**

[Setup as ZIP](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.21-TEST/TheRun-Coop-v0.7.21-TEST-Setup.zip) · [Release notes](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/tag/v0.7.21-TEST) · [English quick start](QUICK-START-EN.md) · [Deutsch](README-DE.md)

</div>

> **This is a test version.** Story scenes and QTEs still have known issues. Two-player sessions have been tested; real three- and four-player sessions remain unverified. Every PC needs its own supported copy of the game and the same mod version.

## Start your run

1. Run **Setup.exe** and choose your game folder. You need the PC game **v1.1.0.0**. Setup prepares the verified LAN base and PowerShell 7 when needed, backs up files it changes and preserves your save.
2. Open **The Run Co-op**. Choose **Host**, **Join** or **Solo**. For internet play, connect everyone to the same [Radmin VPN network](docs/RADMIN-EN.md).
3. The host chooses the **actual number of players joining**: select **2 for two people**. All selected players are required. Guests enter the host's IPv4 address or use **Find host**.
4. Once everyone is ready, the host starts the session in the **lobby window**. Only the host selects **THE RUN → Continue** in the game.
5. Choose your own car in the **garage** and keep that window open. Avoid the game's gas-station car selector.

**Install from the release download above, not Code → Download ZIP.** Updates are available through the launcher.

## Your launcher, your garage

![The v0.7.21 launcher in English](docs/showcase/launcher-current.png)

Host / Join / Solo, remembered connection settings, host difficulty, player count, German / English, updates, repair and optional diagnostics in one place.

![The v0.7.21 garage in English](docs/showcase/garage-current.png)

Pick your own car, style pack and paint. Save favorites and vehicle presets for later races. These are actual v0.7.21 interface captures without a connected game; the cover above is artwork.

## What's included

| Feature | What you get |
|---|---|
| **Story co-op** | LAN story races, NPC opponents, team results, Battle / Eliminator fixes and improved starting positions. Some missions still need work. |
| **Garage** | Personal car selection, style packs, paint choices, favorites and presets. [Garage guide](docs/GARAGE-EN.md) |
| **Solo with extras** | Launch single player with the mod's supported extras from the same launcher. |
| **Film Experience mix** | Music / car balance through the in-game slider. The old fixed +25 dB patch is retired. |
| **HUD choices** | Original, dim or removed speedometer backgrounds. QTE prompts remain visible. |
| **Session tools** | Partner window, session information, optional local diagnostics and file repair. [Session guide](docs/SESSION-EN.md) |

### Choose your HUD

| Original | Dim | Removed |
|---|---|---|
| ![Original speedometer background](docs/showcase/hud-original.png) | ![Dim speedometer background](docs/showcase/hud-dim.png) | ![Removed speedometer background](docs/showcase/hud-clear.png) |

[All mods and extras](docs/MODS.md) · [Add-ons](docs/ADDONS.md) · [Updates and difficulty](docs/UPDATES-DIFFICULTY.md)

## What's new in 0.7.21?

**A cleaner package, with gameplay unchanged from 0.7.18.** App files now live in `app/`, guides in `docs/`, licenses in `licenses/` and diagnostic tools in `diagnostics/`. Build and test files are left out of the player download, old `.cmd` starters are gone, and the launcher provides the diagnostic buttons. Updates switch your shortcuts to the new starter.

The update from 0.7.20 and a host start were tested on one PC on **14 December 2026**. A two-player session on 0.7.21, a fresh installation with its new Setup.exe and undoing that installation have **not** yet been verified.

### Known issues

- Story scenes and QTE synchronization remain experimental; the guest intro in **1.51** still needs work.
- The host's headlights can appear off to guests.
- Fullscreen can cause short freezes; try windowed mode.
- Completing the entire campaign and playing on three or four PCs are not yet verified.

[Detailed patch notes](docs/PATCH-NOTES-EN.md) · [Report a bug](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/issues)

## Auf Deutsch

Gemeinsam durch die Story: mit Launcher, eigener Garage, Musik-Reglermix und wählbarem Tacho-Hintergrund. **0.7.21 räumt das Paket auf; der Gameplay-Stand bleibt 0.7.18.** Cutscenes und QTEs sind weiterhin nicht durchgehend zuverlässig.

**Setup.exe herunterladen**, Spielordner wählen und über **The Run Co-op** starten. Bei zwei Personen **2 erwartete Spieler** auswählen. Der Host startet über das Lobby-Fenster und bedient anschließend das Story-Menü; Gäste warten. Die Garage bleibt während des Spiels offen.

[Deutsche Anleitung](README-DE.md) · [Garage](docs/GARAGE-DE.md) · [Radmin / Verbindung](docs/RADMIN-DE.md) · [Patchnotes](docs/PATCH-NOTES-DE.md)

## Credits and source

- **DogeDuck** — project and testing, with development assistance from Claude and Codex / ChatGPT.
- **[Definitive Edition by BadassBaboon](https://github.com/BadassBaboon/NFS-TheRun-DE)** — including its car-sound fixes. This is a separate author's work; its license, source and pinned build are included with the package.
- **[mRally2's The Run Tools & Research](https://github.com/mRally2/The-Run-Tools-Research)** and the original LAN authors, credited in the package.
- Source is available in this repository's `src/`, `mods/` and `installer/` folders. The player package stays smaller and separate from the development files.

Need for Speed and the original game belong to their respective owners. You need your own game; no complete game or commercial soundtrack is supplied here.
