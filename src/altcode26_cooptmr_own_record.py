"""Altcode-Review 26.11.2026 (Claude, offline, NUR Experiment): Codex' Shared-Timer-HUD `.cooptmr` nur ohne eigenen Satz.

Befund (ALTCODE-2026-11-26.md, Punkt 1):
  Client-Schleife 98CF90..98D097 laeuft ueber die Checkpoint-Saetze [ent+8C..90] (Stride 0x18, +0 ID, +4 Zeit).
  Nativ: nur der Satz mit der lokalen Spieler-ID zaehlt herunter und wird ins HUD geschrieben (98D064 -> E79CA0 ->
  VT+F4 -> 8FBF00(Zeit)). Codex' `.cooptmr` (98CF9C, R2/0.7.14/Experiment bytegleich) schickt zusaetzlich den Satz mit
  **ID 0** ins HUD ("Spieler 0 = Host"), ohne ihn herunterzuzaehlen. Das stammt aus der Zeit mit nur EINEM Satz.
  Seit `.coopchk` (in allen ausgelieferten Servern) hat jeder Mensch einen eigenen Satz. Auf jedem Client mit
  lokaler ID != 0 schreibt die Schleife dann ZWEI Werte pro Frame ins HUD; der letzte gewinnt. Steht der Satz 0 hinter
  dem eigenen, zeigt das HUD den fremden, lokal eingefrorenen Wert (aendert sich nur mit Servernachrichten).
  Ausserdem ist ID 0 nicht immer der HOST (Gaeste verbinden zuerst: HOST-ID 1, SPIELER-3-4-2026-11-25.md).

Fix (eine Stelle, dieselbe wie `.cooptmr`): Einsprung mit den Flags von `cmp [esi],eax` (eax = lokale ID).
  * eigener Satz (ZF)            -> 98CFA2 nativ (wie bisher);
  * fremder Satz, eigener Satz existiert in [ent+8C..90] -> 98D08E (nativer Skip, wie das Original-Spiel);
  * kein eigener Satz            -> `cmp [esi],eax` neu, weiter in Codex' `.cooptmr` (genau das alte Verhalten).
  Register: nur ECX/EDX kurz gesichert und zurueckgeholt; EAX/EBX/ESI/EDI/EBP/ESP unveraendert. Flags am Ende sind
  nur auf dem Weg in `.cooptmr` relevant und dort neu gesetzt. Keine Schreibzugriffe ausser den zwei Zaehlern.

Abschaltcode-Vorschlag: Ziffer '2' (Client). Aus = altes Ziel `.cooptmr` (aus dem JMP an 98CF9C gelesen).
"""
import struct

from checkpoint_humans_adapter import Code
from pe_adapter import append_adapter

SITE, CONTINUE, SKIP, HUD = 0x98CF9C, 0x98CFA2, 0x98D08E, 0x98D064
LIST_BEGIN, LIST_END, STRIDE = 0x8C, 0x90, 0x18
OWN_SKIPS, NO_OWN = 0, 4                     # Zaehler in der Datenseite
STATS_SIZE = 8
SUGGESTED_CODE = '2'
SECTION_NAMES = (b'.ac26tm', b'.ac26td')


def _rel(target, at):
    return struct.pack('<i', target - at)


def old_adapter(raw):
    """Ziel des ausgelieferten JMP an 98CF9C (Codex' `.cooptmr`), Kopf geprueft."""
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    site = pe.read(SITE, 6)
    if site[0] != 0xE9 or site[5] != 0x90:
        raise ValueError('98CF9C ist kein JMP+NOP (nicht R2/0.7.14/Experiment oder schon gepatcht)')
    target = SITE + 5 + struct.unpack('<i', site[1:5])[0]
    head = pe.read(target, 15)
    want = b'\x0f\x84' + _rel(CONTINUE, target + 6) + b'\x83\x3e\x00' + b'\x0f\x85' + _rel(SKIP, target + 15)
    if head != want:
        raise ValueError('Ziel von 98CF9C ist nicht Codex\' .cooptmr (Kopf abweichend)')
    return target


def make_code(base, stats, old):
    c = Code(base)
    c.branch('0f84', CONTINUE)                      # eigener Satz: nativ (Flags von cmp [esi],eax)
    c.emit('5251')                                  # push edx; push ecx
    c.emit('8b8b' + struct.pack('<I', LIST_BEGIN).hex())   # ecx = [ent+8C]
    c.emit('8b93' + struct.pack('<I', LIST_END).hex())     # edx = [ent+90]
    c.label('scan')
    c.emit('39d1'); c.branch('0f83', 'none')        # cmp ecx,edx; jae none
    c.emit('3901'); c.branch('0f84', 'own')         # cmp [ecx],eax; je own
    c.emit('83c1' + bytes([STRIDE]).hex()); c.branch('e9', 'scan')
    c.label('own')
    c.emit('595a')                                  # pop ecx; pop edx
    c.emit('ff05'); c.data += struct.pack('<I', stats + OWN_SKIPS)
    c.branch('e9', SKIP)                            # fremder Satz, eigener existiert: wie das Original-Spiel
    c.label('none')
    c.emit('595a')
    c.emit('ff05'); c.data += struct.pack('<I', stats + NO_OWN)
    c.emit('3906')                                  # cmp [esi],eax: Flags fuer den Kopf von .cooptmr
    c.branch('e9', old)
    return c.finish()


def patch_client(raw):
    """Nur fuer Tests/Einzelbau: neue Sections, 98CF9C -> Fix. Liefert (bytes, info). Experiment: siehe Bericht."""
    old = old_adapter(raw)
    holder = {}

    def factory(address, counter):
        holder['code'] = make_code(address, counter, old)
        return holder['code']

    data, layout, code, _ = append_adapter(bytes(raw), factory, *SECTION_NAMES)
    from pe_image_readonly import PE32
    off = PE32(bytes(data)).offset(SITE, 6)
    data[off:off + 6] = b'\xe9' + _rel(layout['adapter'], SITE + 5) + b'\x90'
    return bytes(data), dict(on=layout['adapter'], off=old, stats=layout['counter'], size=len(code))
