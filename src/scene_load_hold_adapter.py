"""CLIENT: table-driven scene-load hold (Claude 25.11.2026, offline): train106_sync_hold_adapter for every row of
scene_load_hold_table (atlas finding 4). See SZENEN-LADEN-UND-AUSSTEIGEN-2026-11-25.md section 1.

Same sites, same native functions and the same rule as train106 (OFFENE-HYPOTHESEN-2026-11-25.md section 1), per row:
  E1 ClientEventSync onEvent slot 253E6D4 (native E1C920): event Client 0xA23A0E7C of an entity whose data GUID is a
     row's EventSync (first matching row). Own sublevel entity of the row known, valid (VT 253E8C8, data GUID = row
     sublevel) and instantiated ([E+28] != 0) -> native. Otherwise, when holding is on for the row (stats MODE bit HOLD
     and (row flag HOLD or MODE bit OPTIN)), connected LAN client, no report of this row held yet and (row flag CHAL)
     current challenge [[28824E8]+10] GUID == row challenge: hold (PENDING = entity, `ret 4`).
  E2 ClientSubLevel onEvent slot 253E8D4 (E115E0), observe: captures every row's sublevel entity, counts events; the
     row's forwarded event (Init / Start): tick, state (+28, +34, +35), INIT_LOST when +28 == 0, INIT_AFTER_HOLD when
     a report of the row is held (the Out of another client has arrived).
  E3 slot 253E8BC (E1D070, streamed in) and E5 slot 253E8AC (E1CFB0, instance, writes +28), observe: entity + tick.
  E4 per-frame CALL E11B70 at E60AF7: per row with a held report: instantiated -> E11050(entity) (REL_LOADED); else
     without a forwarded event after the hold (INIT_AFTER_HOLD == 0) -> send after HOLD_MS (10 s) (REL_TIMEOUT), at
     any later frame too (review 25.11. finding 6: a frame that first runs after 30 s still sends); only when the
     forwarded event has arrived (the Out of another client) -> forget after DROP_MS (30 s) (DROPPED).
     The entity is re-validated (readable, VT 253E6C8, row EventSync GUID) and the LAN state re-checked before the
     send; FXSAVE around E11050.
Stored pointers (review 25.11. finding 7): the row's sublevel entity (R_SUB_E) is only trusted when
  * its memory and its data GUID are committed and readable (VirtualQuery, IAT 2A8B8E8, routine at ENTRY_READABLE,
    FXSAVE around the call) - a freed and released level heap never faults,
  * the VT is still 253E8C8 (destructor E114A0 -> base destructors rewrite the VT, so a freed entity fails) and the
    data GUID is the row sublevel,
  * it was captured in the current challenge (R_SUB_CHAL = [[28824E8]+10] at capture; both non-zero and different ->
    not ready, so an entity of another chapter is never taken as loaded),
  * and E2 has not seen its StreamOut 0x21F3F677 since (StreamOut clears R_SUB_E, R_SUB_OUT+1; the next event of the
    entity captures it again).
  A retry keeps the challenge data and normally the sublevel entity (the instance survives, OFFENE-HYPOTHESEN 1); its
  instance teardown (sub object slot 2, E1D020) clears +28 natively, so a live entity stays truthful. Cost of the
  epoch: an entity captured in an earlier challenge holds the report until its next event (the forwarded Init of the
  other client's Out re-captures it) or HOLD_MS.
Rows live in the data section (RW): the live tool can switch a row's flags without new code.
MODE 0 = observe only (all rows). Not compatible with train106 in the same image (same slots; patch_client refuses).
The 10.6 row behaves like train106 (tests run the train106 scenarios on it); deliberate differences: the late-frame
send (finding 6) and the pointer checks above.
Not live-tested, not in the package. Live: scene_load_hold_live.py.
"""
import struct
from checkpoint_humans_adapter import Code
import scene_load_hold_table as table
from train106_sync_hold_adapter import (EVSYNC_SLOT, EVSYNC_NATIVE, EVSYNC_VT, SUB_SLOT, SUB_NATIVE, SUB_VT,
                                        STREAMED_SLOT, STREAMED_NATIVE, SUB_SECONDARY_VT, INSTANCE_SLOT,
                                        INSTANCE_NATIVE, FRAME_SITE, FRAME_TARGET, SEND, ONLINE, TICK_IAT,
                                        CLIENT_EVENT, INIT_EVENT, LOAD_EVENT, FRAME_CALL, INSTANCE, LOAD_REQ,
                                        STREAMED_IN, HOLD_MS, DROP_MS, check as _check_sites)

CHALLENGE = 0x28824E8
VQUERY_IAT = 0x2A8B8E8                 # KERNEL32!VirtualQuery (client R2 / 0.7.14, checked by import name)
STREAM_OUT = 0x21F3F677                # ClientSubLevelEntity StreamOut (handled by E115E0 itself)
HOLD, OPTIN = 1, 2                     # stats MODE bits
ROW_HOLD, ROW_CHAL = table.HOLD, table.CHAL
# header (RW)
MODE, FRAMES, NROWS, HOLD_LIMIT, DROP_LIMIT, WRONG_CHAL, LAST_ROW = 0, 4, 8, 0xC, 0x10, 0x14, 0x18
ROWS_OFF, ROW_SIZE, MAX_ROWS = 0x40, 0xA0, 16
# row fields
R_SYNC, R_SUB, R_CHAL, R_FLAGS, R_EVENT = 0x00, 0x10, 0x20, 0x30, 0x34
R_SUB_E, R_PENDING_E, R_PENDING_TICK = 0x38, 0x3C, 0x40
R_REPORTS, R_HELD, R_REL_LOADED, R_REL_TIMEOUT, R_DROPPED, R_STALE = 0x44, 0x48, 0x4C, 0x50, 0x54, 0x58
R_SUB_EVENTS, R_INIT_COUNT, R_INIT_LOST, R_INIT_AFTER_HOLD, R_INIT_STATE, R_LAST_EVENT = 0x5C, 0x60, 0x64, 0x68, 0x6C, 0x70
R_STREAMED, R_INSTANCED, R_T_REPORT, R_T_INIT, R_T_STREAMED, R_T_INSTANCE, R_T_RELEASE = 0x74, 0x78, 0x7C, 0x80, 0x84, 0x88, 0x8C
R_SUB_CHAL, R_SUB_OUT = 0x90, 0x94     # review 25.11.: challenge data at capture, StreamOut clears
# 25.11. review fix: entries moved (larger E1/E2/E4), shared pointer check routine at ENTRY_READABLE
ENTRY_EVSYNC, ENTRY_SUB, ENTRY_STREAMED, ENTRY_FRAME, ENTRY_INSTANCE, ENTRY_READABLE = 0, 0x300, 0x480, 0x580, 0x800, 0x900
ENTITY_SPAN, GUID_SPAN = 0x2C, 0x10    # bytes read from an entity (VT .. +28) / the data GUID at [data-10]


def readable_code(c):
    """Routine: eax = first byte, ecx = byte count. ZF = 1 when [eax, eax+ecx) lies in one committed, readable,
    non-guard region (VirtualQuery). Keeps every register (eax/ecx included) and the stack, clobbers EFLAGS only.
    FXSAVE around the call (WOW64 transition), 0x260 bytes of stack."""
    c.emit('50515257')                                               # push eax, ecx, edx, edi
    c.emit('81ec300200008d7c241f83e7f00fae07')                       # FXSAVE frame (edi)
    c.emit('83ec1c')                                                 # MEMORY_BASIC_INFORMATION at [esp]
    c.emit('6a1c8d54240452' '50')                                    # VirtualQuery(eax, &mbi, 1C)
    c.emit('ff15'); c.data += struct.pack('<I', VQUERY_IAT)
    c.emit('85c0'); c.branch('0f84', 'rd_bad')
    c.emit('817c241000100000'); c.branch('0f85', 'rd_bad')          # State == MEM_COMMIT
    c.emit('f744241401010000'); c.branch('0f85', 'rd_bad')          # not PAGE_NOACCESS / PAGE_GUARD
    c.emit('f7442414ee000000'); c.branch('0f84', 'rd_bad')          # a readable protection
    c.emit('8b04240344240c')                                         # eax = BaseAddress + RegionSize
    c.emit('8b942458020000' '03942454020000'); c.branch('0f82', 'rd_bad')   # edx = first + count (no wrap)
    c.emit('39d0'); c.branch('0f82', 'rd_bad')                       # region ends before the last byte
    c.emit('39c0'); c.branch('e9', 'rd_done')                        # ZF = 1
    c.label('rd_bad'); c.emit('85e4')                                # ZF = 0
    c.label('rd_done')
    c.emit('8d64241c' '0fae0f' '8da42430020000')                     # free mbi, FXRSTOR, free frame (flags kept)
    c.emit('5f5a5958c3')


def emit_readable(c, base, count, fail):
    """eax = pointer: jumps to fail unless count bytes from eax are readable. Clobbers ecx (count)."""
    _a(c, 'b9', count); c.branch('e8', base + ENTRY_READABLE); c.branch('0f85', fail)


def iat_name(raw, va):
    """Function name of the import thunk at va (file is not bound) or None."""
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw)); e = struct.unpack_from('<I', raw, 0x3C)[0]
    imp = struct.unpack_from('<I', raw, e + 24 + 96 + 8)[0]
    u = lambda rva, n=4: pe.read(pe.base + rva, n)
    i = 0
    while True:
        oft, _, _, _, ft = struct.unpack('<5I', u(imp + 20 * i, 20)); i += 1
        if not ft: return None
        k = 0
        while struct.unpack('<I', u(ft + 4 * k))[0]: k += 1
        if ft <= va - pe.base < ft + 4 * k:
            thunk = struct.unpack('<I', u((oft or ft) + 4 * ((va - pe.base - ft) // 4)))[0]
            return None if thunk & 0x80000000 else u(thunk + 2, 64).split(b'\0')[0].decode()


def check_vquery(raw):
    if iat_name(raw, VQUERY_IAT) != 'VirtualQuery': raise ValueError('IAT 2A8B8E8 is not VirtualQuery')


def _a(c, op, value):
    c.emit(op); c.data += struct.pack('<I', value)


def _r(c, op, field, tail=''):
    """op [ebp+disp32] (modrm with rm=101/mod=10 already in op), optional immediate tail."""
    c.emit(op); c.data += struct.pack('<I', field); c.emit(tail)


def _match(c, ptr, field, scratch, fail):
    """Compare the 16 GUID bytes at [ptr-10] with [ebp+field]. ptr/scratch: register numbers (0 eax .. 7 edi)."""
    for i in range(4):
        c.emit('8b%02x%02x' % (0x40 | scratch << 3 | ptr, (0xF0 + 4 * i) & 0xFF))           # mov scratch,[ptr-10+4i]
        c.emit('3b%02x' % (0x80 | scratch << 3 | 5)); c.data += struct.pack('<I', field + 4 * i)  # cmp scratch,[ebp+f]
        c.branch('0f85', fail)


EAX, ECX, EDX, EBX, ESP, EBP, ESI, EDI = range(8)


def _lan(c, fail):
    _a(c, 'a1', ONLINE); c.emit('85c0'); c.branch('0f84', fail)
    c.emit('80780800'); c.branch('0f85', fail)
    c.emit('83b8a400000003'); c.branch('0f85', fail)


def _tick(c):
    c.emit('ff15'); c.data += struct.pack('<I', TICK_IAT)          # eax = GetTickCount(), ecx/edx clobbered


def _challenge(c, p):
    """eax = current challenge data [[28824E8]+10] or 0 (controller missing)."""
    _a(c, 'a1', CHALLENGE); c.emit('85c0'); c.branch('0f84', p + 'c0')
    c.emit('8b4010'); c.label(p + 'c0')


def _capture(c, p):
    """[ebp+R_SUB_E] = esi, [ebp+R_SUB_CHAL] = current challenge data. Clobbers eax."""
    _r(c, '89b5', R_SUB_E); _challenge(c, p); _r(c, '8985', R_SUB_CHAL)


def _sub_ready(c, p, not_ready):
    """Jumps to not_ready unless the row's SUB_E is a readable, valid ClientSubLevelEntity of the row sublevel,
    captured in the current challenge (when both are known), with +28. ebp = row. Clobbers eax, ecx, edx."""
    _challenge(c, p); c.emit('85c0'); c.branch('0f84', p + 'epoch_ok')
    _r(c, '8b8d', R_SUB_CHAL); c.emit('85c9'); c.branch('0f84', p + 'epoch_ok')
    c.emit('39c8'); c.branch('0f85', not_ready)                     # captured in another challenge
    c.label(p + 'epoch_ok')
    _r(c, '8b85', R_SUB_E); c.emit('85c0'); c.branch('0f84', not_ready)
    emit_readable(c, c.base, ENTITY_SPAN, not_ready)                 # freed and released: never read
    c.emit('8138'); c.data += struct.pack('<I', SUB_VT); c.branch('0f85', not_ready)
    c.emit('8b501085d2'); c.branch('0f84', not_ready)
    c.emit('92'); _a(c, '2d', GUID_SPAN); emit_readable(c, c.base, GUID_SPAN, not_ready)   # eax = data-10, edx = E
    _a(c, '05', GUID_SPAN); c.emit('92')                             # eax = E, edx = data again
    _match(c, EDX, R_SUB, ECX, not_ready)
    c.emit('83782800'); c.branch('0f84', not_ready)


def _rows(c, stats, counter):
    """ebp = first row, counter register = row count."""
    _a(c, 'bd', stats + ROWS_OFF)
    c.emit('8b%02x' % (0x05 | counter << 3)); c.data += struct.pack('<I', stats + NROWS)


# Only used with the isolated train_retry test variant. Two reserved dwords per row.
R_TRAIN_RETRY, R_PENDING_CHAL = 0x98, 0x9C


def make_evsync_code(c, stats, *, train_retry=False):
    c.emit('9c60'); c.emit('89ce')                                  # esi = entity
    c.emit('8b442428817804'); c.data += struct.pack('<I', CLIENT_EVENT); c.branch('0f85', 'e_native')
    c.emit('8b561085d2'); c.branch('0f84', 'e_native')              # edx = data
    _rows(c, stats, EBX)
    c.label('e_loop'); c.emit('85db'); c.branch('0f84', 'e_native')
    _match(c, EDX, R_SYNC, EAX, 'e_next'); c.branch('e9', 'e_found')
    c.label('e_next'); _a(c, '81c5', ROW_SIZE); c.emit('4b'); c.branch('e9', 'e_loop')
    c.label('e_found')
    _r(c, 'ff85', R_REPORTS)
    _tick(c); _r(c, '8985', R_T_REPORT); c.emit('89c3')             # ebx = now
    _a(c, 'f605', stats + MODE); c.emit('%02x' % HOLD); c.branch('0f84', 'e_native')
    _r(c, 'f685', R_FLAGS, '%02x' % ROW_HOLD); c.branch('0f85', 'e_rowhold')
    _a(c, 'f605', stats + MODE); c.emit('%02x' % OPTIN); c.branch('0f84', 'e_native')
    c.label('e_rowhold')
    _lan(c, 'e_native')
    _r(c, '83bd', R_PENDING_E, '00')
    if train_retry:
        c.branch('0f84', 'e_first')
        _r(c, '83bd', R_TRAIN_RETRY, '00'); c.branch('0f84', 'e_native')
        # Preserve the first deadline on duplicates. Different instance takes over.
        _r(c, '39b5', R_PENDING_E); c.branch('0f85', 'e_replace')
        _challenge(c, 'e_retry_'); c.emit('85c0'); c.branch('0f84', 'e_swallow')
        _r(c, '83bd', R_PENDING_CHAL, '00'); c.branch('0f84', 'e_swallow')
        _r(c, '3985', R_PENDING_CHAL); c.branch('0f84', 'e_swallow')
        c.label('e_replace')
        _r(c, 'c785', R_PENDING_E, '00000000'); _r(c, 'ff85', R_DROPPED)
        c.label('e_first')
    else:
        c.branch('0f85', 'e_native')  # one held report per row
    _r(c, 'f685', R_FLAGS, '%02x' % ROW_CHAL); c.branch('0f84', 'e_chal_ok')
    _a(c, 'a1', CHALLENGE); c.emit('85c0'); c.branch('0f84', 'e_wrong')
    c.emit('8b401085c0'); c.branch('0f84', 'e_wrong')
    _match(c, EAX, R_CHAL, ECX, 'e_wrong'); c.branch('e9', 'e_chal_ok')
    c.label('e_wrong'); _a(c, 'ff05', stats + WRONG_CHAL); c.branch('e9', 'e_native')
    c.label('e_chal_ok')
    _sub_ready(c, 'e_sr_', 'e_hold')
    c.branch('e9', 'e_native')
    c.label('e_hold')
    if train_retry:
        _r(c, '83bd', R_TRAIN_RETRY, '00'); c.branch('0f84', 'e_save')
        _r(c, 'c785', R_PENDING_CHAL, '00000000')
        _challenge(c, 'e_train_'); c.emit('85c0'); c.branch('0f84', 'e_save')
        c.branch('e8', 'train_bind')
        c.label('e_save')
    _r(c, '89b5', R_PENDING_E); _r(c, '899d', R_PENDING_TICK)
    _r(c, 'c785', R_INIT_AFTER_HOLD); c.data += struct.pack('<I', 0)
    _r(c, 'ff85', R_HELD)
    c.emit('89e8'); _a(c, '2d', stats); _a(c, 'a3', stats + LAST_ROW)   # row offset of the last hold
    c.label('e_swallow'); c.emit('619dc20400')
    c.label('e_native')
    c.emit('619d'); c.branch('e9', EVSYNC_NATIVE)


def make_sub_code(c, stats):
    c.emit('9c60'); c.emit('89ce')
    c.emit('8b561085d2'); c.branch('0f84', 's_native')
    c.emit('8b4424288b7804')                                        # edi = event id
    _rows(c, stats, EBX)
    c.label('s_loop'); c.emit('85db'); c.branch('0f84', 's_native')
    _match(c, EDX, R_SUB, EAX, 's_next')
    _r(c, 'ff85', R_SUB_EVENTS); _r(c, '89bd', R_LAST_EVENT)
    c.emit('81ff'); c.data += struct.pack('<I', STREAM_OUT); c.branch('0f85', 's_capture')
    _r(c, 'c785', R_SUB_E); c.data += struct.pack('<I', 0)          # unload: forget the entity until its next event
    _r(c, 'c785', R_SUB_CHAL); c.data += struct.pack('<I', 0)
    _r(c, 'ff85', R_SUB_OUT); c.branch('e9', 's_next')
    c.label('s_capture')
    _capture(c, 's_cap_')
    _r(c, '3bbd', R_EVENT); c.branch('0f85', 's_next')
    _r(c, 'ff85', R_INIT_COUNT)
    c.emit('52'); _tick(c); c.emit('5a'); _r(c, '8985', R_T_INIT)
    c.emit('31c0837e280074' '02' 'b001')                             # al = (+28 != 0)
    c.emit('8a6634')                                                 # ah = +34
    c.emit('0fb64e35c1e11009c8')                                     # eax |= (+35) << 16
    _r(c, '8985', R_INIT_STATE)
    c.emit('837e2800'); c.branch('0f85', 's_have')
    _r(c, 'ff85', R_INIT_LOST)
    c.label('s_have')
    _r(c, '83bd', R_PENDING_E, '00'); c.branch('0f84', 's_next')
    _r(c, 'ff85', R_INIT_AFTER_HOLD)
    c.label('s_next'); _a(c, '81c5', ROW_SIZE); c.emit('4b'); c.branch('e9', 's_loop')
    c.label('s_native')
    c.emit('619d'); c.branch('e9', SUB_NATIVE)


def _capture_code(c, stats, p, counter, stamp, native):
    """Secondary-VT entry (ecx = entity+18): capture the row entity, count, stamp, then the native method."""
    c.emit('9c60')
    c.emit('8b51f885d2'); c.branch('0f84', p + 'native')            # edx = data ([entity+10] = [ecx-8])
    c.emit('8d71e8')                                                 # esi = entity
    _rows(c, stats, EBX)
    c.label(p + 'loop'); c.emit('85db'); c.branch('0f84', p + 'native')
    _match(c, EDX, R_SUB, EAX, p + 'next')
    _capture(c, p + 'cap_'); _r(c, 'ff85', counter)
    c.emit('52'); _tick(c); c.emit('5a'); _r(c, '8985', stamp)
    c.label(p + 'next'); _a(c, '81c5', ROW_SIZE); c.emit('4b'); c.branch('e9', p + 'loop')
    c.label(p + 'native')
    c.emit('619d'); c.branch('e9', native)


def make_streamed_code(c, stats):
    _capture_code(c, stats, 't_', R_STREAMED, R_T_STREAMED, STREAMED_NATIVE)


def make_instance_code(c, stats):
    _capture_code(c, stats, 'i_', R_INSTANCED, R_T_INSTANCE, INSTANCE_NATIVE)


def make_frame_code(c, stats, *, train_retry=False):
    c.emit('9c60')
    _a(c, 'ff05', stats + FRAMES)
    _rows(c, stats, EBX)
    c.label('f_loop'); c.emit('85db'); c.branch('0f84', 'f_done')
    _r(c, '8bb5', R_PENDING_E); c.emit('85f6'); c.branch('0f84', 'f_next')
    c.emit('53')                                                     # keep the row counter
    _tick(c); c.emit('89c3'); _r(c, '2b85', R_PENDING_TICK); c.emit('89c7')   # ebx = now, edi = elapsed
    if train_retry:
        _r(c, '83bd', R_PENDING_CHAL, '00'); c.branch('0f84', 'f_epoch_ok')
        _challenge(c, 'f_train_'); c.emit('85c0'); c.branch('0f84', 'f_epoch_ok')
        _r(c, '3985', R_PENDING_CHAL); c.branch('0f85', 'f_drop')
        c.label('f_epoch_ok')
    _sub_ready(c, 'f_sr_', 'f_wait')
    _r(c, 'ff85', R_REL_LOADED); c.branch('e9', 'f_release')
    c.label('f_wait')
    _r(c, '83bd', R_INIT_AFTER_HOLD, '00'); c.branch('0f85', 'f_after')   # review 25.11. finding 6
    _a(c, '3b3d', stats + HOLD_LIMIT); c.branch('0f82', 'f_cont')         # no Out of another client: send at 10 s
    _r(c, 'ff85', R_REL_TIMEOUT); c.branch('e9', 'f_release')             # ... or at any later frame
    c.label('f_after')
    _a(c, '3b3d', stats + DROP_LIMIT); c.branch('0f83', 'f_drop')         # Out came from another client: forget
    c.branch('e9', 'f_cont')
    c.label('f_release')
    _r(c, 'c785', R_PENDING_E); c.data += struct.pack('<I', 0)
    _r(c, '899d', R_T_RELEASE)
    c.emit('89f0'); emit_readable(c, c.base, 0x14, 'f_stale')                 # held entity freed meanwhile
    c.emit('813e'); c.data += struct.pack('<I', EVSYNC_VT); c.branch('0f85', 'f_stale')
    c.emit('8b561085d2'); c.branch('0f84', 'f_stale')
    c.emit('89d0'); _a(c, '2d', GUID_SPAN); emit_readable(c, c.base, GUID_SPAN, 'f_stale')
    _match(c, EDX, R_SYNC, EAX, 'f_stale')
    _lan(c, 'f_cont')
    c.emit('81ec300200008d7c241f83e7f00fae07')                       # FXSAVE frame (edi; ebp = row stays)
    c.emit('89f1'); c.branch('e8', SEND)                             # E11050(entity), callee keeps edi/ebp
    c.emit('0fae0f81c430020000')                                     # FXRSTOR, free frame
    c.branch('e9', 'f_cont')
    c.label('f_stale')
    _r(c, 'ff85', R_STALE); c.branch('e9', 'f_cont')
    c.label('f_drop')
    _r(c, 'c785', R_PENDING_E); c.data += struct.pack('<I', 0)
    _r(c, 'ff85', R_DROPPED)
    c.label('f_cont'); c.emit('5b')
    c.label('f_next'); _a(c, '81c5', ROW_SIZE); c.emit('4b'); c.branch('e9', 'f_loop')
    c.label('f_done')
    c.emit('619d'); c.branch('e9', FRAME_TARGET)


def _train_bind(c):
    # Bind only if 10.6 has started. Previous chapter data may still be current.
    # Shared helper in the unused tail of the instance entry, outside the E1 hot path.
    c.label('train_bind')
    c.emit('83e810')
    emit_readable(c, c.base, GUID_SPAN, 'train_done')
    c.emit('565789c68d7d206a0459fcf3a75f5e')  # compare 4 dwords [eax] vs row+20h, preserve esi and edi
    c.branch('0f85', 'train_done')
    c.emit('83c010'); _r(c, '8985', R_PENDING_CHAL)
    c.label('train_done'); c.emit('c3')


def make_code(base, stats, *, train_retry=False):
    c = Code(base)
    for offset, maker in ((ENTRY_EVSYNC, make_evsync_code), (ENTRY_SUB, make_sub_code),
                          (ENTRY_STREAMED, make_streamed_code), (ENTRY_FRAME, make_frame_code),
                          (ENTRY_INSTANCE, make_instance_code), (ENTRY_READABLE, lambda c, _s: readable_code(c))):
        if len(c.data) > offset: raise ValueError('entry %x overlaps' % offset)
        c.data += b'\xcc' * (offset - len(c.data))
        if maker in (make_evsync_code, make_frame_code):
            maker(c, stats, train_retry=train_retry)
        else:
            maker(c, stats)
            if train_retry and maker is make_instance_code: _train_bind(c)
    return c.finish()


def stats_init(rows=None, mode=HOLD, hold_ms=HOLD_MS, drop_ms=DROP_MS, *, train_retry=False):
    rows = table.rows() if rows is None else rows
    if not 0 < len(rows) <= MAX_ROWS: raise ValueError('1..%d rows' % MAX_ROWS)
    d = bytearray(ROWS_OFF + ROW_SIZE * MAX_ROWS)
    struct.pack_into('<3I', d, MODE, mode, 0, len(rows))
    struct.pack_into('<2I', d, HOLD_LIMIT, hold_ms, drop_ms)
    for i, r in enumerate(rows):
        o = ROWS_OFF + i * ROW_SIZE
        if train_retry and r['sync'] == table.rows(['10.6'])[0]['sync']:
            struct.pack_into('<I', d, o + R_TRAIN_RETRY, 1)
        d[o + R_SYNC:o + R_SYNC + 16] = r['sync'].bytes_le
        d[o + R_SUB:o + R_SUB + 16] = r['sub'].bytes_le
        d[o + R_CHAL:o + R_CHAL + 16] = r['challenge'].bytes_le
        struct.pack_into('<2I', d, o + R_FLAGS, r['flags'], r['event'])
    return bytes(d)


def row_offset(index):
    return ROWS_OFF + index * ROW_SIZE


def check(read):
    """Same native anchors as train106. Returns 'native' or 'patched'."""
    return _check_sites(read)


def patch_client(raw, rows=None, mode=HOLD, *, train_retry=False):
    """Appends .slhldc/.slhldd. train_retry is an offline-only candidate, disabled by default."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    if check(pe.read) != 'native': raise ValueError('scene-load sites are not native (train106 already applied?)')
    check_vquery(bytes(raw))
    rows = table.rows() if rows is None else rows

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000, train_retry=train_retry)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(rows, mode, train_retry=train_retry), b'.slhldc', b'.slhldd')
    view = PE32(bytes(out))
    for slot, entry in ((EVSYNC_SLOT, ENTRY_EVSYNC), (SUB_SLOT, ENTRY_SUB), (STREAMED_SLOT, ENTRY_STREAMED),
                        (INSTANCE_SLOT, ENTRY_INSTANCE)):
        off = view.offset(slot, 4); out[off:off + 4] = struct.pack('<I', code_va + entry)
    off = view.offset(FRAME_SITE, 5)
    out[off:off + 5] = b'\xe8' + struct.pack('<i', code_va + ENTRY_FRAME - FRAME_SITE - 5)
    info = dict(code=hex(code_va), stats=hex(data_va), mode=mode, gameplay_verified=False,
                rows=[(r['name'], r['bundle'], r['flags']) for r in rows])
    if train_retry: info['train_retry'] = True
    return bytes(out), info
