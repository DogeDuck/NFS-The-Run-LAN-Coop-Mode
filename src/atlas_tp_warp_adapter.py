"""SERVER: no section-start warp for one human after a co-op retry in 11.4 and 13.4 (Claude 25.11.2026, offline).

Atlas finding 6 (MISSIONS-ATLAS-KAMPAGNE.md), report ATLAS-TELEPORTS-SPERREN-2026-11-25.md section 2.

Data [D] (mrally2 XML): each of these sublevels holds one SimpleAreaTrigger (ATPlayers, RunOnce) on the race road a
short way after the start, wired OnEnter -> TeleportEntity 0x1253BF6D (NetworkedClientAndServer), target = the
start of that section, SnapToRoad, 35-50 m/s. The teleports have no outgoing connections.
  11.4 sm_11_4_sec1_b  trigger e18a373a (3671, 69, -834)  -> 0dc260f8 (2850, 64, -1415)   ~CP1
  11.4 sm_11_4_sec2    trigger 80ec96c7 (3672, 69, -834)  -> a2a46040 (2885, 64, -1404)   CP1 respawn point
  11.4 sm_11_4_sec3    trigger 9e30f520 (3672, ?, -833)   -> 1a881876 (1799, ?, -1717)
  11.4 sm_11_4_sec4    trigger 9dce88bd (3672, 69, -833)  -> 6f632e68 (886, 64, -2408)    CP3/CP4 respawn point
       (11.4 start/CP0 respawn point (3838, 69, -831) facing -x: the triggers sit ~166 m after it.)
  13.4 sm_13_4_sec5    trigger 2b818816 (-119, 185, 246)  -> 3553dd80 (1412, 185, -476)  ~1.7 km ahead, before CP4,
       next to the sec5 StreamIn trigger 578de658 (1388, 186, -477); the trigger sits ~400 m after the CP0 point.
  The section sublevels are streamed in by (not RunOnce) server triggers along the road and streamed out only by
  later road triggers; nothing streams them out on a challenge restart. So the warp fires only when a section is
  still loaded while someone is at the start: the restart-from-section design of these two long events.
Code [C]: ServerTeleportEntity onEvent 13E3E00 (VT 25B7CC0 +0C) -> 13E29F0(event): player event only, player =
  [[event+18]]-8, speed from the data binding, CALL 13E0130(this, player, 0, speed) at 13E2A5C (`ret 0C`). The server
  teleports exactly the player of the event = the human who entered the trigger. The client entity (8D7030) only
  queues that player's id and fires its output when the teleport message arrives (8D5E30); it moves nothing.
Co-op problem [S]: every wreck is a full mission retry in 0.7.13/0.7.14 (.rstmode -> .retrypr -> .coopfx). After a
  retry with a section still loaded the FIRST human over the start line is warped 1-2 km ahead into the section,
  the RunOnce trigger is spent and every other human stays at the start. (Rare second case: a partner still before
  the line when the leader has streamed a section in gets warped forward, a catch-up jump.)
Fix: CALL 13E0130 at 13E2A5C -> CALL stub (sections .wrp/.wrpd). Stub (registers, flags, stack unchanged on the
  native path): MODE bit 1, ServerStoryModeContext [28E5C80] (VT 25B6D50), current challenge [ctx+10] != 0, teleport
  data GUID ([[this+14]-10h]) is a row and the challenge GUID ([C-10h]) is the row's challenge -> `ret 0C` (no warp,
  SKIPPED+1, row counter +1); otherwise -> jmp 13E0130 (native, NATIVE+1). Only these five teleports in these two
  challenges; every other teleport (checkpoint respawns, AI actor placements, race start grid with .rstele) native.
Result: after a co-op retry all humans start together from the start (the user's wish: "Retry: das ganze Level
  startet fuer alle neu"); a late partner gets no catch-up jump (F6 'Zum Partner' remains). Not live-tested, not in
  the package. MODE 0 = native (counts only). Experiment letter proposal: W.
Streaming after a retry (review 25.11. finding 11 'N', assessed offline, no code change):
  * RunOnce events: the section that is still loaded keeps its spent RunOnce triggers in BOTH cases - natively the
    first human is warped to its start and drives through it with the same spent triggers. Sections before it were
    streamed out (later road triggers) and stream in again along the road (StreamIn triggers are not RunOnce), so
    their entities are re-created and their RunOnce triggers fire again. N therefore adds no missing event; it only
    changes where the humans are (all at the start instead of one 1-2 km ahead).
  * Streaming budget: new is that the earlier sections stream in again while the stale later section stays loaded
    until the road trigger behind it unloads it, i.e. one section more than the normal sliding window while the
    earlier part is re-driven. Its StreamIn trigger fires again when reached (already loaded, no-op). Whether one
    extra section fits the level heap cannot be shown offline (no budget data); natively the same sections are
    loaded at the warp target, so the peak differs by at most the re-streamed earlier section.
  * Live check (11.4 retry after SEC2/SEC3, 13.4 retry after sec5 loaded): pop-in / missing geometry, hitches or a
    crash while re-driving the first kilometres; counters SKIPPED/HITS show that N acted. If it fails: letter N off
    (native warp, partner via F6 'Zum Partner') - a server-side StreamOut of the stale section at retry would be
    the real fix, not built.
"""
import struct
import uuid
from checkpoint_humans_adapter import Code, story_guard
from pe_image_readonly import PE32

SITE, NATIVE = 0x13E2A5C, 0x13E0130
ONEVENT, HANDLER, VTABLE_SLOT = 0x13E3E00, 0x13E29F0, 0x25B7CCC     # VT 25B7CC0 +0C
EV_TELEPORT = 0x1253BF6D
BEFORE = bytes.fromhex('51d91c246a00578bce')       # push ecx; fstp [esp]; push 0; push edi; mov ecx,esi
AFTER = bytes.fromhex('5f5e83c40cc20400')          # pop edi; pop esi; add esp,0C; ret 4
CODE_SECTION, DATA_SECTION = b'.wrp', b'.wrpd'
U = uuid.UUID
CHALLENGES = {
    '11.4': U('4553fe47-5cde-4b92-94ff-b7b9612a6631'),
    '13.4': U('2d707c7e-7383-4558-a927-631457df7960'),
}
# (label, teleport entity data GUID, trigger, sublevel partition, target)
ROWS = (
    ('11.4', U('0dc260f8-5365-4c42-9cd4-b9165af14055'), 'e18a373a', 'sm_11_4_sec1_b/layer0_sm_11_4_sec1_b_logic',
     (2849.9, 64.1, -1415.0)),
    ('11.4', U('a2a46040-a906-4bbd-bffe-ad2476a27aba'), '80ec96c7', 'sm_11_4_sec2/layer0_sm_11_4_sec2_logic',
     (2885.0, 63.9, -1403.8)),
    ('11.4', U('1a881876-3ff6-45eb-892d-cfb1611a802b'), '9e30f520', 'sm_11_4_sec3/layer0_sm_11_4_sec3_logic',
     (1798.9, None, -1717.4)),
    ('11.4', U('6f632e68-dc4f-4896-9f1f-6356e95482bc'), '9dce88bd', 'sm_11_4_sec4/layer0_sm_11_4_sec4_logic',
     (886.3, 64.2, -2408.3)),
    ('13.4', U('3553dd80-9a44-4c0f-bda4-a9ed6fd60703'), '2b818816', 'sm_13_4_sec5/layer0_sm_13_4_sec5_cops',
     (1412.0, 185.4, -476.5)),
)
# stats layout (RW)
MODE, NATIVE_CALLS, SKIPPED, WRONG_CHAL = 0, 4, 8, 0xC
HITS = 0x20
STATS_SIZE = 0x40
MODE_ON = 1


def stats_init(mode=MODE_ON):
    return struct.pack('<I', mode) + bytes(STATS_SIZE - 4)


def make_code(base, stats, rows=None):
    rows = ROWS if rows is None else rows
    c = Code(base)

    def absolute(op, value):
        c.emit(op)
        c.data += struct.pack('<I', value)

    c.emit('9c60')                                             # pushfd; pushad (ecx = teleport entity)
    absolute('f605', stats + MODE); c.emit('01'); c.branch('0f84', 'native')
    c.emit('8b511485d2'); c.branch('0f84', 'native')           # edx = [this+14] entity data
    story_guard(c, 'native')                                   # eax = ServerStoryModeContext (VT 25B6D50)
    c.emit('8b481085c9'); c.branch('0f84', 'native')           # ecx = current challenge
    for i, (label, guid, _t, _p, _target) in enumerate(rows):
        nxt = 'next%d' % i
        for k, word in enumerate(struct.unpack('<4I', guid.bytes_le)):
            c.emit('817a%02x' % (0xF0 + 4 * k)); c.data += struct.pack('<I', word)   # cmp [edx-10+4k], teleport
            c.branch('0f85', nxt)
        for k, word in enumerate(struct.unpack('<4I', CHALLENGES[label].bytes_le)):
            c.emit('8179%02x' % (0xF0 + 4 * k)); c.data += struct.pack('<I', word)   # cmp [ecx-10+4k], challenge
            c.branch('0f85', 'wrong')
        absolute('ff05', stats + HITS + 4 * i)
        absolute('ff05', stats + SKIPPED)
        c.emit('619dc20c00')                                   # popad; popfd; ret 0C (no warp)
        c.label(nxt)
    c.branch('e9', 'native')
    c.label('wrong')
    absolute('ff05', stats + WRONG_CHAL)
    c.label('native')
    absolute('ff05', stats + NATIVE_CALLS)
    c.emit('619d'); c.branch('e9', NATIVE)                     # popad; popfd; jmp 13E0130 (args untouched)
    return c.finish()


def call_bytes(site, target):
    return b'\xe8' + struct.pack('<i', target - site - 5)


def check(raw):
    """'native' | 'patched' (CALL into .wrp) | raises on unknown bytes."""
    pe = PE32(raw)
    if pe.read(SITE - len(BEFORE), len(BEFORE)) != BEFORE or pe.read(SITE + 5, len(AFTER)) != AFTER:
        raise ValueError('13E2A5C is not the teleport call of ServerTeleportEntity 13E29F0')
    if struct.unpack('<I', pe.read(VTABLE_SLOT, 4))[0] != ONEVENT:
        raise ValueError('VT 25B7CC0 +0C is not 13E3E00')
    code = pe.read(SITE, 5)
    if code == call_bytes(SITE, NATIVE):
        return 'native'
    if code[0] == 0xE8:
        target = SITE + 5 + struct.unpack('<i', code[1:])[0]
        names = [s['name'] for s in pe.sections
                 if pe.base + s['rva'] <= target < pe.base + s['rva'] + max(s['size'], s['virtual_size'])]
        if names == [CODE_SECTION.decode()]:
            return 'patched'
    raise ValueError('unexpected bytes at 13E2A5C: ' + code.hex())


def patch_server(raw, mode=MODE_ON):
    """raw (bytes) -> (new image, info). Only on the native call (R2, 0.7.14, LAN original)."""
    from patch_cutscene_ai import append_sections
    if check(raw) != 'native':
        raise ValueError('13E2A5C already patched')

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode), CODE_SECTION, DATA_SECTION)
    out = bytearray(out)
    at = PE32(bytes(out)).offset(SITE, 5)
    out[at:at + 5] = call_bytes(SITE, code_va)
    return bytes(out), {'site': hex(SITE), 'code': hex(code_va), 'stats': hex(data_va),
                        'rows': [(r[0], str(r[1])) for r in ROWS]}
