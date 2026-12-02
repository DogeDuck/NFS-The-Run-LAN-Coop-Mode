"""CLIENT candidate (Claude 25.11.2026, offline): 3.52 rest point 3 - Jack's mesh is attached once at the start; when the
own figure is not local yet it stays on the wrong figure. Re-show it once the own figure is local.
See SZENEN-LADEN-UND-AUSSTEIGEN-2026-11-25.md section 3a.

Code [C] (client R2 = 0.7.14 at all sites):
  ClientExternalAnimatableMeshEntity (VT 2480458) onEvent 8D5DF0: Show -> CALL 8D3D40 at 8D5E1D.
  8D3D40: latch [mesh+28] set -> return. Else resolve the scene link F6654D74 (467AC0/45ACD0/44B9E0/8D35D0) into the
  weak handle [mesh+20]; live target T = [[mesh+20]]-350 -> FA69A0(T, [mesh+24]) attaches the mesh. Latch = 1 in every
  case, so the link is never resolved again for this Show.
  8D1FF0 (Hide): latch set -> FA6A10(T, [mesh+24]) detaches from the current target, latch = 0.
  The 3.52 Jack link goes through BasicControllableSpawn b70c7597 = ClientBasicControllableSpawnEntity (VT 246F290)
  getter VT+24 (slot 246F2B4, native EDA3D0 = [+6C] first spawned figure). The package's .qtelbus (2B92000) returns the
  bus of the figure whose player [pawn+D8] has the local bit [player+37B]&8, only in LAN story OOC (mode 3); without
  such a figure it falls back to the native FIRST figure (on the guest normally the host's figure).
  => A Show that resolves before the own figure is local attaches Jack to the first figure and is latched.

Patch (LAN story OOC only, MODE bit 1):
  B  slot 246F2B4 -> wrapper: previous target (.qtelbus or EDA3D0) unchanged; during a Show (S) it repeats the .qtelbus
     test on the spawner's figure list [+5C..+60]; no local figure -> FALLBACK, SPAWNER = this.
  S  CALL 8D3D40 at 8D5E1D -> native Show; afterwards, when B saw the fallback and the mesh is latched: remember it
     with its spawner, the challenge data [[28824E8]+10] and the tick (one pending mesh; a newer fallback Show
     replaces it, REPLACED+1 - after a retry the new mesh is the one that matters).
  F  per-frame CALL at E60AF7 (chains to the CALL target found there: native E11B70 or train106 / scene-load stub, so
     apply this patch AFTER those) -> pending mesh still VT 2480458 and latched, spawner still VT 246F290, and now a
     local figure exists: native 8D1FF0(mesh) then native 8D3D40(mesh) (re-resolves through .qtelbus to the own
     figure), FXSAVE around. Gives up after GIVEUP_MS; drops on Hide / wrong VT.
  Review 25.11. finding 5 (stale pointer), fixed: before the pending mesh is read at all, the frame stub
     - drops it on the first frame outside LAN story OOC (guard or GameplayType 3 fails: retry/loading, section or
       chapter change) - DROPPED+1,
     - drops it when the challenge data differs from the one at arming (new chapter / reload) - DROPPED+1,
     - and checks that mesh (+0..+2C) and spawner (+0..+64) memory is committed and readable (VirtualQuery routine of
       scene_load_hold_adapter at ENTRY_READABLE) - STALE+1 otherwise.
     A freed mesh with mapped memory fails the VT check (destructor -> base destructors rewrite the VT).
No new event, no figure/ownership write, no network message. Not live-tested, not in the package.
"""
import struct
from checkpoint_humans_adapter import Code
from pause_ai_adapter import absolute
import coop_hud_adapter as hud
from qte_hud_scope_adapter import CHALLENGE_CONTROLLER
from qte_spawn_local_bus import SPAWN_VT, SLOT, NATIVE as SPAWN_NATIVE, BASIC_VT, MAX_PAWNS
import scene_load_hold_adapter as slh

MESH_VT, SHOW, HIDE = 0x2480458, 0x8D3D40, 0x8D1FF0
SHOW_SITE = 0x8D5E1D
SHOW_CALL = b'\xe8' + struct.pack('<i', SHOW - SHOW_SITE - 5)
FRAME_SITE, FRAME_NATIVE = 0xE60AF7, 0xE11B70
TICK_IAT = 0x2A8B8E4
VQUERY_IAT = slh.VQUERY_IAT
LATCH, HANDLE = 0x28, 0x20
GIVEUP_MS = 20000
ON = 1
MESH_SPAN, SPAWNER_SPAN = 0x2C, 0x64     # bytes the frame stub reads from the mesh / the spawner
# data (RW)
MODE, SHOWS, IN_SHOW, FALLBACK, SPAWNER, PENDING, PENDING_SPAWNER, PENDING_TICK = range(0, 0x20, 4)
FALLBACKS, ARMED, RESHOWN, GAVE_UP, DROPPED, FRAMES, WAITING, GIVEUP = range(0x20, 0x40, 4)
PENDING_CHAL, STALE, REPLACED = 0x40, 0x44, 0x48     # review 25.11. (offsets below 0x40 unchanged)
DATA_SIZE = 0x50
ENTRY_SHOW, ENTRY_SLOT, ENTRY_FRAME, ENTRY_READABLE = 0, 0x100, 0x300, 0x580


def _ooc(c, fail='native'):
    """hud.guard (connected LAN story) + current challenge GameplayType 3; jumps to fail. eax = challenge data."""
    absolute(c, 'a1', hud.ONLINE); c.emit('85c0'); c.branch('0f84', fail)             # = hud.guard, own label
    c.emit('80780800'); c.branch('0f85', fail)
    c.emit('83b8a400000003'); c.branch('0f85', fail)
    absolute(c, 'a1', hud.MODE); c.emit('85c0'); c.branch('0f84', fail)
    c.emit('83780402'); c.branch('0f85', fail)
    absolute(c, 'a1', CHALLENGE_CONTROLLER); c.emit('85c0'); c.branch('0f84', fail)
    c.emit('8b401085c0'); c.branch('0f84', fail)
    c.emit('83782803'); c.branch('0f85', fail)


def _scan_local(c, p, found, none):
    """ecx = spawner: jumps to found if a figure in [ecx+5C..+60] is local (.qtelbus rule), else none.
    Clobbers eax, edx, esi, edi."""
    c.emit('8b715c8b7960'); c.emit('85f6'); c.branch('0f84', none)
    c.emit('89fa29f2'); c.branch('0f82', none)
    c.emit('f7c203000000'); c.branch('0f85', none)
    c.emit('83fa'); c.data += bytes([4 * MAX_PAWNS]); c.branch('0f87', none)
    c.label(p + 'loop'); c.emit('39fe'); c.branch('0f84', none)
    c.emit('8b0683c60485c0'); c.branch('0f84', p + 'loop')
    c.emit('8138'); c.data += struct.pack('<I', BASIC_VT); c.branch('0f85', p + 'loop')
    c.emit('8b90d800000085d2'); c.branch('0f84', p + 'loop')
    c.emit('f6827b03000008'); c.branch('0f84', p + 'loop')
    c.emit('837810'); c.emit('00'); c.branch('0f84', p + 'loop')
    c.branch('e9', found)


def make_show(c, data):
    absolute(c, 'c705', data + IN_SHOW); c.data += struct.pack('<I', 1)
    absolute(c, 'c705', data + FALLBACK); c.data += struct.pack('<I', 0)
    c.emit('51'); c.branch('e8', SHOW); c.emit('59')                    # native Show, ecx = mesh
    absolute(c, 'c705', data + IN_SHOW); c.data += struct.pack('<I', 0)
    c.emit('9c60')
    absolute(c, 'ff05', data + SHOWS)
    absolute(c, 'f605', data + MODE); c.emit('%02x' % ON); c.branch('0f84', 'native')
    absolute(c, '833d', data + FALLBACK); c.emit('00'); c.branch('0f84', 'native')
    absolute(c, 'ff05', data + FALLBACKS)
    c.emit('8139'); c.data += struct.pack('<I', MESH_VT); c.branch('0f85', 'native')
    c.emit('807928' '01'); c.branch('0f85', 'native')                   # latched by this Show
    absolute(c, 'a1', data + PENDING); c.emit('85c0'); c.branch('0f84', 's_arm')
    c.emit('39c8'); c.branch('0f84', 's_arm')                            # same mesh again
    absolute(c, 'ff05', data + REPLACED)                                 # newer fallback Show wins (retry)
    c.label('s_arm')
    absolute(c, '890d', data + PENDING)
    absolute(c, 'a1', data + SPAWNER); absolute(c, 'a3', data + PENDING_SPAWNER)
    absolute(c, 'a1', CHALLENGE_CONTROLLER); c.emit('85c0'); c.branch('0f84', 's_chal')
    c.emit('8b4010'); c.label('s_chal'); absolute(c, 'a3', data + PENDING_CHAL)   # challenge data at arming
    c.emit('ff15'); c.data += struct.pack('<I', TICK_IAT); absolute(c, 'a3', data + PENDING_TICK)
    absolute(c, 'ff05', data + ARMED)
    c.label('native'); c.emit('619dc3')


def make_slot(c, data, previous):
    c.emit('51'); c.branch('e8', previous); c.emit('59')                # previous getter (.qtelbus / EDA3D0)
    c.emit('9c60')
    absolute(c, '833d', data + IN_SHOW); c.emit('00'); c.branch('0f84', 'native')
    c.emit('89cb')                                                       # ebx = spawner (hud.guard clobbers eax)
    _ooc(c)
    c.emit('89d9')
    c.emit('8139'); c.data += struct.pack('<I', SPAWN_VT); c.branch('0f85', 'native')
    _scan_local(c, 'b_', 'native', 'b_none')
    c.label('b_none')
    absolute(c, 'c705', data + FALLBACK); c.data += struct.pack('<I', 1)
    absolute(c, '891d', data + SPAWNER)
    c.label('native'); c.emit('619dc3')


def make_frame(c, data, previous, readable):
    c.emit('9c60')
    absolute(c, '8b1d', data + PENDING); c.emit('85db'); c.branch('0f84', 'native')   # ebx = mesh
    absolute(c, 'ff05', data + FRAMES)
    _ooc(c, 'f_drop')                                                    # left OOC: forget, never read the mesh
    absolute(c, '3b05', data + PENDING_CHAL); c.branch('0f85', 'f_drop')  # other challenge data: forget
    c.emit('ff15'); c.data += struct.pack('<I', TICK_IAT)
    absolute(c, '2b05', data + PENDING_TICK); absolute(c, '3b05', data + GIVEUP); c.branch('0f83', 'f_giveup')
    c.emit('89d8'); absolute(c, 'b9', MESH_SPAN); c.branch('e8', readable); c.branch('0f85', 'f_stale')
    c.emit('813b'); c.data += struct.pack('<I', MESH_VT); c.branch('0f85', 'f_drop')
    c.emit('807b28' '01'); c.branch('0f85', 'f_drop')                   # hidden meanwhile: native Hide won
    absolute(c, '8b35', data + PENDING_SPAWNER); c.emit('85f6'); c.branch('0f84', 'f_drop')
    c.emit('89f0'); absolute(c, 'b9', SPAWNER_SPAN); c.branch('e8', readable); c.branch('0f85', 'f_stale')
    c.emit('89f1')                                                       # ecx = spawner
    c.emit('8139'); c.data += struct.pack('<I', SPAWN_VT); c.branch('0f85', 'f_drop')
    _scan_local(c, 'f_', 'f_local', 'f_wait')
    c.label('f_wait'); absolute(c, 'ff05', data + WAITING); c.branch('e9', 'native')
    c.label('f_local')
    absolute(c, 'c705', data + PENDING); c.data += struct.pack('<I', 0)
    c.emit('81ec300200008d7c241f83e7f00fae07')                          # FXSAVE frame (edi)
    c.emit('89d9'); c.branch('e8', HIDE)                                 # detach from the first figure, latch 0
    c.emit('89d9'); c.branch('e8', SHOW)                                 # resolve again: own figure now local
    c.emit('0fae0f81c430020000')
    absolute(c, 'ff05', data + RESHOWN); c.branch('e9', 'native')
    c.label('f_giveup')
    absolute(c, 'c705', data + PENDING); c.data += struct.pack('<I', 0); absolute(c, 'ff05', data + GAVE_UP)
    c.branch('e9', 'native')
    c.label('f_stale')
    absolute(c, 'c705', data + PENDING); c.data += struct.pack('<I', 0); absolute(c, 'ff05', data + STALE)
    c.branch('e9', 'native')
    c.label('f_drop')
    absolute(c, 'c705', data + PENDING); c.data += struct.pack('<I', 0); absolute(c, 'ff05', data + DROPPED)
    c.label('native'); c.emit('619d'); c.branch('e9', previous)


def make_code(base, data, slot_previous=0x2B92000, frame_previous=FRAME_NATIVE):
    out = bytearray()
    for offset, maker in ((ENTRY_SHOW, lambda c: make_show(c, data)), (ENTRY_SLOT, lambda c: make_slot(c, data, slot_previous)),
                          (ENTRY_FRAME, lambda c: make_frame(c, data, frame_previous, base + ENTRY_READABLE)),
                          (ENTRY_READABLE, slh.readable_code)):
        if len(out) > offset: raise ValueError('entry %x overlaps' % offset)
        out += b'\xcc' * (offset - len(out))
        c = Code(base + offset); maker(c); out += c.finish()
    return bytes(out)


def data_init(mode=ON, giveup_ms=GIVEUP_MS):
    d = bytearray(DATA_SIZE)
    struct.pack_into('<I', d, MODE, mode); struct.pack_into('<I', d, GIVEUP, giveup_ms)
    return bytes(d)


def _exec_target(pe, va):
    """va is native or lies in an appended executable section (another adapter's stub)."""
    for s in pe.sections:
        lo = pe.base + s['rva']
        if lo <= va < lo + max(s['virtual_size'], s['size']):
            return bool(s['flags'] & 0x20000000)
    return False


def patch_client(raw, mode=ON):
    """Appends .v352mc/.v352md; slot 246F2B4, CALL 8D5E1D and CALL E60AF7 point at the stubs (chained)."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    if pe.read(SHOW_SITE, 5) != SHOW_CALL: raise ValueError('8D5E1D is not CALL 8D3D40 (jack_show_retry?)')
    if pe.read(0x8D3E40, 4) != bytes.fromhex('c6472801') or pe.read(0x8D2029, 4) != bytes.fromhex('c6462800'):
        raise ValueError('mesh latch writes changed (mesh_show_ready?)')
    slh.check_vquery(bytes(raw))
    slot_prev = struct.unpack('<I', pe.read(SLOT, 4))[0]
    if slot_prev != SPAWN_NATIVE and not (slot_prev >= 0x2B00000 and _exec_target(pe, slot_prev)):
        raise ValueError('spawner getter slot is neither native nor a stub')
    frame = pe.read(FRAME_SITE, 5)
    if frame[0] != 0xE8: raise ValueError('E60AF7 is not a CALL')
    frame_prev = FRAME_SITE + 5 + struct.unpack('<i', frame[1:])[0]
    if frame_prev != FRAME_NATIVE and not (frame_prev >= 0x2B00000 and _exec_target(pe, frame_prev)):
        raise ValueError('E60AF7 target unknown')
    layout = {}

    def factory(code_va, data_va):
        layout.update(code=code_va)
        return make_code(code_va, data_va or code_va + 0x10000, slot_prev, frame_prev)
    out, code_va, data_va = append_sections(bytes(raw), factory, data_init(mode), b'.v352mc', b'.v352md')
    out = bytearray(out); view = PE32(bytes(out))
    off = view.offset(SLOT, 4); out[off:off + 4] = struct.pack('<I', code_va + ENTRY_SLOT)
    off = view.offset(SHOW_SITE, 5); out[off:off + 5] = b'\xe8' + struct.pack('<i', code_va + ENTRY_SHOW - SHOW_SITE - 5)
    off = view.offset(FRAME_SITE, 5); out[off:off + 5] = b'\xe8' + struct.pack('<i', code_va + ENTRY_FRAME - FRAME_SITE - 5)
    return bytes(out), dict(code=hex(code_va), data=hex(data_va), slot_previous=hex(slot_prev),
                            frame_previous=hex(frame_prev), gameplay_verified=False)
