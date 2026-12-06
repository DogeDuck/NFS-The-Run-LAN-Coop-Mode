# LAN base files bundled with the co-op setup

From "LAN Script (Online-play) for The Run" v1 (May 29 2024) by Hypercycle, And799 and mRally2
(https://nfsmods.xyz/mod/5541). Only its MIT-licensed parts are bundled, byte-for-byte unchanged:

| File | Component | License |
|---|---|---|
| `dinput8.dll.payload` | Ultimate ASI Loader 7.4.0 by ThirteenAG (https://github.com/ThirteenAG/Ultimate-ASI-Loader) | MIT, `LICENSE-UltimateASILoader.txt` |
| `NFSTR_LANOnlineHelper.asi` | NFSTR_LANOnlineHelper by Hypercycle (https://github.com/hypernucle/NFSTR_LANOnlineHelper) | MIT, `LICENSE-LANOnlineHelper.txt` |

`dinput8.dll.payload` is the unchanged `dinput8.dll`; the setup installs it under that name. It travels renamed because
the launcher's updater refuses packages that contain `.dll` files.

Game executables by Electronic Arts are never bundled. The setup takes the game EXE of the LAN base from your own LAN or
co-op installation (game folder or install backup), or from the original LAN archive (download or your own file).
`NFSTR_Server.exe` is then made on your PC from that EXE (3 bytes, `patches/lan-base.json`). Every file is checked by
SHA-256.

## Deutsch

Aus dem „LAN Script (Online-play) for The Run“ v1 (29.05.2024) von Hypercycle, And799 und mRally2. Mitgeliefert sind nur
die MIT-lizenzierten Teile, unverändert: der Ultimate ASI Loader (`dinput8.dll`, im Paket als `dinput8.dll.payload`,
weil der Updater keine `.dll` in Paketen annimmt) und der LAN-Helfer (`NFSTR_LANOnlineHelper.asi`), jeweils mit
Lizenztext. Spiel-EXEs von Electronic Arts sind nie enthalten. Das Setup nimmt
die Spiel-EXE der LAN-Basis aus deiner vorhandenen LAN- oder Koop-Installation oder aus dem Original-LAN-Archiv und
erzeugt daraus `NFSTR_Server.exe` (3 Byte). Jede Datei wird per SHA-256 geprüft.
