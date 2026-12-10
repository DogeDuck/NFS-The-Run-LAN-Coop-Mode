# Guided setup

[**TheRun-Coop-v0.7.20-TEST-Setup.exe**](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.20-TEST/TheRun-Coop-v0.7.20-TEST-Setup.exe) · Updates: in the launcher (“Check for updates”)

# New in v0.7.20-TEST

New launcher settings: driving assists off, photo mode always, borderless window, host favorites, test connection
and session statistics. Plus everything planned for v0.7.19-TEST (not released on its own): tidy package folder, start without a
console window, logo from your own game installation and tools on the Help page. The game part is unchanged from
v0.7.18-TEST. Not live-tested yet. All changes and the known issues are in **PATCH-NOTES-EN.md** and in the release
notes on GitHub.

# Installation — v0.7.20-TEST

1. Close the game/server. Install your legally owned supported PC game and the required LAN base mod on each PC.
2. Run TheRun-Coop-v0.7.20-TEST-Setup.exe and select your game folder. It checks supported hashes, backs up changed installation files and preserves personal INIs. PowerShell7 is provided when needed. Saves are never restored.
3. Start “The Run Co-op” (desktop, Start menu, package folder or game folder). Choose Host / Join / Solo; guests enter the host VPN IPv4. Use matching packages on every PC and follow [Radmin setup](RADMIN-EN.md).
4. Only the host starts Story. Keep every garage open to retain car choices. The host QTE helper starts automatically. If required, allow friend-only TCP25211/25212 and UDP25200/25214 on the relevant PCs: launcher Help page → “Allow partner through firewall”.
5. Updates come through the launcher (“Check for updates”) or a new Setup.exe. Other files in the package folder are hidden (Explorer: View → Show → Hidden items).

[Features / showcase](README.md) · [Session, garage and diagnostics](SESSION-EN.md) · [Changes and known issues](CHANGELOG.md)

TEST build: new combined gameplay, remote QTE transport, cutscene control/lights and full4-PC compatibility remain unverified. Back up your saves before testing. The old fixed25-dB audio profile is not offered.
