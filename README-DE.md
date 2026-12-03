# Installation mit Setup

[**TheRun-Coop-v0.7.16-TEST-Setup.exe**](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.16-TEST/TheRun-Coop-v0.7.16-TEST-Setup.exe) · ZIP: **Install.cmd**

# Neu in v0.7.16-TEST

Absturz-Schutz für den Server nach einem Level-Wechsel, in 1.51 ist das Host-Auto der Held der Zwischensequenzen,
und das Nachholen im 13.41-Tunnel ist genauer. Diese drei Fixes sind noch nicht live getestet und lassen sich im
Launcher einzeln abschalten („Experimentelle Fixes …“). Dazu alles aus v0.7.15-TEST (1.51 bis zum Ende, Team-Ziel,
Autowahl, Nachholen im 13.41-Tunnel). Neu aussehend: der Launcher mit Seitenleiste und die Garage mit Tier-Gruppen.
Alle Änderungen und die bekannten Probleme stehen in **PATCH-NOTES-DE.md** und in den Release-Notes auf GitHub.

# Installation — v0.7.16-TEST

1. Spiel und Server schließen. Auf jedem PC das eigene unterstützte Originalspiel und die benötigte LAN-Basismod installieren.
2. TheRun-Coop-v0.7.16-TEST.zip vollständig entpacken. Den ganzen Ordner behalten, nicht nur den Installer.
3. Install.cmd starten und den Spielordner wählen. Der Installer prüft bekannte Dateihashes, sichert geänderte Installationsdateien und erhält persönliche INIs. PowerShell7 wird bei Bedarf bereitgestellt. Spielstände werden nie zurückgespielt.
4. Launch-Coop.cmd starten (ein kurz minimiertes Konsolenfenster ist normal). Host / Beitreten / Solo wählen; Gäste geben die VPN-IPv4 des Hosts ein. Alle verwenden dieselbe Paketversion: [Radmin-Anleitung](RADMIN-DE.md).
5. Nur der Host startet die Story. Alle Garage-Fenster geöffnet lassen, damit die Autowahl erhalten bleibt. Der Host-QTE-Helfer startet automatisch. Falls nötig freundbezogene Regeln für TCP25211/25212 und UDP25200/25214 über Enable-HostFirewall.ps1 auf den betreffenden PCs anlegen.

[Funktionen / Vorschau](README.md) · [Sitzung, Garage und Diagnose](SESSION-DE.md) · [Änderungen und bekannte Fehler](CHANGELOG.md)

Testversion: Gesamtpaket, QTE-Netztransport, neue Cutscene-/Lichtfunktionen und vollständige Vier-PC-Unterstützung sind noch nicht live bestätigt. Vorher Spielstand sichern. Der alte feste25-dB-Mix wird nicht angeboten.
