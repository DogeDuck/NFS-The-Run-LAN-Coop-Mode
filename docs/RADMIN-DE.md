# Gemeinsam über Radmin spielen

[English](RADMIN-EN.md) · [Installation](../README-DE.md)

1. Auf beiden PCs [Radmin VPN](https://www.radmin-vpn.com/) installieren und öffnen. Der Host erstellt ein privates Netzwerk; Gäste treten mit demselben Namen und Passwort bei. Ein bestehendes gemeinsames Netzwerk kann weiterverwendet werden. [Offizielle Hilfe](https://www.radmin-vpn.com/help/).
2. Prüfen, dass ihr euch in Radmin gegenseitig online seht. Der Host teilt seine **in Radmin angezeigte IPv4** mit den Gästen. Nicht die eigene Gast-IP oder die normale WLAN-IP verwenden. Persönliche Netzwerkpasswörter gehören nicht ins Mod-Paket.
3. Auf allen PCs dasselbe Mod-Testpaket installieren. „The Run Co-op“ starten. Der Host wählt **Hosten**, Gäste wählen **Beitreten** und tragen die Host-IP ohne `:25200` ein.
4. Wähle als Host die tatsächliche Spielerzahl inklusive dir selbst, also **2** für zwei Personen. Starte die Sitzung in der Lobby erst, wenn die vollständige Besetzung **12 Sekunden** lang gleich geblieben ist. Nur der Host wählt **THE RUN → Fortsetzen**.
5. Host und Gast wählen jeweils ihr Auto und klicken beide auf **Fürs nächste Rennen übernehmen**. Lasst beide Garage-Fenster offen. Wenn ihr die Auswahl mehrfach geändert habt, startet der Host eine normale Etappe oder wählt **Restart Event**. Lasst den Launcher offen und meidet Tankstellen.

## Wenn die Verbindung fehlt

- Spielt alle ohne Italian Pack oder installiert auf jedem PC die vollständige Version 1.2.0. Bei gemischten oder unvollständigen Installationen bleibt der Koop-Start gesperrt. [Italian Pack](GARAGE-DE.md)

- Radmin-Teilnehmer online, gleiches Netzwerk, korrekte Host-IP und gleicher Mod-Teststand prüfen.
- Prüft bei einem Wechsel der Besetzung die Spielerzahl und wartet erneut 12 Sekunden.
- Das Spiel nutzt **UDP 25200**. Die Garage sendet die Gast-Auswahl an die Host-Garage über **TCP 25211** und verwendet automatisch dieselbe Host-IP.
- Windows-Firewall muss diese Verbindungen über das Radmin-Netz erlauben. Falls nötig gibt der Host im Launcher auf der Seite **Hilfe und Reparatur** mit **Firewall für Partner freigeben** genau die Radmin-IP des jeweiligen Gasts frei. Dabei gehört die **Gast-IP** in die Firewall-Regel, nicht die Host-IP. Dieser gezielte Schritt benötigt Administratorrechte; nur bei tatsächlichem Bedarf ausführen.
- Router-Portfreigaben sind für den gemeinsamen Radmin-Weg nicht erforderlich. Keine pauschalen Freigaben ergänzen.

Bei Absturz oder Ladehänger den betroffenen Client und den Zustand melden; nicht mehrere Server nebenher starten. Die genaue Versionsgrenze steht in [README-DE.md](../README-DE.md) und `app\GAMEPLAY-STATUS.json`. Die Vorgabe 1–4 im Launcher ist noch kein bestätigter Vier-PC-Test.
