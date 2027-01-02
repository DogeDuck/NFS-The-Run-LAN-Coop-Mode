# v0.7.26-TEST – Starting a race after the loading screen

**Work in Progress.** Back up your save and close the game and server. Update every PC through **Check for updates** in the launcher or extract `TheRun-Coop-v0.7.26-TEST-Setup.zip` and run the installer. **Then start a new session.**

## What changed

In a three-player session on 0.7.25, the game stalled after the loading screen. All three server slots were full. At **3/3**, the server blocked requests to spawn the cars.

For three or four players, the server and game clients now start with the same default limit as in a two-player session. The launcher no longer sets an extra player limit on either side. The host still sets the actual group size in the lobby. As host, count yourself and choose **3** for three people or **4** for four people.

## What we verified

We confirmed that the server blocked vehicle requests at 3/3. We still need to test a three-player race with this update and a session with four players.

# v0.7.25-TEST – Starting a session with three or four players

**Work in Progress.** Back up your save and close the game and server. Everyone needs to update. Choose **Check for updates** in the launcher or extract `TheRun-Coop-v0.7.25-TEST-Setup.zip` and run the installer on each PC.

As host, count yourself when you set the group size. Choose **3** for yourself and two guests or **4** for yourself and three guests. Wait for everyone to join before starting.

## What changed

In 0.7.24, only the server received the player count at launch. For groups of three or four, the launcher now also passes the host’s count to every game client, including the host’s own. It adds `-Game.MaxPlayerCount 3` or `-Game.MaxPlayerCount 4` automatically. Solo and two-player starts are unchanged.

## What we tested

We started three game clients and a server on one PC with 0.7.24, bypassing the launcher. Both attempts with the standard settings crashed. With `-Game.MaxPlayerCount 3` on each client, all three menus appeared in both attempts.

This test stopped at the menus. We still need to check whether the black screen persists over VPN and whether four players can start and race together.

# v0.7.24-TEST – Italian Pack support and cutscene recovery

**Work in Progress.** Back up your save and update the mod on every PC. You can still play together without the Italian Pack.

## Optional Italian Pack

- Open **Help and repair → Italian Pack**. **Download** opens [Community Patch v1.2.0 by D3M1EN and ShifterSc](https://github.com/D3M1EN/DLC-ITALIAN-PACK/releases/tag/v1.2.0). The co-op download contains no pack assets. Select your own ZIP or extracted folder and confirm **Install pack**. The launcher backs up affected game files. **Remove pack** requires a matching backup.
- Everyone must use the same setup. Either leave the pack off on every PC or install the complete v1.2.0 on every PC. A mixed or incomplete installation blocks co-op.
- Seven stock cars appear in the garage. They stay grey until a regular launcher lobby confirms the full group and the game’s player names match. Starting two clients directly skips this check and leaves the cars locked.
- The launcher and installer pause changes to the Film Experience audio mix while the pack is active. Earlier adjustments may still be audible.

## Driving and story scenes

- **2.2, Altamont Pass.** The mod leaves the extra driving AI off during the intro. Catch-up looks for space along the lead car’s recent path. A sudden jump by the lead car can now cancel a second automatic move.
- **1.51, San Francisco.** If the paused guest stays still near the start for two seconds and the game has yet to confirm AI control, the pause AI can take over.
- **2.2 and 10.4.** The game gets another chance to show Jack when his seat or rooftop scene becomes ready. The rooftop retry now also works on the guest side. The police R35 can still place him incorrectly.
- **10.5 → 10.6.** The train intro can recognize a briefly missing loading confirmation. The fallback can still take about ten seconds.
- **11.4.** Brief damage protection applies during specific helicopter shots while the game controls the car. Crashes and scripted failures are still possible.
- **F6** (default partner key) rejects unsafe targets, including a partner who just teleported. Release the key and press again once the other car is moving normally.

## Lights and launcher

- Headlights and police lights can recover on the local car outside the helicopter event when the lamp models load late. A missing network signal can still leave lights off. The new red and blue police flashes use our own shaders, inspired by [battlerudolf’s NFSTR Beacon Fix](https://github.com/battlerudolf/NFSTR-Beacon-Fix).
- Turn on **Developer mode** on **Fixes (test)** to access experimental settings. Your saved choices carry over.

## What we checked

The launcher recognized all 126 Italian Pack files locally. We tested the combined gameplay changes offline. We still need multiplayer driving tests with the seven cars. QTE timing, camera jumps, lighting differences and positions after pausing remain open issues. If the cars start far apart, try **Restart Event**. Use the garage and avoid gas stations.

# v0.7.23-TEST – Getting back on the road after cutscenes

**Work in Progress.** Back up your saves and install the same version on every PC. Include the host in the player count. Choose **2** for two people.

## Starts and control

- In **6.3, Independence Pass**, the mod leaves its extra driving AI off during the avalanche intro. Previously it could drive the guest over a kilometre ahead while the host was still watching the scene.
- In **10.5, Chicago**, the mod keeps the identified host in the original starting slot and places guests eight metres apart behind the host. Automatic catch-up checks for occupied spots and activates at least five seconds of protection against vehicle contact before moving the car. Walls and obstacles can still cause crashes.
- Each player can set **Catch-up when trailing** to 60 m (default), 90 m, 120 m or Off. A separate recovery option stays active for a car that got stuck during the scene.
- In **3.3 and 10.5**, timers for returning control keep running while the pause menu is open. Extra steering assistance only applies when the pause AI has taken over.

## QTEs, lights and opponents

- The mod captures short button taps for transmission even when the host holds the stick in a direction. When it detects a QTE restart, the guest discards the last stored input. QTE sync remains incomplete.
- During the rooftop intro, the mod tries to show Jack again if his model is still missing. It also checks early loading confirmations again on the way to the train QTE.
- Headlights and police lights can pick up existing requests when the lights load late. In seven duels, the name above an identified boss should match the standings.

## Launcher and garage

- The lobby shows the last launcher contact and response time. Choose **Save locally** to remember up to ten players on this PC. Guests check versions before applying changes to local settings.
- The garage distinguishes a requested car from a confirmed spawn. When confirmation is unavailable, the actual car stays unknown. Pick your car in the garage, apply your choice and leave the garages open. Avoid gas stations.
- The session overview shows available race times and session history. Optional diagnostics let you save a local bug report. Repairs and updates block simultaneous changes to the game folder and check backups more closely.

## Known issues

- In **2.2, Altamont Pass**, Jack can disappear on one screen and the guest can start far ahead after the intro. In a local test, **Restart Event** brought the cars back together.
- In **1.51**, a paused guest can stop before the first hill. In **10.5**, players may see different car positions after pausing. The screen can stay black for about ten seconds before the train QTE.
- In **11.4**, a crash during the helicopter scene can still cause a “Wasted” result. Cameras and lights can look different on each PC.

We tested selected missions with two game windows on one PC. The extra AI stayed off on both sides during the full 6.3 intro. We did not measure the gap at handoff in that run. Separate PCs, three or four live players and the full campaign still need testing.

# v0.7.22-TEST – Garage, lobby and cutscenes

**Use the same version on every PC.** Pick the exact number of players, including the host. For two people, select **2**.

## Start together

- The lobby now waits for the full group to stay connected for at least 12 seconds and checks for fresh confirmations. This gives the games time to start. If a window stays black, close the session and check the player count before reconnecting.
- Each player picks a car in their garage and clicks **Apply for the next race**. Leave the garages open. Only the host starts a stage or selects **Restart Event**. The garage can reconfirm a choice after a short loading gap. If a connection drops for too long, apply the choice again.
- Cutscene changes protect newer police and pause controls in 3.3 and 10.5, extend collision protection after certain back-to-back scenes in 2.2, 3.1 and 3.41, clear stale starting positions on retry and check handoff speed in 9.1 and 9.3.

## Setup and launcher

- Setup checks local LAN files first. The two MIT components are included. For missing files, select your LAN v1 archive or folder. MEGA requires an explicit opt-in. You still need your own supported game.
- German Windows display language selects German on first start. Other systems default to English. You can also select Russian, Spanish or Brazilian Portuguese. Saved preferences take priority.
- Hide the standings in the HUD, check version mismatches in the lobby and see interruptions in the optional session diagnostics. The Film Experience mix uses the in-game slider.

## Test coverage and limits

We confirmed a McLaren MP4-12C on the host and a Lamborghini Sesto Elemento on the guest in 3.3 with two local clients using the same game builds and garage logic. The public lobby countdown was tested offline. Separate PCs and three or four live players still need testing.
Guest cameras, missing characters, control after some scenes and QTEs can still cause problems. Each player must move their own stick in the train QTE. Avoid gas stations and change cars in the garage.

## Traffic for a co-op session

Everyone needs the same mod version. Before starting, the host can choose **Play → Traffic (test)**.

- **Unchanged** keeps your existing settings. Each launcher start defaults to this option.
- **Off** sets the normal traffic density to zero. Scripted vehicles may still appear.
- **Light**, **Heavy** and **Rush hour** use increasing density values. These presets set the vehicle limit to 20. The actual number depends on the route.

The choice applies only to the host session. Joining players and Solo get no new override.
The calculation was checked offline. Two-PC synchronization and individual missions still need testing.
Select **Unchanged** if you encounter problems.

# v0.7.21-TEST: tidy package, no more .cmd files

**Both players need exactly this version.** Otherwise the launcher reports "incompatible".

**Tested on 2026-12-14 on one PC:** the update from v0.7.20-TEST with its updater, then a start as host up to driving.
A session with two players has not been run with this version yet. The game part is unchanged: game and server patch
are the same as in v0.7.18-TEST. Only the layout of the package is new. Every function stays: launcher (host, join,
solo), garage, settings, fixes, statistics, firewall rule, repair, "Undo last installation", diagnostics and the
partner window.

## Downloads
- **TheRun-Coop-v0.7.21-TEST-Setup.exe** (recommended): installs the mod or updates it.
- **TheRun-Coop-v0.7.21-TEST-Setup.zip:** the same Setup.exe together with README-DE.md and README-EN.md, meant for
  nfsmods and Nexus. Extract it and run the Setup.exe.
- `TheRun-Coop-v0.7.21-TEST.zip`: only for "Check for updates" in the launcher. This file holds no EXE; to install by
  hand, take the Setup.exe.

## New since v0.7.20-TEST

### Tidy package
- The package only contains what is needed to play: 176 files instead of 451. Build and test files and internal notes
  are no longer included.
- The program parts live in folders: `app` (program parts), `docs` (guides), `licenses` (license texts) and
  `diagnostics` (diagnostics), plus `addons`, `patches` and `config` as before.
- **"The Run Co-op"**, **README-DE.md** and **README-EN.md** stay visible as before. The other guides are in the
  folder `docs`.

### No more .cmd files
- The package no longer contains a single .cmd file. This should also make false alarms from virus scanners less likely.
- **Stop co-op**, **Undo last installation** and **Diagnostics tools** are buttons in the launcher on the page
  "Help and repair". The first two have been there since v0.7.20-TEST and now work without .cmd.
- **Diagnostics tools** is new and opens a menu with five entries: Record diagnostics, Add marker, Export diagnostics,
  Capture crash and Export crash capture. The recordings need an installed Python as before; the test bundle can be
  exported without Python too.
- The launcher or the starter opens the garage, the partner window and the car choice directly.
- If you used to extract the ZIP and install by hand, you now run the Setup.exe from the Setup.zip.

### Update from v0.7.20-TEST and older
- Click "Check for updates" in the launcher or run the Setup.exe.
- The shortcut "The Run Co-op" (desktop, Start menu, package folder, game folder) points to the new starter afterwards.
  Your own shortcuts on the desktop or in the Start menu that point to old start files for the launcher, garage,
  partner window or car choice are switched over to the starter by the update as well.
- **Shortcuts to the former files for "Stop co-op", "Undo last installation" and the diagnostics no longer work.**
  Use the buttons in the launcher instead.
- Saves are backed up and never restored.

### Funny AI names
- Funny AI names now start switched off; the host turns them on in the launcher. If you already ticked or cleared
  the box, your setting stays.

### Unchanged from v0.7.20-TEST
All settings, fixes and known issues of v0.7.20-TEST and v0.7.18-TEST still apply; the list is in PATCH-NOTES-EN.md
(in the package in the folder `docs`) right below this entry.

## Checked
- The built package, automatically: content and checksums, every PowerShell script without syntax errors, the
  installer in check mode against an existing installation (without changing anything), the Setup.exe unpacks the
  whole package.
- The updaters of v0.7.15-TEST, v0.7.16-TEST, v0.7.17-TEST, v0.7.18-TEST and v0.7.20-TEST accept the new package.
- The offline tests of the project.
- **Tested on 2026-12-14 on one PC:** the updater of v0.7.20-TEST installed this version from a local package. Saves
  and game files stayed unchanged, the four shortcuts point to the new starter, the old package folder is removed, and
  the installer reports no difference in check mode. The launcher, the garage window and the diagnostics menu open.
  Start as host: lobby, server and driving work (one PC, host alone).
- **Not tested:** a session with two players on this version, a fresh installation through the new Setup.exe or
  Setup.zip, and "Undo last installation".

## Known limits
- **Old shortcuts for host or guest:** if you used your own shortcut to start directly as host or guest, you now land
  in the launcher and choose there.
- **Virus scanners:** `TheRunCoop-Starter.exe` is not signed. A virus scanner may report it or move it to quarantine;
  the Setup.exe restores the starter.
- **Taskbar:** a starter of an older version that is pinned to the taskbar no longer works after the update. Start
  "The Run Co-op" from the desktop shortcut and pin it again.
- **Hidden items:** if Explorer shows hidden items, the other files and folders appear faded.

# v0.7.20-TEST: new launcher settings, tidy package folder, start without a console window

**Both players need exactly this version.** Otherwise the launcher reports "incompatible".

**Not live-tested yet.** The game part is unchanged: game and server patch are the same as in v0.7.18-TEST. New are the
package folder, the starter and the launcher. They are checked offline (package check, full test suite, accepted by the
v0.7.18-TEST updater). There is no public v0.7.19-TEST; all of its changes are part of this version.

## New since v0.7.18-TEST

### New settings ("Settings" page, all off by default)
- **Driving assists off (own car only):** turns off the game's steering and lane assists for your own car. The AI drives
  as always. This comes from the bundled Definitive Edition.
- **Photo mode always available:** photo mode is always there in the pause menu. Saving photos in the game still needs
  an Autolog sign-in, according to the Definitive Edition.
- **Borderless window:** removes the game window's frame and title bar and fits it to the screen. Choose windowed mode in
  the game for this. It may also help against the short freezes in exclusive fullscreen (not live-tested yet).

### Joining ("Play" page)
- **Host favorites:** save the entered IP under a name, pick it from the list later or remove it. "Find host" suggests
  the name of the host it found.
- **Test connection:** asks the host's launcher and shows "Reachable (1/2)", "Other version …" or "Not reachable" with a
  short explanation. The host must have started the game already. The game port itself can only be checked after the
  start.

### Help page
- **Statistics:** how often and how long you played with whom, from this PC's session folders. Never uploaded.
- **New buttons** instead of the hidden files:
  - **Allow partner through firewall** (for the host): asks for the partner's VPN IP and opens the firewall after the
    Windows administrator prompt.
  - **Stop co-op:** emergency button, ends game and server of the running co-op session after a confirmation.
  - **Undo last installation:** brings back the files that were in the game folder before the last installation or
    update. After an update that is the previous mod version, **not** the original game. Saves stay, the game must be
    closed. Your personal Definitive Edition settings stay as they are.

### Package folder and start
- The package folder only shows **"The Run Co-op"**, **README-DE.md** and **README-EN.md**. All other files are hidden.
  Install and update through the Setup.exe or in the launcher ("Check for updates").
- The launcher starts through the small `TheRunCoop-Starter.exe`, without a PowerShell or terminal window. "The Run
  Co-op" is on the desktop (checkbox in the setup), in the Start menu, in the package folder and in the game folder.
- The launcher shows the logo from your own game EXE (header bar, "Play" page, window and taskbar). It is only read at
  start and never saved as a file.

### Sturdier
- If an older Definitive Edition INI misses single entries, the launcher adds them instead of not writing the graphics
  settings at all.

### Update from v0.7.18-TEST
- Click "Check for updates" in the launcher or run the Setup.exe.
- The existing desktop shortcut is switched to the new starter.

### Unchanged from v0.7.18-TEST
All fixes and known issues of v0.7.18-TEST still apply; the list is in PATCH-NOTES-EN.md right below this entry.

## Known limits
- **Virus scanners:** `TheRunCoop-Starter.exe` is new and not signed. A virus scanner may report it or move it to
  quarantine at first. Then the launcher does not start through "The Run Co-op"; the Setup.exe restores the starter.
- **Borderless window** only works when the game runs in windowed mode. In exclusive fullscreen nothing changes.
- **Statistics** count launcher sessions, not single races. Race results come later.
- **Hidden items:** if Explorer shows hidden items, the other files appear faded.
- **Older launchers:** if a v0.7.18-TEST launcher is still running after the update, it cannot install v0.7.20-TEST a
  second time. It stops before any change; just start again through "The Run Co-op".

# v0.7.18-TEST: in-race scenes for everybody, 2.5 intro, TRY AGAIN in checkpoint races, 1.51 final jump

**Both players need exactly this version.** Otherwise the launcher reports "incompatible".

**Not live-tested yet.** It builds on the live session of 7 Dec with v0.7.17-TEST on two PCs. The changes in this
version are checked offline only (package check, emulation on the real program files). Every new fix can be switched
off on its own on the launcher page "Fixes (Test)".

## New since v0.7.17-TEST

### Launcher preset
- **W and I are now off.** New preset `QEWHIO680F`.
  - During an in-race scene everybody sees the scene again and the AI drives every car, as in the original game.
  - Before, the AI takeover and the scene only happened for the player who triggered it. The others kept control and
    could drive into the scene car.
- **X stays on and now lets go** (code `X`):
  - In the 2.5 intro X moved the scripted path onto the host car and never let go. Afterwards the host car jumped and
    flipped for about 20 seconds.
  - Now X lets go with the intro's own release. The host starts 2.5 rolling out of the intro, the guest from the grid.
- **Saved choice:** on the first start the launcher applies the new preset once (W and I off). Your own changes stay:
  whoever had unticked X keeps X off; whoever ticks W or I again afterwards keeps that.

### New fixes (experimental, can be switched off)
- **TRY AGAIN in checkpoint races** (code `2`):
  - The verdict now uses your own finish time, even if it arrives up to 0.7 s after the "race over" event.
  - Nobody should get "Try Again" with time left any more. It hit host and guest alike.
- **Scenes during a race** (code `A`, e.g. 3.1, 11.4, 13.41):
  - For scenes without an AI handover in the original, the AI drives the other players' cars until the scene ends.
  - The old 6-second AI handback waits that long. The AI only takes cars that are still in the game.
- **13.41 tunnel** (part of code `7`): whoever opens the pause menu right after the start is no longer placed behind the
  wrong car at the tunnel entry.
- **1.51 final jump** (code `T`, rebuilt):
  - Whoever reaches the finish first does the final jump in their own car.
  - Before, the car was put in a wrong place for a moment and then the AI Camaro jumped.
  - The jump path now holds until the scene ends. It lets go after 30 seconds at most if the scene hangs.
- **B and U stay on** (1.51 hilltop and jump): without them the player further away loses control and the race restarts
  for both.

### Background
- **Garage** (code `6`): unlocking the cars needs far fewer system calls.
- **Helper programs next to the game:**
  - They check less often after the garage unlock.
  - They no longer stop when writing their status file fails once.
  - The QTE mirror keeps its target list and survives a write error.

### Unchanged from v0.7.17-TEST
Everything from v0.7.17-TEST stays; the list is in PATCH-NOTES-EN.md right below this entry.

## Known issues
- **Headlights:** the guest still sees the host's car without lights.
- **Short freezes in fullscreen:** on 7 Dec there were short freezes, only in exclusive fullscreen, not in windowed mode.
  Use the game's windowed mode.
- **1.51, start of the intro:** for the first seconds only the host sees Jack, then both do.
- **1.51, end of the intro:** after driving out, the guest briefly lands in the side street and is then put on their lane.
- **1.51, crash:** instead of the checkpoint you go back to the start of the event, both players.
- **1.51, hilltop:** the cutscene only plays for the player who passes first.
- **1.51, final scene:** for the second player it does not always show their own car.
- **Pause menu:** in co-op the game does not pause, the AI keeps driving.
- **Trains** are simulated on each client separately and are not in the same place everywhere. That is how the original
  works.

## Corrections to older notes
- **"A player in the pause menu can cause TRY AGAIN"** (v0.7.15 to v0.7.17): wrong. On 7 Dec the guest was driving when
  they got "Try Again". The cause was the order of the messages, see code `2`.
- **"Two separate PCs: not re-checked"** (v0.7.15 to v0.7.17): on 7 Dec a whole session ran on two PCs over Radmin,
  without a black screen.

# v0.7.17-TEST: 1.51 without black screens or crashes, Jack visible, Quit/Select, checkpoint music, setup with the LAN base

**Both players need exactly this version.** Otherwise the launcher reports "incompatible".

**Partly live-tested.** On 5 and 6 Dec with two local clients on one PC. The 1.51 fixes ran live, partly through live
switches in the previous test build. The finished executables of this version are checked offline only (package check,
emulation on the real executables). Two separate PCs are not checked again.

## New since v0.7.16-TEST

### 1.51 (first mission)
- **No black screen after a crash any more** (server, no letter, live-tested):
  - In 1.51 the game rewinds a crashed car to the checkpoint by itself. The server used to refuse that and the player
    stayed black.
  - Now a crash restarts the event for both players, like a crash in every other race.
- **No black screen right after the race start** (client, no letter, reproduced live):
  - At the end of the intro two fixes moved the same car one after the other, then the game rewound it.
  - The older intro catch-up now stays out of 1.51. Other races are unchanged.
- **The guest no longer crashes at the end of the intro, the host no longer sees a camera over the bay** (client, no
  letter, live-tested):
  - On the host, the cutscene cameras no longer follow the own car (that made them fly away, with endless LOADING).
  - On the guest they follow the host's car as in the original, so the guest sees the scene correctly. A camera that is
    already gone is skipped instead of crashing.
- **The host's car is the hero** (part of code `5`, scene swap under `A`, live-tested):
  - The host starts on slot #2, the guest on #1. The cutscenes swap the hero slot to the host's car.
  - Unlike v0.7.16-TEST the host no longer gets an AI hero drive; 1.51 stays drivable for both.
- **Race start like in single player** (part of `G`, live-tested): whoever is not at the garage exit at the end of the
  intro is put on their lane, facing the road, with speed instead of standing still, and no longer skewed.

### All races
- **Jack is visible in cutscenes** (code `Y`, live-tested in two race intros):
  - Until now the own figure was invisible in LAN in every scene after getting into the car, because the game shows it
    only in single player.
  - During a scene the other players' drivers are visible too.
- **"Quit to Menu" and Select** (no letter; Select live-tested, Quit not yet):
  - "Quit to Menu" in the pause menu takes everybody in LAN to the main menu instead of a softlock.
  - Select puts only your own car back on the road instead of reloading the mission for everybody. The shared rescue
    stays Pause → Retry.
- **Timed races: the checkpoint music no longer jumps back** (client, no letter, not live-tested yet):
  - Until now the music moved to the next section when the first player passed a checkpoint. When the second player
    passed the same checkpoint, the section restarted for everybody.
  - Now only the first player triggers the change, the others drop it. At the last checkpoint the double repeat that
    exists in single player is left out. Single player is unchanged.

### 13.41 (tunnel, not live-tested yet)
- **Shared win** (code `L`): if the first human arrives before the rival, everybody wins together.
- **No catch-up at the end of "One Last Shot"** (part of code `7`): the train scene no longer teleports anybody.

### Setup and launcher
- **The setup brings the LAN base itself:**
  - ASI Loader (ThirteenAG) and LANOnlineHelper (Hypercycle) are included with their MIT licence texts.
  - The server is derived from the LAN client, the client from an existing co-op or LAN installation.
  - The old LAN archive is only fetched as a fallback, for newcomers without a LAN executable.
  - Not tested with a fresh installation yet.
- **Launcher, page "Fixes (test)":** every switch explains in a tooltip what it changes in the game (DE/EN).
- **Garage:** paint variants show as colour swatches from the game data.
- The preselection stays `QEHO680F`.

### Unchanged from v0.7.16-TEST
Everything from v0.7.16-TEST stays; the list is in PATCH-NOTES-EN.md right below this entry.

## Known issues
- **1.51, end of the intro:** after driving out, the guest briefly ends up in the side street and is then put on their
  lane. On the host the transition is smooth.
- **1.51, start of the intro:** in the first seconds only the host sees Jack, then both.
- **1.51, crash:** instead of the checkpoint you go back to the start of the event, both players.
- **1.51, hilltop:** the cutscene plays only for the player who passes first. The other keeps the previous music.
- **1.51, final jump:** without steering into the jump you often see only the ground. Steering hard left helps. The end
  scene does not always show the human's car.
- **13.41:** if a player is in the pause menu, the catch-up can fail to happen.
- **Pause menu:** in co-op the game does not pause, the AI keeps driving.
- **Two separate PCs:** the black screen from v0.7.10 is not checked again.
- **Trains** are simulated on each client separately and are therefore not in the same place everywhere. That is how
  the original works.

# v0.7.16-TEST: server crash guard, hero 1.51, catch-up 13.41, new launcher

**Both players need exactly this version.** Otherwise the launcher reports "incompatible".

**Not live-tested yet.** This version is v0.7.15-TEST plus three fixes and a new look for the launcher and the garage. The fixes are checked offline (package check, emulation
on the real program files), but have not run in a game yet. Two separate PCs have not been re-tested.

## New since v0.7.15-TEST

### Server
- **Crash guard after a level change** (code `D`, on in the preset, not live-tested yet):
  - After every level change the server waits until every player reports "ready". This covers going back to the menu,
    "Continue The Run" and the end credits.
  - If that report did not come for 60 s, the server tried to remove the stragglers through EA's online service and
    crashed in LAN. Now it simply keeps waiting.
  - If a player never reports "ready", the game stops at that point instead of the server crashing. Then end the session
    and start again.
- **1.51: the host's car is the hero of the cutscenes** (part of code `5`, on in the preset, not live-tested yet):
  - The host starts on the hero's slot (#7) like in single player, the guest on #1.
  - So the intro, the hilltop and the final jump show the host's car on both screens instead of an AI car.
  - The host is recognised by his nickname. If it does not match, the first player of the list becomes the hero.
  - Belongs to `G` (1.51 race start). If the host switches `G` off, their start switches `5` off as well; the guest only gets a warning.
  - With `5` off, 1.51 starts exactly as in v0.7.15-TEST.

### Client
- **13.41 tunnel: more exact catch-up** (code `7`, on in the preset as before, not live-tested yet):
  - The landing of your own catch-up teleport arrives through the server a few frames later. Until now `7` took it for an
    unexplained jump, and the check after it came only after 10 s instead of 1.5 s. Now the landing counts as expected.
  - New is a watch: if your own car lands at its old place again after the catch-up, it is moved up once more. It only
    goes forward, and there are at most two teleports per run.

### Launcher
- **New look:**
  - Side bar with "Play", "Garage", "Settings", "Fixes (test)" and "Help and repair".
  - At the top: the version and whether the game folder was found.
  - At the bottom: the update status, the test fixes that are off, and the start button, always in the same place.
  - Dark title bar and drop-down lists. Esc closes, Enter starts.
- Your own background picture ("Image…") is now the header picture of the "Play" page.
- The "Garage" page has an "Open garage" button. The "Fixes (test)" page explains its two status lines.
- The preset stays `QEHO680F`. `D` is new and on.
- A selection saved in the launcher before gets `D` switched on in addition.

### Garage
- **Car list:** grouped by tier 1–6 and "Fun (experimental)", favourites with a star.
- **Car view:** tier chip next to the name, packs as a toggle.
- **Vehicle presets:** their own row with symbol buttons. Dark title bar and drop-down lists.
- Name fixed: "Hennessey Venom GT" (was "Heynessey"). Favourites and saved presets are kept.

### Unchanged from v0.7.15-TEST
Everything from v0.7.15-TEST stays; the list is in PATCH-NOTES-EN.md right below this entry. Experimental and off in the
preset stay `6`, `8`, `0` and `F` (not live-tested yet) as well as Q, E, H and O (older attempts).

## Known issues
- **1.51 with the new start slot:** if the guest is the first to reach the takeover before the jump, his AI can slow down
  there until it is redirected. This is an assumption from the code review, it has not been seen yet. If it
  happens, switch `5` off.
- **13.41:**
  - The "One Last Shot" scene just before the tunnel takes only the triggering player's car to the tunnel entrance. The
    other player stays where he was until the catch-up brings him into the tunnel.
  - If a player is in the pause menu, the catch-up can fail to happen.
- **Cutscene after the last race:** Jack is invisible and the depth of field is wrong.
- **Pause menu:** in co-op the game does not pause and the AI keeps driving. If a player is in the pause menu, a
  checkpoint race can end with "Try Again".
- **Two separate PCs:** the black screen from v0.7.10 has not been re-tested.
- **Trains** are calculated on each client separately, so they are not in the same place for everyone. That is how the
  original game works.

# v0.7.15-TEST: story co-op 1.51 to the end, team finish, car select, tunnel 13.41

**Both players need exactly this version.** Otherwise the launcher reports "incompatible".

Tested on 2 Dec 2026 with two local clients on one PC: 1.51 complete, 1.2, checkpoint races, Vegas QTE with car select,
13.41 to the end. Two separate PCs have not been re-tested with this version.

## New since v0.7.10-TEST

### Story
- **1.51:**
  - The race starts like in single player: drive out of the garage, then the hilltop.
  - Hilltop scene, AI takeover and jump camera only apply to the player who triggers them. The other player keeps
    driving.
  - The bridge no longer crashes.
  - A crash restarts the race for both.
- **Checkpoint races** (2.1, 2.3B, 4.1, 6.22, 9.22, 12.32): the first player across the line ends the race for everybody.
  Everyone sees their own time in the HUD. Live-tested in 2.1.
- **Team finish 1.2 and 11.4:** the first player across the line ends the race for everybody; the second player no longer
  gets stuck. Seen live: 1.2 with both finishing; the forced end itself is not live-tested yet.
- **After the finish** everyone stops instead of rolling on. The ghost no longer blinks.
- **13.41 (subway tunnel):**
  - No more AI takeover in the tunnel.
  - Whoever is behind is brought up to the leader, also after a retry. At most once per run, never backwards.
- **13.4x:** Both players ride along in the intro.
- **QTEs:**
  - 10.4 → 10.5 continues without Select.
  - The Vegas QTE reaches the partner correctly.

### Cars
- **Car select** (1.3, 3.53, 11.C, 12.C):
  - Everyone picks and drives their own car.
  - The game continues once everybody has confirmed, at the latest 90 s after the first confirmation. The deadline itself
    has not yet run out in a live test.
  - The garage cars disappear only after the last confirmation.
- **Garage window:** the chosen car is kept after a retry and at checkpoints.

### Launcher and installation
- **"Experimental fixes …"** (top left in the launcher): every new fix has a tick box and can be switched off on its own
  if it gets in the way. The preset is the tested setting.
- **Antivirus:**
  - No more hidden PowerShell windows and no `.vbs` starters.
  - "ExecutionPolicy Bypass" remains in one central place only; the Setup.exe does without it.
  - The helper scripts open the game only with the rights they need.
  - This should make false alarms rarer. It has not been measured.

### Experimental, off in the preset
To try them, tick the box in the launcher:
- `6`: unlock the garage cars inside the game instead of by a script.
- `8`: QTE transfer through a memory page of the game's own.
- `0`: in 3.52 the traffic end waits for everybody.
- `F`: garage cars through the server instead of process access.

These four are not live-tested yet. Q, E, H and O are off in the preset as well (older attempts).

## Known issues
- **1.51 cutscenes:** in the intro and at the end the hero car is an AI car instead of a player car. A fix is in progress.
- **13.41:**
  - The "One Last Shot" scene just before the tunnel takes only the triggering player's car to the tunnel entrance. The
    other player stays where he was until the catch-up brings him into the tunnel a few seconds later.
  - If a player is in the pause menu, the catch-up can fail to happen. No wrong teleport happened in the test.
- **Cutscene after the last race:** Jack is invisible and the depth of field is wrong.
- **Server crash after waiting 60 s:** if not every player reports "ready" within 60 s after a level change, the server
  crashes. Seen after going back to the menu and starting an event from the debug menu, and during the credits at the end
  of the game. It did not happen between normal events. A fix is in progress.
- **Pause menu:** in co-op the game does not pause and the AI keeps driving. If a player is in the pause menu, a
  checkpoint race can end with "Try Again".
- **Two separate PCs:** the black screen from v0.7.10 has not been re-tested.
- **Trains** are calculated on each client separately, so they are not in the same place for everyone. That is how the
  original game works.

# Release candidate 0.7.14

Live-tested with two local clients (16–18 Nov): 10.4 QTE → 10.5 without Select, intro ride-along in 13.4x and 13.41,
no AI driving behaviour after AI phases, 1.51 bridge without crash, stop after the finish, ghost without blinking.
Not yet with two real PCs.

## New in 0.7.14
- **Stop after the finish (live-confirmed):** whoever crosses the finish first brakes and stays put until the race ends.
  Before, the AI kept racing to the end of the map and could crash. Applies to sprint, checkpoint and battle races in
  co-op; single player is unchanged.
- **Collision shield without blinking, 7 s (live-confirmed):** after a road reset, a teleport or the intro ride-along you
  drive through the other player for 7 s, without the annoying flash effect and without the throttle cut (was 3 s with
  blinking).

## From 0.7.13
- **Together after race intros (live-confirmed):** a player left standing during the intro instead of riding along with
  the scene car is placed behind the scene car at its end, with its speed and a 7 s collision shield. This only applies
  if the player is at least 60 m behind. A player ahead is never moved. If the teleport snaps back, exactly one second
  attempt follows.
- **13.41 subway tunnel drivable again (live-confirmed):** an older co-op rule ('control briefly lost → AI drives') handed
  the car to the AI in the subway tunnel, which then drove into the train. That rule is removed.
- **Pause-menu AI in 1.51 (cause found live, fix not yet live-tested):** the 1.51 start correction switched the pause-menu AI off again after every
  mid-race cutscene. It now leaves the AI alone while the pause menu or a cutscene is driving.
- **1.51 no more accidental team restart (code review, not yet live-tested):** an automatic road reset, e.g. after leaving the track,
  restarted the whole race for everyone. Now it only puts you back on the road. Select still starts the shared restart in 1.51.
- **13.41 without the rival leash (not yet live-tested):** in the final race 'Rival is getting away' and the fail for falling too far behind
  the rival no longer happen. All other rival races are unchanged.
- **Car handback after cutscenes:** when a scene switches AI on for every player but only switches it off for the story
  player (e.g. 10.5), the guest did not get the car back (stood still or drove on its own until Pause/Select). Now the
  local car gets control back 6 seconds after all scenes ended, through the game's own switch-off path.
- **Stuck brake released:** a scene stop ('brake on, no throttle') that is never lifted is released after 1.5 seconds
  without scene, without AI and with player control.
- **QTE transport (Codex):** two bugs fixed (wrong address comparison, manual peer IP discarded).
- Startup lobby, expected player count, version check, host name for guests, funny AI names as host option (from 0.7.12/MEME2).
- 1.2 train scene: two host progress milestones (Codex).
- **Find host on the LAN/VPN (not yet live-tested):** new 'Find host' button next to the host IP. It finds a running host on the same
  network and enters its address, only if the mod package matches. The version check runs as before. The host needs
  UDP 25215, Enable-HostFirewall.ps1 adds the rule.
- **'Zum Partner' key (F6, not yet live-tested):** puts you 12 m behind your teammate with their speed and a 7 s
  collision shield. Only with control and no pause menu, at most every 3 s. Other key: choose it on the left in the
  launcher (F1–F12 or Off), applies from the next game start.
- **Partner display (not yet live-tested):** the 'Partner display' button in the launcher (or Partner-Fenster.cmd) opens a small window that stays on top and never takes
  the focus from the game. It shows distance and direction to every teammate (arrow, e.g. '85 m · ahead right'). It only
  reads and changes nothing in the game. Visible only in windowed or borderless mode.
- **1.2 train: continue after the train scene (not yet live-tested):** whoever makes the crossing first now starts the
  next cutscene for everybody after the train scene. Before, the game waited for every player and got stuck.
- **1.51 bridge: no more crash at the police roadblock (confirmed live with a test helper, not yet as a package):** the roadblock
  objects sent by the server get the bridge section as owner.
- **1.51: race end with the jump to the next bridge (not yet live-tested):** the server only ended the race once every
  player had finished. The finish only triggers once, so the second player never arrived and everybody got stuck.
  Now in 1.51 the first player at the finish ends the race for everyone, then the outro and the jump follow.
- **1.51: a wreck restarts like everywhere else (not yet live-tested):** a wreck in 1.51 now restarts the race for
  everybody, as in the other story races. Before, the wrecked player stayed on a black screen until everybody had crashed.
- **Preparation for 3–4 players (code review):** AI opponents now also with 3–4 humans in story races. The automatic
  restart in 1.51 when all players are out works for 2–4 players. Not yet tested with 3–4 PCs.
- **Small fixes (code review):** the QTE transport works again after the host restarts. A guest using the host's name
  now gets the correct 'name already taken' message.
- **Funny AI names:** new are Insolvenz-Audi-Ibo, Yeetus-SmellyFeetus-Yasin and Burgy-Bergen.

## Known open
- Jack missing at the wheel in race intros. Cause narrowed down: the scene hides the driver of a non-local player. A fix is being tested.
- During an intro the camera of the player who is not in the scene shows their own car.
- Train QTE sometimes needs one Retry on the first attempt (camera below the track).
- 13.41: 30 fps cap in the subway tunnel in co-op.
- 1.51: not yet checked whether the second player counts as 'did not finish' after the race end.
- Only tested with 2 players. Everyone needs the same package. Back up saves first, never restore old saves.
