"""CLIENT candidate (Claude 16.11.2026, OFFLINE ONLY): Jack/driver meshes that failed to bind on Show are retried.

Native (client DF9F7069, unchanged in R2-MEME dbf5aa0b / 0.7.13):
  ClientExternalAnimatableMeshEntity VT 2480458, onEvent 8D5DF0: Show (D5EB06EF) -> CALL 8D3D40 at 8D5E1D,
  Hide (6BA4096E) -> CALL 8D1FF0 at 8D5E11. The destructor 8D3CE0 also calls Hide first (CALL at 8D3CEB).
  8D3D40 (thiscall, no args): returns at once if latch [mesh+28] is set. Else it resolves the scene link
  (hash F6654D74 via interface, 44B9E0/8D35D0) into the weak handle [mesh+20]; only if that handle holds a live
  target ([[mesh+20]] != 0 and != 0x350, i.e. entity = ptr-0x350 != 0) it attaches the mesh (FA69A0). In every
  case it then sets the latch +28 = 1. A Show that arrives before the car/character is resolvable therefore
  leaves Jack invisible for the whole scene (user: Jack missing at the wheel in nearly all race intros/outros).
Codex' mesh_show_ready_adapter keeps the latch open, but only for OOC (mode 3) and without a retry.
Patch (LAN connected only, all story modes):
  S) 8D5E1D -> show stub: native 8D3D40; if no live target afterwards -> latch back to 0 and remember the mesh.
  H) 8D5E11 and 8D3CEB -> hide stub: forget the mesh, then native 8D1FF0 (so a deliberate Hide or a destroyed
     mesh is never retried).
  F) frame chain (client frame call E6072E, before the existing frame target): every RETRY_MS a pending mesh
     gets the native 8D3D40 again, at most GIVEUP_MS after the first failure; dropped on level change, on a
     foreign latch, or if the object no longer carries the mesh vtable. Max SLOTS meshes.
Not live-tested. Whether the missing Jack really is this timing case is the job of frida_jack_mesh_probe.py.
"""
import struct
import cutscene_ai_adapter as ai
from cutscene_ai_adapter import Asm, EAX, ECX, EDX, EBX, ESP, EBP, ESI, EDI

VT = 0x2480458
SHOW, HIDE = 0x8D3D40, 0x8D1FF0
SHOW_SITE, HIDE_SITES = 0x8D5E1D, (0x8D5E11, 0x8D3CEB)
LATCH, HANDLE = 0x28, 0x20
RETRY_MS, GIVEUP_MS, SLOTS = 250, 6000, 8
SHOWS, ADDED, RETRIES, RETRY_OK, GIVEUP, DROPPED, LAST_LEVEL, HIDES = range(0, 0x20, 4)
SLOT0, SLOT = 0x20, 0x10                     # mesh, first, last, level
DATA_SIZE = SLOT0 + SLOTS * SLOT
SHOW_OFFSET, HIDE_OFFSET, FRAME_OFFSET = 0, 0x200, 0x300


def call_patch(site, target):
    return b'\xe8' + struct.pack('<i', target - site - 5)


def lan(c, fail):
    c.ldg(EAX, ai.ONLINE); c.test(EAX); c.branch('0f84', fail)
    c.emit('80780800'); c.branch('0f85', fail)
    c.emit('83b8a400000003'); c.branch('0f85', fail)


def target_missing(c, mesh, missing):
    """mesh register -> jumps to 'missing' when the native result has no live target (same test as 8D3E08..1A)."""
    c.ld(EAX, mesh, HANDLE); c.test(EAX); c.branch('0f84', missing)
    c.ld(EAX, EAX, 0); c.test(EAX); c.branch('0f84', missing)
    c.emit('3d50030000'); c.branch('0f84', missing)


def find_slot(c, mesh, found, notfound):
    """ebx = slot address of mesh, or jump notfound. Uses ecx."""
    c.movi(EBX, c.d + SLOT0); c.movi(ECX, SLOTS)
    c.label(found + '_loop')
    c.emit('39' + bytes([0x03 | mesh << 3]).hex()); c.branch('0f84', found)   # cmp [ebx], mesh
    c.emit('83c310'); c.emit('49'); c.branch('0f85', found + '_loop')
    c.branch('e9', notfound)


def show_stub(c):
    c.emit('56'); c.mov(ESI, ECX); c.branch('e8', SHOW)                   # native Show, esi = mesh
    c.emit('9c60fc'); c.inc(SHOWS)
    lan(c, 's_out')
    c.cmpm(ESI, 0, VT); c.branch('0f85', 's_out')
    c.cmpb(ESI, LATCH, 0); c.branch('0f84', 's_out')                     # native did not run (latched before)
    target_missing(c, ESI, 's_missing')
    find_slot(c, ESI, 's_known', 's_out')                                 # bound now: forget a pending entry
    c.label('s_known'); c.emit('c70300000000'); c.inc(RETRY_OK); c.branch('e9', 's_out')
    c.label('s_missing')
    c.emit('c6462800')                                                    # latch back: Show stays retryable
    c.emit('ff15'); c.imm(ai.CTL_GETTICK_IAT); c.mov(EDX, EAX)
    find_slot(c, ESI, 's_update', 's_new')
    c.label('s_update'); c.emit('895308'); c.branch('e9', 's_out')   # last = now
    c.label('s_new')
    c.mov(EDI, ESI); c.xor(ESI)                                           # edi = mesh, esi = 0 (search empty)
    find_slot(c, ESI, 's_empty', 's_full')
    c.label('s_empty')
    c.emit('893b'); c.emit('895304'); c.emit('895308')                   # mesh, first, last
    c.lda(EAX, LAST_LEVEL); c.emit('89430c'); c.inc(ADDED); c.branch('e9', 's_out')
    c.label('s_full'); c.inc(DROPPED)
    c.label('s_out'); c.emit('619d5ec3')


def hide_stub(c):
    c.emit('9c60'); c.mov(EDX, ECX)
    find_slot(c, EDX, 'h_found', 'h_out')
    c.label('h_found'); c.emit('c70300000000'); c.inc(HIDES)
    c.label('h_out'); c.emit('619d'); c.branch('e9', HIDE)


def frame_stub(c, next_frame):
    c.emit('9c60fc')
    c.sta(LAST_LEVEL, ECX)
    lan(c, 'f_out')
    c.emit('ff15'); c.imm(ai.CTL_GETTICK_IAT); c.mov(EBP, EAX)            # ebp = now
    c.movi(EBX, c.d + SLOT0)
    c.label('f_slot')
    c.ld(ESI, EBX, 0); c.test(ESI); c.branch('0f84', 'f_next')
    c.lda(EAX, LAST_LEVEL); c.emit('3b430c'); c.branch('0f85', 'f_drop')  # other level
    c.cmpm(ESI, 0, VT); c.branch('0f85', 'f_drop')
    c.cmpb(ESI, LATCH, 0); c.branch('0f85', 'f_drop')                     # someone else latched it
    c.mov(EAX, EBP); c.emit('2b4304'); c.emit('3d'); c.imm(GIVEUP_MS); c.branch('0f83', 'f_giveup')
    c.mov(EAX, EBP); c.emit('2b4308'); c.emit('3d'); c.imm(RETRY_MS); c.branch('0f82', 'f_next')
    c.inc(RETRIES); c.emit('896b08')                                     # last = now
    c.mov(ECX, ESI); c.emit('53'); c.branch('e8', SHOW); c.emit('5b')    # native Show again (ebx kept)
    target_missing(c, ESI, 'f_still')
    c.inc(RETRY_OK); c.branch('e9', 'f_clear')
    c.label('f_still'); c.emit('c6462800'); c.branch('e9', 'f_next')
    c.label('f_giveup'); c.inc(GIVEUP); c.emit('c6462801'); c.branch('e9', 'f_clear')   # native final state
    c.label('f_drop'); c.inc(DROPPED)
    c.label('f_clear'); c.emit('c70300000000')
    c.label('f_next'); c.emit('83c310'); c.emit('81fb'); c.imm(c.d + SLOT0 + SLOTS * SLOT); c.branch('0f82', 'f_slot')
    c.label('f_out'); c.emit('619d'); c.branch('e9', next_frame)


def make_code(base, data, next_frame):
    parts = []
    for off, fn in ((SHOW_OFFSET, show_stub), (HIDE_OFFSET, hide_stub), (FRAME_OFFSET, lambda c: frame_stub(c, next_frame))):
        c = Asm(base + off, data); fn(c); code = c.finish()
        if off != FRAME_OFFSET and len(code) > {SHOW_OFFSET: HIDE_OFFSET, HIDE_OFFSET: FRAME_OFFSET - HIDE_OFFSET}[off]: raise ValueError('stub too long')
        parts.append((off, code))
    out = bytearray(b'\xcc' * (FRAME_OFFSET + len(parts[2][1])))
    for off, code in parts: out[off:off + len(code)] = code
    return bytes(out)


def decode(raw):
    names = ('shows', 'pending_added', 'retries', 'retry_ok', 'giveup', 'dropped', 'last_level', 'hides')
    d = dict(zip(names, struct.unpack_from('<8I', raw)))
    d['pending'] = [hex(struct.unpack_from('<I', raw, SLOT0 + i * SLOT)[0]) for i in range(SLOTS) if struct.unpack_from('<I', raw, SLOT0 + i * SLOT)[0]]
    return d
