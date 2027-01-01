# Session, garage and diagnostics

Start **Host** first, then **Join** on the other PCs. All players need the same
package version and client/server patches. The launcher checks this before
starting a guest game using TCP25212. Gameplay still uses UDP25200 and the garage
uses TCP25211. If required, run the firewall helper for each friend's VPN address.

**Session overview** shows launcher contacts, names, versions and diagnostic
status. These contacts are not native race standings. Full three/four-PC gameplay
support remains unverified. Do not run four local game instances for testing.

As host, set the actual player count including yourself, so **2** for two people. Start the session in the lobby only after the full group has stayed the same for **12 seconds**. Only the host selects **THE RUN → Continue**.

## Players and distance

Select a player in the lobby and choose **Save locally** to store their name and IP on this PC. You can save up to ten contacts. **RTT** measures the host launcher’s response time, including wait time. It cannot tell you the in-game ping or whether the game has loaded.

Under **Catch-up when trailing**, choose 60 m (default), 90 m, 120 m or Off. This applies to a drivable car after a cutscene. If the car was stuck during the scene, the mod can still move it back to the group with catch-up switched off.

## Garage

Everyone must play without the Italian Pack or everyone must install the complete v1.2.0. Mixed or incomplete installations block co-op. Open **Help and repair → Italian Pack** to import [Community Patch v1.2.0 by D3M1EN and ShifterSc](https://github.com/D3M1EN/DLC-ITALIAN-PACK/releases/tag/v1.2.0). The pack files are a separate download. The seven stock cars stay grey until the launcher lobby confirms everyone’s installation and the names of all players match in the game.

Host and guest each choose a car and both click **Apply for the next race**. Keep both garage windows open. If you have changed cars several times, the host starts a normal stage or selects **Restart Event**.

**Favorite** remembers a car; **Favorites only** filters the list. A named
**preset** stores the car, style pack and paint variant. **Load preset** selects
that combination; **Apply** confirms it with the game. Personal favorites and
presets are stored in `%LOCALAPPDATA%\TheRunStoryCoop\garage-profiles.json` and
survive updates. Presets do not replace saves or unlock story progress.

## Optional diagnostics

**Save diagnostics (this PC)** defaults to off. Each player decides independently.
When enabled, bounded JSONL files are stored under:

`GAME FOLDER\TheRun-Coop-Logs\SESSION-ROLE-NICKNAME\`

Version, role, CPU time, RAM and launcher connection status are sampled about
every five seconds. The game exit code is recorded when available. Logs rotate
between at most three files of about 2 MB each. This does not start memory hooks,
Frida probes, synthetic input, video recording or automatic uploads. Actual
runtime overhead has not yet been measured in gameplay.

With the box unchecked, diagnostic time series are not written. Small launcher
session/version metadata and existing save backups remain part of the starter.
The garage retains its existing runtime connection for car selection, independent
of the diagnostic option.

The files are readable text. The player package holds no script that summarises them. To pass them on, the
launcher creates a test bundle, see [DIAGNOSE.md](DIAGNOSE.md).

Missing logs or an absent end code do not establish success or a crash. These
logs cannot judge QTE completion, camera correctness, FPS or race behavior.

## Repair and updates

**Check / repair mod files** reconstructs known native mod files from verified
package deltas and your own installation backups. Missing verified source bytes
stop the operation. Personal INIs and game saves are never repair targets. This
does not repair every game asset or damaged music/HUD archive.

Updates are fully verified before switching packages. Existing personal INIs,
graphics/music/HUD choices, garage profiles and unknown preference fields are
preserved. Old package directories are cleaned only after a verified installation;
personal or modified files prevent automatic removal. Missing PowerShell 7 is
provisioned per user from Microsoft's official release, with checksum and
signature verification.

On **Fixes (test)**, use **Developer mode** to see individual experimental switches. Closing this view keeps your choices. **Use recommended fixes** resets the selection for your current role after confirmation. Changes take effect the next time you start the game.

**Work in Progress.** Back up your save. If you start far apart in **2.2**, try **Restart Event**. Use the garage and avoid gas stations. QTE timing, camera jumps, lighting and control after pausing still need testing. The launcher recognized all 126 Italian Pack files locally. Multiplayer driving tests with the seven cars are pending.
