# Installation mit Setup

[**TheRun-Coop-v0.7.17-TEST-Setup.exe**](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.17-TEST/TheRun-Coop-v0.7.17-TEST-Setup.exe) · ZIP: **Install.cmd**

# Neu in v0.7.17-TEST

1.51 ohne Schwarzbild nach einem Crash oder dem Rennstart, kein Absturz des Gastes am Ende des Intros, das Host-Auto
als steuerbarer Held, Jack sichtbar in den Zwischensequenzen, „Quit to Menu“ und Select im LAN, Checkpoint-Musik in
Zeitrennen ohne Rücksprung, gemeinsamer Sieg in 13.41. Das Setup bringt die LAN-Basis selbst mit. Die 1.51-Fixes
liefen live, der Rest ist offline geprüft. Alle Änderungen und die bekannten Probleme stehen in **PATCH-NOTES-DE.md**
und in den Release-Notes auf GitHub.

# Installation — v0.7.17-TEST

1. Spiel und Server schließen. Auf jedem PC das eigene unterstützte Originalspiel und die benötigte LAN-Basismod installieren.
2. TheRun-Coop-v0.7.17-TEST.zip vollständig entpacken. Den ganzen Ordner behalten, nicht nur den Installer.
3. Install.cmd starten und den Spielordner wählen. Der Installer prüft bekannte Dateihashes, sichert geänderte Installationsdateien und erhält persönliche INIs. PowerShell7 wird bei Bedarf bereitgestellt. Spielstände werden nie zurückgespielt.
4. Launch-Coop.cmd starten (ein kurz minimiertes Konsolenfenster ist normal). Host / Beitreten / Solo wählen; Gäste geben die VPN-IPv4 des Hosts ein. Alle verwenden dieselbe Paketversion: [Radmin-Anleitung](RADMIN-DE.md).
5. Nur der Host startet die Story. Alle Garage-Fenster geöffnet lassen, damit die Autowahl erhalten bleibt. Der Host-QTE-Helfer startet automatisch. Falls nötig freundbezogene Regeln für TCP25211/25212 und UDP25200/25214 über Enable-HostFirewall.ps1 auf den betreffenden PCs anlegen.

[Funktionen / Vorschau](README.md) · [Sitzung, Garage und Diagnose](SESSION-DE.md) · [Änderungen und bekannte Fehler](CHANGELOG.md)

Testversion: Gesamtpaket, QTE-Netztransport, neue Cutscene-/Lichtfunktionen und vollständige Vier-PC-Unterstützung sind noch nicht live bestätigt. Vorher Spielstand sichern. Der alte feste25-dB-Mix wird nicht angeboten.
