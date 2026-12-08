"""CLIENT candidate 'Teil 7 von Code 7' (Claude 08.12.2026, OFFLINE ONLY, not wired, not built, not live-tested):
13.41 - intro_catchup's snapback check never survives a pause menu. PAUSE-NACHHOLEN-1341-2026-12-08.md.

Problem ([C] 5507e4f9 = v0.7.17-TEST, [L] 02.12. Lauf 1, [Emu] test_pause1341_guard_adapter.BaseBuild):
  intro_catchup (.handbk+800) arms a snapback check after each own teleport (RETRY_ARMED, RETRY_SLOT, RETRY_TICK): RETRY_MS
  later it re-teleports behind the scene car in RETRY_SLOT if the own car is >= MIN_MOVE_M (40 m) away from it - no behind
  test - and it 'waits while a scene / input lock lasts' (scene_branch at 2BA1A59). The pause menu writes the minimap byte
  0 every frame, so a pause is a 'scene' there; unlike the scene end (SAW_PAUSE, 'pause phases never teleport', 17.11.)
  the snapback path has no pause rule and no age limit. Opened within RETRY_MS after a catch-up (the solo test pauses the
  GAST right after the race intro: 02.12. 18:21:01 catch-up, 18:21:02 pause), the check waits for the whole pause. In the
  13.41 tunnel phase S2 of code 7 answers 'no scene' at all three reads, so the stale check fires at the FIRST masked read,
  i.e. at the entry of the leader: intro_catchup teleports the paused car behind the car in RETRY_SLOT (02.12. 18:23:06),
  and 7, which only sees 'intro_catchup teleported since the phase start' (TELEPORTS != TP0), counts ABORTS and never
  checks this car again in that phase (live 18:23:16 'released 1, aborts 1', no 7 teleport). If that stale teleport does
  not hold (server snapback) or RETRY_SLOT is not the leader (3-4 players), or the paused car itself leads (it is moved
  BACK behind RETRY_SLOT), the tunnel catch-up is lost or wrong. Without the tunnel the stale check fires when the pause
  closes, wherever the cars are (>= 40 m: teleport behind RETRY_SLOT).
  The rest of 7 has no pause dependency ([C], [L] 02.12. 18:29:10, 05.12. 14:09:16 and 14:14:23: paused follower caught up).

Fix (each client, own car only, LAN story challenge 13.41 only, i.e. inside S2's gate):
  at every state-machine read 2BA1BFA (once per intro_catchup frame) where intro_catchup's snapback check is armed
  (RETRY_ARMED == 1) while the pause menu is open (.pausest ACTIVE, the same flag intro_catchup's SAW_PAUSE uses), the check
  is void: RETRY_ARMED = 0 (dec), STALE + 1. intro_catchup's own rule extended to its snapback path; nothing else changes.
  The snapback check runs before the state machine in the frame, so a pause seen at 2BA1BFA disarms it before any later
  frame - before the tunnel phase or the pause end could let it fire. A check armed and due while no pause is open is
  untouched (also in the tunnel phase: then 7's TP0 abort is as before).
  Switches as Part 5/6: code 7 (S2 off) and 9 (ols_check off) switch it off, and so does Part 5 MODE OFF.

Implementation: no new site, no new section. The 30-byte check sits in ols_check (Part 5) right after its 'inc O_CALLS',
behind ols_check's own filters (2BA1BFA read, not code 9, MODE not OFF). S2 grows by 30 bytes (0x1F57 -> 0x1F75), so the
switch routine copy moves from INIT_OFFSET 0x1F70 to 0x1F78; .t41cu 0x1FF2 -> 0x1FFA (CODE_SPAN 0x2000 kept, .t41cud does
not move). Own fields .t41cud +740..+77F (DATA_SIZE 0x740 -> 0x780, same page, raw 0x800 already there): STALE (+740),
MAGIC 'T41G' (+77C). patch_client() takes a client that carries EXACTLY the current tunnel1341_catchup_adapter block
(5507e4f9) and rewrites .t41cu / the .t41cud tail in place. For the next rebuild the better place is
tunnel1341_catchup_adapter._ols itself (the five lines in _guard_bytes, INIT_OFFSET 0x1F78, DATA_SIZE 0x780), see the doc.
The build here re-runs tunnel1341_catchup_adapter.s2 with _ols wrapped for the duration of the call (module unchanged).
"""
import struct
from contextlib import contextmanager

import fix_switches as fs
import intro_catchup_adapter as intro
import tunnel1341_catchup_adapter as tc
from pe_image_readonly import PE32

INIT_OFFSET = 0x1F78                       # tc: 0x1F70 (S2 + 30 bytes)
G_BASE = tc.DATA_SIZE                      # 0x740: own fields behind Part 6
G_STALE, G_MAGIC = G_BASE + 0x00, G_BASE + 0x3C
DATA_SIZE = G_BASE + 0x40                  # 0x780
MAGIC = b'T41G'
PAUSE_ACTIVE = intro.PAUSE_DATA + intro.PAUSE_ACTIVE        # .pausest ACTIVE (pause_ai_adapter), read by intro_catchup too
RETRY_ARMED = tc.INTRO_DATA + intro.RETRY_ARMED
GUARD_LEN = 30
assert DATA_SIZE <= 0x800 and tc.DATA_SIZE == 0x740 and tc.INIT_OFFSET == 0x1F70


def _guard_bytes(data):
    """cmp [RETRY_ARMED],1 / jne end / cmp [PAUSE_ACTIVE],0 / je end / dec [RETRY_ARMED] / inc [STALE] / end:"""
    p = lambda a: struct.pack('<I', a)
    out = (b'\x83\x3d' + p(RETRY_ARMED) + b'\x01' + b'\x75\x15'
           + b'\x83\x3d' + p(PAUSE_ACTIVE) + b'\x00' + b'\x74\x0c'
           + b'\xff\x0d' + p(RETRY_ARMED)
           + b'\xff\x05' + p(data + G_STALE))
    assert len(out) == GUARD_LEN
    return out


@contextmanager
def _guarded_ols(data):
    """tc._ols with the guard right after its single 'inc O_CALLS' (restored afterwards)."""
    orig = tc._ols
    seen = []

    def ols(c, x):
        def inc(off):
            type(c).inc(c, off)
            if off == tc.O_CALLS:
                seen.append(len(c.data)); c.data += _guard_bytes(data)
        c.inc = inc
        try:
            orig(c, x)
        finally:
            del c.inc
        if len(seen) != 1: raise ValueError('ols_check: expected exactly one inc O_CALLS, got %d' % len(seen))
    tc._ols = ols
    try:
        yield seen
    finally:
        tc._ols = orig


def block(code, data):
    """.t41cu of 7 with the guard: tc.block() layout, S2 from tc.s2 with the guard in ols_check, INIT at INIT_OFFSET."""
    with _guarded_ols(data):
        a, b = tc.s1(code + tc.S1_OFFSET, data), tc.s2(code + tc.S2_OFFSET, data, code + INIT_OFFSET)
    if len(a) > tc.S2_OFFSET - tc.S1_OFFSET or len(b) > INIT_OFFSET - tc.S2_OFFSET: raise ValueError('stub overlap')
    out = a + b'\xcc' * (tc.S2_OFFSET - len(a)) + b
    out += b'\xcc' * (INIT_OFFSET - len(out))
    out += fs.init_code(code + INIT_OFFSET, data, bits=tc.BITS, ready_last=True)
    if len(out) > tc.CODE_SPAN: raise ValueError('.t41cu exceeds its 0x2000 span (.t41cud would move)')
    return out


def guard_site(code, data):
    """VA of the guard inside the guarded block (for tests and probes)."""
    with _guarded_ols(data) as seen:
        tc.s2(code + tc.S2_OFFSET, data, code + INIT_OFFSET)
    return code + tc.S2_OFFSET + seen[0]


def data_tail():
    """.t41cud +740..+77F at start."""
    raw = bytearray(DATA_SIZE - G_BASE)
    raw[G_MAGIC - G_BASE:G_MAGIC - G_BASE + 4] = MAGIC
    return bytes(raw)


def _sections(raw):
    pe = struct.unpack_from('<I', raw, 0x3C)[0]; opt = pe + 24
    count, opt_size = struct.unpack_from('<H', raw, pe + 6)[0], struct.unpack_from('<H', raw, pe + 20)[0]
    base = struct.unpack_from('<I', raw, opt + 28)[0]
    out = {}
    for i in range(count):
        h = opt + opt_size + 40 * i
        vs, rva, size, rawp = struct.unpack_from('<4I', raw, h + 8)
        out[bytes(raw[h:h + 8]).rstrip(b'\0')] = dict(header=h, vs=vs, va=base + rva, size=size, raw=rawp)
    return out


def _seven_sites(pe, code):
    """The four sites of 7 point at this .t41cu, and intro_catchup is the shipped one (with or without skip_151 of
    06.12.: tc.check() predates skip_151 and refuses 5507e4f9, so the intro code is compared here directly)."""
    if pe.read(tc.SITE, len(tc.site_patch(code))) != tc.site_patch(code): raise ValueError('901617 does not jump to S1')
    for s in tc.INTRO_SITES:
        if pe.read(s, 6) != tc.intro_patch(s, code): raise ValueError('%X does not call S2' % s)
    for skip in (False, True):
        expected = intro.make_code(tc.INTRO_CODE, tc.INTRO_DATA, tc.HANDBK, skip_151=skip)
        got = bytearray(pe.read(tc.INTRO_CODE, len(expected)))
        for s in tc.INTRO_SITES: got[s - tc.INTRO_CODE:s - tc.INTRO_CODE + 6] = tc.INTRO_READ
        if bytes(got) == expected: return skip
    raise ValueError('intro_catchup code at 2BA1800 changed')


def check(raw):
    """'native' (current 7 without the guard) / 'patched'; raises on anything else (no 7, another 7 version)."""
    pe = PE32(bytes(raw))
    sec = _sections(raw)
    if tc.CODE_SECTION not in sec or tc.DATA_SECTION not in sec: raise ValueError('code 7 not applied')
    cu, cd = sec[tc.CODE_SECTION], sec[tc.DATA_SECTION]
    _seven_sites(pe, cu['va'])
    pe.read(PAUSE_ACTIVE, 4)                                         # raises if .pausest is not mapped
    old, new = tc.block(cu['va'], cd['va']), block(cu['va'], cd['va'])
    got = bytes(raw[cu['raw']:cu['raw'] + cu['size']])
    if cu['vs'] == len(old) and got[:len(old)] == old and cd['vs'] == tc.DATA_SIZE: return 'native'
    tail = bytes(raw[cd['raw'] + G_BASE:cd['raw'] + DATA_SIZE])
    if cu['vs'] == len(new) and got[:len(new)] == new and cd['vs'] == DATA_SIZE and tail[G_MAGIC - G_BASE:] == MAGIC:
        return 'patched'
    raise ValueError('7 block is neither the current tunnel1341_catchup_adapter block nor the guarded one')


def patch_client(raw):
    """Return (image, info). Input: a client carrying exactly the current code 7 (e.g. 5507e4f9). Only .t41cu (same VA,
    same raw size, VirtualSize 0x1FF2 -> 0x1FFA) and .t41cud +740..+77F (VirtualSize 0x740 -> 0x780) change."""
    if check(raw) != 'native': raise ValueError('guard already applied')
    sec = _sections(raw)
    cu, cd = sec[tc.CODE_SECTION], sec[tc.DATA_SECTION]
    new = block(cu['va'], cd['va'])
    if len(new) > cu['size'] or DATA_SIZE > cd['size']: raise ValueError('raw section too small')
    out = bytearray(raw)
    out[cu['raw']:cu['raw'] + cu['size']] = new + b'\xcc' * (cu['size'] - len(new))
    out[cd['raw'] + G_BASE:cd['raw'] + DATA_SIZE] = data_tail()
    struct.pack_into('<I', out, cu['header'] + 8, len(new))
    struct.pack_into('<I', out, cd['header'] + 8, DATA_SIZE)
    info = dict(code=hex(cu['va']), data=hex(cd['va']), guard=hex(guard_site(cu['va'], cd['va'])),
                init=hex(cu['va'] + INIT_OFFSET), stale=hex(cd['va'] + G_STALE), code_size=hex(len(new)),
                data_size=hex(DATA_SIZE), switches='code 7 / 9 off, Part 5 MODE OFF off (as Part 6)')
    return bytes(out), info


def layout_ok(raw):
    """True if raw (.t41cud, >= DATA_SIZE bytes) carries the guard fields (MAGIC at +77C)."""
    return len(raw) >= DATA_SIZE and raw[G_MAGIC:G_MAGIC + 4] == MAGIC


def decode(raw):
    """{'stale': snapback checks of intro_catchup voided because the pause menu was open while they were armed}."""
    return dict(stale=struct.unpack_from('<I', raw, G_STALE)[0])
