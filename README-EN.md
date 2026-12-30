# Guided setup

[**TheRun-Coop-v0.7.22-TEST-Setup.exe**](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.22-TEST/TheRun-Coop-v0.7.22-TEST-Setup.exe) · Updates: in the launcher (“Check for updates”)

# New in v0.7.22-TEST

Choose and apply a car in each garage before the race. Keep the garages open. The lobby waits for the same group for at least 12 seconds before enabling Start. Hosts can set traffic for one session under **Play**. **Unchanged** keeps your existing settings. Traffic has only been checked offline. See **docs\PATCH-NOTES-EN.md**.

# Installation — v0.7.22-TEST

Install your own supported PC copy of The Run on each computer. Close the game and server before setup. If the mod is already installed, go to step 4.

Setup checks local files first, including the game folder, installation backups and the cache. Only the two MIT-licensed LAN components `dinput8.dll` and `NFSTR_LANOnlineHelper.asi` are bundled. If files are missing, select your own LAN v1 archive or its extracted folder. Setup downloads missing LAN files from MEGA only if you explicitly allow it.

1. Run TheRun-Coop-v0.7.22-TEST-Setup.exe and select your game folder. It checks supported hashes, backs up changed installation files and preserves personal INIs. PowerShell 7 is provided when needed. Saves are never restored.
2. Start “The Run Co-op” (desktop, Start menu, package folder or game folder). Choose Host / Join / Solo; guests enter the host VPN IPv4. Use matching packages on every PC and follow [Radmin setup](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/RADMIN-EN.md).
3. As host, set the actual player count including yourself, so **2** for two people. Start the session in the lobby only after the full group has stayed the same for **12 seconds**. Only the host selects **THE RUN → Continue**. Host and guest each choose a car and both click **Apply for the next race**. Keep both garage windows open. If you have changed cars several times, the host starts a normal stage or selects **Restart Event**. The host QTE helper starts automatically. If required, allow friend-only TCP25211/25212 and UDP25200/25214 on the relevant PCs: launcher Help page → “Allow partner through firewall”.
4. Updates come through the launcher (“Check for updates”) or a new Setup.exe. Other files in the package folder are hidden (Explorer: View → Show → Hidden items).

Stop co-op, “Undo last installation” and the Diagnostics tools are buttons in the launcher on the page “Help and repair”. Shortcuts to the former .cmd files for them no longer work.

After the installation the package folder is in the game folder and is named `TheRun-Coop-v<Version>`. The other guides are there under `TheRun-Coop-v<Version>\docs\` (hidden, see step 4) and on GitHub: [Features / showcase](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode) · [Session, garage and diagnostics](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/SESSION-EN.md) · [Diagnostics tools](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/DIAGNOSE.md) · [Changes and known issues](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/CHANGELOG.md)

TEST build: new combined gameplay, remote QTE transport, cutscene control/lights and full 4-PC compatibility remain unverified. Back up your saves before testing. The old fixed +25 dB audio profile is not offered.
