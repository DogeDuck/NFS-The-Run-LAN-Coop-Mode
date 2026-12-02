"""Experiment-Kandidat (Altcode-Review Runde 2, 26.11.2026, Claude, offline): Eliminator-START-Filter am Client.

Befund (ALTCODE-RUNDE2-2026-11-26.md, Abschnitt 1): Codex' Client-Guard `.btlphg` (990A50) verwirft jeden START
(D71335B4, Zustand 0) fuer eine Gegner-ID, die in derselben Generation schon einmal kam. Die Generation endet nur mit
der RESET-Meldung 5B645B2B (Server 13DB700, Ereignis 10FBDD33) oder einem neuen Controller/Challenge-Zeiger.
Codex' Server-Guard `.svbphg` leert seinen Satz dagegen auch bei Activate (DEAA09DC, 13E2DD0) je Quelle. Ein
Retry (RestartChallenge) laesst Controller und Challenge-Zeiger gleich. Sendet der Server nach einem Activate den
START erneut (Server-Guard: neu, gewollt), verwirft ihn der Client: alter Gegner und alte Restzeit bleiben stehen.

Kandidat (ersetzt die Entscheidung von `.btlphg`, gleiche Stelle 990A50):
- verwerfen nur den echten Live-Fehlerfall 08.11.: START Zustand 0 fuer den Gegner, gegen den gerade laeuft
  ([this+1C] = Gegner-ID, [this+0C] = Restzeit > [23DD828] = 0.0, also genau der Fall, in dem nativ 98C640/98C830
  den laufenden Gegner wertet);
- alles andere nativ (relozierte 6 Byte `push ecx; push esi; mov esi,ecx; xor edx,edx`, weiter 990A56).
Doppelte STARTs derselben Quelle filtert bereits der Server-Guard (`.svbphg`) vor dem Broadcast; der Client braucht
die Gegner-Historie dafuer nicht.
Register, Flags, XMM0 und Stack bleiben unveraendert (XMM0 wird gesichert). Zaehler: +0 verworfen, +4 START
durchgelassen, +8 Aufrufe.
"""
import struct
from checkpoint_humans_adapter import Code
from coop_hud_adapter import guard as lan_story_guard

SITE, RESUME = 0x990A50, 0x990A56
SITE_BYTES = bytes.fromhex('51568bf133d2')
START_MESSAGE, RESET_MESSAGE = 0xD71335B4, 0x5B645B2B
ZERO_F = 0x23DD828                     # native Schwelle (0.0f), comiss in 990AD3
DROPPED, PASSED, CALLS = 0, 4, 8
STATS_SIZE = 12


def absolute(c, op, address):
    c.emit(op); c.data += struct.pack('<I', address)


def old_target(raw_or_pe):
    """Ziel des ausgelieferten `jmp .btlphg` an 990A50 (R2/0.7.14/Experiment gleich)."""
    from pe_image_readonly import PE32
    pe = raw_or_pe if isinstance(raw_or_pe, PE32) else PE32(bytes(raw_or_pe))
    b = pe.read(SITE, 6)
    if b[0] != 0xE9 or b[5] != 0x90:
        raise ValueError('990A50 is not the shipped jmp .btlphg')
    return SITE + 5 + struct.unpack('<i', b[1:5])[0]


def make_code(base, stats):
    c = Code(base)
    c.emit('9c60')                                   # pushfd; pushad (ECX = this, Komponente battle+8C)
    absolute(c, 'ff05', stats + CALLS)
    c.emit('80799800'); c.branch('0f84', 'native')   # nativer Inaktiv-Pfad zuerst (vor Paketzugriff)
    c.emit('8b7c2428')                               # EDI = Paket (urspr. [esp+4])
    c.emit('817f08'); c.data += struct.pack('<I', START_MESSAGE); c.branch('0f85', 'native')
    c.emit('837f4400'); c.branch('0f85', 'native')   # nur START Zustand 0
    lan_story_guard(c)                               # verbundene LAN-Story (liest nur EAX)
    c.emit('8b473c3b411c'); c.branch('0f85', 'pass')  # Gegner-ID != laufender Gegner -> nativ
    c.emit('83ec10f30f7f0424')                       # XMM0 sichern (movdqu [esp],xmm0)
    c.emit('f30f10410c'); absolute(c, '0f2f05', ZERO_F)   # movss xmm0,[ecx+0C]; comiss xmm0,[0.0]
    c.emit('f30f6f04248d642410')                     # movdqu xmm0,[esp]; lea esp,[esp+10] (Flags bleiben)
    c.branch('0f86', 'pass')                         # Restzeit <= 0: kein laufender Kampf -> nativ
    absolute(c, 'ff05', stats + DROPPED)
    c.emit('619dc20400')                             # genau der RET-4-Vertrag von 990A50
    c.label('pass')
    absolute(c, 'ff05', stats + PASSED)
    c.label('native')
    c.emit('619d'); c.data += SITE_BYTES; c.branch('e9', RESUME)
    return c.finish()
