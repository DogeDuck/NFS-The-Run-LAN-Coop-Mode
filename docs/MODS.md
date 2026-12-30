# Mod catalogue / Modübersicht

This repository contains the project's own patches/tools and integrations. A preview
or source file is not an announcement that its development candidate is released.

| Mod / tool | Purpose | Where to find it |
|---|---|---|
| Guided Setup.exe | Local LAN file check, optional MEGA download with explicit permission, PowerShell 7, fresh mod installation, settings/save preservation | [Recommended download](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.22-TEST/TheRun-Coop-v0.7.22-TEST-Setup.exe) |
| Story Co-op native patches | NPCs, team results, Battle phases, story roles and starts | Package folder `patches/`; the source code is not part of the player package |
| Multilingual launcher | Host/Join/Solo, difficulty, graphics, updates | `Connect-Coop.ps1`, language guides |
| Garage | Own-player car selection and host relay | `app\Garage-Fenster.ps1`, `app\Garage-Core.ps1`, GARAGE-DE/EN.md |
| Film Experience slider mix | The only supported audio mix; no global music boost, no songs included | Included: `addons/audio-slider/`; in-game Film Experience slider |
| Speedometer background | Original/Dim/Clear texture-alpha patch | `addons/hudalpha/` in the package; included since 0.7.9 |
| QTE local-actor / host milestones | Experimental story actor selection and two 10.4 milestones | Development documentation; not a complete QTE sync guarantee |
| Installer and runtime hardening | Portable PowerShell 7, verified staging, safe cleanup and preflight | Included in 0.7.9; guided fresh Setup.exe |
| Garage favorites / presets | Personal favorites and named car/pack/paint combinations | Included in 0.7.9 |
| Session / diagnostics / repair | Version check, launcher peers and opt-in bounded local logs | Included in 0.7.9; no automatic log upload |

## Music versions

The fixed **Music Louder +25dB** edition is retired and is not selectable in new
packages. The only supported target is the slider mix: Global_Music unchanged, race music
+6dB on the Film Experience film side, premixed scenes +8dB, affected car groups
rebalanced. Original/earlier known patch states are recognized for safe restoration.
Use the description shipped with your downloaded version.

## Deutsch

Die Sammlung umfasst unsere Koop-Patches, Launcher/Garage, Musikpatches und den
Tacho-Hintergrundpatch. Definitive Edition und der zugrunde liegende LAN-Mod sind
Fremdprojekte mit eigenen Credits. Nicht jeder Entwicklungsstand ist veröffentlicht
oder durch einen kompletten Kampagnentest bestätigt.

Saves, Videos, Dumps, persönliche Einstellungen und vollständige Spielbinärdateien
gehören nicht in das öffentliche Repository. Die Screenshots sind isolierte
Oberflächenvorschauen ohne Nutzerdaten.
