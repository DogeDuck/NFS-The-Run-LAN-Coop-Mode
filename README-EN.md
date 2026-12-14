# Guided setup

[**TheRun-Coop-v0.7.21-TEST-Setup.exe**](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.21-TEST/TheRun-Coop-v0.7.21-TEST-Setup.exe) · Updates: in the launcher (“Check for updates”)

# New in v0.7.21-TEST

Tidy package: the program parts now live in the folders `app`, `docs`, `licenses` and `diagnostics`, build and
test files are no longer included, and there are no more .cmd files. Diagnostics start from buttons in the
launcher. The update switches shortcuts for the launcher, garage, partner window and car choice over to the
starter. Every function stays. The game part is unchanged from v0.7.18-TEST. Tested on 2026-12-14 on one PC
(update from v0.7.20-TEST, start as host), not yet with two players. All changes and the known issues are in
**docs\PATCH-NOTES-EN.md** and in the release notes on GitHub.

# Installation — v0.7.21-TEST

Needed on each PC: your legally owned supported PC game, with the game and server closed. The setup brings the LAN base along. The Setup.exe is in the download next to this guide, or linked above. If the mod is installed already, skip step 1: updates come through the launcher (step 4).

1. Run TheRun-Coop-v0.7.21-TEST-Setup.exe and select your game folder. It checks supported hashes, backs up changed installation files and preserves personal INIs. PowerShell7 is provided when needed. Saves are never restored.
2. Start “The Run Co-op” (desktop, Start menu, package folder or game folder). Choose Host / Join / Solo; guests enter the host VPN IPv4. Use matching packages on every PC and follow [Radmin setup](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/RADMIN-EN.md).
3. Only the host starts Story. Keep every garage open to retain car choices. The host QTE helper starts automatically. If required, allow friend-only TCP25211/25212 and UDP25200/25214 on the relevant PCs: launcher Help page → “Allow partner through firewall”.
4. Updates come through the launcher (“Check for updates”) or a new Setup.exe. Other files in the package folder are hidden (Explorer: View → Show → Hidden items).

Stop co-op, “Undo last installation” and the Diagnostics tools are buttons in the launcher on the page “Help and repair”. Shortcuts to the former .cmd files for them no longer work.

After the installation the package folder is in the game folder and is named `TheRun-Coop-v<Version>`. The other guides are there under `TheRun-Coop-v<Version>\docs\` (hidden, see step 4) and on GitHub: [Features / showcase](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode) · [Session, garage and diagnostics](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/SESSION-EN.md) · [Diagnostics tools](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/DIAGNOSE.md) · [Changes and known issues](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/CHANGELOG.md)

TEST build: new combined gameplay, remote QTE transport, cutscene control/lights and full4-PC compatibility remain unverified. Back up your saves before testing. The old fixed +25 dB audio profile is not offered.
