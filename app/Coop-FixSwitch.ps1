# Experimentelle Fixes: THERUN_FIX_OFF aus dem Launcher statt aus der Konsole (Claude 25.11.2026).
# Reine Funktionen, laufen in PowerShell 5.1 (Diagnose-Export) und 7 (Launcher, Start-Coop.ps1). Nichts hier startet
# ein Spiel, liest Spielspeicher oder schreibt ausserhalb von launcher.log / dem Exportordner.
# Ausnahme seit 27.11. spaet: Invoke-CoopGarageWatch startet bei Code 6 als Rueckfall Unlock-Coop-Garage.ps1 (wie bisher
# der Job bei 6 aus); die Pruefung davor liest nur die Statusseite des Spiels (MemoryMappedFile).
# Ausnahme seit 29.11. (Code 8): Start-CoopQteShmMirror / Step-CoopQteMirrorFallback starten, aufgerufen aus
# Start-SessionTools.ps1, qte_mirror_shm.ps1 bzw. als Rueckfall einmal qte_mirror_net.ps1 (wie bisher ohne Fenster).
#
# Hintergrund (PAKET-EXPERIMENT-2026-11-18.md, fix_switches.py): Spiel und Server lesen THERUN_FIX_OFF einmal pro
# Prozess (GetEnvironmentVariableA, Puffer 32 Byte: hoechstens 31 Zeichen, sonst wird die Variable ganz ignoriert).
# Jeder Buchstabe schaltet genau einen Kandidaten ab. Client-Buchstaben gelten im Spielprozess jedes Spielers,
# Server-Buchstaben nur im NFSTR_Server.exe des Hosts. Die Auswahl gilt nur fuer Pakete mit package-manifest.json fix_switches=true (seit 02.12., Test-CoopFixSwitchPackage).
#
# Vorrang beim Start (Get-CoopFixSwitchEnvironment):
#   1. -FixOff vom Launcher ('-' = alles an)   -> massgeblich fuer die Buchstaben dieses Katalogs
#   2. sonst geerbte Variable THERUN_FIX_OFF   -> unveraendert wie bisher (Entwickler-Konsole)
#   3. sonst gespeicherte Auswahl (launcher.json FixOff) bzw. die Empfehlung fuer den ersten Test
# Geerbte 0.7.14-Buchstaben (P R S) bleiben in Fall 1 und 3 fuer den Client erhalten.
# Review 25.11. (REVIEW-2026-11-25.md, Befunde 4 und 11):
#   * Strenges Lesen der geerbten Variable (ConvertFrom-CoopFixOffValue): nur bekannte Buchstaben, jeder Buchstabe
#     hoechstens einmal je Wort, '-' = alles an. Woerter wie 'none'/'keine' (N O E bzw. K E I N!) werden mit Warnung
#     ignoriert statt Buchstabe fuer Buchstabe abzuschalten. Bleibt nichts uebrig, gilt die Variable als nicht gesetzt.
#   * W (Client, Uebernahme-Tabelle) gehoert zu I (Host-Server, Eingabesperre pro Spieler): Ist I auf dem Host-Server
#     aus, wird W in jedem Client abgeschaltet (Host: Add-CoopFixSwitchCoupling, Gast: Add-CoopFixSwitchPeerCoupling
#     mit der Server-Auswahl aus der Host-Antwort). Gast-W + Host ohne I sperrte sonst die Eingabe des fernen Spielers.
# 26.11.: Codes sind Buchstaben A-Z und Ziffern 0-9 (fix_switches.CODES). Ziffern laufen ueberall wie Buchstaben mit
#   (gespeicherte Auswahl, -FixOff, strenges Lesen, FixServer der Host-Antwort); unbekannte Codes gelten als ungueltig.
# 29.11.: Die Ziffer 0 ist jetzt ein Server-Code (3.52-Verkehrshalt, eigene Schalterroutine, Vorauswahl aus: QEHO680), sie
#   laeuft wie die anderen Server-Codes nur zum Host-Server. Mit 31 Codes ist "alles aus" genau 31 Zeichen lang (Grenze).
# 29.11. spaet: Server-Code F (Garagenautos ueber eine Seite statt Prozesszugriff, Vorauswahl aus: QEHO680F) ist der 32. Code.
#   Die 31 Zeichen gelten je Prozess (Puffer 32 Byte in Spiel und Server): Get-CoopFixSwitchEnvironment teilt die Auswahl in
#   den Client- und den Serverteil, Assert-CoopFixSwitchLength prueft beide. Die gespeicherte Auswahl, -FixOff und FixServer
#   tragen beide Haelften zusammen und duerfen deshalb bis zu 63 Zeichen haben ($script:CoopFixSwitchSettingMaxLength).
# 02.12. spaet: Server-Code D (Absturz-Schutz nach Level-Wechsel, war reserviert) ist der 33. Code, in der Vorauswahl AN
#   (QEHO680F bleibt). "Alles aus" hat 33 Codes; je Prozess bleiben es hoechstens 31 (Client 20 + P R S, Server 13).
# 03.12.2026 (KOPPLUNG-G5-2026-12-03.md): 5 gehoert zu G. Mit 5 setzt S1 den Host in 1.51 auf den Heldenplatz #7, das passt nur
#   zu G an (SZENEN-AUTO-151-S1-2026-12-02.md Risiko 4). Der Server sieht die Client-Schalter nicht: Ist G im Spiel des Hosts
#   aus, bekommt der Host-Server 5 mit aus (Add-CoopFixSwitchServerCoupling, launcher.log coupled=5). Der Gast aendert nichts,
#   er warnt nur, wenn er G aus hat und der Host-Server 5 an (Add-CoopFixSwitchPeerG5Warning).
# 08.12.2026 nachts (LIVE-ERGEBNISSE-2026-12-07.md): Vorauswahl jetzt QEWHIO680F, W und I aus (X kurz aus, auf Nutzerwunsch wieder an). W + I beschraenken KI-Uebernahme
#   und Eingabesperre auf den Ausloeser; Nutzerentscheid 07.12.: bei Szenen im Rennen sehen alle die Szene, die KI faehrt alle.
#   X gab live in 2.5 das Host-Auto nie frei; seit 08.12. folgt X der Freigabe des Intros (EF1AFF). Gespeicherte Auswahlen
#   uebernehmen die neue Vorauswahl dort, wo sie noch der alten folgen (FixPreset, VORAUSWAHL-UEBERNAHME-2026-12-08.md).

# BEGIN FIX CATALOG (fix_switch_launcher_edits.py erzeugt diesen Block beim Paketbau neu aus fix_switches.py)
$script:CoopFixSwitchCatalog=@(
 [ordered]@{Letter='A';Side='Client';De='F1 Startplatz-Alias: Szenen nehmen dein Auto statt Startplatz 7. Dazu 1.51: Intro und Ende zeigen den Menschen auf #2 (den Host) als Helden, der KI-Camaro spielt den geparkten Wagen (gehört zu 5). Neu: In Szenen mitten im Rennen fährt die KI die anderen Spieler';En='F1 grid alias: scenes use your car instead of grid slot 7. Also 1.51: intro and ending show the human on #2 (the host) as the hero, the AI Camaro plays the parked car (belongs to 5). New: in cutscenes during a race the AI drives the other players';HelpDe='Szenen nehmen im Koop das Auto eines Spielers statt Startplatz 7, in 1.51 ist der Host der Held. Läuft mitten im Rennen eine Szene, fährt die KI die Autos der anderen Spieler, bis sie endet.';HelpEn='Cutscenes use a player''s car in co-op instead of grid slot 7, in 1.51 the host is the hero. When a cutscene plays during a race, the AI drives the other players'' cars until it ends.';ru='Своя машина в сценах (F1)';Helpru='В сценах используется машина игрока вместо машины с позиции 7. В 1.51 главный герой — хост на позиции 2, а Camaro под управлением ИИ играет роль припаркованной машины (код 5). Во время сцен в гонке ИИ ведёт машины остальных игроков.';es='Tu coche en las escenas (F1)';Helpes='Las escenas usan el coche de un jugador en lugar del puesto 7. En 1.51 el anfitrión del puesto 2 es el protagonista y el Camaro de la IA hace de coche aparcado (código 5). Durante las escenas de carrera, la IA conduce los coches de los demás.';pt='Seu carro nas cenas (F1)';Helppt='As cenas usam o carro de um jogador em vez do carro da posição 7. Em 1.51 o anfitrião da posição 2 é o protagonista, e o Camaro da IA faz o papel do carro estacionado (código 5). A IA dirige os carros dos demais durante as cenas da corrida.'}
 [ordered]@{Letter='T';Side='Client';De='1.51 Sprung-Spur auf das eigene Auto';En='1.51 jump track on your own car';HelpDe='Beim Sprung in 1.51 bewegt die Sprung-Animation dein eigenes Auto statt des Autos auf Startplatz 7.';HelpEn='At the jump in 1.51 the jump animation moves your own car instead of the car on grid slot 7.';ru='1.51 · Прыжок на своей машине';Helpru='При прыжке в 1.51 анимация перемещает вашу машину вместо машины со стартовой позиции 7.';es='1.51 · Salto con tu propio coche';Helpes='La animación del salto en 1.51 mueve tu coche en lugar del que ocupa el puesto 7 de la parrilla.';pt='1.51 · Salto com seu próprio carro';Helppt='A animação do salto em 1.51 move o seu carro em vez do carro da posição 7 do grid.'}
 [ordered]@{Letter='U';Side='Client';De='1.51 KI-Übernahme und Sprung-Kamera nur am Auslöser';En='1.51 AI takeover and jump camera only at the trigger';HelpDe='Vor dem Sprung in 1.51 übernimmt die KI kurz das Steuer und die Kamera wechselt, aber nur bei dem Spieler, der die Stelle erreicht. Alle anderen fahren normal weiter.';HelpEn='Before the jump in 1.51 the AI briefly takes the wheel and the camera changes, but only for the player who reaches that spot. Everyone else keeps driving.';ru='1.51 · Камера и ИИ у места прыжка';Helpru='Перед прыжком в 1.51 камера меняется и ИИ ненадолго берёт управление только у игрока, который доехал до этого места. Остальные продолжают ехать сами.';es='1.51 · Cámara e IA al llegar al salto';Helpes='Antes del salto en 1.51, la cámara cambia y la IA toma el volante unos instantes solo para quien llega a ese punto. Los demás siguen conduciendo.';pt='1.51 · Câmera e IA ao chegar ao salto';Helppt='Antes do salto em 1.51, a câmera muda e a IA assume o volante por um instante só para quem chega ao local. Os demais continuam dirigindo.'}
 [ordered]@{Letter='Q';Side='Client';De='Renn-Intro: jeder sieht seine eigene Figur (.qtelbus)';En='Race intro: everyone sees their own driver (.qtelbus)';HelpDe='In Szenen, auch in den Intros vor einem Rennen, ist auf jedem Bildschirm die eigene Figur der Held.';HelpEn='In scenes, the intros before a race included, every screen shows its own driver as the hero.';ru='Свой водитель во вступлении к гонке';Helpru='В сценах, включая вступление к гонке, каждый видит своего водителя в роли главного героя (.qtelbus).';es='Tu piloto en la introducción de la carrera';Helpes='En todas las escenas, incluidas las introducciones de carrera, cada jugador ve a su piloto como protagonista (.qtelbus).';pt='Seu piloto na abertura da corrida';Helppt='Em todas as cenas, inclusive nas aberturas de corrida, cada jogador vê seu piloto como protagonista (.qtelbus).'}
 [ordered]@{Letter='J';Side='Client';De='Jack sitzt im Auto seines Spielers (J2)';En='Jack rides in his own player''s car (J2)';HelpDe='Jack, die Fahrerfigur, sitzt im Auto des Spielers, zu dem er gehört, statt in einem fremden Auto.';HelpEn='Jack, the driver figure, sits in the car of the player he belongs to instead of someone else''s car.';ru='Джек в машине своего игрока (J2)';Helpru='Джек садится за руль машины того игрока, которому принадлежит персонаж.';es='Jack en el coche de su jugador (J2)';Helpes='Jack se sienta al volante del coche del jugador al que pertenece el personaje.';pt='Jack no carro do próprio jogador (J2)';Helppt='Jack se senta ao volante do carro do jogador a quem o personagem pertence.'}
 [ordered]@{Letter='K';Side='Client';De='Gast überspringt die 1.51-Innenraum-Kameras (K1)';En='Guest skips the 1.51 in-car camera shots (K1)';HelpDe='Im Intro von 1.51 überspringt der Gast die drei Kameraeinstellungen im Innenraum. Der Host sieht sie wie im Solo.';HelpEn='In the 1.51 intro the guest skips the three in-car camera shots. The host sees them as in solo.';ru='1.51 · Гость пропускает виды из салона (K1)';Helpru='Во вступлении к 1.51 гость пропускает три кадра из салона. Хост видит их как в одиночной игре.';es='1.51 · El invitado omite las tomas interiores (K1)';Helpes='En la introducción de 1.51 el invitado se salta las tres tomas desde el interior del coche. El anfitrión las ve como en solitario.';pt='1.51 · Convidado pula as cenas internas (K1)';Helppt='Na abertura de 1.51 o convidado pula as três tomadas de dentro do carro. O anfitrião as vê como no modo solo.'}
 [ordered]@{Letter='E';Side='Client';De='Stage-Ende im LAN direkt ins nächste Kapitel';En='Stage end in LAN goes straight to the next chapter';HelpDe='Am Ende einer Stage geht es im Koop direkt ins nächste Kapitel, ohne Umweg über Menü und Kartenansicht.';HelpEn='At the end of a stage co-op goes straight on to the next chapter, without the detour through menu and map.';ru='Переход к следующей главе по локальной сети';Helpru='По завершении этапа совместная игра сразу переходит к следующей главе, минуя меню и карту.';es='Paso directo al siguiente capítulo en LAN';Helpes='Al terminar una etapa en modo cooperativo, el juego pasa al capítulo siguiente sin abrir el menú ni el mapa.';pt='Próximo capítulo direto em LAN';Helppt='Ao terminar uma etapa no modo cooperativo, o jogo passa ao próximo capítulo sem abrir o menu nem o mapa.'}
 [ordered]@{Letter='G';Side='Client';De='1.51-Rennstart wie im Solo (Garagen-Ausfahrt, Bergkuppe)';En='1.51 race start like solo (garage exit, hilltop)';HelpDe='Der Rennstart in 1.51 läuft wie im Solo: aus der Garage mit Tempo statt Teleport, an der Bergkuppe mit der passenden Startanimation. Wer nicht an der Ausfahrt ist, startet auf seiner Spur in Fahrtrichtung.';HelpEn='The 1.51 race start works like solo: out of the garage at speed instead of a teleport, with the matching start animation at the hilltop. Anyone not at the exit starts in their own lane, facing down the road.';ru='1.51 · Старт как в одиночной игре';Helpru='Машина выезжает из гаража на скорости без телепортации. На вершине холма включается стартовая анимация. Игроки вне выезда стартуют на своих полосах по ходу движения.';es='1.51 · Salida como en solitario';Helpes='El coche sale del garaje a velocidad sin teletransporte. En la cima se reproduce la animación de salida. Quien esté lejos de la salida arranca en su carril y en la dirección correcta.';pt='1.51 · Largada como no modo solo';Helppt='O carro sai da garagem em velocidade, sem teletransporte. No topo da colina aparece a animação de largada. Quem estiver longe da saída larga na própria faixa, no sentido da pista.'}
 [ordered]@{Letter='B';Side='Client';De='1.51 Hügel-Tor: Bergkuppen-Szene nur für den Spieler an der Kuppe';En='1.51 hilltop gate: hilltop scene only for the player at the hilltop';HelpDe='Die Bergkuppen-Szene in 1.51 (Zeitlupe, Kamera, KI bremst) bekommt nur, wer wirklich an der Kuppe ist. Wer weiter hinten fährt, behält die Steuerung.';HelpEn='The hilltop scene in 1.51 (slow motion, camera, AI braking) only plays for whoever is really at the hilltop. Anyone further back keeps control.';ru='1.51 · Сцена только на вершине холма';Helpru='Замедление, смена камеры и торможение ИИ срабатывают только у игрока на вершине холма. Те, кто отстаёт, сохраняют управление.';es='1.51 · Escena solo al llegar a la cima';Helpes='Solo quien llega a la cima ve la cámara lenta y el cambio de plano mientras la IA frena. Los que van detrás conservan el control.';pt='1.51 · Cena só ao chegar ao topo';Helppt='Só quem chega ao topo vê a câmera lenta e a mudança de ângulo enquanto a IA freia. Quem vem atrás continua no controle.'}
 [ordered]@{Letter='Z';Side='Client';De='Szenen-Lade-Halt: Szene wartet, bis der Abschnitt geladen ist (1.1, 3.3, 10.6, 13.41)';En='Scene-load hold: a scene waits until its section is loaded (1.1, 3.3, 10.6, 13.41)';HelpDe='Eine Szene startet erst, wenn ihr Streckenabschnitt auch bei dir fertig geladen ist (1.1, 3.3, 10.6, 13.41).';HelpEn='A scene only starts once its part of the route has finished loading on your PC, too (1.1, 3.3, 10.6, 13.41).';ru='Запуск сцены после загрузки участка';Helpru='В 1.1, 3.3, 10.6 и 13.41 сцена ждёт, пока участок трассы полностью загрузится на вашем ПК.';es='Esperar a que se cargue el tramo';Helpes='En 1.1, 3.3, 10.6 y 13.41 la escena empieza cuando tu PC termina de cargar el tramo correspondiente.';pt='Aguardar o carregamento do trecho';Helppt='Em 1.1, 3.3, 10.6 e 13.41 a cena começa quando seu PC termina de carregar o trecho da pista.'}
 [ordered]@{Letter='Y';Side='Client';De='Jack-Figur: 3.52 neu anzeigen, sobald die eigene Figur da ist; Jack bleibt in Szenen aus dem Auto sichtbar (1.51- und 13.41-Intro, Schluss-Szene), auch der Fahrer des Mitspielers';En='Jack figure: 3.52 show Jack again once your own figure exists; Jack stays visible in scenes that start from the car (1.51 and 13.41 intro, final scene), the teammate''s driver too';HelpDe='Jack bleibt in Szenen sichtbar, die aus dem Auto starten (Intro von 1.51 und 13.41, Schluss-Szene), auch als Fahrer des Mitspielers. In 3.52 erscheint er neu, falls er an der falschen Figur hing.';HelpEn='Jack stays visible in scenes that start from the car (1.51 and 13.41 intro, final scene), as the teammate''s driver too. In 3.52 he reappears if he was attached to the wrong figure.';ru='Видимость Джека и водителя напарника';Helpru='Джек и водитель напарника остаются видны в сценах, начинающихся в машине (вступления к 1.51 и 13.41, финал). В 3.52 Джек появляется заново, если был привязан к чужой модели.';es='Visibilidad de Jack y del piloto del compañero';Helpes='Jack y el piloto del compañero siguen visibles en las escenas que empiezan en el coche (introducciones de 1.51 y 13.41 y escena final). En 3.52 Jack reaparece si estaba asociado al modelo equivocado.';pt='Visibilidade de Jack e do piloto do parceiro';Helppt='Jack e o piloto do parceiro continuam visíveis nas cenas que começam no carro (aberturas de 1.51 e 13.41 e cena final). Em 3.52 Jack reaparece se estava vinculado ao modelo errado.'}
 [ordered]@{Letter='M';Side='Client';De='13.41 Tunnel: versteckte Minikarte ohne 30-fps-Limit und ohne KI';En='13.41 tunnel: hidden minimap without 30 fps cap and without AI';HelpDe='Im U-Bahn-Tunnel von 13.41 bleibt die Minikarte ausgeblendet, ohne dass das Spiel auf 30 fps fällt oder die KI dein Auto übernimmt.';HelpEn='In the 13.41 subway tunnel the minimap stays hidden without the game dropping to 30 fps or the AI taking over your car.';ru='13.41 · Тоннель без мини-карты и без ИИ';Helpru='В тоннеле метро мини-карта скрыта. Игра не ограничивает частоту кадров до 30 кадров/с, и вы сохраняете управление.';es='13.41 · Túnel sin minimapa ni IA';Helpes='En el túnel del metro el minimapa sigue oculto sin que el juego limite la velocidad a 30 FPS ni la IA tome el volante.';pt='13.41 · Túnel sem minimapa nem IA';Helppt='No túnel do metrô o minimapa fica oculto sem limitar o jogo a 30 FPS nem passar o controle à IA.'}
 [ordered]@{Letter='W';Side='Client';De='KI-Übernahme und Szene nur am Auslöser, 7 Missionen ohne 1.51 (gehört zu I)';En='AI takeover and scene only at the trigger, 7 missions without 1.51 (belongs to I)';HelpDe='In 1.2, 2.5, 3.3, 5.1, 10.5, 12.2 und 12.32 laufen KI-Übernahme und Szene nur bei dem Spieler, der die Stelle auslöst. Wirkt nur zusammen mit I beim Host.';HelpEn='In 1.2, 2.5, 3.3, 5.1, 10.5, 12.2 and 12.32 the AI takeover and the scene only happen for the player who triggers them. Only works together with I on the host.';ru='Сцена и ИИ только у инициатора (нужен I)';Helpru='В 1.2, 2.5, 3.3, 5.1, 10.5, 12.2 и 12.32 сцена и передача управления ИИ срабатывают только у вызвавшего их игрока. Хосту нужно включить I.';es='Escena e IA solo para quien las activa (requiere I)';Helpes='En 1.2, 2.5, 3.3, 5.1, 10.5, 12.2 y 12.32 solo quien activa la escena la ve y cede el volante a la IA. El anfitrión debe activar I.';pt='Cena e IA só para quem as ativa (requer I)';Helppt='Em 1.2, 2.5, 3.3, 5.1, 10.5, 12.2 e 12.32 só quem ativa a cena a vê e passa o volante à IA. O anfitrião precisa ativar I.'}
 [ordered]@{Letter='X';Side='Client';De='Intro-Spuren 2.5, 6.1, 6.21 auf das Host-Auto';En='Intro tracks 2.5, 6.1, 6.21 on the host car';HelpDe='In den Intros von 2.5, 6.1 und 6.21 bewegt die vorgegebene Fahrspur das Auto des Hosts statt eines leeren Startplatzes.';HelpEn='In the intros of 2.5, 6.1 and 6.21 the scripted path moves the host''s car instead of an empty grid slot.';ru='Машина хоста во вступлениях 2.5, 6.1 и 6.21';Helpru='Во вступлениях к этим гонкам по заданной траектории едет машина хоста. Раньше она назначалась пустой стартовой позиции.';es='Coche del anfitrión al inicio de 2.5, 6.1 y 6.21';Helpes='En las introducciones, la trayectoria programada se aplica al coche del anfitrión en lugar de a un puesto vacío de la parrilla.';pt='Carro do anfitrião no início de 2.5, 6.1 e 6.21';Helppt='Nas aberturas o trajeto programado se aplica ao carro do anfitrião em vez de uma posição vazia no grid.'}
 [ordered]@{Letter='H';Side='Server';De='Server: kein Gruppenversatz beim Renn-Outro (11.4)';En='Server: no group offset in the race outro (11.4)';HelpDe='Am Ende eines Rennens (Outro, etwa in 11.4) wird niemand mehr hinter den Host teleportiert.';HelpEn='At the end of a race (outro, for example in 11.4) nobody gets teleported behind the host any more.';ru='Сервер · Финиш без переноса группы (11.4)';Helpru='В заключительной сцене гонки, например в 11.4, остальных игроков больше не переносят за машину хоста.';es='Servidor · Final sin mover al grupo (11.4)';Helpes='En la escena final de una carrera, por ejemplo en 11.4, ya no se teletransporta a nadie detrás del anfitrión.';pt='Servidor · Final sem mover o grupo (11.4)';Helppt='Na cena final de uma corrida, como em 11.4, ninguém mais é teletransportado para trás do anfitrião.'}
 [ordered]@{Letter='V';Side='Server';De='Server: 3.52-Festnahme zählt einmal pro Lauf';En='Server: the 3.52 arrest counts once per run';HelpDe='In 3.52 (Vegas) zählt die Festnahme nur einmal pro Lauf: Eine zweite startet den Abschnitt am Zaun nicht mehr für alle neu.';HelpEn='In 3.52 (Vegas) the arrest only counts once per run: a second one no longer restarts the fence section for everybody.';ru='Сервер · Один арест за попытку в 3.52';Helpru='В 3.52 (Вегас) учитывается только первый арест за попытку. Повторный арест не заставляет всех заново проходить участок у ограды.';es='Servidor · Un arresto por intento en 3.52';Helpes='En 3.52 (Las Vegas) solo cuenta el primer arresto de cada intento. Un segundo arresto ya no obliga a todos a repetir el tramo de la valla.';pt='Servidor · Uma prisão por tentativa em 3.52';Helppt='Em 3.52 (Las Vegas) só conta a primeira prisão de cada tentativa. Uma segunda prisão não obriga todos a repetir o trecho da cerca.'}
 [ordered]@{Letter='I';Side='Server';De='Server: Eingabesperre nur für den Spieler am Auslöser (gehört zu W)';En='Server: input lock only for the player at the trigger (belongs to W)';HelpDe='Sperrt eine Szene Gas, Bremse und Lenkung, gilt das nur für den Spieler, der sie auslöst (2.5, 3.3, 12.2, 12.32). Gehört zu W, beide zusammen an oder aus.';HelpEn='When a scene locks throttle, brake and steering, that only applies to the player who triggers it (2.5, 3.3, 12.2, 12.32). Belongs to W, keep both on or both off.';ru='Сервер · Блокировка у инициатора сцены (W)';Helpru='В 2.5, 3.3, 12.2 и 12.32 сцена блокирует газ, тормоз и руль только у игрока, который её запустил. Включайте или выключайте I и W вместе.';es='Servidor · Bloqueo para quien activa la escena (W)';Helpes='En 2.5, 3.3, 12.2 y 12.32 solo se bloquean el acelerador, el freno y la dirección de quien activa la escena. Activa o desactiva I y W a la vez.';pt='Servidor · Bloqueio para quem ativa a cena (W)';Helppt='Em 2.5, 3.3, 12.2 e 12.32 a cena bloqueia o acelerador, o freio e a direção só de quem a ativou. Ative ou desative I e W em conjunto.'}
 [ordered]@{Letter='N';Side='Server';De='Server: kein Abschnitts-Sprung nach Retry in 11.4 und 13.4';En='Server: no section warp after a retry in 11.4 and 13.4';HelpDe='Nach einem Unfall mit Retry in 11.4 und 13.4 starten alle gemeinsam am Start, statt in einen späteren Abschnitt zu springen.';HelpEn='After a crash and retry in 11.4 and 13.4 everyone restarts together at the start instead of jumping to a later section.';ru='Сервер · Повтор без пропуска участка в 11.4 и 13.4';Helpru='После аварии и повтора в 11.4 и 13.4 все начинают вместе со старта, не перескакивая на следующий участок.';es='Servidor · Reintento sin saltos en 11.4 y 13.4';Helpes='Tras un accidente, al reintentar en 11.4 y 13.4 todos vuelven a la salida sin saltar a un tramo posterior.';pt='Servidor · Reinício sem pular trechos em 11.4 e 13.4';Helppt='Ao tentar de novo após uma batida em 11.4 e 13.4, todos voltam juntos à largada sem pular trechos.'}
 [ordered]@{Letter='O';Side='Server';De='Server: Aussteigen für alle (3.53, 10.5, 10.6), nur Live-Test';En='Server: leave the car for everybody (3.53, 10.5, 10.6), live test only';HelpDe='In 3.53, 10.5 und 10.6 steigen alle Spieler aus dem Auto aus, nicht nur einer. Nur für Live-Tests gedacht.';HelpEn='In 3.53, 10.5 and 10.6 every player gets out of the car, not just one. Meant for live tests only.';ru='Сервер · Выход из машин для всех (тест)';Helpru='В 3.53, 10.5 и 10.6 из машин выходят все игроки. Только для тестов в игре.';es='Servidor · Todos salen del coche (prueba)';Helpes='En 3.53, 10.5 y 10.6 todos salen del coche. Solo para pruebas en partida.';pt='Servidor · Todos saem do carro (teste)';Helppt='Em 3.53, 10.5 e 10.6 todos saem do carro. Apenas para testes em partida.'}
 [ordered]@{Letter='C';Side='Server';De='Server: Autowahl wartet auf alle Menschen (1.3, 3.53, 11.C, 12.C), Frist 90 s über Code 4 (mit 4 aus ohne Frist). Die Garagenautos verschwinden erst nach der letzten Bestätigung oder mit der Freigabe. Hängt die Garage: Sitzung beenden und mit C aus neu starten (C aus wirkt erst nach Server-Neustart)';En='Server: car select waits for every human (1.3, 3.53, 11.C, 12.C), 90 s deadline via code 4 (with 4 off no timeout). The garage cars disappear only after the last confirmation or with the release. If the garage hangs: end the session and restart with C off (C off only takes effect after a server restart)';HelpDe='Bei der Autowahl (1.3, 3.53, 11.C, 12.C) geht es erst weiter, wenn alle Spieler ihr Auto bestätigt haben, jeder fährt sein eigenes. Hängt die Garage, Sitzung beenden und mit C aus neu starten.';HelpEn='At the car select (1.3, 3.53, 11.C, 12.C) the game only continues once every player has confirmed a car, everyone drives their own. If the garage hangs, end the session and restart with C off.';ru='Сервер · Ожидание выбора машин всеми игроками';Helpru='В 1.3, 3.53, 11.C и 12.C каждый выбирает свою машину. Машины в гараже видны до последнего подтверждения или снятия ожидания. Код 4 задаёт лимит 90 с, без него время не ограничено. Если гараж завис, завершите сеанс и перезапустите сервер с выключенным C.';es='Servidor · Esperar a que todos elijan coche';Helpes='En 1.3, 3.53, 11.C y 12.C cada jugador elige su coche. Los coches siguen visibles hasta la última confirmación o el fin de la espera. El código 4 fija un límite de 90 s. Sin él no hay límite. Si se bloquea el garaje, termina la sesión y reinicia el servidor con C desactivada.';pt='Servidor · Aguardar todos escolherem o carro';Helppt='Em 1.3, 3.53, 11.C e 12.C cada jogador escolhe seu carro. Os carros ficam visíveis até a última confirmação ou o fim da espera. O código 4 define um limite de 90 s. Sem ele não há limite. Se a garagem travar, encerre a sessão e reinicie o servidor com C desativada.'}
 [ordered]@{Letter='L';Side='Server';De='Server: Team-Ziel 1.2, 11.4 und 13.41, der erste Mensch im Ziel beendet das Rennen für alle (13.41: gemeinsamer Sieg)';En='Server: team finish 1.2, 11.4 and 13.41, the first human at the finish ends the race for everybody (13.41: shared win)';HelpDe='In 1.2, 11.4 und 13.41 beendet der erste Spieler im Ziel das Rennen für alle. In 13.41 gewinnt ihr gemeinsam, wenn einer vor dem Gegner ankommt.';HelpEn='In 1.2, 11.4 and 13.41 the first player at the finish ends the race for everybody. In 13.41 you win together if one of you beats the rival.';ru='Сервер · Командный финиш в 1.2, 11.4 и 13.41';Helpru='Когда первый игрок пересекает финиш, гонка заканчивается для всех. В 13.41 для общей победы достаточно одному игроку опередить соперника.';es='Servidor · Meta de equipo en 1.2, 11.4 y 13.41';Helpes='La carrera termina para todos cuando el primer jugador cruza la meta. En 13.41 ganáis todos si uno de vosotros vence al rival.';pt='Servidor · Chegada em equipe em 1.2, 11.4 e 13.41';Helppt='A corrida termina para todos quando o primeiro jogador cruza a linha de chegada. Em 13.41 todos vencem se um de vocês superar o rival.'}
 [ordered]@{Letter='1';Side='Server';De='Server (Ziffer eins): Team-Ziel Checkpoint-Rennen (2.1, 2.3B, 4.1, 6.22, 9.22, 12.32): der erste Mensch im Ziel beendet für alle, Zeitkonto vom Mitspieler';En='Server (digit one): team finish in checkpoint races (2.1, 2.3B, 4.1, 6.22, 9.22, 12.32): the first human at the finish ends it for everybody, time bank from the teammate';HelpDe='In den Checkpoint-Rennen (2.1, 2.3B, 4.1, 6.22, 9.22, 12.32) beendet der erste Spieler im Ziel das Rennen für alle. Wer keine Zeit mehr hat, fährt mit dem Zeitkonto eines Mitspielers weiter.';HelpEn='In the checkpoint races (2.1, 2.3B, 4.1, 6.22, 9.22, 12.32) the first player at the finish ends the race for everybody. Whoever runs out of time carries on with a teammate''s time.';ru='Сервер · Командный финиш на контрольных точках';Helpru='В 2.1, 2.3B, 4.1, 6.22, 9.22 и 12.32 первый финишировавший игрок завершает гонку для всех. Если время вышло, можно продолжить за счёт времени напарника.';es='Servidor · Meta en equipo con puntos de control';Helpes='En 2.1, 2.3B, 4.1, 6.22, 9.22 y 12.32 el primer jugador en cruzar la meta termina la carrera para todos. Quien se quede sin tiempo continúa con el de un compañero.';pt='Servidor · Chegada em equipe nos pontos de controle';Helppt='Em 2.1, 2.3B, 4.1, 6.22, 9.22 e 12.32 o primeiro jogador a cruzar a linha encerra a corrida para todos. Quem ficar sem tempo continua com o tempo de um parceiro.'}
 [ordered]@{Letter='2';Side='Client';De='Checkpoint-Timer zeigt deine eigene Zeit, nicht die von Spieler 0 (.cooptmr). Neu: TRY AGAIN wertet deine eigene Zeit, auch wenn sie spät ankommt';En='Checkpoint timer shows your own time, not the one of player 0 (.cooptmr). New: TRY AGAIN judges your own time, even if it arrives late';HelpDe='Der Timer in Checkpoint-Rennen zeigt deine eigene Zeit, sonst springt oder steht er bei allen außer dem ersten Spieler. Am Ende zählt deine eigene Zeit, damit niemand trotz Restzeit TRY AGAIN bekommt.';HelpEn='The timer in checkpoint races shows your own time, otherwise it jumps or freezes for everyone but the first player. At the end your own time counts, so nobody gets TRY AGAIN with time left.';ru='Свой таймер на контрольных точках';Helpru='Таймер показывает ваше время, а не время игрока 0 (.cooptmr). Это предотвращает скачки и зависания. Даже если данные пришли поздно, TRY AGAIN учитывает ваше время.';es='Tiempo propio en los puntos de control';Helpes='El cronómetro muestra tu tiempo en vez del del jugador 0 (.cooptmr). Así se evitan saltos y bloqueos. TRY AGAIN usa tu tiempo aunque el dato llegue tarde.';pt='Tempo individual nos pontos de controle';Helppt='O cronômetro usa o seu tempo em vez do tempo do jogador 0 (.cooptmr). Isso evita saltos e travamentos. TRY AGAIN considera o seu tempo mesmo se os dados chegarem tarde.'}
 [ordered]@{Letter='3';Side='Client';De='Eliminator: der neue Gegner nach einem Retry kommt an (nur der doppelte START des laufenden Gegners wird verworfen)';En='Eliminator: the new rival after a retry gets through (only a duplicate START of the running rival is dropped)';HelpDe='Im Eliminator startet nach einem Retry der neue Gegner richtig. Ohne den Fix konnte sein Start verloren gehen.';HelpEn='In the Eliminator race the new rival starts properly after a retry. Without the fix the rival''s start could get lost.';ru='Выбывание · Новый соперник после повтора';Helpru='После повтора новый соперник стартует как положено. Игра пропускает только повторный сигнал START для уже стартовавшего соперника.';es='Eliminación · Nuevo rival tras un reintento';Helpes='El rival nuevo sale correctamente al reintentar. Solo se ignora un START duplicado del rival que ya está en carrera.';pt='Eliminação · Novo rival após reiniciar';Helppt='Na nova tentativa o próximo rival larga normalmente. Só é ignorado um START duplicado do rival que já está correndo.'}
 [ordered]@{Letter='4';Side='Server';De='Server: Frist 90 s für die Autowahl (C): wer dann noch wählt, behält sein altes Auto; ohne C wirkungslos';En='Server: 90 s deadline for the car select (C): whoever still chooses keeps the old car; no effect without C';HelpDe='Gibt der Autowahl von C eine Frist: 90 s nach der ersten Bestätigung geht es weiter, wer dann noch wählt, behält sein altes Auto. Ohne C wirkungslos.';HelpEn='Gives the car select of C a deadline: 90 s after the first confirmation the game continues, whoever is still choosing keeps their old car. No effect without C.';ru='Сервер · 90 с на выбор машины (нужен C)';Helpru='Через 90 с после первого подтверждения игра продолжается. Кто не успел выбрать, остаётся на прежней машине. Действует только вместе с C.';es='Servidor · 90 s para elegir coche (requiere C)';Helpes='El juego continúa 90 s después de la primera confirmación. Quien aún esté eligiendo conserva el coche anterior. Solo funciona con C.';pt='Servidor · 90 s para escolher o carro (requer C)';Helppt='O jogo continua 90 s após a primeira confirmação. Quem ainda estiver escolhendo fica com o carro anterior. Só funciona com C.'}
 [ordered]@{Letter='5';Side='Server';De='Server: Startplätze für Spieler 3 und 4 hinter dem Feld (33 von 39 Rennen), Spieler 1 und 2 wie bisher. Dazu 1.51: der Host startet auf #2, der Gast auf #1, die KI behält den Helden-Platz #7; die Szenen zeigen den Host als Helden über A (gehört zu G und A)';En='Server: start slots for players 3 and 4 behind the field (33 of 39 races), players 1 and 2 as before. Also 1.51: the host starts on #2, the guest on #1, the AI keeps the hero slot #7; the scenes show the host as the hero via A (belongs to G and A)';HelpDe='Spieler 3 und 4 starten hinter dem Feld statt auf dem Platz einer KI. In 1.51 startet der Host auf #2 und der Gast auf #1, die KI behält den Heldenplatz (gehört zu G und A).';HelpEn='Players 3 and 4 start behind the field instead of taking an AI''s slot. In 1.51 the host starts on #2 and the guest on #1, the AI keeps the hero slot (belongs to G and A).';ru='Сервер · Стартовые места для игроков 3 и 4';Helpru='В 33 гонках из 39 игроки 3 и 4 стартуют позади группы. Для игроков 1 и 2 ничего не меняется. В 1.51 хост стартует со второй позиции, гость с первой, а ИИ с седьмой. В сценах хост играет героя благодаря A. Используйте вместе с G и A.';es='Servidor · Puestos para los jugadores 3 y 4';Helpes='En 33 de 39 carreras los jugadores 3 y 4 salen detrás del grupo. Los puestos de 1 y 2 no cambian. En 1.51 el anfitrión sale segundo, el invitado primero y la IA séptima. A muestra al anfitrión como protagonista. Úsala con G y A.';pt='Servidor · Posições para os jogadores 3 e 4';Helppt='Em 33 de 39 corridas os jogadores 3 e 4 largam atrás do grupo. As posições de 1 e 2 não mudam. Em 1.51 o anfitrião larga em segundo, o convidado em primeiro e a IA em sétimo. A mostra o anfitrião como protagonista. Use com G e A.'}
 [ordered]@{Letter='6';Side='Client';De='Garagenautos (Ziffer sechs): das Spiel schaltet sie selbst frei, ohne das Hintergrund-Skript Unlock-Coop-Garage.ps1, seit 29.11. auch im Menü vor der ersten Stage. Testfunktion; schaltet das Spiel nicht frei, startet automatisch das Skript. Aus (Vorauswahl) = das Skript läuft wie bisher';En='Garage cars (digit six): the game unlocks them itself, without the background script Unlock-Coop-Garage.ps1, since 29 Nov also in the menu before the first stage. Test function; if the game does not unlock them, the script starts automatically. Off (preset) = the script runs as before';HelpDe='Das Spiel schaltet die Garagenautos selbst frei, ohne das Hintergrund-Skript. Klappt das nicht, startet das Skript automatisch wie bisher.';HelpEn='The game unlocks the garage cars itself, without the background script. If that fails, the script starts automatically as before.';ru='Разблокировка машин в гараже самой игрой';Helpru='Тестовая функция. Игра открывает машины даже в меню до первого этапа. Если это не удалось, автоматически запускается Unlock-Coop-Garage.ps1. По умолчанию функция выключена и работает скрипт.';es='El juego desbloquea los coches del garaje';Helpes='Función de prueba. El juego desbloquea los coches incluso en el menú anterior a la primera etapa. Si falla, se ejecuta Unlock-Coop-Garage.ps1 automáticamente. Por defecto está desactivada y se usa el script.';pt='O jogo desbloqueia os carros da garagem';Helppt='Função de teste. O jogo libera os carros até no menu anterior à primeira etapa. Se falhar, Unlock-Coop-Garage.ps1 é executado automaticamente. Por padrão a função fica desativada e o script é usado.'}
 [ordered]@{Letter='7';Side='Client';De='13.41-Tunnel (Ziffer sieben): wer bei der ersten Einfahrt weit hinten ist, wird nach 4,5 s hinter den Führenden geholt, auch mit M. Neu: Pausieren kurz nach dem Start führt an der Einfahrt nicht mehr zu einem falschen Zurücksetzen';En='13.41 tunnel (digit seven): whoever is far behind at the first entry is brought behind the leader after 4.5 s, also with M. New: pausing right after the start no longer causes a wrong teleport at the entry';HelpDe='Wer bei der ersten Tunneleinfahrt in 13.41 weit zurückliegt, wird nach 4,5 s hinter den Führenden gesetzt. Wer kurz nach dem Start pausiert, wird dort nicht mehr hinter den falschen Wagen gesetzt.';HelpEn='Whoever is far behind at the first entry into the 13.41 tunnel is placed behind the leader after 4.5 s. Pausing right after the start no longer puts you behind the wrong car there.';ru='13.41 · Помощь отставшим при въезде в тоннель';Helpru='При первом въезде в тоннель сильно отставших через 4,5 с переносят за лидера. Работает и с M. Пауза сразу после старта больше не приводит к переносу за чужую машину.';es='13.41 · Reagrupar al entrar en el túnel';Helpes='En la primera entrada al túnel, a los 4,5 s los más rezagados pasan detrás del líder. Funciona con M. Hacer una pausa justo al salir ya no te coloca detrás del coche equivocado.';pt='13.41 · Reagrupar na entrada do túnel';Helppt='Na primeira entrada do túnel, após 4,5 s, quem ficou muito para trás é colocado atrás do líder. Funciona com M. Pausar logo após a largada não coloca mais você atrás do carro errado.'}
 [ordered]@{Letter='9';Side='Client';De='13.41-Tunnel (Ziffer neun, Vergleich zu 7): Nachholen je Spieler; aus = nur der echte Minikarten-Zustand, Nachholen erst bei der ersten Ausfahrt';En='13.41 tunnel (digit nine, comparison for 7): catch-up per player; off = only the real minimap state, catch-up at the first exit';HelpDe='Vergleichsschalter zu 7 im Tunnel von 13.41. An = Nachholen je Spieler wie bei 7, aus = Nachholen erst bei der ersten Tunnel-Ausfahrt wie früher.';HelpEn='Comparison switch for 7 in the 13.41 tunnel. On = catch-up per player as with 7, off = catch-up only at the first tunnel exit as before.';ru='13.41 · Возврат в группу по игрокам (сравнить с 7)';Helpru='С этим кодом отставших возвращают по отдельности, как с кодом 7. Без него игра учитывает только состояние мини-карты и возвращает отставших на первом выезде из тоннеля.';es='13.41 · Reagrupar por jugador (comparar con 7)';Helpes='Si está activa, cada jugador se reagrupa por separado, como con 7. Si no, solo se usa el estado del minimapa y se reagrupa en la primera salida del túnel.';pt='13.41 · Reagrupar por jogador (comparar com 7)';Helppt='Quando ativa, reagrupa cada jogador por vez, como em 7. Quando desativada, só considera o estado do minimapa e reagrupa na primeira saída do túnel.'}
 [ordered]@{Letter='8';Side='Client';De='QTE-Spiegel (Ziffer acht): das Spiel legt eine eigene Speicherseite an, der Spiegel nutzt nur diese, ohne Zugriff auf den Spielprozess. Testfunktion; kommt die Seite nicht, startet automatisch der bisherige Spiegel qte_mirror_net.ps1. Aus (Vorauswahl) = qte_mirror_net.ps1 wie bisher';En='QTE mirror (digit eight): the game creates a memory page of its own, the mirror uses only that page, without access to the game process. Test function; if the page does not appear, the previous mirror qte_mirror_net.ps1 starts automatically. Off (preset) = qte_mirror_net.ps1 as before';HelpDe='Die gemeinsamen Quick-Time-Events (QTE) laufen über eine Speicherseite, die das Spiel selbst anlegt, statt über einen Zugriff auf den Spielprozess. Klappt das nicht, startet automatisch der bisherige Weg.';HelpEn='The shared quick-time events (QTE) run through a memory page the game creates itself instead of accessing the game process. If that fails, the previous way starts automatically.';ru='Синхронизация QTE через общую память';Helpru='Тестовый режим QTE использует отдельную страницу памяти, созданную игрой, без доступа к процессу игры. При сбое автоматически запускается qte_mirror_net.ps1. По умолчанию используется этот скрипт.';es='Sincronizar QTE con memoria compartida';Helpes='Esta prueba sincroniza los QTE mediante una página de memoria creada por el juego sin acceder a su proceso. Si falla, se inicia qte_mirror_net.ps1 automáticamente. Por defecto se usa ese script.';pt='Sincronizar QTE com memória compartilhada';Helppt='O teste sincroniza os QTE por uma página de memória criada pelo jogo sem acessar o processo dele. Se falhar, qte_mirror_net.ps1 é iniciado automaticamente. Por padrão é usado esse script.'}
 [ordered]@{Letter='0';Side='Server';De='Server (Ziffer null): 3.52 Vegas, Verkehrs-Ende: wer zuerst ankommt, wartet, bis alle Menschen da sind (höchstens 20 s). Testfunktion. Aus (Vorauswahl) = wie bisher, der Erste am Verkehrs-Ende beendet 3.52 für alle';En='Server (digit zero): 3.52 Vegas, traffic end: whoever arrives first waits until every human is there (at most 20 s). Test function. Off (preset) = as before, the first one at the traffic end ends 3.52 for everybody';HelpDe='In 3.52 (Vegas, zu Fuß durch den Verkehr) wartet, wer zuerst am Ende ankommt, bis alle da sind, höchstens 20 s. Aus = der Erste beendet 3.52 für alle.';HelpEn='In 3.52 (Vegas, on foot through traffic) whoever reaches the end first waits until everyone is there, at most 20 s. Off = the first one ends 3.52 for everybody.';ru='Сервер · Ожидание в конце 3.52 (Вегас)';Helpru='Тестовая функция. В конце пешего участка среди машин первый игрок ждёт остальных до 20 с. По умолчанию функция выключена и первый добравшийся завершает 3.52 для всех.';es='Servidor · Espera al final de 3.52 (Las Vegas)';Helpes='Prueba. Al final del tramo a pie entre el tráfico, quien llega primero espera al resto hasta 20 s. Por defecto está desactivada y el primero termina 3.52 para todos.';pt='Servidor · Espera no fim de 3.52 (Las Vegas)';Helppt='Teste. No fim do trecho a pé em meio ao trânsito, quem chega primeiro espera os demais por até 20 s. Por padrão a função fica desativada e o primeiro encerra 3.52 para todos.'}
 [ordered]@{Letter='F';Side='Server';De='Server (Buchstabe F): Garagenautos ohne Zugriff auf den Server-Prozess: das Garage-Fenster des Hosts legt eine Speicherseite an, der Server liest dort bei jedem Spawn das gewählte Auto. Testfunktion; öffnet der Server die Seite nicht, schreibt das Fenster automatisch wie bisher. Aus (Vorauswahl) = wie bisher, das Fenster schreibt in den Server-Prozess';En='Server (letter F): garage cars without access to the server process: the host garage window creates a memory page, the server reads the chosen car there at every spawn. Test function; if the server does not open the page, the window writes as before automatically. Off (preset) = as before, the window writes into the server process';HelpDe='Das Garage-Fenster des Hosts gibt die gewählten Autos über eine Speicherseite an den Server, statt in den Server-Prozess zu schreiben. Klappt das nicht, schreibt das Fenster automatisch wie bisher.';HelpEn='The host''s garage window hands the chosen cars to the server through a memory page instead of writing into the server process. If that fails, the window writes as before automatically.';ru='Сервер · Выбор машин через общую память';Helpru='В тестовом режиме окно гаража хоста передаёт выбор через общую память. При появлении машины сервер считывает выбор с этой страницы. Если она недоступна, окно снова записывает данные в процесс сервера, как по умолчанию.';es='Servidor · Selección con memoria compartida';Helpes='En esta prueba el garaje del anfitrión comparte la selección en una página de memoria. El servidor la lee al aparecer cada coche. Si falla, el garaje vuelve a escribir en el proceso del servidor como hace por defecto.';pt='Servidor · Seleção com memória compartilhada';Helppt='Neste teste a garagem do anfitrião compartilha a escolha em uma página de memória. O servidor a lê quando cada carro aparece. Se falhar, a garagem volta a gravar no processo do servidor como faz por padrão.'}
 [ordered]@{Letter='D';Side='Server';De='Server (Buchstabe D): Absturz-Schutz nach einem Level-Wechsel. Meldet sich 60 s lang nicht jeder bereit (z. B. Menü, lange Zwischensequenz, Abspann), wollte der Server Spieler über Blaze entfernen und stürzte im LAN ab. An (Vorauswahl) = der Server wartet weiter; aus = wie bisher, der Server stürzt dann ab';En='Server (letter D): crash guard after a level change. If not everybody reports ready for 60 s (e.g. menu, long cutscene, credits), the server tried to remove players through Blaze and crashed in LAN. On (preset) = the server keeps waiting; off = as before, the server then crashes';HelpDe='Verhindert einen Server-Absturz, wenn nach einem Level-Wechsel nicht alle innerhalb von 60 s bereit sind (Menü, lange Szene, Abspann). Der Server wartet dann einfach weiter.';HelpEn='Prevents a server crash when not everybody is ready within 60 s after a level change (menu, long cutscene, credits). The server simply keeps waiting.';ru='Сервер · Защита от сбоя после смены уровня';Helpru='Если через 60 с после смены уровня ещё не все готовы из-за меню, долгой сцены или титров, сервер продолжает ждать. Защита включена по умолчанию. Без неё попытка удалить игроков через Blaze вызывает сбой в локальной сети.';es='Servidor · Evitar fallos al cambiar de nivel';Helpes='Si tras 60 s todavía hay jugadores en un menú, una escena larga o los créditos, el servidor sigue esperando. Activada por defecto. Sin ella, el servidor falla en LAN al intentar expulsar jugadores mediante Blaze.';pt='Servidor · Evitar falhas na troca de fase';Helppt='Se após 60 s ainda houver jogadores em um menu, uma cena longa ou os créditos, o servidor continua esperando. Ativada por padrão. Sem ela, o servidor trava em LAN ao tentar remover jogadores pelo Blaze.'}
)
$script:CoopFixSwitchDefaultOff='QEWHIO680F'
$script:CoopFixSwitchLegacyClient='PRS'
# END FIX CATALOG

$script:CoopFixSwitchVariable='THERUN_FIX_OFF'
$script:CoopFixSwitchMaxLength=31
$script:CoopFixSwitchSettingMaxLength=63   # 29.11. spaet: gespeicherte Auswahl, -FixOff, FixServer (Client + Server zusammen)
# Woerter fuer "alles an/aus", die man in die Variable schreiben koennte (einige bestehen nur aus gueltigen Buchstaben).
# 26.11. day: Zahlwoerter (Review des Neubaus 26.11.: 'eins' bestand nur aus gueltigen Buchstaben E I N S und schaltete
# sie ab, die Ziffer 1 blieb an). Gemeint ist die Ziffer: '1' statt 'eins'.
$script:CoopFixSwitchWords=@('none','no','nein','kein','keine','keiner','nichts','nix','nothing','null','nil','empty','leer','off','aus','on','an','ein','all','alle','alles','default','standard','true','false','yes','ja',
    'zero','eins','zwei','drei','vier','fuenf','fünf','sechs','sieben','acht','neun','zehn',
    'one','two','three','four','five','six','seven','eight','nine','ten')

function Get-CoopFixSwitchLetters([ValidateSet('All','Client','Server')][string]$Side='All'){
    $out=''
    foreach($entry in $script:CoopFixSwitchCatalog){if($Side -eq 'All' -or $entry.Side -eq $Side){$out+=$entry.Letter}}
    return $out
}
function Get-CoopFixSwitchEntry([string]$Letter){
    foreach($entry in $script:CoopFixSwitchCatalog){if($entry.Letter -ceq $Letter){return $entry}}
    return $null
}
# Kanonische Form: Grossbuchstaben, jeder einmal, nur erlaubte Buchstaben, in der Reihenfolge von $Allowed.
function ConvertTo-CoopFixOffLetters([AllowEmptyString()][AllowNull()][string]$Value,[string]$Allowed=(Get-CoopFixSwitchLetters)){
    $upper=([string]$Value).ToUpperInvariant();$out=''
    foreach($letter in $Allowed.ToCharArray()){if($upper.IndexOf($letter) -ge 0 -and $out.IndexOf($letter) -lt 0){$out+=$letter}}
    return $out
}
# Buchstaben-Satz <-> Schalterzustand (Haken = Fix aktiv).
function ConvertTo-CoopFixSwitchStates([AllowEmptyString()][AllowNull()][string]$Off){
    $canonical=ConvertTo-CoopFixOffLetters $Off;$states=[ordered]@{}
    foreach($entry in $script:CoopFixSwitchCatalog){$states[$entry.Letter]=($canonical.IndexOf($entry.Letter) -lt 0)}
    return $states
}
function ConvertFrom-CoopFixSwitchStates([System.Collections.IDictionary]$States){
    $out=''
    foreach($entry in $script:CoopFixSwitchCatalog){if($States.Contains($entry.Letter) -and !$States[$entry.Letter]){$out+=$entry.Letter}}
    return $out
}
# Launcher -> Start-Coop.ps1: '-' steht fuer "alles an", damit das Argument nie leer ist.
function ConvertTo-CoopFixOffArgument([AllowEmptyString()][AllowNull()][string]$Off){$canonical=ConvertTo-CoopFixOffLetters $Off;if($canonical){return $canonical};return '-'}
function ConvertFrom-CoopFixOffArgument([AllowEmptyString()][AllowNull()][string]$Value){if($Value -eq '-'){return ''};return ConvertTo-CoopFixOffLetters $Value}

# Gespeicherte Auswahl aufloesen. $Saved: FixOff aus launcher.json ($null = nie gespeichert), $Known: FixKnown, die
# Buchstaben, die der Launcher beim Speichern kannte. Ein spaeter hinzugekommener Buchstabe bekommt die Empfehlung.
# 08.12.2026 (VORAUSWAHL-UEBERNAHME-2026-12-08.md): $Preset = FixPreset, die Vorauswahl, die beim Speichern galt (Connect-Coop.ps1
#   schreibt sie neben FixOff und FixKnown). Hat sich die Vorauswahl eines bekannten Buchstabens seitdem geaendert und folgt die
#   gespeicherte Auswahl dort noch der damaligen Vorauswahl, gilt die neue (Rueckgabe Redefault, z. B. 'WI'). Weicht sie dort
#   schon ab, bleibt die eigene Wahl. $Preset weggelassen, $null oder ungueltig: nichts wird uebernommen.
#   Read-CoopFixSwitchSetting: Eine Auswahl ohne FixPreset stammt aus der Zeit vor dem 08.12., ihre Vorauswahl war
#   $script:CoopFixSwitchLegacyDefaultOff (QEHO680F seit 29.11.; W und I waren in jeder frueheren Vorauswahl an). Diesen
#   Wert nie aendern: Er beschreibt alte launcher.json, nicht die aktuelle Empfehlung. Beim naechsten Speichern steht die
#   aktuelle Vorauswahl in FixPreset, die Uebernahme passiert also einmal.
$script:CoopFixSwitchLegacyDefaultOff='QEHO680F'
function Resolve-CoopFixSwitchSetting([AllowNull()]$Saved,[AllowNull()]$Known,[AllowNull()]$Preset=$null){
    $all=Get-CoopFixSwitchLetters;$default=ConvertTo-CoopFixOffLetters $script:CoopFixSwitchDefaultOff
    if($null -eq $Saved){return [ordered]@{Off=$default;Source='default';NewLetters='';Redefault=''}}
    if($Saved -isnot [string] -or $Saved -notmatch '^[A-Za-z0-9]{0,63}$'){return [ordered]@{Off=$default;Source='invalid';NewLetters='';Redefault=''}}
    $knownLetters=if($Known -is [string] -and $Known -match '^[A-Za-z0-9]{0,64}$'){ConvertTo-CoopFixOffLetters $Known}else{$all}
    $then=if($Preset -is [string] -and $Preset -match '^[A-Za-z0-9]{0,63}$'){ConvertTo-CoopFixOffLetters $Preset}else{$default}
    $upper=$Saved.ToUpperInvariant();$off='';$new='';$redefault=''
    foreach($letter in $all.ToCharArray()){
        $nowOff=($default.IndexOf($letter) -ge 0)
        if($knownLetters.IndexOf($letter) -ge 0){
            $isOff=($upper.IndexOf($letter) -ge 0);$thenOff=($then.IndexOf($letter) -ge 0)
            if($thenOff -ne $nowOff -and $isOff -eq $thenOff){$isOff=$nowOff;$redefault+=$letter}   # folgte der alten Vorauswahl
            if($isOff){$off+=$letter}
        }
        else{$new+=$letter;if($nowOff){$off+=$letter}}
    }
    return [ordered]@{Off=$off;Source='saved';NewLetters=$new;Redefault=$redefault}
}
function Read-CoopFixSwitchSetting([string]$Path){
    $saved=$null;$known=$null;$preset=$script:CoopFixSwitchLegacyDefaultOff
    try{
        if($Path -and (Test-Path -LiteralPath $Path -PathType Leaf) -and (Get-Item -LiteralPath $Path).Length -le 1MB){
            $json=Get-Content -LiteralPath $Path -Raw -Encoding UTF8|ConvertFrom-Json
            if($json -and $json.PSObject.Properties.Name -contains 'FixOff'){$saved=$json.FixOff}
            if($json -and $json.PSObject.Properties.Name -contains 'FixKnown'){$known=$json.FixKnown}
            if($json -and $json.PSObject.Properties.Name -contains 'FixPreset'){$preset=$json.FixPreset}   # 08.12.: fehlt = vor dem 08.12. gespeichert
        }
    }catch{return [ordered]@{Off=(ConvertTo-CoopFixOffLetters $script:CoopFixSwitchDefaultOff);Source='unreadable';NewLetters='';Redefault=''}}
    return Resolve-CoopFixSwitchSetting $saved $known $preset
}
# Strenges Lesen einer von Hand gesetzten THERUN_FIX_OFF. Woerter durch Leerzeichen , ; + | / getrennt; ein Wort gilt
# nur, wenn es aus bekannten Buchstaben besteht, keinen Buchstaben doppelt hat und kein Wort wie 'none' ist.
# Rueckgabe: Valid (nichts ignoriert), Letters (kanonisch), Ignored (Woerter), AllOn ('-' ohne Buchstaben), TooLong.
function ConvertFrom-CoopFixOffValue([AllowEmptyString()][AllowNull()][string]$Value,[string]$Known=((Get-CoopFixSwitchLetters)+$script:CoopFixSwitchLegacyClient)){
    $text=([string]$Value).Trim();$letters='';$ignored=@();$explicit=$false
    if($text.Length -gt $script:CoopFixSwitchMaxLength){
        # das Spiel ignoriert eine zu lange Variable ganz (Puffer 32 Byte): hier ebenso, mit Warnung
        return [ordered]@{Valid=$false;Letters='';Ignored=@($text.Substring(0,$script:CoopFixSwitchMaxLength)+'...');AllOn=$false;TooLong=$true}
    }
    foreach($token in @($text -split '[\s,;+|/]+'|Where-Object {$_})){
        if($token -eq '-'){$explicit=$true;continue}
        $upper=$token.ToUpperInvariant();$ok=($token -cmatch '^[A-Za-z0-9]+$') -and ($script:CoopFixSwitchWords -notcontains $token.ToLowerInvariant())
        if($ok){foreach($ch in $upper.ToCharArray()){if($Known.IndexOf($ch) -lt 0 -or $upper.IndexOf($ch) -ne $upper.LastIndexOf($ch)){$ok=$false;break}}}
        if($ok){$letters+=$upper}else{$ignored+=($token -replace '[^\x21-\x7E]','?')}
    }
    $canonical=ConvertTo-CoopFixOffLetters $letters $Known
    return [ordered]@{Valid=($ignored.Count -eq 0);Letters=$canonical;Ignored=$ignored;AllOn=($explicit -and !$canonical);TooLong=$false}
}
$script:CoopFixWarningLabels=@{
    ru=@{
        TooLong='THERUN_FIX_OFF длиннее {0} символов. Значение игнорируется.'
        Ignored='THERUN_FIX_OFF · Пропущено {0}. Допустимые коды — {1}. Знак «-» включает все исправления.'
        Unknown='настройки сервера хоста неизвестны'
        Host='на сервере хоста выключен I'
        CoupledW='Код W отключён. Для него нужен I ({0}).'
        Coupled5='Код 5 отключён. Для него нужен G, а хост отключил G.'
        Peer='У вас выключен G, а у хоста включён код 5. В 1.51 ваша машина перекроет выезд из гаража. Во избежание аварии включите G или попросите хоста отключить G и 5.'
    }
    es=@{
        TooLong='THERUN_FIX_OFF supera los {0} caracteres. Se ignora el valor.'
        Ignored='THERUN_FIX_OFF · Se ha ignorado {0}. Usa los códigos {1}. El signo «-» activa todo.'
        Unknown='se desconoce la configuración del servidor'
        Host='el anfitrión ha desactivado I en el servidor'
        CoupledW='Se ha desactivado W porque requiere I ({0}).'
        Coupled5='Se ha desactivado 5 porque requiere G y el anfitrión ha desactivado G.'
        Peer='Tienes G desactivada y el anfitrión usa 5. Tu coche bloquea la salida del garaje en 1.51. Para evitar choques, activa G o pide al anfitrión que desactive G y 5.'
    }
    pt=@{
        TooLong='THERUN_FIX_OFF excede {0} caracteres. O valor será ignorado.'
        Ignored='THERUN_FIX_OFF · Valor ignorado {0}. Use os códigos {1}. O sinal - ativa tudo.'
        Unknown='configuração do servidor desconhecida'
        Host='o anfitrião desativou I no servidor'
        CoupledW='W foi desativada porque exige I ({0}).'
        Coupled5='O código 5 foi desativado porque depende de G e o anfitrião desativou G.'
        Peer='Você desativou G e o anfitrião usa 5. Seu carro bloqueia a saída da garagem em 1.51. Para evitar colisões, ative G ou peça ao anfitrião para desativar G e 5.'
    }
}
function Get-CoopFixWarningLabel([string]$Key,[string]$Original){
    $lang=Get-Variable -Name CoopLanguage -Scope Script -ValueOnly -ErrorAction SilentlyContinue
    if($lang -and $script:CoopFixWarningLabels.ContainsKey($lang)){
        return $script:CoopFixWarningLabels[$lang][$Key]
    }
    return $Original
}
function Format-CoopFixOffWarning($Parsed){
    if($Parsed.TooLong){return ((Get-CoopFixWarningLabel TooLong 'THERUN_FIX_OFF ist laenger als {0} Zeichen und wird ignoriert / is longer than {0} characters and is ignored') -f $script:CoopFixSwitchMaxLength)}
    return ((Get-CoopFixWarningLabel Ignored 'THERUN_FIX_OFF: ignoriert / ignored: {0} (nur die Codes {1}; - = alles an / all on)') -f ((@($Parsed.Ignored)|ForEach-Object {"'"+$_+"'"}) -join ' '),((Get-CoopFixSwitchLetters)+$script:CoopFixSwitchLegacyClient))
}
function Test-CoopFixSwitchPackage([string]$PackageDirectory){
    try{
        $manifest=Get-Content -LiteralPath (Join-Path $PackageDirectory 'package-manifest.json') -Raw -Encoding UTF8|ConvertFrom-Json
        return (($manifest.fix_switches -is [bool]) -and $manifest.fix_switches)
    }catch{return $false}
}

# Umgebung fuer Spiel (Client) und Host-Server. Rein: liest und setzt keine Variable.
function Get-CoopFixSwitchEnvironment{
    param([ValidateSet('Host','Guest')][string]$Role='Host',[AllowEmptyString()][string]$FixOff='',[AllowEmptyString()][AllowNull()][string]$Inherited='',
          [bool]$Experiment=$true,[AllowNull()]$Setting=$null)
    $inheritedValue=[string]$Inherited
    $result=[ordered]@{Variable=$script:CoopFixSwitchVariable;Role=$Role;Experiment=$Experiment;Managed=$false;Source='none';Selected='';
                       Client=$inheritedValue;Server=$(if($Role -eq 'Host'){$inheritedValue}else{$null});Inherited=$inheritedValue;Kept='';IgnoredServer='';
                       Coupled='';HostServer=$null;Warnings=@()}
    if(!$Experiment){return $result}
    $parsed=ConvertFrom-CoopFixOffValue $inheritedValue
    if($inheritedValue -and !$parsed.Valid){$result.Warnings=@($result.Warnings)+(Format-CoopFixOffWarning $parsed)}
    if($FixOff){$result.Source='launcher';$selected=ConvertFrom-CoopFixOffArgument $FixOff}
    elseif($inheritedValue -and $parsed.Valid){
        # von Hand gesetzt und gueltig: unveraendert wie bisher (Entwickler-Konsole); nur die W/I- und die G/5-Kopplung greifen
        $result.Source='environment'
        return (Assert-CoopFixSwitchLength (Add-CoopFixSwitchServerCoupling (Add-CoopFixSwitchCoupling $result $result.Server) -Raw))
    }
    elseif($inheritedValue -and ($parsed.Letters -or $parsed.AllOn)){$result.Source='environment';$selected=ConvertTo-CoopFixOffLetters $parsed.Letters}   # nur die gueltigen Woerter
    else{
        if($null -eq $Setting){$Setting=Resolve-CoopFixSwitchSetting $null $null}
        $result.Source=$(if([string]$Setting.Source -eq 'saved'){'saved'}else{'default'});$selected=ConvertTo-CoopFixOffLetters ([string]$Setting.Off)
    }
    $kept=ConvertTo-CoopFixOffLetters $parsed.Letters $script:CoopFixSwitchLegacyClient   # nur aus gueltigen Woertern
    $client=(ConvertTo-CoopFixOffLetters $selected (Get-CoopFixSwitchLetters Client))+$kept
    $server=ConvertTo-CoopFixOffLetters $selected (Get-CoopFixSwitchLetters Server)
    $result.Managed=$true;$result.Selected=$selected;$result.Kept=$kept;$result.Client=$client
    if($Role -eq 'Host'){$result.Server=$server}else{$result.Server=$null;$result.IgnoredServer=$server}
    return (Assert-CoopFixSwitchLength (Add-CoopFixSwitchServerCoupling (Add-CoopFixSwitchCoupling $result $result.Server)))
}
function Assert-CoopFixSwitchLength($Result){
    foreach($value in @($Result.Client,$Result.Server)){
        if(([string]$value).Length -gt $script:CoopFixSwitchMaxLength){throw ((Get-CoopFixWarningLabel TooLong 'THERUN_FIX_OFF is longer than {0} characters; the game would ignore it / THERUN_FIX_OFF ist laenger als {0} Zeichen; das Spiel wuerde sie ignorieren.') -f $script:CoopFixSwitchMaxLength)}
    }
    return $Result
}
# W/I-Kopplung (Review 25.11., Befund 4). $ServerOff = abgeschaltete Buchstaben des Host-Servers. -Unknown: die Auswahl
# des Host-Servers ist unbekannt, dann vorsichtshalber W aus. Ohne W oder I im Katalog (aelteres Paket) bleibt alles.
function Add-CoopFixSwitchCoupling($Result,[AllowNull()][AllowEmptyString()][string]$ServerOff,[switch]$Unknown){
    if(!$Result.Experiment -or !(Get-CoopFixSwitchEntry 'W') -or !(Get-CoopFixSwitchEntry 'I')){return $Result}
    if($Result.Role -eq 'Guest' -and !$Unknown -and $null -eq $ServerOff){return $Result}   # Gast: erst die Host-Antwort entscheidet
    $serverI=$Unknown -or ((ConvertTo-CoopFixOffLetters $ServerOff 'I') -eq 'I')
    if(!$serverI -or (ConvertTo-CoopFixOffLetters $Result.Client 'W') -eq 'W'){return $Result}
    if($Result.Managed){$Result.Client=(ConvertTo-CoopFixOffLetters ([string]$Result.Client+'W') (Get-CoopFixSwitchLetters Client))+$Result.Kept}
    else{$Result.Managed=$true;$Result.Client=[string]$Result.Client+'W'}   # geerbter Wert + W; der Server behaelt den geerbten Wert
    $Result.Coupled='W'
    $why=if($Unknown){(Get-CoopFixWarningLabel Unknown 'Server-Auswahl des Hosts unbekannt / host server choice unknown')}else{(Get-CoopFixWarningLabel Host 'I ist auf dem Host-Server aus / I is off on the host server')}
    $Result.Warnings=@($Result.Warnings)+((Get-CoopFixWarningLabel CoupledW 'W abgeschaltet, W wirkt nur zusammen mit I ({0}) / W switched off, it only works together with I') -f $why)
    return $Result
}
# 03.12.2026 (KOPPLUNG-G5-2026-12-03.md): G/5-Kopplung. 5 setzt mit S1 den Host in 1.51 auf den Heldenplatz #7. Das passt nur zu
# G an (SZENEN-AUTO-151-S1-2026-12-02.md Risiko 4): mit G aus setzt .spnfix den Gast stehend 4-8 m vor die Freigabestelle, an der
# der Host-Held mit 27 m/s herauskommt. Das Host-Auto selbst braucht G nicht (#7 liegt ausserhalb des .spnfix-Zweigs). Der Server
# sieht die Client-Schalter nicht und startet vor dem Gast; der Launcher empfiehlt beiden Spielern dieselben Spiel-Fixes, im
# lokalen Test ist es genau die Auswahl beider Clients. Deshalb: G im Spiel des Hosts aus -> 5 im Host-Server aus (S1 und die
# Startplaetze fuer Spieler 3/4 wie ohne 5, 1.51 wie live am 02.12.). -Raw: von Hand gesetzte Variable (Fall 2), der Server
# bekommt den geerbten Wert + 5, das Spiel behaelt den geerbten Wert. Ohne G oder 5 im Katalog (aelteres Paket) bleibt alles.
function Test-CoopFixSwitchG5Catalog{return [bool]((Get-CoopFixSwitchEntry 'G') -and (Get-CoopFixSwitchEntry '5'))}
function Add-CoopFixSwitchServerCoupling($Result,[switch]$Raw){
    if(!$Result.Experiment -or $Result.Role -ne 'Host' -or !(Test-CoopFixSwitchG5Catalog)){return $Result}
    if((ConvertTo-CoopFixOffLetters $Result.Client 'G') -ne 'G' -or (ConvertTo-CoopFixOffLetters $Result.Server '5') -eq '5'){return $Result}
    if($Raw){$Result.Managed=$true;$Result.Server=[string]$Result.Server+'5'}   # geerbter Wert + 5 (wie W bei der W/I-Kopplung)
    else{$Result.Server=ConvertTo-CoopFixOffLetters ([string]$Result.Server+'5') (Get-CoopFixSwitchLetters Server)}
    $Result.Coupled=[string]$Result.Coupled+'5'
    $Result.Warnings=@($Result.Warnings)+(Get-CoopFixWarningLabel Coupled5 '5 abgeschaltet, 5 wirkt nur zusammen mit G (G ist im Spiel des Hosts aus) / 5 switched off, it only works together with G (G is off in the host''s game)')
    return $Result
}
# Gast (nach der Versionspruefung, $ServerOff = FixServer der Host-Antwort): G hier aus und 5 im Host-Server an ist Risiko 4.
# Den laufenden Host-Server kann der Gast nicht aendern, und G schaltet der Start nie gegen die Auswahl ein (jede Kopplung
# schaltet nur ab, aus = wie bisher). Deshalb nur eine Warnung (launcher.log, session.json). Host-Auswahl unbekannt: keine
# Warnung (ein Host ohne FixServer hat kein S1).
function Add-CoopFixSwitchPeerG5Warning($Result,[AllowNull()][AllowEmptyString()][string]$ServerOff){
    if(!$Result.Experiment -or $Result.Role -ne 'Guest' -or !(Test-CoopFixSwitchG5Catalog)){return $Result}
    if((ConvertTo-CoopFixOffLetters $Result.Client 'G') -ne 'G' -or (ConvertTo-CoopFixOffLetters $ServerOff '5') -eq '5'){return $Result}
    $Result.Warnings=@($Result.Warnings)+(Get-CoopFixWarningLabel Peer 'G ist hier aus, der Host-Server hat 5 an: in 1.51 steht dein Auto ohne G vor der Garagen-Ausfahrt des Host-Helden (Auffahrgefahr), G anlassen oder beim Host G und 5 aus / G is off here but the host server has 5 on: in 1.51 your car stands in front of the host hero''s garage exit (rear-end risk), keep G on or switch G and 5 off on the host')
    return $Result
}
# Server-Buchstaben aus der Antwort des Hosts (Test-CoopPeerVersion, Feld FixServer). Fehlt oder ungueltig -> $null.
function Get-CoopFixSwitchPeerServer($Reply){
    if($null -eq $Reply){return $null}
    $value=$null
    if($Reply -is [System.Collections.IDictionary]){if($Reply.Contains('FixServer')){$value=$Reply['FixServer']}else{return $null}}
    elseif($Reply.PSObject.Properties.Name -contains 'FixServer'){$value=$Reply.FixServer}else{return $null}
    if($null -eq $value){$value=''}
    if($value -isnot [string] -or $value -notmatch '^[A-Za-z0-9-]{0,63}$'){return $null}
    return [string]$value
}
# Gast: nach der Versionspruefung beim Host. Host-Server ohne I (oder unbekannt) -> W aus. Wirft nie.
function Add-CoopFixSwitchPeerCoupling($FixEnvironment,$HostReply){
    if(!$FixEnvironment -or $FixEnvironment.Role -ne 'Guest' -or !$FixEnvironment.Experiment){return $FixEnvironment}
    $server=Get-CoopFixSwitchPeerServer $HostReply
    $FixEnvironment.HostServer=$server
    if($null -eq $server){return (Add-CoopFixSwitchCoupling $FixEnvironment $null -Unknown)}
    return (Add-CoopFixSwitchPeerG5Warning (Add-CoopFixSwitchCoupling $FixEnvironment $server) $server)
}
# Kurzform fuer session.json, launcher.log und den Diagnose-Export.
function Get-CoopFixSwitchRecord($FixEnvironment){
    return [ordered]@{Source=$FixEnvironment.Source;Managed=[bool]$FixEnvironment.Managed;Selected=$FixEnvironment.Selected;Client=$FixEnvironment.Client;
                      Server=$FixEnvironment.Server;Kept=$FixEnvironment.Kept;IgnoredServer=$FixEnvironment.IgnoredServer;Inherited=$FixEnvironment.Inherited;
                      Coupled=[string]$FixEnvironment.Coupled;HostServer=$FixEnvironment.HostServer;Warnings=@($FixEnvironment.Warnings)}
}
function Format-CoopFixSwitchValue([AllowNull()][AllowEmptyString()][string]$Value){if($Value){return $Value};return '(leer/empty)'}
function Format-CoopFixSwitchLogLine($FixEnvironment,[string]$Role,[string]$Version){
    $server=if($Role -eq 'Host'){Format-CoopFixSwitchValue $FixEnvironment.Server}else{'(kein Server/no server)'}
    $line=('start role={0} version={1} source={2} managed={3} client THERUN_FIX_OFF={4} server THERUN_FIX_OFF={5} kept={6} ignored_server={7}' -f
            $Role,$Version,$FixEnvironment.Source,([bool]$FixEnvironment.Managed).ToString().ToLowerInvariant(),(Format-CoopFixSwitchValue $FixEnvironment.Client),$server,
            (Format-CoopFixSwitchValue $FixEnvironment.Kept),(Format-CoopFixSwitchValue $FixEnvironment.IgnoredServer))
    if($FixEnvironment.Coupled){$line+=' coupled='+$FixEnvironment.Coupled}
    if($Role -eq 'Guest' -and $null -ne $FixEnvironment.HostServer){$line+=' host_server='+(Format-CoopFixSwitchValue $FixEnvironment.HostServer)}
    foreach($warning in @($FixEnvironment.Warnings)){if($warning){$line+=' WARN: '+$warning}}
    return $line
}
# Launcher-Protokoll der Sitzung (launcher.log im Sitzungsordner). Wirft nie: ein Protokollfehler blockiert keinen Start.
function Write-CoopFixSwitchLog([string]$SessionDirectory,[string]$Message){
    try{
        if(!$SessionDirectory){return}
        [void][IO.Directory]::CreateDirectory($SessionDirectory)
        $line=(Get-Date).ToString('o')+' '+($Message -replace '[\r\n]+',' ')+"`r`n"
        [IO.File]::AppendAllText((Join-Path $SessionDirectory 'launcher.log'),$line,(New-Object Text.UTF8Encoding($false)))
    }catch{}
}
# Spielprozess: nur wenn der Launcher die Auswahl verwaltet; sonst bleibt die geerbte Umgebung unveraendert.
function Set-CoopFixSwitchStartInfo($StartInfo,$FixEnvironment){
    if(!$FixEnvironment -or !$FixEnvironment.Managed){return}
    if($FixEnvironment.Client){$StartInfo.EnvironmentVariables[$script:CoopFixSwitchVariable]=[string]$FixEnvironment.Client}
    elseif($StartInfo.EnvironmentVariables.ContainsKey($script:CoopFixSwitchVariable)){$StartInfo.EnvironmentVariables.Remove($script:CoopFixSwitchVariable)}
}
# 27.11. abends (Code 6, garage_unlock_native_adapter): Der Client schaltet die Garagenautos selbst frei, wenn das Paket das im
# Manifest fuehrt (garage_unlock_native) und 6 nicht im THERUN_FIX_OFF des Spielprozesses steht. Nur dann entfaellt der
# verdeckte Start von Unlock-Coop-Garage.ps1 (Prozesszugriff aus PowerShell); mit 6 aus laeuft das Skript wie bisher.
# Wie das Spiel: Ziffern zaehlen roh, eine Variable mit mehr als 31 Zeichen ignoriert es ganz (dann ist 6 an).
$script:CoopFixSwitchGarageCode='6'
function Test-CoopFixSwitchGarageNative([string]$PackageDirectory){
    try{
        $manifest=Get-Content -LiteralPath (Join-Path $PackageDirectory 'package-manifest.json') -Raw -Encoding UTF8|ConvertFrom-Json
        return ($manifest.garage_unlock_native -eq $true)
    }catch{return $false}
}
# Wert, den der Spielprozess bekommt: aus der StartInfo (geerbt oder vom Launcher gesetzt).
function Get-CoopFixSwitchStartValue($StartInfo){
    if($StartInfo -and $StartInfo.EnvironmentVariables.ContainsKey($script:CoopFixSwitchVariable)){return [string]$StartInfo.EnvironmentVariables[$script:CoopFixSwitchVariable]}
    return ''
}
# $true = Unlock-Coop-Garage.ps1 starten (Paket ohne Freischaltung im Spiel, oder 6 im Wert des Spielprozesses).
function Test-CoopFixSwitchGarageScript([string]$PackageDirectory,[AllowNull()][AllowEmptyString()][string]$ClientValue){
    if(!(Test-CoopFixSwitchGarageNative $PackageDirectory)){return $true}
    $value=[string]$ClientValue
    return ($value.Length -le $script:CoopFixSwitchMaxLength -and $value.Contains($script:CoopFixSwitchGarageCode))
}
function Format-CoopFixSwitchGarageLine([string]$PackageDirectory,[AllowNull()][AllowEmptyString()][string]$ClientValue,[string]$GamePid){
    $mode=if(Test-CoopFixSwitchGarageScript $PackageDirectory $ClientValue){if(Test-CoopFixSwitchGarageNative $PackageDirectory){'script (6 aus/off)'}else{'script'}}else{'native (6 an/on, Skript nur als Rueckfall/script only as fallback)'}
    return ('garage-unlock game={0} mode={1} THERUN_FIX_OFF={2}' -f $GamePid,$mode,(Format-CoopFixSwitchValue $ClientValue))
}
# 27.11. spaet (Code 6, REVIEW-2026-11-27-ABEND.md G1, PAKET-EXPERIMENT-2026-11-18.md Abschnitt 17): automatischer Rueckfall.
# Der Client legt beim ersten Stub-Aufruf selbst eine benannte Seite an (Name aus THERUN_COOP_GARAGE_SHM, nur
# 'Local\TheRunCoop...') und schreibt dort jeden Frame seine Zaehler hin. Hier wird sie nur mit
# MemoryMappedFile.OpenExisting gelesen: kein Prozess-Handle, kein Lesen von Spielspeicher, nichts angelegt.
# Seite: +00 'TRGU', +04 Version 1, +08 PID des Spiels, +10 Herzschlag (Aufrufe), +40 Zaehler in dieser Reihenfolge.
$script:CoopGarageShmVariable='THERUN_COOP_GARAGE_SHM'
$script:CoopGarageShmPrefix='Local\TheRunCoopGarage-'
$script:CoopGarageMagic=[uint32]0x55475254
$script:CoopGarageCounters=@('Calls','Passes','Unlocked','LastArray','LastCount','LastTick','Offline','NotReady','Disabled','BadType','BadFlags','LastWritten','SwOn','SwOff','Same','Armed','Checks','BadIndex')
$script:CoopGarageTimeoutSeconds=120
$script:CoopGarageLevelBytes=[long]600MB   # Frontend etwa 240-290 MB, Level etwa 900 MB (garage-unlock.log 15.11.)
function New-CoopGarageShmName{return $script:CoopGarageShmPrefix+[guid]::NewGuid().ToString('N')}
# Vor Process.Start: eigener Seitenname je Spielprozess (ein zweiter Client mit demselben Namen bekaeme die Seite nicht).
function Set-CoopGarageShmStartInfo($StartInfo){$name=New-CoopGarageShmName;$StartInfo.EnvironmentVariables[$script:CoopGarageShmVariable]=$name;return $name}
# $null = keine Seite (noch kein Stub-Aufruf, Seite fremd/kaputt oder Spiel beendet), sonst die Zaehler.
function Read-CoopGarageStatus([string]$Name,[int]$ProcessId){
    if(!$Name -or !$Name.StartsWith('Local\TheRunCoop',[StringComparison]::Ordinal)){return $null}
    $map=$null;$view=$null
    try{
        $map=[IO.MemoryMappedFiles.MemoryMappedFile]::OpenExisting($Name,[IO.MemoryMappedFiles.MemoryMappedFileRights]::Read)
        $view=$map.CreateViewAccessor(0,4096,[IO.MemoryMappedFiles.MemoryMappedFileAccess]::Read)
        if($view.ReadUInt32(0) -ne $script:CoopGarageMagic -or $view.ReadUInt32(4) -ne 1 -or $view.ReadInt32(8) -ne $ProcessId){return $null}
        $status=[ordered]@{Heartbeat=[long]$view.ReadUInt32(16)}
        for($i=0;$i -lt $script:CoopGarageCounters.Count;$i++){$status[$script:CoopGarageCounters[$i]]=[long]$view.ReadUInt32(64+4*$i)}
        $status['BadIndex']=[long]$view.ReadInt32(64+4*17)
        return $status
    }catch{return $null}
    finally{if($view){$view.Dispose()};if($map){$map.Dispose()}}
}
function Format-CoopGarageStatus($Status){
    if(!$Status){return 'page=none'}
    return ('calls={0} checks={1} passes={2} unlocked={3} disabled={4} bad_type={5} bad_flags={6} not_ready={7} offline={8} same={9}' -f $Status.Calls,$Status.Checks,$Status.Passes,$Status.Unlocked,$Status.Disabled,$Status.BadType,$Status.BadFlags,$Status.NotReady,$Status.Offline,$Status.Same)
}
# Regel: '' = weiter warten, 'ok' = der Stub hat den Katalog vollstaendig freigeschaltet, sonst der Rueckfall-Grund.
# LevelSeconds: Sekunden seit dem ersten Level-Zeichen, -1 = keins. 29.11. (REVIEW-2026-11-27-SPAET.md B1, Menue-Glied E6073A):
# die Seite entsteht jetzt schon im Menue, "Seite gesehen" ist kein Level-Zeichen mehr. Level-Zeichen = Arbeitsspeicher
# ueber der Level-Schwelle (mit oder ohne Seite) oder CHECKS > OFFLINE auf der Seite (das Online-Tor hat einmal gehalten).
function Test-CoopGarageLevelSign($Status){return [bool]($Status -and [long]$Status.Checks -gt [long]$Status.Offline)}
function Get-CoopGarageFallbackReason($Status,[double]$LevelSeconds,[int]$TimeoutSeconds=$script:CoopGarageTimeoutSeconds){
    if($Status -and $Status.Disabled -ne 0){return 'disabled'}
    if($Status -and $Status.Passes -gt 0){return 'ok'}
    if($LevelSeconds -ge 0 -and $LevelSeconds -ge $TimeoutSeconds){if($Status){return 'no-unlock'}else{return 'no-status-page'}}
    return ''
}
# Laeuft bis zum Spielende. Rueckfall: Unlock-Coop-Garage.ps1 mit denselben Argumenten wie der Job bei 6 aus,
# danach keine weitere Pruefung. Jede Entscheidung steht in launcher.log (garage-watch / garage-unlock ... mode=fallback).
function Invoke-CoopGarageWatch{
    param([int]$GameProcessId,[string]$ShmName,[string]$Worker,[string]$GameDirectory,[AllowNull()][AllowEmptyString()][string]$WorkerLog,
        [AllowNull()][AllowEmptyString()][string]$SessionDirectory,[int]$TimeoutSeconds=$script:CoopGarageTimeoutSeconds,
        [long]$LevelBytes=$script:CoopGarageLevelBytes,[int]$PollMilliseconds=1000,[switch]$NoWorker)
    Write-CoopFixSwitchLog $SessionDirectory ('garage-watch game={0} start timeout={1}s level>={2}MB page={3}' -f $GameProcessId,$TimeoutSeconds,[long]($LevelBytes/1MB),$ShmName)
    $clock=[Diagnostics.Stopwatch]::StartNew();$levelAt=-1.0;$seen=$false;$ok=$false;$status=$null;$reason=''
    while($true){
        $game=Get-Process -Id $GameProcessId -ErrorAction SilentlyContinue
        if(!$game){Write-CoopFixSwitchLog $SessionDirectory ('garage-watch game={0} ended (game closed) {1}' -f $GameProcessId,(Format-CoopGarageStatus $status));return 'exited'}
        $now=$clock.Elapsed.TotalSeconds
        $read=Read-CoopGarageStatus $ShmName $GameProcessId
        if($read){$status=$read}
        if($read -and !$seen){
            $seen=$true   # 29.11. (B1): kein Level-Zeichen mehr, die Seite kommt mit dem Menue-Glied schon im Menue
            Write-CoopFixSwitchLog $SessionDirectory ('garage-watch game={0} page seen after {1:0}s working_set={2}MB {3}' -f $GameProcessId,$now,[long]($game.WorkingSet64/1MB),(Format-CoopGarageStatus $read))   # MB: Frontend oder Level (G2)
        }
        if($levelAt -lt 0 -and [long]$game.WorkingSet64 -ge $LevelBytes){
            $levelAt=$now
            Write-CoopFixSwitchLog $SessionDirectory ('garage-watch game={0} level by working set {1}MB after {2:0}s, {3}' -f $GameProcessId,[long]($game.WorkingSet64/1MB),$now,$(if($seen){'page seen'}else{'no page yet'}))
        }
        if($levelAt -lt 0 -and (Test-CoopGarageLevelSign $status)){
            $levelAt=$now
            Write-CoopFixSwitchLog $SessionDirectory ('garage-watch game={0} level by checks (online gate passed) after {1:0}s working_set={2}MB {3}' -f $GameProcessId,$now,[long]($game.WorkingSet64/1MB),(Format-CoopGarageStatus $status))
        }
        $reason=Get-CoopGarageFallbackReason $status $(if($levelAt -lt 0){-1}else{$now-$levelAt}) $TimeoutSeconds
        if($reason -eq 'ok'){if(!$ok){$ok=$true;Write-CoopFixSwitchLog $SessionDirectory ('garage-unlock game={0} mode=native ok {1}' -f $GameProcessId,(Format-CoopGarageStatus $status))}}
        elseif($reason){break}
        Start-Sleep -Milliseconds $(if($ok){5*$PollMilliseconds}else{$PollMilliseconds})   # 08.12. (LAUFZEIT-PRUEFUNG Nr. 5): nach ok nur noch Spielende/disabled, 5 s statt 1 s
    }
    Write-CoopFixSwitchLog $SessionDirectory ('garage-unlock game={0} mode=fallback reason={1} after={2:0}s {3}' -f $GameProcessId,$reason,$clock.Elapsed.TotalSeconds,(Format-CoopGarageStatus $status))
    if($NoWorker){return $reason}
    try{& $Worker -GameProcessId $GameProcessId -GameDirectory $GameDirectory -LogPath $WorkerLog}
    catch{Write-CoopFixSwitchLog $SessionDirectory ('WARN garage-fallback-failed game={0} {1}' -f $GameProcessId,(("$($_.Exception.Message)" -replace '\s+',' ').Trim()))}
    return $reason
}
# Start-Coop.ps1: dieselbe Pruefung in einem eigenen Runspace dieses Prozesses (kein zweiter Prozess, kein Fenster, kein Job).
function Start-CoopGarageWatch([string]$PackageDirectory,[hashtable]$Arguments){
    $ps=[PowerShell]::Create()
    [void]$ps.AddScript([IO.File]::ReadAllText((Join-Path $PackageDirectory 'Coop-FixSwitch.ps1')),$false)
    [void]$ps.AddStatement().AddCommand('Invoke-CoopGarageWatch').AddParameters($Arguments)
    return [pscustomobject]@{PowerShell=$ps;Handle=$ps.BeginInvoke()}
}
function Stop-CoopGarageWatch($Watch){
    if(!$Watch){return}
    try{if(!$Watch.Handle.IsCompleted){[void]$Watch.PowerShell.BeginStop($null,$null).AsyncWaitHandle.WaitOne(5000)}}catch{}
    try{$Watch.PowerShell.Dispose()}catch{}
}
# 29.11.2026 (Code 8, qte_shm_adapter, QTE-SHM-VERDRAHTUNG-2026-11-29.md): QTE-Spiegel ueber eine Seite, die das Spiel selbst
# anlegt. Steht 8 nicht im THERUN_FIX_OFF des Spielprozesses und hat das Paket qte_mirror_shm.ps1, bekommt das Spiel
# THERUN_COOP_SHM=Local\TheRunCoop-<GUID> (session.json: QteShm). Start-SessionTools.ps1 startet dann qte_mirror_shm.ps1
# (nur MemoryMappedFile, kein Prozess-Handle) statt qte_mirror_net.ps1. Endet es vorzeitig (Exitcode 3 = keine Seite,
# 4 = fremde Seite, sonst ein Fehler) und laeuft das Spiel noch, startet einmal qte_mirror_net.ps1 mit den alten Argumenten
# (launcher.log: qte-mirror ... mode=fallback). Mit 8 aus (Vorauswahl QEHO680F): keine Variable, alles wie bisher.
# Wie das Spiel: eine Variable mit mehr als 31 Zeichen ignoriert es ganz (dann ist 8 an).
$script:CoopQteShmCode='8'
$script:CoopQteShmVariable='THERUN_COOP_SHM'
$script:CoopQteShmPrefix='Local\TheRunCoop-'
$script:CoopQteShmScript='qte_mirror_shm.ps1'
$script:CoopQteNetScript='qte_mirror_net.ps1'
$script:CoopQteShmLevelSeconds=120
$script:CoopQteShmLevelBytes=[long]600MB   # wie beim Rueckfall von Code 6: Frontend etwa 240-290 MB, Level etwa 900 MB
function Test-CoopQteShmPackage([string]$PackageDirectory){
    try{
        if(!(Test-Path -LiteralPath (Join-Path (Join-Path $PackageDirectory 'app') $script:CoopQteShmScript) -PathType Leaf)){return $false}
        $manifest=Get-Content -LiteralPath (Join-Path $PackageDirectory 'package-manifest.json') -Raw -Encoding UTF8|ConvertFrom-Json
        return [bool]$manifest.qte_mirror_data
    }catch{return $false}
}
# $true = Seite statt Prozesszugriff (Paket mit qte_mirror_shm.ps1, 8 nicht im Wert des Spielprozesses).
function Test-CoopFixSwitchQteShm([string]$PackageDirectory,[AllowNull()][AllowEmptyString()][string]$ClientValue){
    if(!(Test-CoopQteShmPackage $PackageDirectory)){return $false}
    $value=[string]$ClientValue
    return !($value.Length -le $script:CoopFixSwitchMaxLength -and $value.Contains($script:CoopQteShmCode))
}
function New-CoopQteShmName{return $script:CoopQteShmPrefix+[guid]::NewGuid().ToString('N')}
function Test-CoopQteShmName([AllowNull()][AllowEmptyString()][string]$Name){return ([string]$Name) -cmatch '^Local\\TheRunCoop[0-9A-Za-z-]{1,47}$'}
# Vor Process.Start, nach Set-CoopFixSwitchStartInfo: '' = keine Variable gesetzt (wie bisher), sonst der Seitenname.
function Set-CoopQteShmStartInfo($StartInfo,[string]$PackageDirectory){
    if(!(Test-CoopFixSwitchQteShm $PackageDirectory (Get-CoopFixSwitchStartValue $StartInfo))){return ''}
    $name=New-CoopQteShmName;$StartInfo.EnvironmentVariables[$script:CoopQteShmVariable]=$name;return $name
}
function Format-CoopQteMirrorLine([string]$PackageDirectory,[AllowNull()][AllowEmptyString()][string]$ClientValue,[string]$GamePid,[AllowNull()][AllowEmptyString()][string]$ShmName){
    if($ShmName){$mode='shm (8 an/on, '+$script:CoopQteShmScript+', Rueckfall/fallback '+$script:CoopQteNetScript+') page='+$ShmName}
    elseif(Test-CoopQteShmPackage $PackageDirectory){$mode='net (8 aus/off, '+$script:CoopQteNetScript+')'}
    else{$mode='net ('+$script:CoopQteNetScript+')'}
    return ('qte-mirror game={0} mode={1} THERUN_FIX_OFF={2}' -f $GamePid,$mode,(Format-CoopFixSwitchValue $ClientValue))
}
# Start-SessionTools.ps1: Seitenname aus session.json (nur gesetzt, wenn Start-Coop.ps1 die Variable gesetzt hat). '' = wie bisher.
function Get-CoopQteShmSession($Record,[string]$PackageDirectory){
    if(!$Record){return ''}
    $name=[string]$Record.QteShm
    if(!(Test-CoopQteShmName $name) -or !(Test-Path -LiteralPath (Join-Path $PackageDirectory $script:CoopQteShmScript) -PathType Leaf)){return ''}
    return $name
}
# Gleiche Argumente wie fuer qte_mirror_net.ps1 (Mode, ProcessId, SessionFile, PackageDirectory, HostAddress); nur das Skript
# hinter -File und '-DataAddress <VA>' -> '-ShmName <Name>', dazu die Wartegrenzen. Ohne Fenster wie der bisherige Spiegel.
# Nur PowerShell 7 (ProcessStartInfo.ArgumentList).
function New-CoopQteShmStartInfo($NetInfo,[string]$ShmName,[string]$PackageDirectory,[int]$LevelSeconds=$script:CoopQteShmLevelSeconds,[long]$LevelBytes=$script:CoopQteShmLevelBytes){
    $info=New-Object Diagnostics.ProcessStartInfo($NetInfo.FileName)
    $info.UseShellExecute=$false;$info.CreateNoWindow=$NetInfo.CreateNoWindow
    $list=@($NetInfo.ArgumentList)
    for($i=0;$i -lt $list.Count;$i++){
        $item=[string]$list[$i]
        if($item -eq '-File' -and $i+1 -lt $list.Count){$info.ArgumentList.Add($item);$info.ArgumentList.Add((Join-Path $PackageDirectory $script:CoopQteShmScript));$i++}
        elseif($item -eq '-DataAddress' -and $i+1 -lt $list.Count){$info.ArgumentList.Add('-ShmName');$info.ArgumentList.Add($ShmName);$i++}
        else{$info.ArgumentList.Add($item)}
    }
    foreach($item in @('-LevelSeconds',[string]$LevelSeconds,'-LevelMegabytes',[string][long]($LevelBytes/1MB))){$info.ArgumentList.Add($item)}
    return $info
}
function Start-CoopQteShmMirror($NetInfo,[string]$ShmName,[string]$PackageDirectory,[string]$SessionDirectory,[string]$GamePid){
    $info=New-CoopQteShmStartInfo $NetInfo $ShmName $PackageDirectory
    Write-CoopFixSwitchLog $SessionDirectory ('qte-mirror game={0} mode=shm start script={1} page={2} level>={3}MB+{4}s, Rueckfall/fallback {5}' -f $GamePid,$script:CoopQteShmScript,$ShmName,[long]($script:CoopQteShmLevelBytes/1MB),$script:CoopQteShmLevelSeconds,$script:CoopQteNetScript)
    return [Diagnostics.Process]::Start($info)
}
function Get-CoopQteMirrorFallbackReason([int]$ExitCode){switch($ExitCode){3{return 'no-page'}4{return 'foreign-page'}default{return ('shm-exit-'+$ExitCode)}}}
# Das Seiten-Skript ist beendet, das Spiel laeuft noch: Exitcode 0 = regulaeres Ende (kein Rueckfall), sonst einmal
# qte_mirror_net.ps1. Gibt den Prozess zurueck, der danach laeuft (oder den beendeten). Wirft nie.
function Step-CoopQteMirrorFallback($Worker,$NetInfo,[string]$SessionDirectory,[string]$GamePid){
    $code=-1;$after=0.0
    try{$code=[int]$Worker.ExitCode}catch{}
    try{$after=($Worker.ExitTime-$Worker.StartTime).TotalSeconds}catch{}
    if($code -eq 0){
        Write-CoopFixSwitchLog $SessionDirectory ('qte-mirror game={0} mode=shm ended exit=0 after={1:0}s (kein Rueckfall/no fallback)' -f $GamePid,$after)
        return $Worker
    }
    Write-CoopFixSwitchLog $SessionDirectory ('qte-mirror game={0} mode=fallback reason={1} exit={2} after={3:0}s script={4}' -f $GamePid,(Get-CoopQteMirrorFallbackReason $code),$code,$after,$script:CoopQteNetScript)
    try{$Worker.Dispose()}catch{}
    try{return [Diagnostics.Process]::Start($NetInfo)}
    catch{Write-CoopFixSwitchLog $SessionDirectory ('WARN qte-fallback-failed game={0} {1}' -f $GamePid,(("$($_.Exception.Message)" -replace '\s+',' ').Trim()));return $null}
}
# Host-Server (Start-Process erbt die Prozessumgebung): setzen direkt vor dem Start, danach der alte Wert zurueck.
# Leer = Variable entfernen (Remove-Item Env:), denn PowerShell reicht $null an .NET-Strings als "" weiter.
function Set-CoopFixSwitchProcessVariable([AllowNull()][AllowEmptyString()][string]$Value){
    if($Value){Set-Item -LiteralPath ('Env:'+$script:CoopFixSwitchVariable) -Value $Value}
    else{Remove-Item -LiteralPath ('Env:'+$script:CoopFixSwitchVariable) -ErrorAction SilentlyContinue}
}
function Enter-CoopFixSwitchServerEnvironment($FixEnvironment){
    if(!$FixEnvironment -or !$FixEnvironment.Managed -or $FixEnvironment.Role -ne 'Host'){return}
    Set-CoopFixSwitchProcessVariable ([string]$FixEnvironment.Server)
}
function Exit-CoopFixSwitchServerEnvironment([AllowNull()][AllowEmptyString()][string]$Previous){Set-CoopFixSwitchProcessVariable $Previous}

# 29.11.2026 spaet (Code F, garage_server_shm_adapter, GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md): Garagenautos ueber eine Seite
# statt WriteProcessMemory. Fuehrt das Paket den Adapter (package-manifest.json garage_server_shm) und steht F nicht im
# THERUN_FIX_OFF des Host-Servers, bekommen der Host-Server und das Garage-Fenster des Hosts denselben neuen Namen
# THERUN_COOP_SERVER_GARAGE_SHM=Local\TheRunCoopServerGarage-<GUID> (session.json: GarageServerShm). Das Fenster legt die Seite an
# und schreibt die Wuensche hinein (Garage-ServerWrite.ps1), der Server liest sie bei jedem Spawn im Auto-Getter. Rueckfall:
# das Fenster schreibt wie bisher mit WriteProcessMemory (F aus, keine Seite, oder der Server oeffnet sie nicht); es schreibt
# selbst garage-server ... mode=shm|fallback in launcher.log (Sitzungsordner aus THERUN_COOP_SESSION_DIRECTORY). Der Gast
# (-RelayOnly) aendert sich nicht. Wie der Server: eine Variable mit mehr als 31 Zeichen ignoriert er ganz (dann ist F an);
# die Schalter-Routine liest f wie F.
$script:CoopServerGarageCode='F'
$script:CoopServerGarageVariable='THERUN_COOP_SERVER_GARAGE_SHM'
$script:CoopServerGaragePrefix='Local\TheRunCoopServerGarage-'
$script:CoopSessionDirectoryVariable='THERUN_COOP_SESSION_DIRECTORY'
$script:CoopServerGarageScript='Garage-ServerWrite.ps1'
function Test-CoopServerGaragePackage([string]$PackageDirectory){
    try{
        $manifest=Get-Content -LiteralPath (Join-Path $PackageDirectory 'package-manifest.json') -Raw -Encoding UTF8|ConvertFrom-Json
        return ($manifest.garage_server_shm -eq $true)
    }catch{return $false}
}
# Wert, den der Host-Server bekommt: der verwaltete Serverteil, sonst die geerbte Variable (wie beim Start).
function Get-CoopFixSwitchServerValue($FixEnvironment){
    if(!$FixEnvironment){return ''}
    if($FixEnvironment.Managed){return [string]$FixEnvironment.Server}
    return [string]$FixEnvironment.Inherited
}
# $true = Seite statt Prozesszugriff (Paket mit Adapter, F nicht im Wert des Servers).
function Test-CoopFixSwitchServerGarageShm([string]$PackageDirectory,[AllowNull()][AllowEmptyString()][string]$ServerValue){
    if(!(Test-CoopServerGaragePackage $PackageDirectory)){return $false}
    $value=[string]$ServerValue
    return !($value.Length -le $script:CoopFixSwitchMaxLength -and $value.ToUpperInvariant().Contains($script:CoopServerGarageCode))
}
function New-CoopServerGarageShmName{return $script:CoopServerGaragePrefix+[guid]::NewGuid().ToString('N')}
# Wie der Server (garage_server_shm_adapter._open): Praefix 'Local\TheRunCoopServerGarage', dann nur [0-9A-Za-z-], hoechstens 63 Zeichen.
function Test-CoopServerGarageShmName([AllowNull()][AllowEmptyString()][string]$Name){return ([string]$Name) -cmatch '^Local\\TheRunCoopServerGarage[0-9A-Za-z-]{1,35}$'}
# Start-Coop.ps1 (Host): '' = keine Seite (Gast, kein Experiment, Paket ohne Adapter oder F aus), sonst ein neuer Name.
function Get-CoopServerGarageShmPlan($FixEnvironment,[string]$PackageDirectory){
    if(!$FixEnvironment -or $FixEnvironment.Role -ne 'Host' -or !$FixEnvironment.Experiment){return ''}
    if(!(Test-CoopFixSwitchServerGarageShm $PackageDirectory (Get-CoopFixSwitchServerValue $FixEnvironment))){return ''}
    return New-CoopServerGarageShmName
}
# Leer = Variable entfernen (wie Set-CoopFixSwitchProcessVariable).
function Set-CoopNamedProcessVariable([string]$Name,[AllowNull()][AllowEmptyString()][string]$Value){
    if($Value){Set-Item -LiteralPath ('Env:'+$Name) -Value $Value}
    else{Remove-Item -LiteralPath ('Env:'+$Name) -ErrorAction SilentlyContinue}
}
# Host-Server (Start-Process erbt die Prozessumgebung): direkt vor dem Start setzen bzw. entfernen, danach der alte Wert.
# Ohne Seite wird ein geerbter Name entfernt: der Server oeffnet nie eine Seite, die das Fenster nicht kennt.
function Enter-CoopServerGarageShmEnvironment([AllowNull()][AllowEmptyString()][string]$Name){Set-CoopNamedProcessVariable $script:CoopServerGarageVariable $Name}
function Exit-CoopServerGarageShmEnvironment([AllowNull()][AllowEmptyString()][string]$Previous){Set-CoopNamedProcessVariable $script:CoopServerGarageVariable $Previous}
# Garage-Fenster (Start-GarageWindow.ps1 startet pwsh mit der Umgebung dieses Prozesses): Seitenname und Sitzungsordner
# (fuer launcher.log) nur fuer diesen einen Start. Rueckgabe: die alten Werte fuer Exit-CoopServerGarageWindowEnvironment.
function Enter-CoopServerGarageWindowEnvironment([AllowNull()][AllowEmptyString()][string]$Name,[AllowNull()][AllowEmptyString()][string]$SessionDirectory){
    $previous=@{Name=[Environment]::GetEnvironmentVariable($script:CoopServerGarageVariable,'Process');Session=[Environment]::GetEnvironmentVariable($script:CoopSessionDirectoryVariable,'Process')}
    Set-CoopNamedProcessVariable $script:CoopServerGarageVariable $Name
    Set-CoopNamedProcessVariable $script:CoopSessionDirectoryVariable $SessionDirectory
    return $previous
}
function Exit-CoopServerGarageWindowEnvironment($Previous){
    if($null -eq $Previous){return}
    Set-CoopNamedProcessVariable $script:CoopServerGarageVariable ([string]$Previous.Name)
    Set-CoopNamedProcessVariable $script:CoopSessionDirectoryVariable ([string]$Previous.Session)
}
# launcher.log beim Serverstart: der geplante Weg. Ob der Server die Seite wirklich oeffnet, schreibt das Garage-Fenster.
function Format-CoopServerGarageLine([string]$PackageDirectory,$FixEnvironment,[string]$ServerPid,[AllowNull()][AllowEmptyString()][string]$ShmName){
    $value=Get-CoopFixSwitchServerValue $FixEnvironment
    if($ShmName){$mode='shm (F an/on, Garage-Fenster schreibt in die Seite/window writes to the page, Rueckfall/fallback '+$script:CoopServerGarageScript+') page='+$ShmName}
    elseif(!(Test-CoopServerGaragePackage $PackageDirectory)){$mode='fallback reason=no-adapter ('+$script:CoopServerGarageScript+')'}
    else{$mode='fallback reason=f-off (F aus/off, '+$script:CoopServerGarageScript+' wie bisher/as before)'}
    return ('garage-server server={0} mode={1} THERUN_FIX_OFF={2}' -f $ServerPid,$mode,(Format-CoopFixSwitchValue $value))
}

# Text fuer die Anzeige: aktive und abgeschaltete Buchstaben.
function Get-CoopFixSwitchLists([AllowEmptyString()][AllowNull()][string]$Off,[ValidateSet('All','Client','Server')][string]$Side='All'){
    $letters=Get-CoopFixSwitchLetters $Side;$canonical=ConvertTo-CoopFixOffLetters $Off $letters;$active=@();$disabled=@()
    foreach($letter in $letters.ToCharArray()){if($canonical.IndexOf($letter) -ge 0){$disabled+=[string]$letter}else{$active+=[string]$letter}}
    return [ordered]@{Active=($active -join ' ');Off=($disabled -join ' ')}
}

# --- Diagnose-Export: Schwaerzen (rein) ------------------------------------------------------------------------------
# Ersetzt Benutzerprofil-Pfade, Spielernamen ($Names ab 3 Zeichen, dazu jeder Wert eines Nickname-Felds in JSON), den
# Rechnernamen, IPv6-Adressen (ausser ::1 und ::), MAC-Adressen und IPv4-Adressen (ausser 127.0.0.1 und 0.0.0.0).
# Fuer JSON, JSONL und Logtext.
function Protect-CoopFixSwitchText([AllowEmptyString()][AllowNull()][string]$Text,[string]$UserProfile=[Environment]::GetFolderPath('UserProfile'),
                                   [AllowNull()][string[]]$Names=@(),[AllowEmptyString()][AllowNull()][string]$ComputerName=$env:COMPUTERNAME){
    $value=[string]$Text;$ignore=[Text.RegularExpressions.RegexOptions]::IgnoreCase
    if($UserProfile -and $UserProfile.Length -ge 4){
        foreach($form in @($UserProfile,$UserProfile.Replace('\','\\'),$UserProfile.Replace('\','/'))){
            $value=[regex]::Replace($value,[regex]::Escape($form),'%USERPROFILE%',$ignore)
        }
    }
    $value=[regex]::Replace($value,'(?i)\b([A-Z]:(?:\\\\|\\|/)Users(?:\\\\|\\|/))(?!%USERPROFILE%)([^\\/"\r\n<>|:*?]+)','${1}<user>')
    # Spielernamen: fester Platzhalter je Name (Reihenfolge der Liste), laengere Namen zuerst ersetzt
    $unique=New-Object Collections.ArrayList
    foreach($name in @($Names)){$n=[string]$name;if($n.Length -ge 3 -and !(@($unique)|Where-Object {$_ -ieq $n})){[void]$unique.Add($n)}}
    $tags=@(for($i=0;$i -lt $unique.Count;$i++){[pscustomobject]@{Name=$unique[$i];Tag=('<name{0}>' -f ($i+1));Length=$unique[$i].Length}})
    foreach($entry in @($tags|Sort-Object Length -Descending)){
        $value=[regex]::Replace($value,'(?<![A-Za-z0-9_])'+[regex]::Escape($entry.Name)+'(?![A-Za-z0-9_])',$entry.Tag,$ignore)
    }
    $value=[regex]::Replace($value,'("(?:Nickname|HostNickname|PartnerName|PlayerName|ClientName)"\s*:\s*")(?!<name)[^"\\\r\n]{1,64}"','${1}<name>"')
    if($ComputerName -and $ComputerName.Length -ge 3){$value=[regex]::Replace($value,'(?<![A-Za-z0-9_])'+[regex]::Escape($ComputerName)+'(?![A-Za-z0-9_])','<pc>',$ignore)}
    # IPv6 (Link-Local kann aus der MAC abgeleitet sein): Kandidat suchen, mit IPAddress.TryParse bestaetigen
    $value=[regex]::Replace($value,'(?<![0-9A-Za-z_:.])(?:[0-9A-Fa-f]{0,4}:){2,7}[0-9A-Fa-f]{0,4}(?:%[0-9A-Za-z]{1,16})?(?![0-9A-Za-z_:.])',{param($match)
        $core=$match.Value.Split('%')[0];$ip=$null
        if($core -eq '::' -or $core -eq '::1' -or $core -notmatch '[0-9A-Fa-f]' -or ![Net.IPAddress]::TryParse($core,[ref]$ip) -or $ip.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetworkV6){return $match.Value}
        return '<ipv6>'})
    $value=[regex]::Replace($value,'(?<![0-9A-Fa-f:-])[0-9A-Fa-f]{2}([:-])(?:[0-9A-Fa-f]{2}\1){4}[0-9A-Fa-f]{2}(?![0-9A-Fa-f:-])','xx-xx-xx-xx-xx-xx')
    $octet='(?:25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])'
    $value=[regex]::Replace($value,"(?<![0-9.])$octet\.$octet\.$octet\.$octet(?![0-9]|\.[0-9])",{param($match)if($match.Value -in @('127.0.0.1','0.0.0.0')){$match.Value}else{'x.x.x.x'}})
    return $value
}
