# Installation mit Setup

[**TheRun-Coop-v0.7.18-TEST-Setup.exe**](https://github.com/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/v0.7.18-TEST/TheRun-Coop-v0.7.18-TEST-Setup.exe) · ZIP: **Install.cmd**

# Neu in v0.7.18-TEST

Szenen im Rennen wieder für alle mit KI-Fahrt (neue Vorauswahl, W und I aus), 2.5-Intro ohne Überschläge des
Host-Autos (X), TRY AGAIN in Checkpoint-Rennen nur noch bei echter Niederlage (2), KI für die anderen Autos in Szenen
mitten im Rennen (A), 13.41-Tunnel nach der Pause (7), 1.51-Schlusssprung mit dem eigenen Auto (T) und robustere
Hilfsprogramme. Diese Änderungen sind noch nicht live getestet. Alle Änderungen und die bekannten Probleme stehen in
**PATCH-NOTES-DE.md** und in den Release-Notes auf GitHub.

# Installation — v0.7.18-TEST

1. Spiel und Server schließen. Auf jedem PC das eigene unterstützte Originalspiel und die benötigte LAN-Basismod installieren.
2. TheRun-Coop-v0.7.18-TEST.zip vollständig entpacken. Den ganzen Ordner behalten, nicht nur den Installer.
3. Install.cmd starten und den Spielordner wählen. Der Installer prüft bekannte Dateihashes, sichert geänderte Installationsdateien und erhält persönliche INIs. PowerShell7 wird bei Bedarf bereitgestellt. Spielstände werden nie zurückgespielt.
4. Launch-Coop.cmd starten (ein kurz minimiertes Konsolenfenster ist normal). Host / Beitreten / Solo wählen; Gäste geben die VPN-IPv4 des Hosts ein. Alle verwenden dieselbe Paketversion: [Radmin-Anleitung](RADMIN-DE.md).
5. Nur der Host startet die Story. Alle Garage-Fenster geöffnet lassen, damit die Autowahl erhalten bleibt. Der Host-QTE-Helfer startet automatisch. Falls nötig freundbezogene Regeln für TCP25211/25212 und UDP25200/25214 über Enable-HostFirewall.ps1 auf den betreffenden PCs anlegen.

[Funktionen / Vorschau](README.md) · [Sitzung, Garage und Diagnose](SESSION-DE.md) · [Änderungen und bekannte Fehler](CHANGELOG.md)

Testversion: Gesamtpaket, QTE-Netztransport, neue Cutscene-/Lichtfunktionen und vollständige Vier-PC-Unterstützung sind noch nicht live bestätigt. Vorher Spielstand sichern. Der alte feste25-dB-Mix wird nicht angeboten.
