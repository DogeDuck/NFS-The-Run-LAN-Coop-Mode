"""Checkpoint-Rennen (Regeltyp 1) im Koop sauber beenden (Claude 26.11.2026, offline, NICHT installiert, kein Paket).

Befund (CHECKPOINT-KOOP-2026-11-26.md): R2 7738be35, 0.7.14 d6c61db3 und 0.7.15-EXPERIMENT f12c099d tragen Codex'
.coopchk schon (13E734D/13E7388 alle Menschen im Init, 13DBAA2/13DBAFE Team-Zeit), byte-gleich mit
checkpoint_humans_adapter / checkpoint_team_timer_adapter. Jeder Mensch hat also einen eigenen 24-Byte-Satz
(+0 ID, +4 Zeitkonto, +8 Checkpoints, +C, +10 Zielzeit, +14 letzter Bonus). Es fehlen zwei Dinge:

 1. Ausloeser: der erste Mensch im Ziel beendet das Rennen fuer alle. Gleiche Kette wie L (.teamfin): CALL 13CC31E ->
    .cpfin (GUID-Tabelle der 6 Checkpoint-Rennen; Treffer -> ForceEndRace 13CA160, sonst JMP auf das bisherige Ziel
    des CALL, also L-Wrapper/.teamfin/.racefin/nativ 13CA2F0). Code aus race_team_finish_scope.make_server_code.
 2. Zeitkonto beim Zieleintrag: finishRacer 13E8300 liest an 13E835A das EIGENE Konto [esi+4]. Wer nur dank der
    Team-Zeitanzeige noch faehrt, hat dort <= 0 -> Zwangsende gibt +10 = 0, und die Ziel-Nachricht (Bit 0x10, sendet
    +4 roh, 13DBBE3) zeigt dem Client +4 <= 0 -> 991150 wertet Verlust. Fix: ist das eigene Konto <= 0, uebernimmt
    der Satz das groesste positive Konto eines Mitspielers, der schon im Ziel ist (+10 > 0) oder mindestens so viele
    Checkpoints hat (+8 >= eigenes +8). Sonst nativ (kein erfundener Wert, keine Zeit ohne Team-Zeit).
    Dann setzt 13E8300 nativ +10 = Rennzeit, Platz 1, OnPlayerFinished -> State 7, und der Client des Mitspielers
    wertet mit echtem 991150 Sieg (out+4 > 0, out+10 != 0), ohne Client-Patch.

Beides haengt an EINEM Schalter, Code 1 (26.11. frueh verdrahtet: experiment_switches, nach L). Optionaler Client-Getter .teamcp v2 (Buchstabe D) unten:
wie der Entwurf in race_team_finish_scope, aber nur Saetze mit +4 > 0 UND +10 > 0 (der Entwurf nimmt bei
Team-Zeit den eigenen Satz mit +10 = 0 und verliert).
Nichts hier installiert, startet oder schreibt ausserhalb der zurueckgegebenen Bytes.
"""
import base64
import hashlib
import json
import struct
import uuid
from pathlib import Path

from checkpoint_humans_adapter import Code, story_guard
import checkpoint_humans_adapter as humans
import checkpoint_team_timer_adapter as timer

ROOT = Path(__file__).resolve().parent
ORIGINAL_SERVER = ROOT / 'backups/NFSTR_Server.exe.headless-original'          # 198c0d47, ohne Koop-Patches
INSTALLED_SERVER = Path(r'X:\EA Games\Need for Speed The Run\Need for Speed The Run\NFSTR_Server.exe')
# 'exp' is the experiment WITHOUT code 1 (f12c099d, C v1, L): since the rebuild 26.11. early the current experiment
# outputs/experiment-0.7.15 already carries .cpfin (experiment_switches wires code 1 after L), so the module tests
# patch the superseded build f12c099d instead.
PACKAGE_DIFFS = {'0714': ROOT / 'outputs/handback-0.7.14/TheRun-Coop-v0.7.14-HANDBACK-CANDIDATE/patches/server.json',
                 'exp': ROOT / 'outputs/superseded/experiment-0.7.15-f12c099d-20261126/TheRun-Coop-v0.7.15-EXPERIMENT/patches/server.json'}
HASHES = {'orig': '198c0d47', 'r2': '7738be35', '0714': 'd6c61db3', 'exp': 'f12c099d'}

GUIDS = {'2.1': '82005267-fb28-45e0-a4cc-d339d92e745e', '2.3B': '7d23b109-e687-43db-bd4b-460c96a4d3db',
         '4.1': '48b37ac0-34f5-4ea6-8461-9890325a5099', '6.22': '0658c585-caf5-4719-a3b1-43ad3265b39f',
         '9.22': '386db773-e445-4667-8999-84e88f53a078', '12.32': '08db30ef-5035-44a7-89ec-d0207d2e5fcd'}

TRIGGER_SITE = 0x13CC31E            # CALL in RaceManager.onRacerStateChanged (race_first_human_finish.SITE)
NATIVE_ALL_HUMANS = 0x13CA2F0       # nativer CALL-Zielort
FORCE_END_RACE = 0x13CA160
BANK_SITE, BANK_RESUME = 0x13E835A, 0x13E835F
BANK_ORIGINAL = bytes.fromhex('f30f104e04')                 # movss xmm1,[esi+4] (einziger Eingang: Fallthrough 13E8354)
FINISH_ANCHORS = ((0x13E8350, bytes.fromhex('8b063bc30f85cd000000')),      # Satz-ID == id
                  (0x13E835F, bytes.fromhex('0f2fc87707807c246800')),      # comiss; ja; cmp forced
                  (0x13E837F, bytes.fromhex('f30f114610')),                # +10 = xmm0
                  (0x13E8437, bytes.fromhex('6a108d8f88000000')))          # Bit 0x10 (sendet +4,+8,+10)
CODE_SECTION, DATA_SECTION = b'.cpfin', b'.cpfind'
BANK_OFFSET = 0x200                 # Bank-Stub im Code-Abschnitt
# Zaehler (.cpfind): +0 Ausloeser ForceEndRace, +4 Ausloeser nativ (race_first_human_finish.FORCED/NATIVE),
# +8 Konto uebernommen, +C Konto nativ
INHERITED, BANK_NATIVE = 8, 0xC
MAX_RECORD_BYTES = 64 * 24


# ---------------------------------------------------------------- Server-Images (nur lesen)
def rebuild(diff_path, original=None):
    """Paket-Server aus headless-original + patches/server.json (Changes + Append), Hash wird geprueft."""
    d = json.loads(Path(diff_path).read_text(encoding='utf-8-sig'))
    raw = bytearray(original if original is not None else ORIGINAL_SERVER.read_bytes())
    if hashlib.sha256(raw).hexdigest() != d['OriginalSha256'].lower():
        raise ValueError('Unexpected original server')
    for c in d.get('Changes', ()):
        before, after, at = base64.b64decode(c['Before']), base64.b64decode(c['After']), c['Offset']
        if raw[at:at + len(before)] != before:
            raise ValueError('Diff does not match at %x' % at)
        raw[at:at + len(after)] = after
    raw += base64.b64decode(d.get('Append', ''))
    if len(raw) != d['PatchedLength'] or hashlib.sha256(raw).hexdigest() != d['PatchedSha256'].lower():
        raise ValueError('Rebuilt server hash mismatch')
    return bytes(raw)


def server_images():
    """{'orig','r2','0714','exp'} soweit vorhanden. R2 nur, wenn der installierte Server wirklich 7738be35 ist."""
    out = {}
    if ORIGINAL_SERVER.is_file():
        out['orig'] = ORIGINAL_SERVER.read_bytes()
    if INSTALLED_SERVER.is_file():
        raw = INSTALLED_SERVER.read_bytes()
        if hashlib.sha256(raw).hexdigest().startswith(HASHES['r2']):
            out['r2'] = raw
    for name, path in PACKAGE_DIFFS.items():
        if path.is_file() and 'orig' in out:
            out[name] = rebuild(path, out['orig'])
    return out


def coopchk_state(raw):
    """Prueft, ob Codex' vier Hooks auf .coopchk zeigen und die Slots byte-gleich mit den heutigen Modulen sind."""
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    sec = [s for s in pe.sections if s['name'] == '.coopchk']
    sites = [(humans.PREDICATE_SITE, humans.ORIGINAL_PREDICATE, humans.make_predicate),
             (humans.CONTINUE_SITE, humans.ORIGINAL_CONTINUE, humans.make_continue)] + [
                (s, timer.ORIGINAL, lambda a, s=s: timer.make_code(a, s)) for s in timer.SITES]
    if not sec:
        native = all(pe.read(site, len(orig)) == orig for site, orig, _ in sites)
        return dict(installed=False, native=native)
    base = pe.base + sec[0]['rva']
    slots = []
    for i, (site, orig, factory) in enumerate(sites):
        slot = base + 0x200 * i
        hook = b'\xe9' + struct.pack('<i', slot - site - 5) + b'\x90' * (len(orig) - 5)
        code = factory(slot)
        slots.append(pe.read(site, len(orig)) == hook and pe.read(slot, len(code)) == code)
    return dict(installed=True, base=base, slots=slots, identical=all(slots))


# ---------------------------------------------------------------- Server: Zeitkonto an 13E835A
def make_bank_code(base, stats):
    """jmp-Ziel fuer 13E835A. ESI = gefundener Satz, EDI = ServerCheckpointRaceEntity. Register/Flags unveraendert."""
    c = Code(base)

    def absolute(op, value):
        c.emit(op)
        c.data += struct.pack('<I', value)

    c.emit('9c60')
    story_guard(c, 'native')
    c.emit('8b460485c0'); c.branch('0f8f', 'native')            # eigenes Konto > 0: nativ
    c.emit('8b8fb80000008b97bc00000039d1'); c.branch('0f83', 'native')
    c.emit('89d029c83d'); c.data += struct.pack('<I', MAX_RECORD_BYTES); c.branch('0f87', 'native')
    c.emit('31db')                                              # ebx = bestes Konto (Ganzzahlbild, 0 = keins)
    c.label('loop')
    c.emit('39d1'); c.branch('0f83', 'done')
    c.emit('39f1'); c.branch('0f84', 'next')                    # nicht der eigene Satz
    c.emit('8b410485c0'); c.branch('0f8e', 'next')              # Mitspieler-Konto > 0 ...
    c.emit('3d0000807f'); c.branch('0f83', 'next')              # ... und endlich
    c.emit('8b691085ed'); c.branch('0f8e', 'cp')                # im Ziel (+10 > 0, endlich) ...
    c.emit('81fd0000807f'); c.branch('0f82', 'qualify')
    c.label('cp')
    c.emit('8b69083b6e08'); c.branch('0f8c', 'next')            # ... oder mindestens so weit (+8 >= eigenes +8)
    c.label('qualify')
    c.emit('39d8'); c.branch('0f8e', 'next')
    c.emit('89c3')
    c.label('next')
    c.emit('83c118'); c.branch('e9', 'loop')
    c.label('done')
    c.emit('85db'); c.branch('0f84', 'native')
    c.emit('895e04'); absolute('f0ff05', stats + INHERITED); c.branch('e9', 'out')
    c.label('native')
    absolute('f0ff05', stats + BANK_NATIVE)
    c.label('out')
    c.emit('619d')
    c.data += BANK_ORIGINAL
    c.branch('e9', BANK_RESUME)
    return c.finish()


def bank_replay(base):
    """Aus-Pfad fuer einen Schalter-Wrapper: die verdraengte Instruktion und zurueck."""
    c = Code(base)
    c.data += BANK_ORIGINAL
    c.branch('e9', BANK_RESUME)
    return c.finish()


def make_trigger_code(base, stats, fallback):
    import race_team_finish_scope as scope
    return scope.make_server_code(base, stats, tuple(GUIDS.values()), fallback=fallback)


def patch_server(raw):
    """Haengt .cpfin/.cpfind an, biegt CALL 13CC31E und 13E835A um. Verlangt .coopchk (alle Menschen registriert).
    Rueckgabe: (bytes, info) mit den Aus-Zielen fuer einen Schalter-Wrapper. Schreibt nichts."""
    from pe_adapter import append_adapter
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    state = coopchk_state(raw)
    if not (state['installed'] and state['identical']):
        raise ValueError('Server needs Codex .coopchk (all humans registered) first')
    if any(s['name'] in (CODE_SECTION.decode(), DATA_SECTION.decode()) for s in pe.sections):
        raise ValueError('Server already carries .cpfin')
    if pe.read(BANK_SITE, len(BANK_ORIGINAL)) != BANK_ORIGINAL:
        raise ValueError('13E835A is not native')
    for at, expected in FINISH_ANCHORS:
        if pe.read(at, len(expected)) != expected:
            raise ValueError('Checkpoint finishRacer changed at %x' % at)
    call = pe.read(TRIGGER_SITE, 5)
    if call[0] != 0xE8:
        raise ValueError('13CC31E is not a CALL')
    previous = TRIGGER_SITE + 5 + struct.unpack('<i', call[1:])[0]
    layout = {}

    def factory(code, stats):
        layout.update(code=code, stats=stats)
        trig = make_trigger_code(code, stats, previous)
        if len(trig) > BANK_OFFSET:
            raise ValueError('Trigger code too large')
        return trig + b'\xcc' * (BANK_OFFSET - len(trig)) + make_bank_code(code + BANK_OFFSET, stats)

    patched, info, _, _ = append_adapter(bytes(raw), factory, CODE_SECTION, DATA_SECTION)
    # Datenabschnitt: VirtualSize 8 -> 16 (vier Zaehler)
    pe_off = struct.unpack_from('<I', patched, 0x3C)[0]
    count = struct.unpack_from('<H', patched, pe_off + 6)[0]
    table = pe_off + 24 + struct.unpack_from('<H', patched, pe_off + 20)[0]
    for i in range(count):
        if patched[table + 40 * i:table + 40 * i + 8] == DATA_SECTION.ljust(8, b'\0'):
            struct.pack_into('<I', patched, table + 40 * i + 8, 0x10)
    new = PE32(bytes(patched))
    off = new.offset(TRIGGER_SITE, 5)
    patched[off:off + 5] = b'\xe8' + struct.pack('<i', layout['code'] - TRIGGER_SITE - 5)
    off = new.offset(BANK_SITE, 5)
    patched[off:off + 5] = b'\xe9' + struct.pack('<i', layout['code'] + BANK_OFFSET - BANK_SITE - 5)
    info.update(trigger=layout['code'], bank=layout['code'] + BANK_OFFSET, stats=layout['stats'],
                trigger_off_target=previous, bank_off=bank_replay.__name__, guids=dict(GUIDS),
                sites=dict(trigger=hex(TRIGGER_SITE), bank=hex(BANK_SITE)), gameplay_verified=False)
    return bytes(patched), info


# ---------------------------------------------------------------- Client: .teamcp v2 (optional, Buchstabe D)
def make_checkpoint_team_getter_v2(base, stats):
    """Wie race_team_finish_scope.make_checkpoint_team_getter, aber ein Satz zaehlt nur mit +4 > 0 UND +10 > 0
    (beides endlich). Mit Codex' Team-Zeit hat jeder Satz am Client +4 > 0; der Entwurf nahm dann den ersten
    Menschen-Satz, oft den eigenen mit +10 = 0, und lieferte Verlust."""
    from team_finish_dynamic_adapter import PLAYER_VTABLE
    from race_team_finish_scope import CHECKPOINT_GETTER
    c = Code(base)

    def absolute(op, value):
        c.emit(op)
        c.data += struct.pack('<I', value)

    c.emit('9c60')
    absolute('a1', 0x2888F7C); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('80780800'); c.branch('0f85', 'native')
    c.emit('83b8a400000003'); c.branch('0f85', 'native')
    absolute('a1', 0x28824E8); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('8b401085c0'); c.branch('0f84', 'native')
    c.emit('8b48f00b48f40b48f80b48fc'); c.branch('0f84', 'native')
    absolute('a1', 0x2888F78); c.emit('85c0'); c.branch('0f84', 'native')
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
    c.emit('8b4424283bc7'); c.branch('0f83', 'native')
    c.emit('8b148685d2'); c.branch('0f84', 'native')
    c.emit('80ba6002000000'); c.branch('0f85', 'native')
    c.emit('89f589fb8b4c24188bb18c0000008bb99000000039f7'); c.branch('0f86', 'native')
    c.emit('85f6'); c.branch('0f84', 'native')
    c.emit('89f82bc63d80040000'); c.branch('0f87', 'native')
    c.emit('31d2b918000000f7f185d2'); c.branch('0f85', 'native')
    c.label('record')
    c.emit('8b0639d8'); c.branch('0f83', 'record_next')
    c.emit('8b54850085d2'); c.branch('0f84', 'record_next')
    c.emit('80ba6002000000'); c.branch('0f85', 'record_next')
    c.emit('8b560485d2'); c.branch('0f8e', 'record_next')                 # +4 > 0
    c.emit('81fa0000807f'); c.branch('0f8d', 'record_next')
    c.emit('8b561085d2'); c.branch('0f8e', 'record_next')                 # NEU: +10 > 0 (im Ziel)
    c.emit('81fa0000807f'); c.branch('0f8d', 'record_next')
    c.emit('89442428'); absolute('f0ff05', stats); c.branch('e9', 'native')
    c.label('record_next'); c.emit('83c6183bf7'); c.branch('0f82', 'record')
    c.label('native'); c.emit('619d'); c.branch('e9', CHECKPOINT_GETTER)
    return c.finish()


def patch_client_checkpoint_v2(raw):
    """Vorschlag Buchstabe D: .teamcp/.teamcps mit v2-Getter, CALL 991237 umgebogen. Schreibt nichts."""
    from pe_adapter import append_adapter
    from pe_image_readonly import PE32
    from race_team_finish_scope import CHECKPOINT_SITE, CHECKPOINT_GETTER
    pe = PE32(bytes(raw))
    if pe.read(CHECKPOINT_SITE, 5) != b'\xe8' + struct.pack('<i', CHECKPOINT_GETTER - CHECKPOINT_SITE - 5):
        raise ValueError('991237 is not the native CALL 98D300')
    layout = {}

    def factory(code, stats):
        layout.update(code=code, stats=stats)
        return make_checkpoint_team_getter_v2(code, stats)

    patched, info, _, _ = append_adapter(bytes(raw), factory, b'.teamcp', b'.teamcps')
    off = PE32(bytes(patched)).offset(CHECKPOINT_SITE, 5)
    patched[off:off + 5] = b'\xe8' + struct.pack('<i', layout['code'] - CHECKPOINT_SITE - 5)
    info.update(layout, site=hex(CHECKPOINT_SITE), gameplay_verified=False)
    return bytes(patched), info


def guid_bytes():
    return [uuid.UUID(g).bytes_le for g in GUIDS.values()]
