"""Checkpoint-Rennen im LAN-Koop: TRY AGAIN trotz Ziel (Claude 08.12.2026 nachts, offline, NICHT verdrahtet).

Befund (CHECKPOINT-TRYAGAIN-2026-12-08.md):
  Der Client entscheidet Sieg/Niederlage im Moment, in dem das Server-Ereignis GameplayComplete ankommt
  (Challenge-Dispatcher 9933F0 -> 99371E CALL 991150 -> Regeltyp 1 -> 991237 CALL 98D300(lokale ID, out)).
  Sieg nur bei out+4 > 0 UND out+10 != 0. Die Zielzeit +10 kommt am Client NUR ueber das Ghost-Bit 0x10 der
  Checkpoint-Entity (999F40). GameplayComplete ist ein Netz-Ereignis (NetworkedClientAndServer) und nicht hinter
  dem Ghost-Update eingereiht. Live 02.12. (gleicher PC) wurden die Checkpoint-Ghosts nur etwa alle 0,7 s
  angewendet; zwischen Ziel und GameplayComplete liegen im LAN nur ~0,1-0,2 s. Steht +10 noch auf 0 -> 991150
  falsch -> [this+4C] = 3, OnFail -> TRY AGAIN. Trifft den Zwangsbeendeten (kuerzeres Fenster) und manchmal auch
  den, der selbst durchs Ziel fuhr.

Fix (Client, eine Stelle, ersetzt das CALL-Ziel 98D300 an 991237):
  1. nativer Aufruf 98D300(id, out) mit denselben Argumenten (out wie nativ gefuellt);
  2. nur Story-LAN mit 2..4 Menschen und Aufrufer-ID = Mensch (gleiche Pruefung wie .teamcp v2);
  3. hat der eigene Satz out+10 == 0 (Zielzeit noch nicht repliziert) UND out+4 > 0 (endlich; am Client das
     lokal heruntergezaehlte Team-Konto, die Zeit ist also nicht abgelaufen), dann out+10 := out+4 als Marker.
     991150 liest out+10 nur auf != 0. Sonst bleibt alles nativ.
  Begruendung, dass das dem spaeteren Server-Urteil entspricht: GameplayComplete kommt erst nach PostRace, also wenn
  jeder Racer auf dem Server im Ziel ist (13E34C0 -> 13C75D0). Ein Satz im Ziel hat auf dem Server +10 != 0, ausser
  beim Zwangsende mit eigenem Konto <= 0 ohne Mitspieler mit Zeit (Code 1, 13E835A). Das setzt voraus, dass auch das
  Team-Konto <= 0 ist; dann zeigt der Client hier out+4 <= 0 und bleibt nativ.
  Register: EAX/EDX wie nach 98D300, alles andere und EFLAGS unveraendert, kein SSE-Register angefasst (991150
  braucht xmm1 = 0 nach dem CALL).

Zaehler: +0 vorweggenommen (presumed), +4 Zielzeit war schon da (had_data), +8 nativ (Pruefung nicht erfuellt oder
Konto <= 0).

Platz: der 0.7.17-Client hat nach pe_header_room nur noch EINEN freien Abschnittskopf, ein eigenes Paar passt im
Experiment-Bau nicht. patch_in_ac26() legt den Ersatz deshalb in den Leerraum des Paars .ac26tm/.ac26td (Code '2',
gleiches Thema): Code ab .ac26tm+80 (dort nur int3-Fuellung, endet vor dem Rohdaten-Ende 0x200), Zaehler ab
.ac26td+10. Nur die beiden VirtualSize-Felder wachsen innerhalb der Seite; kein Rohzeiger, keine spaetere VA aendert sich.
patch_client() (eigenes Paar .cptry/.cptryd) bleibt fuer R2/0.7.14-Einzelbau und Tests.
Nichts hier installiert, startet oder schreibt ausserhalb der zurueckgegebenen Bytes.
"""
import struct

from checkpoint_humans_adapter import Code

SITE = 0x991237                     # 991150, Regeltyp 1: CALL 98D300(lokale ID, out24)
NATIVE_GETTER = 0x98D300            # thiscall, ret 8: kopiert den (letzten) Satz mit der ID nach out
PREDICATE = 0x991150
SECTION_NAMES = (b'.cptry', b'.cptryd')
PRESUMED, HAD_DATA, NATIVE = 0, 4, 8
STATS_SIZE = 0x10
SUGGESTED_CODE = '2'                # alle Codes vergeben; '2' ist schon der Client-Checkpoint-Schalter
HOST_SECTIONS = (b'.ac26tm', b'.ac26td')   # Experiment-Bau: Leerraum des '2'-Paars (altcode26_cooptmr_own_record)
HOST_CODE_OFFSET, HOST_STATS_OFFSET = 0x80, 0x10

# Client-Globals (gleich wie .teamcp v2 / race_team_finish_scope)
NET_CONTEXT, STORY_CONTEXT, PLAYERS = 0x2888F7C, 0x28824E8, 0x2888F78
INFINITY_BITS = 0x7F800000

# Nativer Kontext in 991150, gegen den gepatcht wird (in R2 dbf5aa0b, 0.7.14 56dfa7c9 und 0.7.17 5507e4f9 gleich)
ANCHORS = (
    (0x991220, bytes.fromhex('0f57c98d4c241851558bc8')),                          # xorps xmm1; lea ecx,out; push; push ebp; mov ecx,eax
    (0x99122B, bytes.fromhex('f30f114c2424f30f114c2430')),                       # out+4 = 0, out+10 = 0
    (0x99123C, bytes.fromhex('f30f1044241c0f2fc1761b')),                          # out+4 > 0 ?
    (0x991247, bytes.fromhex('f30f104424280f2ec19ff6c4447b0c')),                  # out+10 != 0 ?
    (0x99371E, bytes.fromhex('e82ddaffff84c074bb')),                              # GameplayComplete -> 991150 -> sonst Fail
)


def call_bytes(site, target):
    return b'\xe8' + struct.pack('<i', target - site - 5)


def make_code(base, stats):
    """Ersatz fuer 98D300 an 991237 (thiscall: ECX = Checkpoint-Entity, [esp+4] ID, [esp+8] out; ret 8)."""
    from team_finish_dynamic_adapter import PLAYER_VTABLE
    c = Code(base)

    def absolute(op, value):
        c.emit(op)
        c.data += struct.pack('<I', value)

    c.emit('ff742408ff742408')                  # push out; push id (ECX = this bleibt)
    c.branch('e8', NATIVE_GETTER)               # nativ fuellen
    c.emit('9c60')                              # [esp+28] ID, [esp+2C] out
    # Story-LAN (wie .teamcp v2): Netz-Kontext, Story-Challenge gesetzt, 2..4 Menschen, Aufrufer ist Mensch
    absolute('a1', NET_CONTEXT); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('80780800'); c.branch('0f85', 'native')
    c.emit('83b8a400000003'); c.branch('0f85', 'native')
    absolute('a1', STORY_CONTEXT); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('8b401085c0'); c.branch('0f84', 'native')
    c.emit('8b48f00b48f40b48f80b48fc'); c.branch('0f84', 'native')
    absolute('a1', PLAYERS); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('8b780883ff02'); c.branch('0f82', 'native')
    c.emit('83ff40'); c.branch('0f87', 'native')
    c.emit('8bb0c000000085f6'); c.branch('0f84', 'native')
    c.emit('31c931db')
    c.label('roster')
    c.emit('8b048e85c0'); c.branch('0f84', 'roster_next')
    c.emit('8138'); c.data += struct.pack('<I', PLAYER_VTABLE); c.branch('0f85', 'native')
    c.emit('398834030000'); c.branch('0f85', 'native')
    c.emit('80b86002000001'); c.branch('0f84', 'roster_next')
    c.emit('80b86002000000'); c.branch('0f85', 'native')
    c.emit('4383fb04'); c.branch('0f87', 'native')
    c.label('roster_next'); c.emit('4139f9'); c.branch('0f82', 'roster')
    c.emit('83fb02'); c.branch('0f82', 'native')
    c.emit('8b4424283bc7'); c.branch('0f83', 'native')         # ID < Spielerzahl
    c.emit('8b148685d2'); c.branch('0f84', 'native')
    c.emit('80ba6002000000'); c.branch('0f85', 'native')       # Aufrufer ist Mensch
    # eigener Satz: Zielzeit schon da?
    c.emit('8b5c242c')                                          # ebx = out
    c.emit('8b4310a9ffffff7f'); c.branch('0f85', 'had_data')   # out+10 != +-0: Ghost-Bit 0x10 ist angekommen
    c.emit('8b430485c0'); c.branch('0f8e', 'native')           # Konto <= 0 (oder kein Satz: 991150 setzt +4 = 0)
    c.emit('3d'); c.data += struct.pack('<I', INFINITY_BITS); c.branch('0f83', 'native')
    c.emit('894310')                                            # out+10 := Konto (Marker, nur != 0 wird gelesen)
    absolute('f0ff05', stats + PRESUMED); c.branch('e9', 'out')
    c.label('had_data')
    absolute('f0ff05', stats + HAD_DATA); c.branch('e9', 'out')
    c.label('native')
    absolute('f0ff05', stats + NATIVE)
    c.label('out')
    c.emit('619dc20800')                                        # popad; popfd; ret 8
    return c.finish()


def check_anchors(raw):
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    for at, expected in ANCHORS:
        if pe.read(at, len(expected)) != expected:
            raise ValueError('991150/9933F0 changed at %x' % at)
    if pe.read(SITE, 5) != call_bytes(SITE, NATIVE_GETTER):
        raise ValueError('991237 is not the native CALL 98D300')
    return pe


def patch_client(raw):
    """Fuer Tests/Einzelbau: haengt .cptry/.cptryd an und biegt CALL 991237 auf den Ersatz. Schreibt nichts.
    Rueckgabe (bytes, info): info['getter'] = An-Ziel, info['off'] = 98D300 (Aus-Ziel fuer einen Schalter-Wrapper)."""
    from pe_adapter import append_adapter
    from pe_image_readonly import PE32
    check_anchors(raw)
    pe = PE32(bytes(raw))
    if any(s['name'] in tuple(n.decode() for n in SECTION_NAMES) for s in pe.sections):
        raise ValueError('Client already carries .cptry')
    layout = {}

    def factory(code, stats):
        layout.update(getter=code, stats=stats)
        return make_code(code, stats)

    patched, info, _, _ = append_adapter(bytes(raw), factory, *SECTION_NAMES)
    patched = bytearray(patched)
    pe_off = struct.unpack_from('<I', patched, 0x3C)[0]                   # Datenabschnitt: VirtualSize 8 -> 0x10
    table = pe_off + 24 + struct.unpack_from('<H', patched, pe_off + 20)[0]
    for i in range(struct.unpack_from('<H', patched, pe_off + 6)[0]):
        if patched[table + 40 * i:table + 40 * i + 8] == SECTION_NAMES[1].ljust(8, b'\0'):
            struct.pack_into('<I', patched, table + 40 * i + 8, STATS_SIZE)
    off = PE32(bytes(patched)).offset(SITE, 5)
    patched[off:off + 5] = call_bytes(SITE, layout['getter'])
    info.update(layout, off=NATIVE_GETTER, site=hex(SITE), suggested_code=SUGGESTED_CODE, gameplay_verified=False)
    return bytes(patched), info


def _section_headers(data):
    pe_off = struct.unpack_from('<I', data, 0x3C)[0]
    count, opt = struct.unpack_from('<H', data, pe_off + 6)[0], struct.unpack_from('<H', data, pe_off + 20)[0]
    base = struct.unpack_from('<I', data, pe_off + 24 + 28)[0]
    table = pe_off + 24 + opt
    out = {}
    for i in range(count):
        h = table + 40 * i
        vs, rva, rs, rp = struct.unpack_from('<IIII', data, h + 8)
        out[bytes(data[h:h + 8]).rstrip(b'\0')] = dict(header=h, vs=vs, va=base + rva, rs=rs, rp=rp)
    return out


def patch_in_ac26(raw):
    """Experiment-Bau (kein neuer Abschnittskopf): Ersatz in den Leerraum von .ac26tm/.ac26td, CALL 991237 -> Ersatz.
    Verweigert (ValueError), wenn die Anker fehlen, das Paar fehlt, der Leerraum nicht nur int3/Null enthaelt oder der
    Ersatz nicht in die vorhandenen Rohdaten passt. Rueckgabe (bytes, info) wie patch_client."""
    pe = check_anchors(raw)
    out = bytearray(raw)
    sec = _section_headers(out)
    code_sec, data_sec = (sec.get(n) for n in HOST_SECTIONS)
    if not code_sec or not data_sec:
        raise ValueError('.ac26tm/.ac26td missing (build code 2 first)')
    if any(n in sec for n in SECTION_NAMES):
        raise ValueError('Client already carries .cptry')
    getter, stats = code_sec['va'] + HOST_CODE_OFFSET, data_sec['va'] + HOST_STATS_OFFSET
    body = make_code(getter, stats)
    end, stats_end = HOST_CODE_OFFSET + len(body), HOST_STATS_OFFSET + STATS_SIZE
    if code_sec['vs'] > HOST_CODE_OFFSET or end > code_sec['rs']:
        raise ValueError('.ac26tm has no room at +%X (vs %X, raw %X, need %X)' % (HOST_CODE_OFFSET, code_sec['vs'],
                                                                               code_sec['rs'], end))
    if data_sec['vs'] > HOST_STATS_OFFSET or stats_end > data_sec['rs']:
        raise ValueError('.ac26td has no room at +%X' % HOST_STATS_OFFSET)
    gap = bytes(out[code_sec['rp'] + code_sec['vs']:code_sec['rp'] + code_sec['rs']])
    if gap.strip(b'\xcc') and gap.strip(b'\0'):
        raise ValueError('.ac26tm slack is not int3/zero fill')
    if any(out[data_sec['rp'] + data_sec['vs']:data_sec['rp'] + data_sec['rs']]):
        raise ValueError('.ac26td slack is not zero')
    at = code_sec['rp'] + HOST_CODE_OFFSET
    out[at:at + len(body)] = body
    struct.pack_into('<I', out, code_sec['header'] + 8, end)
    struct.pack_into('<I', out, data_sec['header'] + 8, stats_end)
    off = pe.offset(SITE, 5)
    out[off:off + 5] = call_bytes(SITE, getter)
    info = dict(getter=getter, stats=stats, off=NATIVE_GETTER, site=hex(SITE), suggested_code=SUGGESTED_CODE,
                placement='.ac26tm+%X / .ac26td+%X' % (HOST_CODE_OFFSET, HOST_STATS_OFFSET), gameplay_verified=False)
    return bytes(out), info
