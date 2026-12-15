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
3. Wait until it says it is finished. The setup checks your game files, backs up everything it changes and
   installs the LAN base and the mod. Your save is backed up and never overwritten.
   If PowerShell 7 is missing, the setup installs it for you.
4. You now have a **"The Run Co-op"** shortcut on your desktop. That is the launcher.

Windows may warn you because the setup is not signed. The full source code is on GitHub.

## Play together

1. **Internet only:** everyone opens Radmin VPN. The host creates a network, everyone else joins it
   (same network name and password).
2. Everyone opens the **launcher** and enters a player name.
3. **Host:** choose **Host**, then click **Start as host**.
4. **Guests:** choose **Join**, enter the host's **IPv4 address from Radmin** (without a port) or click
   **Find host**, then click **Connect**.
5. **Host:** select the actual number of people joining (2 for two people). All selected players are required.
   Once everyone is ready, start the session using the **lobby window**.
6. **Only the host** chooses **THE RUN → Continue** in the game. Guests just wait.
7. A **garage window** opens with the game. Pick your car there and keep the window open, so your car stays
   selected. Don't change cars at gas stations.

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
