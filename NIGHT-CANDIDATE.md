> Historische Notiz zu einem früheren internen Testkandidaten, beschreibt nicht v0.7.18-TEST. Aktuell: PATCH-NOTES-DE.md.
> Historical note about an earlier internal test candidate, it does not describe v0.7.18-TEST. Current: PATCH-NOTES-EN.md.

# Private offline test candidate / Privater Offline-Testkandidat

Not published or gameplay-tested. Use this same package for HOST and every GUEST; never mix with0.7.10.
Nicht veröffentlicht oder im Spiel bestätigt. HOST und alle GÄSTE brauchen dieses gleiche Paket.

Includes asynchronous cutscene-AI ownership, pause cooperation, recovery of formerly-normal human input mode, host-only OutroFixup sends and2–4-human Story OutroFixup placement with8m spacing/native short ghost.

Contains no complete QTE/camera fix, no confirmed pause-menu fix and no confirmed rubber-band fix. Only actual ClientRaceDoOutroFixupMessage transitions are covered; animation-only exits remain open.
Kein vollständiger QTE-/Kamera-Fix, Pausemenü-/Gummibandfehler nicht bestätigt behoben. Nur tatsächliche OutroFixup-Übergänge abgedeckt, reine Animationsenden weiterhin offen.

Before a later test: close games, freshly back up current saves, keep current release rollback files. Never restore older saves. Do not run four clients on this PC.
Vor späterem Test Spiele schließen, aktuelle Saves frisch sichern und Rückbau der aktuellen Dateien sichern. Keine alten Saves zurückspielen, maximal2lokale Clients.
