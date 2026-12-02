"""SERVER: in-fiction car select (1.3, 3.53, 11.C, 12.C) continues only after EVERY human confirmed (Claude 26.11.2026).

Report: AUTOWAHL-STAGE-ENDE-2026-11-26.md. Offline candidate, not live-tested, not in a package.

Native [C][Emu] (test_autowahl_carselect): prefab `infictioncarselectinternal`, each client: OK -> SelectVehicle ->
89E5E0(key, 1) sends 0x849766F5 (server 13EBE80 writes the spawn car [player+[2731FE4]+E0]) -> Fade -> OnDone ->
client challenge event 0x37C439D6 -> ClientChallengeChangeFromState(IntroNIS = 3). Server 13E7060 (jump table
13E724C, from-state 3 -> 13E7116): the FIRST report of any client calls 13E1110(4) = Active for all. The other human
is pulled along with his selection still open, never sends his car and keeps the old one.

Fix: the 7 bytes at 13E7116 (`mov ecx,[ebx-0C]; mov byte [ebx+0E],1`) become `jmp stub; nop; nop`.
Registers there: ebx = entity+20, edi = entity, message = [esp+2C].
  MODE bit 0 clear, entity state [edi+24] != 3, no story context (VT 25B6D50), current challenge ([ctx+10],
  GUID at -10h) not one of CHALLENGES                                  -> native (original 7 bytes, jmp 13E711D)
  sender: connection [msg+28] -> 12F2210 -> player (as Codex' .racemil); roster [[28A3220]+78..7C], human iff
  [p+260] == 0, 2..4 humans; anything unclear (no sender, sender not a human, 1 or >4 humans) -> native
  bit of the sender's roster index ORed into MASK (epoch = entity, challenge, human count)
  MASK == all humans  -> MASK = 0, native (13E1110(4), Active for all)
  otherwise           -> jmp 13E716B (native epilogue `pop edi; pop esi; pop ebx; add esp,1C; ret 4`): ignored
Effect: the first who confirms waits (screen stays faded) until the last human confirmed; then Active as natively.
A late report after the release meets state 4 -> native ignore, same as before. Each human's own 0x849766F5 is sent
before his report, so every human drives his own car in the next challenge.
Known limits [S]: no timeout (the server re-evaluates only on a report). A human who never presses OK, or who drops
out while the other waits, leaves the waiting one in the faded garage -> letter switches back to native. The server
EventSync 0a4e4b71 (removes the 5 garage cars) still fires at the FIRST OnDone; it sits behind the shared 12A3AC0
chain (.racemil/.racemile) and is only proposed, not changed here.
Counters (.csgd): MODE, CALLS, NATIVE, WAITING, RELEASED, NO_SENDER, SINGLE, TOO_MANY, EPOCHS, MASK, ENTITY, CHAL,
HUMANS, HITS per row. Experiment letter proposal: C (alternatives D, L) -> MODE = 0.
Teil 2 (26.11., AUTOWAHL-STAGE-ENDE-2026-11-26.md "Teil 2"): default departure=True. Reported humans are kept as player
pointers (.csgd+50, 4 slots, pruned to the CURRENT roster on every report), the epoch is entity + challenge only, and a
report releases as soon as every current human has reported: a human who left no longer blocks, a human who joined must
report too. New counter SHRINK (+38, human count fell inside a round); ACC (+3C) is scratch. Every native release of a
matched row (release, SINGLE, NO_SENDER, TOO_MANY) clears MASK and the slots. A report of a human who is already in a
slot starts a NEW visit (natively one OnDone per visit; REVIEW-2026-11-26.md finding 3): slots cleared, REVISIT (+68).
GetTickCount (IAT 2A8B8E4) stamps START_TICK (+60, round start) and LAST_TICK (+64, last report), diagnostics and the
base for a deadline; no age rule (an age discard would turn a slow but valid confirmation into a hang). .csgd grows to
0x70 (v1: 0x60). Still no timeout: the server re-evaluates
only on a report; there is no periodic path in the ServerChallenge entity (vtable 25B8428: only the event handler
13E8EE0 and base methods). departure=False reproduces the stub of the experiment 26.11. (f12c099d, V1_SHA256).
"""
import struct
import uuid
from checkpoint_humans_adapter import Code, story_guard
from pe_image_readonly import PE32

SITE = 0x13E7116
SITE_BYTES = bytes.fromhex('8b4bf4c6430e01')       # mov ecx,[ebx-0C] ; mov byte [ebx+0E],1
BEFORE = bytes.fromhex('c20400')                    # 13E7113: ret 4 (end of the state-2 case)
AFTER = bytes.fromhex('80796a00')                   # 13E711D: cmp byte [ecx+6A],0
RESUME, HOLD = 0x13E711D, 0x13E716B
JUMP_TABLE, CASE_INTRO = 0x13E724C, 0x13E7116
PEER_PLAYER, PLAYERS = 0x12F2210, 0x28A3220
CODE_SECTION, DATA_SECTION = b'.csg', b'.csgd'
MSG_ON_STACK = 0x2C + 0x24                          # [esp+2C] at the site, +pushfd +pushad
U = uuid.UUID
CHALLENGES = (
    ('1.3', U('33e8af68-b937-4c2e-a7c6-00586810e87e')),
    ('3.53', U('9d4860fd-d95f-4251-b098-7bb1f19907ab')),
    ('11.C', U('bc474dc3-39e0-45eb-8cb5-98ca886845c5')),
    ('12.C', U('af8b0a23-4abf-4483-8ba5-e5fde0c67250')),
)
(MODE, CALLS, NATIVE, WAITING, RELEASED, NO_SENDER, SINGLE, TOO_MANY, EPOCHS, MASK, ENTITY, CHAL, HUMANS,
 BIT, SHRINK, ACC) = range(0, 64, 4)
HITS = 0x40
REPORTED = 0x50                                     # departure variant: player pointer of each reported human (4 slots)
SLOTS = 4
START_TICK, LAST_TICK, REVISIT, NOW = range(0x60, 0x70, 4)   # departure variant: GetTickCount of round start / last report
GETTICK_IAT = 0x2A8B8E4                             # server KERNEL32!GetTickCount (LAN, 0.7.14, experiment)
STATS_SIZE = 0x70
STATS_SIZE_V1 = 0x60                                # .csgd of the experiment 26.11. (f12c099d)
MODE_ON = 1
V1_SHA256 = '64864e8f4b89bd45108e98650b0f248a8eb2bd792a829f7f3b935b9960a6f95e'   # make_code(2C00000, 2C10000, departure=False)


def stats_init(mode=MODE_ON, size=STATS_SIZE):
    return struct.pack('<I', mode) + bytes(size - 4)


def make_code(base, stats, rows=CHALLENGES, departure=True):
    """departure=False: the stub of the experiment build 26.11. (server f12c099d), bytes pinned by V1_SHA256.
    departure=True (Teil 2, 26.11.): reported humans are kept as player pointers, the epoch no longer restarts when the
    human count changes, and a report releases as soon as every CURRENT human has reported (a human who left no longer
    blocks; a human who joined must report too)."""
    c = Code(base)

    def absolute(op, value):
        c.emit(op)
        c.data += struct.pack('<I', value)

    c.emit('9c60')                                             # pushfd; pushad
    absolute('ff05', stats + CALLS)
    absolute('f605', stats + MODE); c.emit('01'); c.branch('0f84', 'native')
    c.emit('837f2403'); c.branch('0f85', 'native')             # entity still in IntroNIS
    story_guard(c, 'native')                                   # eax = ServerStoryModeContext
    c.emit('8b481085c9'); c.branch('0f84', 'native')           # ecx = current challenge asset
    for i, (_label, guid) in enumerate(rows):
        nxt = 'row%d' % (i + 1)
        for k, word in enumerate(struct.unpack('<4I', guid.bytes_le)):
            c.emit('8179%02x' % (0xF0 + 4 * k)); c.data += struct.pack('<I', word)
            c.branch('0f85', nxt)
        absolute('ff05', stats + HITS + 4 * i)
        c.branch('e9', 'matched')
        c.label(nxt)
    c.branch('e9', 'native')
    c.label('matched')
    c.emit('89cd')                                             # ebp = challenge (callee-saved)
    c.emit('8b4424%02x' % MSG_ON_STACK)                        # eax = message
    c.emit('8b482885c9'); c.branch('0f84', 'no_sender')        # ecx = sender connection
    c.branch('e8', PEER_PLAYER)
    c.emit('85c0'); c.branch('0f84', 'no_sender')
    c.emit('89c2')                                             # edx = sender player
    absolute('a1', PLAYERS); c.emit('85c0'); c.branch('0f84', 'no_sender')
    c.emit('8b70788b587c85f6'); c.branch('0f84', 'no_sender')  # esi = begin, ebx = end
    c.emit('39f3'); c.branch('0f82', 'no_sender')              # end < begin
    c.emit('89d829f03d00010000'); c.branch('0f87', 'no_sender')
    c.emit('a803'); c.branch('0f85', 'no_sender')
    if departure:
        _tail_departure(c, stats, absolute)
        return c.finish()
    absolute('c705', stats + BIT); c.data += struct.pack('<I', 0)
    c.emit('31c9')                                             # ecx = humans seen
    c.label('loop')
    c.emit('39de'); c.branch('0f83', 'roster_done')
    c.emit('8b0683c60485c0'); c.branch('0f84', 'loop')
    c.emit('80b86002000000'); c.branch('0f85', 'loop')         # racer / AI
    c.emit('83f904'); c.branch('0f83', 'too_many')
    c.emit('39d0'); c.branch('0f85', 'not_sender')
    c.emit('b801000000d3e0'); absolute('a3', stats + BIT)      # BIT = 1 << index
    c.label('not_sender')
    c.emit('41'); c.branch('e9', 'loop')
    c.label('roster_done')
    c.emit('83f902'); c.branch('0f82', 'single')
    absolute('a1', stats + BIT); c.emit('85c0'); c.branch('0f84', 'no_sender')
    absolute('393d', stats + ENTITY); c.branch('0f85', 'epoch')
    absolute('392d', stats + CHAL); c.branch('0f85', 'epoch')
    absolute('390d', stats + HUMANS); c.branch('0f84', 'same')
    c.label('epoch')
    absolute('893d', stats + ENTITY); absolute('892d', stats + CHAL)
    absolute('c705', stats + MASK); c.data += struct.pack('<I', 0)
    absolute('ff05', stats + EPOCHS)
    c.label('same')
    absolute('890d', stats + HUMANS)
    absolute('0905', stats + MASK)                             # MASK |= BIT
    c.emit('b801000000d3e048')                                 # eax = (1 << humans) - 1
    absolute('8b15', stats + MASK); c.emit('21c239c2'); c.branch('0f84', 'release')
    absolute('ff05', stats + WAITING)
    c.emit('619d'); c.branch('e9', HOLD)
    c.label('release')
    absolute('c705', stats + MASK); c.data += struct.pack('<I', 0)
    absolute('ff05', stats + RELEASED); c.branch('e9', 'run')
    c.label('too_many'); absolute('ff05', stats + TOO_MANY); c.branch('e9', 'run')
    c.label('single'); absolute('ff05', stats + SINGLE); c.branch('e9', 'run')
    c.label('no_sender'); absolute('ff05', stats + NO_SENDER); c.branch('e9', 'run')
    c.label('native'); absolute('ff05', stats + NATIVE)
    c.label('run')
    c.emit('619d')
    c.data += SITE_BYTES
    c.branch('e9', RESUME)
    return c.finish()


def _tail_departure(c, stats, absolute):
    """Roster walk with esi = begin, ebx = end, edx = sender, edi = entity, ebp = challenge (inside pushfd/pushad)."""
    def zero(off):
        absolute('c705', stats + off); c.data += struct.pack('<I', 0)

    def clear_reported():
        for k in range(SLOTS): zero(REPORTED + 4 * k)
    c.emit('52'); absolute('ff15', GETTICK_IAT); c.emit('5a')  # NOW = GetTickCount() (edx = sender kept)
    absolute('a3', stats + NOW)
    absolute('393d', stats + ENTITY); c.branch('0f85', 'epoch')        # epoch = entity + challenge only
    absolute('392d', stats + CHAL); c.branch('0f84', 'same')
    c.label('epoch')
    absolute('893d', stats + ENTITY); absolute('892d', stats + CHAL)
    zero(MASK); zero(HUMANS); clear_reported()
    absolute('ff05', stats + EPOCHS)
    absolute('a1', stats + NOW); absolute('a3', stats + START_TICK)
    c.branch('e9', 'fresh')
    c.label('same')
    for k in range(SLOTS):                                     # sender already reported: one OnDone per visit, so
        absolute('3b15', stats + REPORTED + 4 * k); c.branch('0f84', 'revisit')   # this is a NEW visit (review 26.11.)
    c.branch('e9', 'fresh')
    c.label('revisit')
    zero(MASK); clear_reported()
    absolute('ff05', stats + REVISIT)
    absolute('a1', stats + NOW); absolute('a3', stats + START_TICK)
    c.label('fresh')
    zero(BIT); zero(ACC)
    c.emit('83ec10' + '31c0' + '890424' + '89442404' + '89442408' + '8944240c')   # 4 new slots on the stack
    c.emit('31c9')                                             # ecx = humans seen
    c.label('loop')
    c.emit('39de'); c.branch('0f83', 'roster_done')
    c.emit('8b0683c60485c0'); c.branch('0f84', 'loop')
    c.emit('80b86002000000'); c.branch('0f85', 'loop')         # racer / AI
    c.emit('83f904'); c.branch('0f83', 'too_many')
    c.emit('39d0'); c.branch('0f85', 'not_sender')
    c.emit('50b801000000d3e0'); absolute('a3', stats + BIT); c.emit('58')    # BIT = 1 << index
    c.branch('e9', 'mark')
    c.label('not_sender')
    for k in range(SLOTS):
        absolute('3b05', stats + REPORTED + 4 * k); c.branch('0f84', 'mark')
    c.branch('e9', 'next')
    c.label('mark')
    c.emit('89048c')                                           # new slot [esp + 4*index] = player
    c.emit('50b801000000d3e0'); absolute('0905', stats + ACC); c.emit('58')  # ACC |= 1 << index
    c.label('next')
    c.emit('41'); c.branch('e9', 'loop')
    c.label('roster_done')
    c.emit('83f902'); c.branch('0f82', 'single_pop')
    absolute('a1', stats + BIT); c.emit('85c0'); c.branch('0f84', 'no_sender_pop')
    absolute('3b0d', stats + HUMANS); c.branch('0f83', 'no_shrink')
    absolute('ff05', stats + SHRINK)                           # a human left while the others waited
    c.label('no_shrink')
    absolute('a1', stats + NOW); absolute('a3', stats + LAST_TICK)
    absolute('890d', stats + HUMANS)
    for k in range(SLOTS):                                     # REPORTED = reported CURRENT humans (pruned)
        c.emit('8b4424%02x' % (4 * k)); absolute('a3', stats + REPORTED + 4 * k)
    c.emit('83c410')
    absolute('a1', stats + ACC); absolute('a3', stats + MASK)
    c.emit('b801000000d3e048')                                 # eax = (1 << humans) - 1
    absolute('8b15', stats + MASK); c.emit('21c239c2'); c.branch('0f84', 'release')
    absolute('ff05', stats + WAITING)
    c.emit('619d'); c.branch('e9', HOLD)
    c.label('too_many'); c.emit('83c410'); absolute('ff05', stats + TOO_MANY); c.branch('e9', 'clear_run')
    c.label('single_pop'); c.emit('83c410'); absolute('ff05', stats + SINGLE); c.branch('e9', 'clear_run')
    c.label('no_sender_pop'); c.emit('83c410')
    c.label('no_sender'); absolute('ff05', stats + NO_SENDER); c.branch('e9', 'clear_run')
    c.label('release'); absolute('ff05', stats + RELEASED)
    c.label('clear_run'); zero(MASK); clear_reported()         # every native release of a row starts the next round empty
    c.branch('e9', 'run')
    c.label('native'); absolute('ff05', stats + NATIVE)
    c.label('run')
    c.emit('619d')
    c.data += SITE_BYTES
    c.branch('e9', RESUME)


def site_patch(stub):
    return b'\xe9' + struct.pack('<i', stub - SITE - 5) + b'\x90\x90'


def check(raw):
    """'native' | 'patched' (jmp into .csg) | raises on unknown bytes."""
    pe = PE32(raw)
    if pe.read(SITE - 3, 3) != BEFORE or pe.read(RESUME, 4) != AFTER:
        raise ValueError('13E7116 is not the IntroNIS case of ServerChallenge 13E7060')
    if struct.unpack('<I', pe.read(JUMP_TABLE + 4, 4))[0] != CASE_INTRO:
        raise ValueError('jump table 13E724C[1] is not 13E7116')
    code = pe.read(SITE, 7)
    if code == SITE_BYTES:
        return 'native'
    if code[0] == 0xE9 and code[5:] == b'\x90\x90':
        target = SITE + 5 + struct.unpack('<i', code[1:5])[0]
        names = [s['name'] for s in pe.sections
                 if pe.base + s['rva'] <= target < pe.base + s['rva'] + max(s['size'], s['virtual_size'])]
        if names == [CODE_SECTION.decode()]:
            return 'patched'
    raise ValueError('unexpected bytes at 13E7116: ' + code.hex())


def patch_server(raw, mode=MODE_ON, departure=True):
    """raw (bytes) -> (new image, info). Only on native bytes (LAN original, R2, 0.7.14, experiment 0.7.15).
    departure=False rebuilds the stub of the experiment 26.11. (f12c099d); the default is the departure variant."""
    from patch_cutscene_ai import append_sections
    if check(raw) != 'native':
        raise ValueError('13E7116 already patched')

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000, departure=departure)
    size = STATS_SIZE if departure else STATS_SIZE_V1
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode, size), CODE_SECTION, DATA_SECTION)
    out = bytearray(out)
    at = PE32(bytes(out)).offset(SITE, 7)
    out[at:at + 7] = site_patch(code_va)
    return bytes(out), {'site': hex(SITE), 'code': hex(code_va), 'stats': hex(data_va),
                        'rows': [(label, str(g)) for label, g in CHALLENGES], 'departure': departure}
