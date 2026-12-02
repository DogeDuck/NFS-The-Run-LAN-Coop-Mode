"""CLIENT: Stage-Ende im LAN-Koop ohne Rueckweg ins Frontend (Claude 18.11.2026 nachts, offline, Thema F).

Befund (STAGE-ENDE-12C-2026-11-18.md, echte Bytes, LAN-Client 33853c17 = R2 = 0.7.14 an diesen Stellen):
Am letzten Challenge einer Stage (12.C Uris Garage, 3.53, 11.C ...) geht das Spiel nativ NICHT direkt ins naechste
Level. Es kehrt ins Frontend zurueck (Kartenansicht, "Continue" startet die naechste Stage):
  1. UI carselectstagecomplete -> PostRaceGraphRun "InStageComplete": Set Map View FE Entry Point, Set Load Screen
     "LoadingStageCompleteFlow", Notify Challenge User Continuing Run (883320 -> 860B50: Challenge +51 = 1),
     Event 0x108A69AD an den Client-Challenge-Handler 9933F0.
  2. 993603: letzter Challenge der Stage (1038BF0) -> ClientStoryModeQuittingBackToFeMessage (AF31B529, Ctor 226AB50)
     an den Server, danach ClientChallengeChangeFromState(Results=6).
     Server 13D0050: QuittingBackToFe setzt StoryContext +40 = 0. Damit beendet 13D1700 das Kapitel NICHT
     (kein 13CE410, kein Laden von 12.1). +40 = 1 setzt nur der Konstruktor 13CA6C0.
  3. Server deaktiviert die Challenge, Client-Zustand 0 -> 99BFF5: +51 gesetzt und letzter der Stage
     -> 99BD80: NFSUIRequestLoadingScreen und NetworkClientInitiateLoadLevelMessage("_c4/Levels/FE/FrontEnd/FrontEnd").
     Server 128F750 laedt daraufhin das Frontend fuer alle.
Im LAN haengt genau dieser Frontend-Umweg (Ladebild / Menue statt 12.1, siehe Bericht). Der normale Kapitelweg
(13D1700 -> 13CE410 -> 103DBA0 naechste Challenge, auch ueber die Stage-Grenze -> 13CE390 laedt das Level) laeuft im
LAN nachweislich (10.31 -> 10.4, 11.x) und deckt den Stage-Wechsel nativ ab (Unicorn, test_stage_end_lan_continue).

Fix (nur verbundener LAN-Client: [2888F7C] != 0, +8 IsSinglePlayer == 0, +A4 == 3, MODE != 0):
  A 993654  lea ecx,[esp+0C]; call 226AB50 (9 Byte)  -> jmp Stub A, 4 nop. LAN: QuittingBackToFe NICHT senden,
            weiter bei 993672 (natives ChangeFromState(Results) bleibt). Sonst: Originalbefehle, weiter 99365D.
  B 99C03B  mov ecx,esi; call 99BD80 (7 Byte)        -> jmp Stub B, 2 nop. LAN: kein Frontend-Ladeauftrag,
            weiter 99C042 (nativer Rest des Inactive-Zweigs). Sonst: Originalbefehle, weiter 99C042.
Der Server bleibt unveraendert: er sieht nur noch ChangeFromState(Results) und geht nativ ins naechste Kapitel.
Solo (+8 == 1) und getrennte Verbindung bleiben vollstaendig nativ. Pause -> Beenden nutzt diese Stellen nicht.
Zaehler (RW): MODE +0, QUIT_SKIPPED +4, FE_SKIPPED +8, QUIT_NATIVE +C, FE_NATIVE +10.
Nicht live getestet, nicht im Paket.
"""
import struct
from checkpoint_humans_adapter import Code

ONLINE = 0x2888F7C
SITE_A, ORIG_A, NEXT_A, SKIP_A = 0x993654, bytes.fromhex('8d4c240ce8f3748d01'), 0x99365D, 0x993672
QUIT_CTOR = 0x226AB50
SITE_B, ORIG_B, NEXT_B = 0x99C03B, bytes.fromhex('8bcee83efdffff'), 0x99C042
FE_REQUEST = 0x99BD80
# Kontext rund um die Stellen (unveraendert in LAN-Basis, R2 und 0.7.14 geprueft)
CONTEXT = ((0x993641, bytes.fromhex('8b41088b56148b7a6050e8a0556a003bf8751e')),          # 1038BF0 letzter der Stage
           (0x99365D, bytes.fromhex('8d44240c508bcbe807735400')),                         # push msg; EDA970
           (0x993672, bytes.fromhex('8d4c245ce8657c8d01')),                               # ChangeFromState-Ctor
           (0x99C018, bytes.fromhex('807e51007424')),                                   # +51 continuing run
           (0x99C042, bytes.fromhex('8b0d38c48802')))
MODE, QUIT_SKIPPED, FE_SKIPPED, QUIT_NATIVE, FE_NATIVE = 0, 4, 8, 0xC, 0x10
STATS_SIZE = 0x20


def _lan_gate(c, stats, native):
    def absolute(op, value):
        c.emit(op); c.data += struct.pack('<I', value)
    absolute('8b0d', ONLINE); c.emit('85c9'); c.branch('0f84', native)       # mov ecx,[online]; test
    c.emit('80790800'); c.branch('0f85', native)                              # IsSinglePlayer == 0
    c.emit('83b9a400000003'); c.branch('0f85', native)                        # ConnectionState == 3
    absolute('833d', stats + MODE); c.emit('00'); c.branch('0f84', native)
    return absolute


def make_code(base, stats):
    """Zwei Stubs hintereinander. Rueckgabe (bytes, offset_B). ecx ist an beiden Stellen frei (wird nativ gesetzt)."""
    c = Code(base)
    absolute = _lan_gate(c, stats, 'a_native')
    absolute('ff05', stats + QUIT_SKIPPED); c.branch('e9', SKIP_A)
    c.label('a_native')
    absolute('ff05', stats + QUIT_NATIVE)
    c.emit('8d4c240c'); c.branch('e8', QUIT_CTOR); c.branch('e9', NEXT_A)
    while len(c.data) % 16: c.emit('cc')
    off_b = len(c.data)
    _lan_gate(c, stats, 'b_native')
    absolute('ff05', stats + FE_SKIPPED); c.branch('e9', NEXT_B)
    c.label('b_native')
    absolute('ff05', stats + FE_NATIVE)
    c.emit('8bce'); c.branch('e8', FE_REQUEST); c.branch('e9', NEXT_B)
    return c.finish(), off_b


def site_patches(code):
    _, off_b = make_code(code, code + 0x10000)
    a = b'\xe9' + struct.pack('<i', code - SITE_A - 5) + b'\x90' * 4
    b = b'\xe9' + struct.pack('<i', code + off_b - SITE_B - 5) + b'\x90' * 2
    return a, b


def stats_init(mode=1):
    return struct.pack('<I', mode) + bytes(STATS_SIZE - 4)


def check_sites(pe):
    if pe.read(SITE_A, len(ORIG_A)) != ORIG_A: raise ValueError('993654 ist nicht der native QuittingBackToFe-Bau')
    if pe.read(SITE_B, len(ORIG_B)) != ORIG_B: raise ValueError('99C03B ist nicht der native Frontend-Ladeauftrag')
    for at, expected in CONTEXT:
        if pe.read(at, len(expected)) != expected: raise ValueError('Kontext bei %X veraendert' % at)


def patch_client(raw, mode=1):
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    check_sites(PE32(bytes(raw)))
    out, code_va, data_va = append_sections(bytes(raw), lambda cv, dv: make_code(cv, dv or cv + 0x10000)[0],
                                            stats_init(mode), b'.stgend', b'.stgendd')
    a, b = site_patches(code_va)
    pe = PE32(bytes(out))
    for site, patch in ((SITE_A, a), (SITE_B, b)):
        off = pe.offset(site, len(patch)); out[off:off + len(patch)] = patch
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), sites=[hex(SITE_A), hex(SITE_B)], mode=mode,
                            gameplay_verified=False)
