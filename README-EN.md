# Guided setup

[**TheRun-Coop-v0.7.24-TEST-Setup.exe**](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.24-TEST/TheRun-Coop-v0.7.24-TEST-Setup.exe) · Updates: in the launcher (“Check for updates”)

# New in v0.7.24-TEST

Open **Help and repair** to import the optional Italian Pack from your own ZIP or folder. Everyone needs the same setup. The garage lists seven additional stock cars. Developer mode keeps experimental switches separate. See **docs\PATCH-NOTES-EN.md** for details.

# Installation — v0.7.24-TEST

Install your own supported PC copy of The Run on each computer. Close the game and server before setup. If the mod is already installed, go to step 4.

Setup checks local files first, including the game folder, installation backups and the cache. Only the two MIT-licensed LAN components `dinput8.dll` and `NFSTR_LANOnlineHelper.asi` are bundled. If files are missing, select your own LAN v1 archive or its extracted folder. Setup downloads missing LAN files from MEGA only if you explicitly allow it.

1. Run TheRun-Coop-v0.7.24-TEST-Setup.exe and select your game folder. It checks supported hashes, backs up changed installation files and preserves personal INIs. PowerShell 7 is provided when needed. Saves are never restored.
2. Start “The Run Co-op” (desktop, Start menu, package folder or game folder). Choose Host / Join / Solo; guests enter the host VPN IPv4. Use matching packages on every PC and follow [Radmin setup](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/RADMIN-EN.md).
3. As host, set the actual player count including yourself, so **2** for two people. Start the session in the lobby only after the full group has stayed the same for **12 seconds**. Only the host selects **THE RUN → Continue**. Host and guest each choose a car and both click **Apply for the next race**. Keep both garage windows open. If you have changed cars several times, the host starts a normal stage or selects **Restart Event**. The host QTE helper starts automatically. If required, allow friend-only TCP25211/25212 and UDP25200/25214 on the relevant PCs: launcher Help page → “Allow partner through firewall”.
4. Updates come through the launcher (“Check for updates”) or a new Setup.exe. Other files in the package folder are hidden (Explorer: View → Show → Hidden items).

Stop co-op, “Undo last installation” and the Diagnostics tools are buttons in the launcher on the page “Help and repair”. Shortcuts to the former .cmd files for them no longer work.

After the installation the package folder is in the game folder and is named `TheRun-Coop-v<Version>`. The other guides are there under `TheRun-Coop-v<Version>\docs\` (hidden, see step 4) and on GitHub: [Features / showcase](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode) · [Session, garage and diagnostics](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/SESSION-EN.md) · [Diagnostics tools](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/DIAGNOSE.md) · [Changes and known issues](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/blob/main/docs/CHANGELOG.md)

## Optional Italian Pack

1. Close the game and server. In **Help and repair → Italian Pack**, select **Download** to open [the authors’ release page](https://github.com/D3M1EN/DLC-ITALIAN-PACK/releases/tag/v1.2.0). Under **Assets**, download the v1.2.0 ZIP (about 310 MB). The co-op package contains no Italian Pack assets.
2. Select your ZIP or the extracted folder containing `Data` and `Update`. Confirm **Install pack**. The launcher checks 126 files and backs up the files it replaces. **Remove pack** requires that matching backup. Keep your save backup separate.
3. Start a new session through **Host** and **Join**. Everyone must play without the Italian Pack or everyone must install the complete v1.2.0. Mixed or incomplete installations block co-op. If a check fails, keep the backup and check the pack status on each PC before trying again.

While the Italian Pack is active, setup and the launcher pause changes to the Film Experience audio mix. Previous changes can remain audible.

On **Fixes (test)**, use **Developer mode** to see individual experimental switches. Closing this view keeps your choices. **Use recommended fixes** resets the selection for your current role after confirmation. Changes take effect the next time you start the game.

**Work in Progress.** Back up your save. If you start far apart in **2.2**, try **Restart Event**. Use the garage and avoid gas stations. QTE timing, camera jumps, lighting and control after pausing still need testing. The launcher recognized all 126 Italian Pack files locally. Multiplayer driving tests with the seven cars are pending.
