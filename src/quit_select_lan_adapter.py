"""CLIENT: Pause -> Quit im LAN-Koop wie im Einzelspieler, Select nur fuers eigene Auto (Claude 05.12.2026, offline).

Befunde (QUIT-SELECT-2026-12-05.md, echte Bytes LAN-Basis 33853c17 = 0.7.16-TEST-Client 5ae8b683 an diesen Stellen):

A Quit-Softlock. UI-Graph pauseselectionfilter: Quit-Dialog -> Einzelspieler: "Request Loading Screen" ->
  "Quit To Menu" (0x9bc0bf14, Param '_c4/Levels/FE/FrontEnd/FrontEnd') = Client 8945C0; Mehrspieler (also jeder
  verbundene LAN-Client): "RequestLoadingScreen" -> "Quit MP" (0x521be839) = Client 887A60. 887A60 postet nur zwei
  lokale Presence-Anfragen (Playgroup-Art 2, Game-Art 3 -> 7E48E0 Blaze leaveGame, im LAN ohne Blaze-Spiel wirkungslos):
  kein ClientStoryModeQuittingBackToFeMessage, kein NetworkClientInitiateLoadLevelMessage. Das Level bleibt geladen,
  das Ladebild/Pausemenue ist weg -> Softlock. Der Quit im Ergebnis-Menue nutzt 8945C0 und funktioniert live (Server
  128F750 laedt das Frontend fuer alle).
B Select. 8F79E4 ruft 8ECA70(1) (Eingabe 0x24); 8F79AA ist der automatische Strassen-Reset 8ECA70(0). Im Paket faengt
  der S-Hook (5ae8b683: 8ECA70 -> 2B80400) in 1.51 Argument 1 ab und macht daraus ein gemeinsames Retry (864350(1)),
  Argument 0 laeuft nativ (Review C1) in den lokalen Strassen-Reset 8ECAF0. Ausserhalb von 1.51 fuehren beide
  Argumente zu 8ECAF0 (8ECA81 jmp 8ECAF0 seit der integrierten Basis).

Fix (nur verbundener LAN-Client: [2888F7C] != 0, +8 IsSinglePlayer == 0, +A4 == 3, eigenes MODE-Wort != 0):
  A 887A60  push 88h (5 Byte)              -> jmp Stub A. LAN + MODE_QUIT: arg1 durch eine eigene FrontEnd-Parameter-
            kette ersetzen und jmp 8945C0 (= exakt der Einzelspieler-Quit, gleiche Signatur thiscall/ret 0Ch).
            Sonst: push 88h; jmp 887A65. ecx (this) bleibt in beiden Wegen erhalten.
  B 8F79E0  push 1; mov ecx,esi; call 8ECA70 (9 Byte) -> jmp Stub B, 4 nop. LAN + MODE_SELECT: push 0 statt push 1
            (lokaler Strassen-Reset, auch in 1.51). Sonst push 1. Danach mov ecx,esi; call 8ECA70; jmp 8F79E9.
            Der S-Hook bleibt davor und entscheidet weiter (THERUN_FIX_OFF=S erzwingt dort auch bei 0 das Retry).
Pause -> Retry (RestartChallengeMessage) bleibt unberuehrt: der gemeinsame Neustart fuer alle.
Solo (+8 == 1) und getrennte Verbindung bleiben vollstaendig nativ. Unfall/Totalschaden ist NICHT Teil dieses Moduls
(Server-Hook 13FA023 -> voller Retry, Plan B2 in der Notiz).
Daten (RW): MODE_QUIT +0, MODE_SELECT +4, QUIT_REDIRECTED +8, QUIT_NATIVE +C, SELECT_LOCAL +10, SELECT_NATIVE +14,
Parameterkette +20..+37 (wird bei jedem Quit neu gesetzt), FrontEnd-Pfad +40.
Nicht live getestet. Seit 05.12. im Experiment-Client: experiment_switches.client legt make_code in das gemeinsame
Abschnittspaar von client_pair_0512 (+400, Daten +100); kein Buchstabe frei, Schalter = die beiden MODE-Worte
(experiment_switches.QUIT_SELECT_MODES, 0 = nativ).
"""
import struct
from checkpoint_humans_adapter import Code

ONLINE = 0x2888F7C
SITE_A, ORIG_A, NEXT_A = 0x887A60, bytes.fromhex('6888000000'), 0x887A65
QUIT_TO_MENU = 0x8945C0
SITE_B, ORIG_B, NEXT_B = 0x8F79E0, bytes.fromhex('6a018bcee88750ffff'), 0x8F79E9
ROAD_RESET = 0x8ECA70
FRONTEND = b'_c4/Levels/FE/FrontEnd/FrontEnd\0'
# Kontext (unveraendert in LAN-Basis und 5ae8b683 geprueft)
CONTEXT = ((0x887A65, bytes.fromhex('e84664bdff83c40485c0740b6a028bc8e8d6baf5ff')),   # Presence-Anfrage Art 2
           (0x887AE4, bytes.fromhex('5ec20c00')),                                     # pop esi; ret 0Ch
           (0x8945C0, bytes.fromhex('81ecbc0000005657 8bbc24c8000000 8b07 8b08 8379fc00'.replace(' ', ''))),
           (0x8945DD, bytes.fromhex('8b0d7c8f880285c9')),                              # online-Objekt
           (0x894605, bytes.fromhex('8d4c242ce842659d01')),                            # QuittingBackToFe-Ctor 226AB50
           (0x8946E8, bytes.fromhex('c20c00')),                                        # ret 0Ch
           (0x8F79C1, bytes.fromhex('6a248bcfe8c63a8d00')),                            # Eingabe 0x24 (Select)
           (0x8F79E9, bytes.fromhex('eb2a')),
           (0x8F79A6, bytes.fromhex('6a008bcee8c150ffff')))                            # Auto-Reset 8ECA70(0)
MODE_QUIT, MODE_SELECT, QUIT_REDIRECTED, QUIT_NATIVE, SELECT_LOCAL, SELECT_NATIVE = 0, 4, 8, 0xC, 0x10, 0x14
PARAM, PARAM_A, PARAM_COUNT, PARAM_B, PATH = 0x20, 0x28, 0x2C, 0x30, 0x40
STATS_SIZE = 0x80


def _lan_gate(c, stats, mode, native):
    """Verbundener LAN-Client und MODE != 0, sonst Sprung nach native. Veraendert ecx und Flags."""
    def absolute(op, value):
        c.emit(op); c.data += struct.pack('<I', value)
    absolute('8b0d', ONLINE); c.emit('85c9'); c.branch('0f84', native)       # mov ecx,[online]; test
    c.emit('80790800'); c.branch('0f85', native)                              # IsSinglePlayer == 0
    c.emit('83b9a400000003'); c.branch('0f85', native)                        # ConnectionState == 3
    absolute('833d', stats + mode); c.emit('00'); c.branch('0f84', native)
    return absolute


def make_code(base, stats):
    """Zwei Stubs hintereinander. Rueckgabe (bytes, offset_B)."""
    c = Code(base)

    def store(offset, value):                                                 # mov dword [stats+offset], imm32
        c.emit('c705'); c.data += struct.pack('<II', stats + offset, value)
    c.emit('51')                                                              # push ecx (this von Quit MP)
    absolute = _lan_gate(c, stats, MODE_QUIT, 'a_native')
    c.emit('59')                                                              # pop ecx
    absolute('ff05', stats + QUIT_REDIRECTED)
    store(PARAM, stats + PARAM_A)                                             # arg1 -> A -> B, [B-4] = 1, [B] = Pfad
    store(PARAM_A, stats + PARAM_B)
    store(PARAM_COUNT, 1)
    store(PARAM_B, stats + PATH)
    c.emit('c7442404'); c.data += struct.pack('<I', stats + PARAM)            # mov dword [esp+4], Parameter
    c.branch('e9', QUIT_TO_MENU)
    c.label('a_native')
    c.emit('59')                                                              # pop ecx
    absolute('ff05', stats + QUIT_NATIVE)
    c.emit('6888000000'); c.branch('e9', NEXT_A)                              # Originalbefehl push 88h
    while len(c.data) % 16: c.emit('cc')
    off_b = len(c.data)
    _lan_gate(c, stats, MODE_SELECT, 'b_native')
    absolute('ff05', stats + SELECT_LOCAL)
    c.emit('6a00'); c.branch('e9', 'b_call')                                  # push 0: nur das eigene Auto
    c.label('b_native')
    absolute('ff05', stats + SELECT_NATIVE)
    c.emit('6a01')                                                            # Original: push 1
    c.label('b_call')
    c.emit('8bce'); c.branch('e8', ROAD_RESET); c.branch('e9', NEXT_B)
    return c.finish(), off_b


def site_patches(code):
    _, off_b = make_code(code, code + 0x10000)
    a = b'\xe9' + struct.pack('<i', code - SITE_A - 5)
    b = b'\xe9' + struct.pack('<i', code + off_b - SITE_B - 5) + b'\x90' * 4
    return a, b


def stats_init(quit_mode=1, select_mode=1):
    data = bytearray(STATS_SIZE)
    struct.pack_into('<II', data, 0, quit_mode, select_mode)
    data[PATH:PATH + len(FRONTEND)] = FRONTEND
    return bytes(data)


NAMES = ('mode_quit', 'mode_select', 'quit_redirected', 'quit_native', 'select_local', 'select_native')


def decode(raw):
    return dict(zip(NAMES, struct.unpack_from('<6I', raw)))


def check_sites(pe):
    if pe.read(SITE_A, len(ORIG_A)) != ORIG_A: raise ValueError('887A60 ist nicht der native Quit-MP-Kopf')
    if pe.read(SITE_B, len(ORIG_B)) != ORIG_B: raise ValueError('8F79E0 ist nicht der native Select-Aufruf')
    for at, expected in CONTEXT:
        if pe.read(at, len(expected)) != expected: raise ValueError('Kontext bei %X veraendert' % at)


def patch_client(raw, quit_mode=1, select_mode=1):
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    check_sites(PE32(bytes(raw)))
    out, code_va, data_va = append_sections(bytes(raw), lambda cv, dv: make_code(cv, dv or cv + 0x10000)[0],
                                            stats_init(quit_mode, select_mode), b'.qsel', b'.qseld')
    a, b = site_patches(code_va)
    pe = PE32(bytes(out))
    for site, patch in ((SITE_A, a), (SITE_B, b)):
        off = pe.offset(site, len(patch)); out[off:off + len(patch)] = patch
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), sites=[hex(SITE_A), hex(SITE_B)],
                            quit_mode=quit_mode, select_mode=select_mode, gameplay_verified=False)
