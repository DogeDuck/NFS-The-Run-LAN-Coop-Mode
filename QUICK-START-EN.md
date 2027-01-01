# NFS The Run LAN Coop Mode – Quick Start

Play the story of Need for Speed: The Run together with your friends.
This is a **test build**: expect bugs, and back up your save before you play.

## What you need

- **Need for Speed: The Run for PC, version 1.1.0.0** (your own copy) on every PC.
- **The same mod version on every PC.**
- To play over the internet: **[Radmin VPN](https://www.radmin-vpn.com/)** (free).
  In the same home network you don't need it.

## Install

1. Download the **Setup.exe** from the
   [GitHub releases](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases).
   *Or use the ZIP from nfsmods or Nexus: extract the whole ZIP and run the **Setup.exe** inside.
   (ZIPs of v0.7.20-TEST and older have no Setup.exe: run `Install.cmd` there instead.)*
2. Run it and select your **game folder** (the folder with `Need For Speed The Run.exe`).
3. Setup checks local LAN files first. It includes the two MIT components. If prompted, select your LAN v1
   archive or its extracted folder. MEGA is optional and requires your consent.
4. Wait for setup to finish. It checks files, backs up changes, keeps your save and provides PowerShell 7
   when needed. Open **The Run Co-op** from the Start menu or your desktop shortcut.

Windows may warn you because the setup is unsigned. Download it from the official release linked above.

## Optional Italian Pack (0.7.24 and later)

Everyone can play without this pack. To use its seven extra cars, install the same
[Community Patch 1.2.0](https://github.com/D3M1EN/DLC-ITALIAN-PACK/releases/tag/v1.2.0)
on every PC. The co-op setup does not contain these files.

1. With the game and server closed, open **Help and repair → Italian Pack** in the launcher.
2. Select your ZIP or extracted folder and confirm **Install pack**. Keep the backup for removal.
3. Join the regular launcher lobby together. A mixed or incomplete installation blocks co-op.
   The cars stay grey until the lobby confirms the pack and the in-game names match.
   The launcher pauses Film Experience audio changes while the pack is active.

## Play together

1. **Internet only:** everyone opens Radmin VPN. The host creates a network, everyone else joins it
   (same network name and password).
2. Everyone opens the **launcher** and enters a player name.
3. **Host:** choose **Host** and set the exact group size, including yourself (**2** for two people). Click **Start as host**.
4. **Guests:** choose **Join**, enter the host's **IPv4 address from Radmin** (without a port) or click
   **Find host**, then click **Connect**.
5. **Host:** wait for the full group and the 12-second countdown in the **lobby window**.
   Start the session once all players have confirmed. If a window stays black, check the player count and reconnect.
6. In each **garage**, choose a car and apply it for the next race. Leave all garages open.
7. **Only the host** chooses **THE RUN → Continue** or starts a stage. To try new cars in the same race,
   confirm both choices and let the host select **Restart Event**. Avoid gas stations.

Keep the launcher open until the game ends.

**Solo:** choose **Solo**, then **Start single player** to play alone with the mod's extras.

**Updates:** use the update button in the launcher.

## If something goes wrong

- **"Incompatible":** not everyone has the same mod version. Update all PCs to the same version.
- **Guests can't connect:**
  - Everyone must be online in the **same Radmin network**.
  - Guests must enter the **host's** Radmin IP, not their own.
  - If it still fails, Windows Firewall may be blocking it. Over Radmin the mod uses UDP 25200 and 25214 and
    TCP 25211 and 25212. You don't need port forwarding on your router.
- **Short freezes in fullscreen:** switch the game to **windowed mode**.
- **Bugs and questions:** [GitHub Issues](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/issues).
