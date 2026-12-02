"""Server-Kandidat (Claude 18.11.2026, offline): kein Gruppenversatz mehr beim Renn-Outro von 11.4 (HELI-FINALE-2026-11-18.md).

Befund [D]: Das Ereignis DoOutroFixup (0x5595C4AF) steht in allen Leveldaten NUR im generischen
_c4/cameras/Core_Drive/Generic_Outros/Outro_Prefab (SelectEvent 4bfb4c66, beim Start der Outro-Kamera nach
OnWin/OnFail). Der Server-Handler 13CE030 (ClientRaceDoOutroFixupMessage) ist damit ein reines Renn-Ende-Ereignis.
Codex' R2-Gruppenversatz `.sctele` (scene_team_teleport_adapter, CALL 13CE090 -> 2B96000) setzt dort alle weiteren
Menschen 8/16/24 m hinter die Outro-Pose des HOST. Die Outro-Kamera zeigt zu diesem Zeitpunkt schon das eigene Auto:
erst steht es am alten Ort, eine Netzlaufzeit spaeter springt es hinter den HOST (Nutzerbeschwerde "erst woanders,
dann hinter den anderen teleportiert", Heli-Finale 11.4 nach der Post-Heli-Szene).

Review-Fix 18.11. (REVIEW-NACHT-2026-11-18.md Befund 4): Der native Weg gilt NUR fuer Challenge 11.4
(GUID 4553fe47-5cde-4b92-94ff-b7b9612a6631). Alle anderen Rennen behalten den Gruppenversatz, denn die Live-Helfer
eventsync (13.41-Tunnel, 1.2 sec2) und parenting_outro_fixup senden DoOutroFixup gerade wegen dieses Versatzes.

Patch: CALL 13CE090 -> CALL <Stub> (eigene Sektionen .helio/.heliod). Stub (Register, Flags, Stack unveraendert):
  ServerStoryModeContext [28E5C80] mit VT 25B6D50 (story_guard wie die anderen Server-Adapter),
  aktuelle Challenge [ctx+10] != 0 und GUID ([ctx+10]-0x10) == 11.4  -> jmp 12E9BF0 (nativ, NATIVE_HITS += 1)
  sonst                                                               -> jmp <altes Ziel .sctele> (GROUP += 1)
Der native Handler teleportiert dann nur den Story-Spieler (132AC60, im Paket per host_first_human der HOST) auf
seine eigene gemeldete Outro-Pose, wie im Solo. Die anderen Menschen bleiben fuer ihr Outro dort, wo sie sind.
Der Rest von 13CE030 (13CDE10, 127D290, Nachrichten) laeuft unveraendert genau einmal.
Offen: ob der Server bei DoOutroFixup von 11.4 noch 11.4 als aktuelle Challenge fuehrt (ist er schon weiter, gilt
.sctele wie bisher - sicherer Rueckfall).
Nicht im 0.7.14-Paket. Einbau nur im Experiment (experiment_switches, Buchstabe H).
"""
import struct
import uuid
from checkpoint_humans_adapter import Code, story_guard
from pe_image_readonly import PE32

SITE, NATIVE = 0x13CE090, 0x12E9BF0
SECTION = '.sctele'
CODE_SECTION, DATA_SECTION = b'.helio', b'.heliod'
CHALLENGE_114 = uuid.UUID('4553fe47-5cde-4b92-94ff-b7b9612a6631')
ORIGINAL_CALL = b'\xe8' + struct.pack('<i', NATIVE - SITE - 5)
# native Nachbarbytes 13CE085..13CE09C ohne den CALL (aus dem LAN-Original 198c0d47)
BEFORE = bytes.fromhex('510f57c08bc80f29442428')    # 13CE085: push ecx; xorps xmm0,xmm0; mov ecx,eax; movaps [esp+28]
AFTER = bytes.fromhex('8bcee8')                      # 13CE095: mov ecx,esi; call 13CDE10
# RW-Zaehler
NATIVE_HITS, GROUP = 0, 4
STATS_SIZE = 0x10


def _offset(pe, address):
    return pe.offset(address, 1)


def call_target(raw):
    pe = PE32(raw)
    code = pe.read(SITE, 5)
    if code[0] != 0xE8:
        raise ValueError('13CE090 ist kein CALL')
    return SITE + 5 + struct.unpack('<i', code[1:])[0], pe


def call_bytes(site, target):
    return b'\xe8' + struct.pack('<i', target - site - 5)


def make_code(base, stats, group_target):
    c = Code(base)

    def absolute(op, value):
        c.emit(op)
        c.data += struct.pack('<I', value)

    c.emit('9c60')                                   # pushfd; pushad
    story_guard(c, 'group')                          # eax = ServerStoryModeContext (VT 25B6D50)
    c.emit('8b401085c0'); c.branch('0f84', 'group')  # eax = aktuelle Challenge-Entity
    for i, word in enumerate(struct.unpack('<4I', CHALLENGE_114.bytes_le)):
        c.emit('8178%02x' % (0xF0 + 4 * i)); c.data += struct.pack('<I', word)   # cmp [eax-10+4i], GUID 11.4
        c.branch('0f85', 'group')
    absolute('ff05', stats + NATIVE_HITS)
    c.emit('619d'); c.branch('e9', NATIVE)            # 11.4: nativer Teleport nur des Story-Spielers
    c.label('group')
    absolute('ff05', stats + GROUP)
    c.emit('619d'); c.branch('e9', group_target)      # sonst: Codex' Gruppenversatz wie bisher
    return c.finish()


def patch_server(raw):
    """raw (bytes) -> (neues Bild, Info). Nur wenn 13CE090 heute in die Sektion .sctele springt."""
    from patch_cutscene_ai import append_sections
    target, pe = call_target(raw)
    if pe.read(SITE - len(BEFORE), len(BEFORE)) != BEFORE or pe.read(SITE + 5, len(AFTER)) != AFTER:
        raise ValueError('Umgebung von 13CE090 ist nicht der native Outro-Fixup-Handler')
    if target == NATIVE:
        raise ValueError('13CE090 ruft schon nativ 12E9BF0 (doppelt gepatcht oder ohne .sctele)')
    names = [s['name'] for s in pe.sections
             if pe.base + s['rva'] <= target < pe.base + s['rva'] + max(s['size'], s['virtual_size'])]
    if names != [SECTION]:
        raise ValueError('13CE090 springt nicht nach %s, sondern %s' % (SECTION, names))

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000, target)
    out, code_va, data_va = append_sections(bytes(raw), factory, bytes(STATS_SIZE), CODE_SECTION, DATA_SECTION)
    out = bytearray(out)
    at = _offset(PE32(bytes(out)), SITE)
    out[at:at + 5] = call_bytes(SITE, code_va)
    return bytes(out), {'site': hex(SITE), 'old_target': hex(target), 'new_target': hex(code_va),
                        'code': hex(code_va), 'stats': hex(data_va), 'native': hex(NATIVE),
                        'challenge': str(CHALLENGE_114)}
