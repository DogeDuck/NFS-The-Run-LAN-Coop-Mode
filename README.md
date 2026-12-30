<div align="center">

[![Watch the Stage 3.3 co-op race on YouTube — McLaren and Lamborghini at the finish](docs/showcase/finish-0722.jpg)](https://www.youtube.com/watch?v=EXEYiyDLvJo)

**[▶ Watch the co-op showcase on YouTube · Stage 3.3 · 1:58](https://www.youtube.com/watch?v=EXEYiyDLvJo)**<br>
McLaren MP4-12C (host, left) · Lamborghini Sesto Elemento (guest, right)

# The Run · Story Co-op

**One road trip. Your friends. Your own cars.**

Play Need for Speed: The Run's story together over LAN or VPN, with a shared launcher, personal garage and optional visual and audio extras.

**Work in Progress**

**[Download Setup.exe · v0.7.22-TEST](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.22-TEST/TheRun-Coop-v0.7.22-TEST-Setup.exe)**

[Setup as ZIP](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.22-TEST/TheRun-Coop-v0.7.22-TEST-Setup.zip) · [Release notes](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/tag/v0.7.22-TEST) · [English quick start](QUICK-START-EN.md) · [Deutsch](README-DE.md)

</div>

> **This is a test version.** Story scenes and QTEs still have known issues. In a two-client test in Chicago (10.5), the host and guest saw the guest’s car in different places after pausing. Two-player sessions have been tested. Three- and four-player sessions remain unverified. Every PC needs its own supported copy of the game and the same mod version.

## Start your run

1. Run **Setup.exe** and choose your game folder. You need the PC game **v1.1.0.0**. Setup checks local LAN files first. If it needs more files, select your own LAN v1 archive or folder. MEGA is optional.
2. Open **The Run Co-op**. Choose **Host**, **Join** or **Solo**. For internet play, connect everyone to the same [Radmin VPN network](docs/RADMIN-EN.md).
3. The host chooses the **actual number of players joining**: select **2 for two people**. All selected players are required. Guests enter the host's IPv4 address or use **Find host**.
4. After the lobby countdown, the host starts the session. Only the host selects **THE RUN → Continue** in the game.
5. Choose your own car in the **garage**, apply it before the race and keep that window open. Avoid the game's gas-station car selector.

**Install from the release download above, not Code → Download ZIP.** Updates are available through the launcher.

## Your launcher, your garage

![The v0.7.21 launcher in English](docs/showcase/launcher-current.png)

Host / Join / Solo, remembered connection settings, host difficulty, player count, five language options, updates, repair and optional diagnostics in one place.

![The v0.7.21 garage in English](docs/showcase/garage-current.png)

Pick your own car, style pack and paint. Save favorites and vehicle presets for later races. The interface previews show v0.7.21 before connecting. The finish image shows both players in our latest local test.

## What's included

| Feature | What you get |
|---|---|
| **Story co-op** | LAN story races, NPC opponents, team results, Battle / Eliminator fixes and improved starting positions. Some missions still need work. |
| **Garage** | Personal car selection, style packs, paint choices, favorites and presets. [Garage guide](docs/GARAGE-EN.md) |
| **Solo with extras** | Launch single player with the mod's supported extras from the same launcher. |
| **Film Experience mix** | Music / car balance through the in-game slider. The old fixed +25 dB patch is retired. |
| **HUD choices** | Original, dim or removed speedometer backgrounds and optional standings. QTE prompts remain visible. |
| **Session tools** | Partner window, session information, optional local diagnostics and file repair. [Session guide](docs/SESSION-EN.md) |

### Choose your HUD

| Original | Dim | Removed |
|---|---|---|
| ![Original speedometer background](docs/showcase/hud-original.png) | ![Dim speedometer background](docs/showcase/hud-dim.png) | ![Removed speedometer background](docs/showcase/hud-clear.png) |

[All mods and extras](docs/MODS.md) · [Add-ons](docs/ADDONS.md) · [Updates and difficulty](docs/UPDATES-DIFFICULTY.md)

## What's new in 0.7.22?

- **Two drivers, two cars.** The garage can reconfirm your choice across brief loading gaps. In our local run of 3.3, the host started in a McLaren MP4-12C and the guest in a Lamborghini Sesto Elemento.
- **Starting together.** The lobby waits at least 12 seconds for a stable group before the host can start. New checks help protect steering, speed and collision recovery around selected cutscenes and restarts.
- **More control.** The host can try different traffic levels for one session. Players can hide the standings. Traffic synchronization on separate PCs still needs testing.

We tested the game builds and garage on **one PC with two clients**. The public lobby countdown was tested offline. [Full patch notes](docs/PATCH-NOTES-EN.md)

### Known issues

- Story scenes and QTE synchronization remain experimental; the guest intro in **1.51** still needs work.
- The host's headlights can appear off to guests.
- Fullscreen can cause short freezes; try windowed mode.
- Completing the entire campaign and playing on three or four PCs are not yet verified.

[Detailed patch notes](docs/PATCH-NOTES-EN.md) · [Report a bug](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/issues)

## Auf Deutsch

In **0.7.22-TEST** haben wir die Fahrzeugauswahl beim Laden, den gemeinsamen Start und den Kollisionsschutz nach einzelnen Szenen überarbeitet. Der Host kann den Verkehr pro Sitzung einstellen. Cutscenes und QTEs funktionieren weiterhin nicht durchgehend zuverlässig.

**Setup.exe herunterladen**, Spielordner wählen und über **The Run Co-op** starten. Bei zwei Personen **2 erwartete Spieler** auswählen. Der Host startet nach dem Countdown in der Lobby. Wählt in beiden Garagen ein Auto, bestätigt die Wahl und lasst die Garagen offen. Nur der Host startet die Etappe.

[Deutsche Anleitung](README-DE.md) · [Garage](docs/GARAGE-DE.md) · [Radmin / Verbindung](docs/RADMIN-DE.md) · [Patchnotes](docs/PATCH-NOTES-DE.md)

## Credits and source

- **DogeDuck** — project and testing, with development assistance from Claude and Codex / ChatGPT.
- **[Definitive Edition by BadassBaboon](https://github.com/BadassBaboon/NFS-TheRun-DE)** — including its car-sound fixes. This is a separate author's work; its license, source and pinned build are included with the package.
- **[mRally2's The Run Tools & Research](https://github.com/mRally2/The-Run-Tools-Research)** and the original LAN authors, credited in the package.
- Source is available in this repository's `src/`, `mods/` and `installer/` folders. The player package stays smaller and separate from the development files.

Need for Speed and the original game belong to their respective owners. You need your own game; no complete game or commercial soundtrack is supplied here.
