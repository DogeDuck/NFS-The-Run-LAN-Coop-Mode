"""CLIENT candidate (Claude 15.11.2026, OFFLINE ONLY): no-collision ghost without the reset-ghost blink and throttle cut.

Native (client DF9F7069), vehicle VT 2400150:
  +E8 691C70 setTimedGhost(bool): on -> AE2=1, B00=3.0 ([23FFDFC]); off -> AE2=0, B00=0.
  6917A0 per frame: if AE2: B00 -= dt (arg2), at <=0 (or [V+1881]&0x10) AE2=0. Ghost layer when AE3||AE2.
  69B38D: while AE2 the throttle is replaced by a constant (reset ghost). AE3 is read only by 6917A0 and isGhost.
  User report: the ghost blinks. Hypothesis: the blink belongs to the TIMED reset ghost (AE2).
Patch (connected LAN story only):
  1) 691C70 entry (7 bytes) -> stub. on: if AE3 == 0 -> AE3 = 2 (marker 'ours, timed'), B00 = 3.0, AE2 untouched (0).
     If AE3 already set (permanent ghost, e.g. cutscene AI) nothing changes. off: AE3==2 -> AE3=0; then native off.
  2) 6917A4 'cmp byte [esi+AE2],0' (7 bytes) -> stub: if AE3 == 2: B00 -= dt; at <=0 or [V+1881]&0x10 -> AE3=0,B00=0.
     Then the original compare, back to 6917AB.
  Result: ghost layer (AE3 != 0) for GHOST_SECONDS (7 s since 17.11., native 3 s), no AE2 -> no throttle cut, no timed-ghost visuals. AE3 is replicated
  like AE2 (12E82B5/12E830A), so the other client also treats the car as ghost.
Offline: everything except LAN story is native. Whether the blink really depends on AE2 is NOT verified.
Live 17.11. late (R2, 2 clients): the flash is GONE with this adapter (blink = AE2 confirmed), but the cars still
collided: AE3=2 lived only ~0.1 s. Cause: the vehicle network writer 12E8280 reads the timed ghost (vt+EC) and then
calls setTimedGhost(0) itself (12E82EE, after every send), and our 'off' cleared the marker. Fix: 'off' while AE3 == 2
is ignored (counted as KEPT); our own 3 s timer in the per-frame stub ends the ghost. AE3 itself is replicated
(12E830A, vt+FC): the other client saw AE3=2 on our car. Second live finding: after Select the vehicle reset 69E480
zeroes AE3 (69E59C) right after setTimedGhost(1); the per-frame stub re-asserts AE3 = 2 while B00 > 0 with AE2 == 0
(REASSERTED).
"""
import struct
from checkpoint_humans_adapter import Code
import coop_hud_adapter as hud

SET_SITE, SET_ON, SET_OFF = 0x691C70, 0x691C77, 0x691C91
SET_ORIGINAL = bytes.fromhex('807c240400741a')
TICK_SITE, TICK_RESUME = 0x6917A4, 0x6917AB
TICK_ORIGINAL = bytes.fromhex('80bee20a000000')
THREE = 0x23FFDFC                  # native 3.0 s (setTimedGhost)
GHOST_SECONDS = 7.0                # 17.11. user: 7 s without blink as the standard
AE2, AE3, TIMER, FLAGS = 0xAE2, 0xAE3, 0xB00, 0x1881
OURS = 2
CONVERTED, CLEARED, TICKS, KEPT, REASSERTED = 0, 4, 8, 0xC, 0x10
DATA_SIZE = 0x14
TICK_OFFSET = 0x100


def site_patch(site, stub):
    return b'\xe9' + struct.pack('<i', stub - site - 5) + b'\x90\x90'


def setter(base, data):
    c = Code(base)
    def absolute(op, v): c.emit(op); c.data += struct.pack('<I', v)
    c.emit('9c60'); hud.guard(c)
    c.emit('807c242800'); c.branch('0f84', 'off')                  # arg (esp+4 +36)
    c.emit('80b9e30a000000'); c.branch('0f85', 'done')            # AE3 already set: keep permanent ghost
    c.emit('c681e30a000002')                                      # AE3 = 2 (ours)
    c.emit('c781000b0000'); c.data += struct.pack('<f', GHOST_SECONDS)   # B00 = 7.0 s (user wish, native 3.0)
    absolute('ff05', data + CONVERTED)
    c.label('done'); c.emit('619dc20400')
    c.label('off')
    c.emit('80b9e30a000002'); c.branch('0f85', 'native_off')
    absolute('ff05', data + KEPT); c.emit('619dc20400')           # ours: ignore 'off' (12E82EE after every send)
    c.label('native_off'); c.emit('619d'); c.branch('e9', SET_OFF)
    c.label('native'); c.emit('619d')
    c.data += SET_ORIGINAL[:5]; c.branch('0f84', SET_OFF); c.branch('e9', SET_ON)
    return c.finish()


def ticker(base, data):
    c = Code(base)
    def absolute(op, v): c.emit(op); c.data += struct.pack('<I', v)
    # Inline hook: unlike a function call, XMM0/1 are live caller state.
    c.emit('9c6083ec200f1104240f114c2410')
    c.emit('80bee30a000002'); c.branch('0f84', 'ours')            # our timed marker
    # Live 17.11.: the Select road reset calls setTimedGhost(1) and THEN the vehicle reset 69E480, which writes AE3 = 0
    # (69E59C) but leaves AE2/B00. 'AE2 == 0, AE3 == 0, B00 > 0' only exists after our conversion (native off/clear
    # paths zero B00) - except 699997, which ends a NATIVE AE2 early; so this re-assert runs on a LAN story client only.
    c.emit('80bee30a000000'); c.branch('0f85', 'native')          # someone else's permanent ghost
    c.emit('80bee20a000000'); c.branch('0f85', 'native')          # native timed ghost
    c.emit('f30f1086000b0000'); c.emit('0f57c90f2fc1'); c.branch('0f86', 'native')   # B00 <= 0: nothing pending
    hud.guard(c)
    c.emit('c686e30a000002')                                      # AE3 = 2 again (re-assert after the reset)
    absolute('ff05', data + REASSERTED)
    c.label('ours')
    absolute('ff05', data + TICKS)
    c.emit('f68681180000' + '10'); c.branch('0f85', 'clear')      # native 'clear on [V+1881]&10'
    c.emit('f30f1086000b0000')                                    # xmm0 = B00
    c.emit('f30f5c442454')                                        # dt after 32-byte SIMD save
    c.emit('0f57c9'); c.emit('0f2fc1'); c.branch('0f86', 'clear') # xorps xmm1; comiss xmm0,xmm1; jbe clear
    c.emit('f30f1186000b0000'); c.branch('e9', 'native')          # store B00
    c.label('clear'); c.emit('c686e30a000000')                    # AE3 = 0
    c.emit('c786000b000000000000')                                # B00 = 0
    absolute('ff05', data + CLEARED)
    c.label('native'); c.emit('0f1004240f104c241083c420619d'); c.data += TICK_ORIGINAL; c.branch('e9', TICK_RESUME)
    return c.finish()


def make_code(base, data):
    s = setter(base, data)
    if len(s) > TICK_OFFSET: raise ValueError('setter too long')
    return s + b'\xcc' * (TICK_OFFSET - len(s)) + ticker(base + TICK_OFFSET, data)


def stubs(base):
    return base, base + TICK_OFFSET


def patch_client(raw):
    """Appends .ghostnb/.ghostns and points 691C70 / 6917A4 at the stubs. Returns bytes + info, writes nothing."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    for site, original in ((SET_SITE, SET_ORIGINAL), (TICK_SITE, TICK_ORIGINAL)):
        if pe.read(site, len(original)) != original: raise ValueError('ghost site %X changed' % site)

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000)
    out, code_va, data_va = append_sections(bytes(raw), factory, bytes(DATA_SIZE), b'.ghostnb', b'.ghostns')
    p2 = PE32(bytes(out)); s, t = stubs(code_va)
    for site, stub in ((SET_SITE, s), (TICK_SITE, t)):
        off = p2.offset(site, 7); out[off:off + 7] = site_patch(site, stub)
    return bytes(out), dict(code=hex(code_va), data=hex(data_va), seconds=GHOST_SECONDS, gameplay_verified=True)
