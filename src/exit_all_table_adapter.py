"""SERVER candidate (Claude 25.11.2026, offline): table-driven variant of fix B (vegas_qte_exit_all_adapter): the
'leave the car' event 0x50666858 of a table VehicleInteraction applies to every human. Atlas finding 3 (3.52 pattern
in 3.53, 10.5, 10.6). LIVE-TEST ONLY, not for the package before the 3.52 live check of fix B.
See SZENEN-LADEN-UND-AUSSTEIGEN-2026-11-25.md section 2.

Native [C] ServerVehicleInteractionEntity (VT 25B7E68, data getter slot 5 EDB8B0 = [this+10]) onEvent 13E2A70,
branch 0x50666858 (13E2B70): non-player event -> ONE player = 132AC60 (story player, with host_first_human the HOST),
vt+0C true -> 12DA0A0(P, 1, 1). Every other human stays in his car.
Patch: CALL 132AC60 at 13E2BAE (EDI = entity) -> stub: native selector -> P (returned unchanged, the native code then
ejects P as before). Only in the server story context [28E5C80] (VT 25B6D50) and only when (current challenge
[[ctx]+10] GUID, entity data GUID [[EDI+10]-10]) is a table row with flag ENABLED, MODE bit ON and 2..64 humans in
ServerPlayerManager[28A3220]+78..7C (+260 == 0): every other human H with H->vt+0C() true gets 12DA0A0(H, 1, 1) first.
Unlike fix B there is no GameplayType test (3.53 is a NIS, 10.5 Survival): the row key is the scope.
Rows live in the RW data section (live tools can flip ENABLED). Same site as fix B: mutually exclusive.
"""
import struct
import uuid
from checkpoint_humans_adapter import Code, story_guard
from pause_ai_adapter import absolute
from vegas_qte_exit_all_adapter import SITE, SELECTOR, EXIT, HANDLER, ORIGINAL, PLAYERS, call_patch

EXIT_EVENT, ENTER_EVENT = 0x50666858, 0x79087890
ENABLED = 1
ON = 1
# (challenge, challenge GUID, VehicleInteraction GUID, source of the 0x50666858, default flags, why)
ROWS = (
    ('3.52', 'd92d87bd-af0a-4ee7-ad4a-1ea69c416d31', '4ad237b3-d079-4544-b8db-bde777af74cf',
     'VEGASOOC Start (challenge OnStart)', ENABLED, 'fix B: on-foot chase, guest must leave the car (VEGAS-QTE-3-52)'),
    ('3.53', '9d4860fd-d95f-4251-b098-7bb1f19907ab', 'b3ab371a-1fc8-4336-9a7e-3efc4d2c41b0',
     'Challenge cfbd087d 0x1c3da53e (car select start)', ENABLED,
     'in-fiction car select (UI at every client) starts on foot; stage end follows (frontend reload)'),
    ('10.5', '28ff8b76-510f-40cf-979e-3f061eade803', '7cb357fd-30b2-4047-9977-bb5dac8904b5',
     'Challenge 615865f1 OnFail', 0,
     'exit only on FAIL (busted); the retry re-enters via 0x79087890 on OnStart, which guest_script_vehicle_adapter '
     'already spreads over all humans. Value low, opt-in after the live check.'),
    ('10.6', '1c32c269-918f-413b-9067-cc6fbc582125', 'cb6d66cc-c6c7-4f19-b11b-3224ef64edc4',
     'EventSync 844ba05f Out (train scene start)', ENABLED,
     'train OOC on foot; same EventSync as the scene-load hold (a second Out finds nobody in a car: no-op)'),
)
# data layout
MODE, CALLS, NROWS, NO_ROW, NO_VEHICLE, LAST_ROW, CUR_ROW = 0, 4, 8, 0xC, 0x10, 0x14, 0x18
ROWS_OFF, ROW_SIZE = 0x40, 0x40
R_CHAL, R_ENTITY, R_FLAGS, R_MATCHED, R_ARMED, R_EJECTED, R_DISABLED = 0, 0x10, 0x20, 0x24, 0x28, 0x2C, 0x30


def rows():
    return [dict(name=n, challenge=uuid.UUID(c), entity=uuid.UUID(e), source=s, flags=f, why=w)
            for n, c, e, s, f, w in ROWS]


def data_init(table=None, mode=ON):
    table = rows() if table is None else table
    d = bytearray(ROWS_OFF + ROW_SIZE * len(table))
    struct.pack_into('<3I', d, MODE, mode, 0, len(table))
    for i, r in enumerate(table):
        o = ROWS_OFF + i * ROW_SIZE
        d[o + R_CHAL:o + R_CHAL + 16] = r['challenge'].bytes_le
        d[o + R_ENTITY:o + R_ENTITY + 16] = r['entity'].bytes_le
        struct.pack_into('<I', d, o + R_FLAGS, r['flags'])
    return bytes(d)


def _match(c, ptr_modrm_base, field, fail):
    """cmp 16 bytes at [ptr-10] with [esi+field]; ptr in eax (0) or edx (2); scratch ebx."""
    for i in range(4):
        c.emit('8b%02x%02x' % (0x58 | ptr_modrm_base, 0xF0 + 4 * i))        # mov ebx,[ptr-10+4i]
        c.emit('3b9e'); c.data += struct.pack('<I', field + 4 * i)            # cmp ebx,[esi+field]
        c.branch('0f85', fail)


def make_code(base, data):
    c = Code(base)
    c.branch('e8', SELECTOR)                        # native story player, ECX = player manager as at the site
    c.emit('9c60')                                  # EAX (P) is restored by POPAD
    absolute(c, 'ff05', data + CALLS)
    c.emit('85c0'); c.branch('0f84', 'done')
    c.emit('89c5')                                  # ebp = P
    story_guard(c, 'done')                          # eax = ServerStoryModeContext
    c.emit('8b401085c0'); c.branch('0f84', 'done')  # eax = challenge data
    c.emit('8b571085d2'); c.branch('0f84', 'done')  # edx = entity data ([edi+10], getter EDB8B0)
    absolute(c, 'be', data + ROWS_OFF); absolute(c, '8b0d', data + NROWS)
    c.label('row'); c.emit('85c9'); c.branch('0f84', 'no_row')
    _match(c, 0, R_CHAL, 'row_next'); _match(c, 2, R_ENTITY, 'row_next')
    c.branch('e9', 'found')
    c.label('row_next'); absolute(c, '81c6', ROW_SIZE); c.emit('49'); c.branch('e9', 'row')
    c.label('no_row'); absolute(c, 'ff05', data + NO_ROW); c.branch('e9', 'done')
    c.label('found')
    c.emit('ff86'); c.data += struct.pack('<I', R_MATCHED)
    absolute(c, '8935', data + CUR_ROW)
    c.emit('f686'); c.data += struct.pack('<I', R_FLAGS); c.emit('%02x' % ENABLED); c.branch('0f84', 'disabled')
    absolute(c, 'f605', data + MODE); c.emit('%02x' % ON); c.branch('0f84', 'disabled')
    absolute(c, '8b35', PLAYERS); c.emit('85f6'); c.branch('0f84', 'done')
    c.emit('8b5e788b7e7c85db'); c.branch('0f84', 'done')
    c.emit('89fa29da'); c.branch('0f82', 'done')
    c.emit('81fa00010000'); c.branch('0f87', 'done')
    c.emit('f6c203'); c.branch('0f85', 'done')
    c.emit('31c989de')                              # count humans: ecx = 0, esi = begin
    c.label('count'); c.emit('39fe'); c.branch('0f84', 'counted')
    c.emit('8b0683c60485c0'); c.branch('0f84', 'count')
    c.emit('80b86002000000'); c.branch('0f85', 'count')
    c.emit('41'); c.branch('e9', 'count')
    c.label('counted'); c.emit('83f902'); c.branch('0f82', 'done')
    absolute(c, 'a1', data + CUR_ROW); c.emit('ff40%02x' % R_ARMED)
    c.emit('2d'); c.data += struct.pack('<I', data); absolute(c, 'a3', data + LAST_ROW)
    c.emit('89de')                                  # esi = begin
    c.label('next'); c.emit('39fe'); c.branch('0f84', 'done')
    c.emit('8b0683c60485c0'); c.branch('0f84', 'next')
    c.emit('80b86002000000'); c.branch('0f85', 'next')
    c.emit('39e8'); c.branch('0f84', 'next')        # story player: native path below the site
    c.emit('89c18b11ff520c84c0'); c.branch('0f84', 'no_vehicle')   # H->vt+0C()
    c.emit('8b4efc6a016a01'); c.branch('e8', EXIT)  # 12DA0A0(H, 1, 1), thiscall RET 8
    absolute(c, 'a1', data + CUR_ROW); c.emit('ff40%02x' % R_EJECTED); c.branch('e9', 'next')
    c.label('no_vehicle'); absolute(c, 'ff05', data + NO_VEHICLE); c.branch('e9', 'next')
    c.label('disabled'); c.emit('ff86'); c.data += struct.pack('<I', R_DISABLED)
    c.label('done'); c.emit('619dc3')
    return c.finish()


def patch_server(raw, table=None, mode=ON):
    """Offline image: append .exalltc/.exalltd and redirect the CALL at 13E2BAE. Returns (bytes, report)."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(raw)
    if pe.read(SITE, 5) != ORIGINAL: raise ValueError('13E2BAE is not CALL 132AC60 (fix B already applied?)')
    if pe.read(SITE - 6, 6) != bytes.fromhex('8b0d') + struct.pack('<I', PLAYERS): raise ValueError('player manager load changed')
    if pe.read(SITE + 5, 12) != bytes.fromhex('8bf08b168b420c8bceffd084'): raise ValueError('native exit path changed')
    if pe.read(0x13E2A7A, 2) != bytes.fromhex('8bf9'): raise ValueError('EDI is no longer the entity')
    if pe.read(0xEDB8B0, 4) != bytes.fromhex('8b4110c3'): raise ValueError('data getter EDB8B0 changed')
    if struct.unpack('<I', pe.read(0x25B7E68 + 0x14, 4))[0] != 0xEDB8B0: raise ValueError('VehicleInteraction VT changed')
    d = data_init(table, mode)
    out, code, data = append_sections(raw, lambda c, dd: make_code(c, dd or c + 0x10000), d, b'.exalltc', b'.exalltd')
    out = bytearray(out)
    off = PE32(bytes(out)).offset(SITE, 5); out[off:off + 5] = call_patch(code)
    return bytes(out), dict(site=hex(SITE), code=hex(code), data=hex(data), installed=False, gameplay_verified=False,
                            rows=[(r[0], r[4]) for r in ROWS] if table is None else [(r['name'], r['flags']) for r in table])
