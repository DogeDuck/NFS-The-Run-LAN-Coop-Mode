"""Server: der ERSTE Mensch im Ziel beendet das Rennen fuer alle (Claude 17.11.2026, offline).

Befund (RENNENDE-SERVER-ANALYSE.md):
  Racer.setState(7) 13CC440 -> RaceManager.onRacerStateChanged 13CC2D0. Ist der Racer ein Mensch in PostRace,
  ruft 13CC2D0 den Check 13CA2F0: Rennen im Zustand 2..6 UND 13C7300(0) = "jeder aktive Mensch ist fertig
  (State/Desired 7) oder Quit (8)". Nur dann folgt ForceEndRace 13CA160: alle uebrigen Racer werden ueber das
  RuleSet zwangsweise beendet und RaceEntity.requestState(7) -> PostRace -> OnRaceStateChanged(7) -> Gate a1eefb3b
  -> OnPostRace -> Challenge GameplayComplete -> Outro.
  Sonst startet 13CC2D0 nur den HurryTimer [mgr+5D0] (NfsGameSettings+1C). Herunterzaehlen und ForceEndRace bei
  Ablauf gibt es aber nur fuer GameMode == CareerMode (1) in 13D6820; der Server laeuft mit StoryMode (2).
  Im Koop wartet das Rennen also fuer immer auf den zweiten Menschen (1.51: RunOnce-Zieltrigger 8a528f12).

Fix (ein CALL-Umweg, keine Datenaenderung):
  13CC31E  CALL 13CA2F0  ->  CALL <code>
  <code>: nur mit ServerStoryModeContext (VT 25B6D50), standardmaessig nur Challenge 1.51 (GUID 6f244028),
  der Racer aus dem Aufrufer (EDI) ist Mensch (+14 == 0) in PostRace (+18 == 7), das Rennen ist Racing
  (RaceEntity +B8 == 6) und hat PostRace noch nicht angefordert (+BC != 7):
      -> JMP 13CA160 (natives ForceEndRace, wie RaceManager-Event ForceEndRace 1F247DE2 / Interface ForceRaceFinish)
  sonst -> JMP 13CA2F0 (byte-gleich nativ).
Ein Mensch = gleiche Entscheidung wie nativ (13C7300 ist dann ohnehin wahr). Danach (Racing->PostRace angefordert)
laeuft alles nativ. Neue Datei; nichts eingebaut, nichts installiert, nicht live geprueft.
"""
import struct
from checkpoint_humans_adapter import Code, story_guard
from manual_retry_mode_adapter import _guid

SITE = 0x13CC31E                  # in RaceManager.onRacerStateChanged 13CC2D0
ALL_HUMANS_CHECK = 0x13CA2F0      # nativ: alle Menschen fertig? -> ForceEndRace
FORCE_END_RACE = 0x13CA160        # nativ: uebrige Racer beenden, RaceEntity.requestState(7)
CODE_SECTION, DATA_SECTION = b'.racefin', b'.racefst'
# RW-Zaehler
FORCED, NATIVE = 0, 4

# Nativer Kontext, gegen den gepatcht wird (R2-Server 7738be35 == Original 198c0d47 an diesen Stellen).
ANCHORS = (
    (0x13CC308, bytes.fromhex('837f1807')),                 # Racer +18 == 7
    (0x13CC312, bytes.fromhex('837f1400')),                 # Racer +14 == 0 (Mensch)
    (0x13CC31C, bytes.fromhex('8bce')),                     # mov ecx, esi (RaceManager)
    (0x13CA2F0, bytes.fromhex('568bf18b86ac050000')),       # 13CA2F0 Prolog, [mgr+5AC] RaceEntity
    (0x13CA30D, bytes.fromhex('6a00e8eccfffff')),           # push 0; call 13C7300 (Menschen)
    (0x13CA160, bytes.fromhex('5355578bf98b9f6c050000')),   # 13CA160 Prolog, Racerliste +56C
    (0x13CA1D2, bytes.fromhex('6a07e807a50100')),           # push 7; call 13E46E0 (RaceEntity.requestState)
)


def call_bytes(site, target):
    return b'\xe8' + struct.pack('<i', target - site - 5)


def make_code(base, stats, only_1_51=True):
    c = Code(base)

    def absolute(op, value):
        c.emit(op)
        c.data += struct.pack('<I', value)

    c.emit('9c60')                                   # pushfd; pushad (ECX = RaceManager, EDI = Racer bleiben)
    story_guard(c, 'native')                         # eax = [28E5C80] ServerStoryModeContext
    if only_1_51:
        c.emit('8b401085c0'); c.branch('0f84', 'native')     # aktuelle Challenge-Entity
        _guid(c, '78', 'native')                             # ChallengeData 1_51 6f244028-...
    c.emit('85ff'); c.branch('0f84', 'native')
    c.emit('837f1400'); c.branch('0f85', 'native')           # Mensch
    c.emit('837f1807'); c.branch('0f85', 'native')           # gerade PostRace bestaetigt
    c.emit('8b91ac05000085d2'); c.branch('0f84', 'native')   # edx = RaceEntity
    c.emit('83bab800000006'); c.branch('0f85', 'native')     # Rennen Racing
    c.emit('83babc00000007'); c.branch('0f84', 'native')     # PostRace noch nicht angefordert
    absolute('ff05', stats + FORCED)
    c.emit('619d'); c.branch('e9', FORCE_END_RACE)
    c.label('native')
    absolute('ff05', stats + NATIVE)
    c.emit('619d'); c.branch('e9', ALL_HUMANS_CHECK)
    return c.finish()


def _file_offset(data, address):
    from pe_image_readonly import PE32
    return PE32(bytes(data)).offset(address, 1)


def patch_server(raw, only_1_51=True):
    """Haengt .racefin/.racefst an und biegt den CALL 13CC31E um. Schreibt keine Datei, gibt Bytes + Info zurueck."""
    from pe_adapter import append_adapter
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    if any(s['name'] == CODE_SECTION.decode() for s in pe.sections):
        raise ValueError('Server already carries .racefin')
    if pe.read(SITE, 5) != call_bytes(SITE, ALL_HUMANS_CHECK):
        raise ValueError('13CC31E is not the native CALL 13CA2F0')
    for address, expected in ANCHORS:
        if pe.read(address, len(expected)) != expected:
            raise ValueError('Native race-end code changed at %x' % address)
    layout = {}

    def factory(code, stats):
        layout.update(code=code, stats=stats)
        return make_code(code, stats, only_1_51)

    patched, info, code, _ = append_adapter(bytes(raw), factory, CODE_SECTION, DATA_SECTION)
    offset = _file_offset(patched, SITE)
    patched[offset:offset + 5] = call_bytes(SITE, layout['code'])
    info.update(layout, site=hex(SITE), only_1_51=only_1_51, gameplay_verified=False)
    return bytes(patched), info
