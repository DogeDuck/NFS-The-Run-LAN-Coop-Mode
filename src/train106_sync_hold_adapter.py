"""CLIENT: 10.6 train QTE - hold the own report to EventSync 844ba05f until the own SM_10_6_INTRO is instantiated
(Claude 25.11.2026, offline). See OFFENE-HYPOTHESEN-2026-11-25.md section 1.

Data [D] (event_path_trace.py, Level_3000_ChicagoDowntown):
  storymode SubWorldRef e407ab61 (SM_10_6) OnStreamedIn -> 0x4b62c178 -> SM_10_6 interface b087b242 -> [Server only]
  SubWorldRef 68ff50fa (SM_10_6_INTRO, StreamRealm_Both, AutoLoad False) Load 0x0476ba6e. No client connection loads it.
  68ff50fa OnStreamedIn -> 0x94001858 -> server AND gate e3c6c8ed (+ challenge 56b5cf75 OnStreamIn) -> challenge
  0x615b35d7 -> OnStart [NetworkedClient] -> Fade 5317b79b -> OnDone -> EventSync 844ba05f input Client.
  EventSync Out -> [NetworkedClientAndServer] e407ab61 0xa49174b2 -> b087b242 -> on the client: 68ff50fa Init
  (7C8238FF), camera AntEvents 09069e12/f74d62fb, sequence fa953c9c, vehicle spawn events ...
  Only SM_10_6_INTRO's own 0x2f869587 (after Init) starts the QTE branchlogic 9b3e6624.
Code [C] (client R2 dbf5aa0b = 0.7.14 56dfa7c9 at all sites):
  ClientEventSyncEntity VT 253E6C8, onEvent E1C920 (slot 253E6D4): event Client 0xA23A0E7C -> E11050(entity):
  builds EventSyncReachedClientMessage and sends it (E1108E CALL EDA970). The server handler 12A3AC0 fires Out on
  EVERY report, no counting (HELI-FINALE-2026-11-18.md, heli_native_flow_test).
  ClientSubLevelEntity VT 253E8C8, data [+10] (SubWorldReferenceObjectData, BundleName [data+60]), onEvent E115E0
  (slot 253E8D4): Load 0x0476BA6E sets +34 and requests the bundle; every other event (Init included) is forwarded
  to the instantiated sublevel [+28] (E116E7: `mov ecx,[esi+28]; test ecx,ecx; je` -> DROPPED when +28 == 0).
  Sub object entity+18 (ctor E1CF00: [esi+18] = VT 253E8A8, 8 slots): slot 1 E1CFB0 (253E8AC) creates the
  sub world instance and stores it at +28 (sets +34); slot 5 E1D070 (253E8BC) sets +35 = 1, keeps the sub world at
  +14 and fires OnStreamedIn 0x263CB49E. Live 12./17.11. (1.51 SEC05, BRUECKE-1-51-ROADBLOCK-2026-11-12.md): when the
  SERVER loads a sublevel, both clients' +28 is replaced without any client Load event, i.e. the client instance
  follows the server load with its own (network + disk) delay. So an Init that arrives before the own client instantiated
  SM_10_6_INTRO is lost silently: camera active without its animation ('under the track'), no 0x2f869587, no QTE.
  On a retry the sublevel is already there, which matches 'works after the retry'.

Fix (all parts only on a connected LAN client, [2888F7C] +8 == 0, +A4 == 3):
  E1 EventSync slot 253E6D4: event Client of the entity with data GUID 844ba05f. Own INTRO entity known, valid
     (VT 253E8C8, data GUID 68ff50fa) and instantiated ([E+28] != 0) -> native E1C920. Otherwise (MODE bit HOLD)
     the report is held: PENDING = entity, `ret 4`.
  E2 SubLevel onEvent slot 253E8D4 (observe): captures the INTRO entity, counts its events; Init: tick, state
     (+28, +34, +35) and INIT_LOST when +28 == 0; Init while a report is held = INIT_AFTER_HOLD.
  E3 SubLevel streamed-in slot 253E8BC (observe): captures the INTRO entity and the tick.
  E5 SubLevel create-instance slot 253E8AC (observe): captures the INTRO entity and the tick (+28 is written here).
  E4 per-frame CALL E11B70 at E60AF7 (client level update, game thread): with a held report
     INTRO instantiated -> E11050(entity) natively (REL_LOADED): the server fires Out again and this client's
       Init now reaches its own sublevel;
     else HOLD_MS (10 s) passed and no Init arrived yet (nobody reached the server) -> send anyway (REL_TIMEOUT,
       no dead lock when both clients are slow);
     else DROP_MS (30 s) passed -> forget the report (DROPPED); the Out already came from another client.
     The held entity is re-validated (VT 253E6C8, data GUID) before the call; FXSAVE around E11050.
Gate: the two GUIDs exist only in 10.6, so the fix is 10.6-only by construction. MODE 0 = observe only (probe).
Known side effect [S]: the earlier client receives a second Out when the later client releases its report
(natively both Outs arrive within milliseconds). Not live-tested, not in the package. Live: train106_sync_live.py.
"""
import struct
import uuid
from checkpoint_humans_adapter import Code

EVSYNC_SLOT, EVSYNC_NATIVE, EVSYNC_VT = 0x253E6D4, 0xE1C920, 0x253E6C8
SUB_SLOT, SUB_NATIVE, SUB_VT = 0x253E8D4, 0xE115E0, 0x253E8C8
STREAMED_SLOT, STREAMED_NATIVE, SUB_SECONDARY_VT = 0x253E8BC, 0xE1D070, 0x253E8A8   # secondary VT slot 5
INSTANCE_SLOT, INSTANCE_NATIVE = 0x253E8AC, 0xE1CFB0                                  # secondary VT slot 1
FRAME_SITE, FRAME_TARGET = 0xE60AF7, 0xE11B70
SEND = 0xE11050                                # thiscall(entity): EventSyncReachedClientMessage -> EDA970
ONLINE, TICK_IAT = 0x2888F7C, 0x2A8B8E4
CLIENT_EVENT, INIT_EVENT, LOAD_EVENT = 0xA23A0E7C, 0x7C8238FF, 0x0476BA6E
EVSYNC_HEAD = bytes.fromhex('8b442404817804' + '7c0e3aa2' + '7505e81e47ffffc20400')
SUB_HEAD = bytes.fromhex('56578b7c240c8b47043dade18b1a8bf1')
SUB_FORWARD = (0xE116E7, bytes.fromhex('8b4e2885c974'))        # mov ecx,[esi+28]; test ecx,ecx; je
STREAMED_HEAD = bytes.fromhex('568bf1578b7c240cc6461d01')      # push esi; mov esi,ecx; push edi; mov edi,[esp+c]; mov byte [esi+1d],1
INSTANCE_HEAD = bytes.fromhex('8b5424085657' '8bf1')           # mov edx,[esp+8]; push esi; push edi; mov esi,ecx
SEND_HEAD = bytes.fromhex('83ec44578bf98b0d7c8f8802')
FRAME_CALL = bytes.fromhex('e87410fbff')
EVSYNC_GUID = uuid.UUID('844ba05f-68db-4f51-8b2a-7add5eee1baf')     # storymode layer12_sm_10_6_gameflow_schematic
INTRO_GUID = uuid.UUID('68ff50fa-16d9-44dc-8bd8-c7af64788ba6')      # SubWorldRef SM_10_6_INTRO in sm_10_6
INTRO_BUNDLE = '_c4/Levels/Level_3000_ChicagoDowntown/SM_10_6_INTRO'
INSTANCE, LOAD_REQ, STREAMED_IN = 0x28, 0x34, 0x35         # ClientSubLevelEntity fields
HOLD = 1
HOLD_MS, DROP_MS = 10000, 30000
# stats (RW)
MODE, FRAMES, REPORTS, HELD, REL_LOADED, REL_TIMEOUT, DROPPED = 0, 4, 8, 0xC, 0x10, 0x14, 0x18
INTRO_EVENTS, INIT_COUNT, INIT_LOST, STREAMED = 0x1C, 0x20, 0x24, 0x28
INTRO_E, PENDING_E, PENDING_TICK = 0x2C, 0x30, 0x34
T_REPORT, T_INIT, T_STREAMED, T_RELEASE = 0x38, 0x3C, 0x40, 0x44
INIT_AFTER_HOLD, HOLD_LIMIT, DROP_LIMIT, LAST_EVENT, INIT_STATE, STALE = 0x48, 0x4C, 0x50, 0x54, 0x58, 0x5C
INSTANCED, T_INSTANCE = 0x60, 0x64
STATS_SIZE = 0x80
ENTRY_EVSYNC, ENTRY_SUB, ENTRY_STREAMED, ENTRY_FRAME, ENTRY_INSTANCE = 0, 0x200, 0x300, 0x380, 0x600


def _a(c, op, value):
    c.emit(op); c.data += struct.pack('<I', value)


def _guid(c, reg_modrm, guid, fail):
    """cmp dword [reg-10+4i], word_i for the 4 GUID words (reg_modrm: 0x7A edx, 0x78 eax)."""
    for i, word in enumerate(struct.unpack('<4I', guid.bytes_le)):
        c.emit('81%02x%02x' % (reg_modrm, 0xF0 + 4 * i)); c.data += struct.pack('<I', word); c.branch('0f85', fail)


def _lan(c, fail):
    _a(c, 'a1', ONLINE); c.emit('85c0'); c.branch('0f84', fail)
    c.emit('80780800'); c.branch('0f85', fail)
    c.emit('83b8a400000003'); c.branch('0f85', fail)


def _intro_ready(c, stats, not_ready, p):
    """Jumps to not_ready unless INTRO_E is a valid ClientSubLevelEntity of 68ff50fa with an instance at +28.
    Clobbers eax, edx."""
    _a(c, 'a1', stats + INTRO_E); c.emit('85c0'); c.branch('0f84', not_ready)
    c.emit('8138'); c.data += struct.pack('<I', SUB_VT); c.branch('0f85', not_ready)
    c.emit('8b501085d2'); c.branch('0f84', not_ready)
    _guid(c, 0x7A, INTRO_GUID, not_ready)
    c.emit('83782800'); c.branch('0f84', not_ready)


def _tick(c):
    c.emit('ff15'); c.data += struct.pack('<I', TICK_IAT)          # eax = GetTickCount(), ecx/edx clobbered


def make_evsync_code(c, stats):
    c.emit('9c60'); c.emit('89ce')                                  # esi = entity
    c.emit('8b442428817804'); c.data += struct.pack('<I', CLIENT_EVENT); c.branch('0f85', 'e_native')
    c.emit('8b561085d2'); c.branch('0f84', 'e_native')
    _guid(c, 0x7A, EVSYNC_GUID, 'e_native')
    _a(c, 'ff05', stats + REPORTS)
    _tick(c); _a(c, 'a3', stats + T_REPORT); c.emit('89c3')         # ebx = now
    _a(c, 'f605', stats + MODE); c.emit('%02x' % HOLD); c.branch('0f84', 'e_native')
    _lan(c, 'e_native')
    _a(c, '833d', stats + PENDING_E); c.emit('00'); c.branch('0f85', 'e_native')   # one held report at a time
    _intro_ready(c, stats, 'e_hold', 'e')
    c.branch('e9', 'e_native')
    c.label('e_hold')
    _a(c, '8935', stats + PENDING_E); _a(c, '891d', stats + PENDING_TICK)
    _a(c, 'c705', stats + INIT_AFTER_HOLD); c.data += struct.pack('<I', 0)
    _a(c, 'ff05', stats + HELD)
    c.emit('619dc20400')
    c.label('e_native')
    c.emit('619d'); c.branch('e9', EVSYNC_NATIVE)


def make_sub_code(c, stats):
    c.emit('9c60'); c.emit('89ce')
    c.emit('8b561085d2'); c.branch('0f84', 's_native')
    _guid(c, 0x7A, INTRO_GUID, 's_native')
    _a(c, '8935', stats + INTRO_E); _a(c, 'ff05', stats + INTRO_EVENTS)
    c.emit('8b4424288b4004'); _a(c, 'a3', stats + LAST_EVENT)
    c.emit('3d'); c.data += struct.pack('<I', INIT_EVENT); c.branch('0f85', 's_native')
    _a(c, 'ff05', stats + INIT_COUNT)
    _tick(c); _a(c, 'a3', stats + T_INIT)
    c.emit('31c0837e280074' '02' 'b001')                             # al = (+28 != 0)
    c.emit('8a6634')                                                 # ah = +34
    c.emit('0fb65635c1e21009d0')                                     # eax |= (+35) << 16
    _a(c, 'a3', stats + INIT_STATE)
    c.emit('837e2800'); c.branch('0f85', 's_have')
    _a(c, 'ff05', stats + INIT_LOST)
    c.label('s_have')
    _a(c, '833d', stats + PENDING_E); c.emit('00'); c.branch('0f84', 's_native')
    _a(c, 'ff05', stats + INIT_AFTER_HOLD)
    c.label('s_native')
    c.emit('619d'); c.branch('e9', SUB_NATIVE)


def _capture_code(c, stats, p, counter, stamp, native):
    """Secondary-VT entry (ecx = entity+18): capture the INTRO entity, count, stamp, then the native method."""
    c.emit('9c60')
    c.emit('8b51f885d2'); c.branch('0f84', p + 'native')            # edx = data ([entity+10] = [ecx-8])
    _guid(c, 0x7A, INTRO_GUID, p + 'native')
    c.emit('8d41e8'); _a(c, 'a3', stats + INTRO_E)                  # INTRO_E = ecx - 18
    _a(c, 'ff05', stats + counter)
    _tick(c); _a(c, 'a3', stats + stamp)
    c.label(p + 'native')
    c.emit('619d'); c.branch('e9', native)


def make_streamed_code(c, stats):
    _capture_code(c, stats, 't_', STREAMED, T_STREAMED, STREAMED_NATIVE)


def make_instance_code(c, stats):
    _capture_code(c, stats, 'i_', INSTANCED, T_INSTANCE, INSTANCE_NATIVE)


def make_frame_code(c, stats):
    c.emit('9c60')
    _a(c, 'ff05', stats + FRAMES)
    _a(c, '8b35', stats + PENDING_E); c.emit('85f6'); c.branch('0f84', 'f_done')
    _tick(c); c.emit('89c3'); _a(c, '2b05', stats + PENDING_TICK); c.emit('89c7')   # ebx = now, edi = elapsed
    _intro_ready(c, stats, 'f_wait', 'f')
    _a(c, 'ff05', stats + REL_LOADED); c.branch('e9', 'f_release')
    c.label('f_wait')
    _a(c, '3b3d', stats + DROP_LIMIT); c.branch('0f83', 'f_drop')
    _a(c, '3b3d', stats + HOLD_LIMIT); c.branch('0f82', 'f_done')
    _a(c, '833d', stats + INIT_AFTER_HOLD); c.emit('00'); c.branch('0f85', 'f_done')
    _a(c, 'ff05', stats + REL_TIMEOUT)
    c.label('f_release')
    _a(c, 'c705', stats + PENDING_E); c.data += struct.pack('<I', 0)
    _a(c, '891d', stats + T_RELEASE)
    c.emit('813e'); c.data += struct.pack('<I', EVSYNC_VT); c.branch('0f85', 'f_stale')
    c.emit('8b561085d2'); c.branch('0f84', 'f_stale')
    _guid(c, 0x7A, EVSYNC_GUID, 'f_stale')
    _lan(c, 'f_done')
    c.emit('81ec300200008d6c241f83e5f00fae4500')                     # FXSAVE frame (ebp)
    c.emit('89f1'); c.branch('e8', SEND)                             # E11050(entity)
    c.emit('0fae4d0081c430020000')                                   # FXRSTOR, free frame
    c.branch('e9', 'f_done')
    c.label('f_stale')
    _a(c, 'ff05', stats + STALE); c.branch('e9', 'f_done')
    c.label('f_drop')
    _a(c, 'c705', stats + PENDING_E); c.data += struct.pack('<I', 0)
    _a(c, 'ff05', stats + DROPPED)
    c.label('f_done')
    c.emit('619d'); c.branch('e9', FRAME_TARGET)


def make_code(base, stats):
    """One code block with four entries at ENTRY_* offsets."""
    c = Code(base)
    for offset, maker in ((ENTRY_EVSYNC, make_evsync_code), (ENTRY_SUB, make_sub_code),
                          (ENTRY_STREAMED, make_streamed_code), (ENTRY_FRAME, make_frame_code),
                          (ENTRY_INSTANCE, make_instance_code)):
        if len(c.data) > offset: raise ValueError('entry %x overlaps' % offset)
        c.data += b'\xcc' * (offset - len(c.data))
        maker(c, stats)
    return c.finish()


def stats_init(mode=HOLD, hold_ms=HOLD_MS, drop_ms=DROP_MS):
    d = bytearray(STATS_SIZE)
    struct.pack_into('<I', d, MODE, mode)
    struct.pack_into('<2I', d, HOLD_LIMIT, hold_ms, drop_ms)
    return bytes(d)


def check(read):
    """Raises on unexpected native bytes; returns 'native' or 'patched' (EventSync slot)."""
    if read(EVSYNC_NATIVE, len(EVSYNC_HEAD)) != EVSYNC_HEAD: raise ValueError('E1C920 changed')
    if read(SUB_NATIVE, len(SUB_HEAD)) != SUB_HEAD: raise ValueError('E115E0 changed')
    if read(SUB_FORWARD[0], len(SUB_FORWARD[1])) != SUB_FORWARD[1]: raise ValueError('E116E7 forward changed')
    if read(STREAMED_NATIVE, len(STREAMED_HEAD)) != STREAMED_HEAD: raise ValueError('E1D070 changed')
    if read(INSTANCE_NATIVE, len(INSTANCE_HEAD)) != INSTANCE_HEAD: raise ValueError('E1CFB0 changed')
    if read(SEND, len(SEND_HEAD)) != SEND_HEAD: raise ValueError('E11050 changed')
    if read(TICK_IAT, 4) == b'\0' * 4: raise ValueError('GetTickCount IAT empty')
    slots = [struct.unpack('<I', read(s, 4))[0] for s in (EVSYNC_SLOT, SUB_SLOT, STREAMED_SLOT, INSTANCE_SLOT)]
    frame = read(FRAME_SITE, 5)
    if slots == [EVSYNC_NATIVE, SUB_NATIVE, STREAMED_NATIVE, INSTANCE_NATIVE] and frame == FRAME_CALL: return 'native'
    return 'patched'


def patch_client(raw, mode=HOLD):
    """Appends .tr106c/.tr106d; points the three slots and the frame CALL at the stubs."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    if check(pe.read) != 'native': raise ValueError('10.6 sites are not native')

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode), b'.tr106c', b'.tr106d')
    view = PE32(bytes(out))
    for slot, entry in ((EVSYNC_SLOT, ENTRY_EVSYNC), (SUB_SLOT, ENTRY_SUB), (STREAMED_SLOT, ENTRY_STREAMED),
                        (INSTANCE_SLOT, ENTRY_INSTANCE)):
        off = view.offset(slot, 4); out[off:off + 4] = struct.pack('<I', code_va + entry)
    off = view.offset(FRAME_SITE, 5)
    out[off:off + 5] = b'\xe8' + struct.pack('<i', code_va + ENTRY_FRAME - FRAME_SITE - 5)
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), mode=mode, gameplay_verified=False,
                            slots=[hex(EVSYNC_SLOT), hex(SUB_SLOT), hex(STREAMED_SLOT), hex(INSTANCE_SLOT)], frame=hex(FRAME_SITE))
