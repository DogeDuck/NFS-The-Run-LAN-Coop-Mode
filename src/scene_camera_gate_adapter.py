"""K1 scene-camera gate (Claude 18.11.2026 night, topic E, OFFLINE ONLY). Basis: KAMERAS-UEBERGAENGE-2026-11-18.md.

Problem [D][C][L]: the 1.51 garage intro (SM_1_5_NIS_GETTONOBHILL) films shots 1-10 with world-space ANT cameras
(NFSAntCamera_Prefab, link 0xB36BA28C per shot). Shot 5 (CinebotStateLogic dd363a3f, SC015_hoodslam_Mode) and
shots 7/9 (07f88384, Playbook_dashboard_nonoise_mode) push a Cinebot mode instead, whose rig sits ON the target
car (TorusTransposer BONE_DASHBOARD / CAMERA_HOOD, FOV 20, radius <= 1 m).
  CinebotStateLogicEntity VT 2581C20, onEvent slot 2581C2C = 11540A0: Begin 0x0C9380A2 resolves the optional link
  0x85DD5EE7 (not connected in the data); without it 1179400 pushes Mode onto the CURRENT camera
  [[28A1940]]->vt+14 = EF3930 = [288D0F0+0x184] (camera stack top, set by F090F0). End 0x0B87A32A -> 1178840, a
  no-op when nothing was pushed ([esi] == 0 -> 1178893).
  The current camera belongs to the local view, so the rig films the OWN car. In solo the own car is the hero (#7).
  In co-op the hero is the player-slot spawner (#7, F1 aliases it to the HOST car on the HOST client only), so on the
  GUEST these shots show the inside/hood of the GUEST's own car, wherever it stands (screenshot 17./18.11.).
Fix (smallest): on the GUEST only, swallow Begin for exactly these in-car NIS modes of F1 races. The shot's ANT
camera (world space, shows the HOST hero car replicated) stays active. Everything else is native: End, other
modes, handover prefabs (CharacterNIS/Cinematics_IntroHandover: chase/bumper/hood must stay with the own car),
HOST, solo, offline, other challenges.
Conditions for a skip (all):
  - event id == Begin 0x0C9380A2, data [ecx+14] != 0, mode [data+10] != 0;
  - (mode GUID, current challenge GUID) in TABLE (GUIDs are the 16 bytes before the object, as .spnfix / F1 read them);
  - connected LAN story (coop_hud_adapter.guard: [2888F7C] +8 == 0, +A4 == 3, [288239C]+4 == 2);
  - role GUEST: launcher env THERUN_COOP_ROLE read once via GetEnvironmentVariableA (IAT 2A8B850, same bytes as
    qte_guest_fail_guard_adapter), exact 'GUEST' any case -> ROLE 2; anything else -> 1 (fail closed = native).
    A live helper may preset ROLE (stats+8).
Diagnostics: every Begin goes into a 16-entry ring (tick, mode GUID dword0, data GUID dword0, action 0 native /
1 skipped / 2 table match but not GUEST); Begins of a handover mode (chaseMode / ToDrivingMode) are counted with
their tick (HANDOVER/HANDOVER_TICK): the exact moment the gameplay camera takes over, for a later ride-along trigger.
Registers and flags are preserved on the native path (jump to 11540A0 with the original stack). Not installed, not
in the package, not live-tested.
"""
import struct
import uuid
from checkpoint_humans_adapter import Code
import coop_hud_adapter as hud

SLOT, NATIVE = 0x2581C2C, 0x11540A0            # CinebotStateLogicEntity VT 2581C20 + 0C (onEvent)
NATIVE_HEAD = bytes.fromhex('8b4424048b400483ec4c568bf1')
GETENV_IAT, GETTICK_IAT = 0x2A8B850, 0x2A8B8E4
CHALLENGE = 0x28824E8                          # [[28824E8]+10] = current challenge data, GUID at -0x10
BEGIN, END = 0x0C9380A2, 0x0B87A32A
ENV_NAME = b'THERUN_COOP_ROLE\0'

CHALLENGE_151 = uuid.UUID('6f244028-7f50-4db1-b7c1-4ce150b0b77d')
CHALLENGE_31 = uuid.UUID('a879cf15-a57a-4dfb-acf7-63c43f24e329')
MODES = {
    'Playbook_dashboard_nonoise_mode': uuid.UUID('671b6e9a-d57c-47ab-bd79-b3194e1da5a8'),
    'SC015_hoodslam_Mode': uuid.UUID('90f6cc8c-08a9-493f-8816-4d318b4f7fc3'),
    'Playbook_dashboard_mode': uuid.UUID('72ee6a9a-8923-4845-9445-0eb37be15331'),
}
HANDOVER_MODES = (uuid.UUID('2adf7160-72ee-419f-87e9-f6c98ed8614f'),   # Core/Modes/chaseMode (CharacterNIS handover)
                  uuid.UUID('c63fdd46-30f7-452a-ba7c-29d29e63128e'))   # Core/Modes/ToDrivingMode (generic intros)
# (mode, challenge): in-car NIS modes of F1 races (PlayerGridPosition >= 3, so the GUEST is never the hero there)
TABLE = ((MODES['Playbook_dashboard_nonoise_mode'], CHALLENGE_151),       # 1.51 shots 7, 9 (07f88384)
         (MODES['SC015_hoodslam_Mode'], CHALLENGE_151))                   # 1.51 shot 5 (dd363a3f)
EXTENDED = ((MODES['Playbook_dashboard_mode'], CHALLENGE_31),)            # 3.1 vegastop50 (f18dd8d2), opt-in

# stats (RW)
CALLS, BEGINS, ROLE, ROLE_READS, SKIPPED, RING_N, NOT_GUEST, HANDOVER, HANDOVER_TICK = range(0, 0x24, 4)
NAME, RING, RING_ENTRIES = 0x30, 0x50, 16
STATS_SIZE = RING + RING_ENTRIES * 16
ROLE_UNREAD, ROLE_OTHER, ROLE_GUEST = 0, 1, 2
TABLE_OFFSET = 0x400                           # table lives in the code section, after the stub
ACTIONS = {0: 'native', 1: 'skipped', 2: 'match-not-guest'}


def stats_init(role=ROLE_UNREAD):
    raw = bytearray(STATS_SIZE)
    struct.pack_into('<I', raw, ROLE, role)
    raw[NAME:NAME + len(ENV_NAME)] = ENV_NAME
    return bytes(raw)


def table_bytes(rows):
    return b''.join(m.bytes_le + ch.bytes_le for m, ch in rows) + b''.join(h.bytes_le for h in HANDOVER_MODES)


def make_code(base, stats, rows=TABLE, getenv_iat=GETENV_IAT, gettick_iat=GETTICK_IAT):
    """onEvent stub (thiscall ecx = CinebotStateLogicEntity, [esp+4] = event, RET 4). Code + table bytes."""
    c = Code(base)
    table = base + TABLE_OFFSET
    handover = table + 0x20 * len(rows)

    def absolute(op, value):
        c.emit(op); c.data += struct.pack('<I', value)

    def guid_eq(obj_reg_modrm, entry_reg, entry_off, fail):
        """compare the 16 GUID bytes before obj (reg) with [entry_reg+entry_off]; uses ecx."""
        for i in range(4):
            c.emit('8b' + bytes([0x48 | obj_reg_modrm]).hex() + bytes([(0xF0 + 4 * i) & 0xFF]).hex())  # mov ecx,[r-10+4i]
            c.emit('3b' + bytes([0x48 | entry_reg]).hex() + bytes([entry_off + 4 * i]).hex())          # cmp ecx,[e+off+4i]
            c.branch('0f85', fail)

    c.emit('9c60')                                   # pushfd; pushad  ([esp+24] ret, [esp+28] event, ECX at [esp+18])
    absolute('bb', stats)                            # mov ebx, stats
    c.emit('ff03')                                   # inc [ebx]      CALLS
    c.emit('8b442428'); c.emit('85c0'); c.branch('0f84', 'native')          # eax = event
    c.emit('8178' + '04'); c.data += struct.pack('<I', BEGIN); c.branch('0f85', 'native')
    c.emit('ff4304')                                 # BEGINS
    c.emit('8b7914'); c.emit('85ff'); c.branch('0f84', 'native')            # edi = data [ecx+14]
    c.emit('8b7710'); c.emit('85f6'); c.branch('0f84', 'native')            # esi = mode [data+10]
    # handover modes: count + tick, always native
    absolute('ba', handover); c.emit('bd'); c.data += struct.pack('<I', len(HANDOVER_MODES))
    c.label('ho_loop')
    guid_eq(6, 2, 0, 'ho_next')
    c.emit('ff431c')                                 # HANDOVER
    absolute('ff15', gettick_iat); c.emit('894320')  # HANDOVER_TICK
    c.emit('31c9'); c.branch('e8', 'log'); c.branch('e9', 'native')
    c.label('ho_next'); c.emit('83c210'); c.emit('4d'); c.branch('0f85', 'ho_loop')
    # table rows (mode GUID, challenge GUID)
    absolute('a1', CHALLENGE); c.emit('85c0'); c.branch('0f84', 'log_native')
    c.emit('8b4010'); c.emit('85c0'); c.branch('0f84', 'log_native')       # eax = challenge data
    absolute('ba', table); c.emit('bd'); c.data += struct.pack('<I', len(rows))
    c.emit('85ed'); c.branch('0f84', 'log_native')
    c.label('row')
    guid_eq(6, 2, 0, 'row_next')                     # mode
    guid_eq(0, 2, 0x10, 'row_next')                  # challenge
    c.branch('e9', 'matched')
    c.label('row_next'); c.emit('83c220'); c.emit('4d'); c.branch('0f85', 'row')
    c.label('log_native'); c.emit('31c9'); c.branch('e8', 'log'); c.branch('e9', 'native')
    c.label('matched')
    hud.guard(c)                                     # connected LAN story, else 'native' (not logged as match)
    c.emit('837b0800'); c.branch('0f85', 'have_role')
    # role read once (same bytes as qte_guest_fail_guard_adapter, name at stats+0x30)
    c.emit('81ec300200008d6c241f83e5f00fae45008d04246a1050' + '8d4330' + '50')
    absolute('ff15', getenv_iat)
    c.emit('ff430cc7430801000000')
    c.emit('83f805'); c.branch('0f85', 'role_done')
    c.emit('8b042425dfdfdfdf3d47554553'); c.branch('0f85', 'role_done')
    c.emit('8a44240424df3c54'); c.branch('0f85', 'role_done')
    c.emit('c7430802000000')
    c.label('role_done'); c.emit('0fae4d0081c430020000')
    c.label('have_role')
    c.emit('837b0802'); c.branch('0f84', 'skip')
    c.emit('ff4318')                                 # NOT_GUEST
    c.emit('b902000000'); c.branch('e8', 'log'); c.branch('e9', 'native')
    c.label('skip')
    c.emit('ff4310')                                 # SKIPPED
    c.emit('b901000000'); c.branch('e8', 'log')
    c.emit('619dc20400')                             # popad; popfd; ret 4   (Begin swallowed)
    c.label('native')
    c.emit('619d'); c.branch('e9', NATIVE)
    # log: ecx = action, esi = mode, edi = data, ebx = stats; clobbers eax, ecx, edx
    c.label('log')
    c.emit('51'); absolute('ff15', gettick_iat); c.emit('59')
    c.emit('ba01000000f00fc15314')                   # mov edx,1; lock xadd [ebx+14],edx
    c.emit('83e20f'); c.emit('c1e204')               # and edx,15; shl edx,4
    c.emit('8d5413' + bytes([RING]).hex())           # lea edx,[ebx+edx+RING]
    c.emit('8902')                                   # [edx] = tick
    c.emit('8b46f0'); c.emit('894204')               # mode GUID dword0
    c.emit('8b47f0'); c.emit('894208')               # data GUID dword0
    c.emit('894a0c'); c.emit('c3')
    code = c.finish()
    if len(code) > TABLE_OFFSET: raise ValueError('stub too long')
    return code + b'\xcc' * (TABLE_OFFSET - len(code)) + table_bytes(rows)


def decode(raw):
    v = struct.unpack_from('<9I', raw)
    d = dict(zip(('calls', 'begins', 'role', 'role_reads', 'skipped', 'ring_n', 'match_not_guest', 'handover',
                  'handover_tick'), v))
    ring = []
    for i in range(min(v[5], RING_ENTRIES)):
        idx = (v[5] - 1 - i) % RING_ENTRIES
        tick, mode0, data0, action = struct.unpack_from('<4I', raw, RING + idx * 16)
        ring.append(dict(tick=tick, mode=hex(mode0), data=hex(data0), action=ACTIONS.get(action, action)))
    d['ring'] = ring
    return d


def patch_client(raw, extended=False, role=ROLE_UNREAD):
    """Appends .scamg/.scamd and points the vtable slot at the stub. Returns bytes + info, writes nothing."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    if struct.unpack('<I', pe.read(SLOT, 4))[0] != NATIVE: raise ValueError('vtable slot 2581C2C is not 11540A0')
    if pe.read(NATIVE, len(NATIVE_HEAD)) != NATIVE_HEAD: raise ValueError('11540A0 changed')
    rows = TABLE + (EXTENDED if extended else ())
    layout = {}

    def factory(code_va, data_va):
        layout.update(code=code_va, stats=data_va)
        return make_code(code_va, data_va or code_va + 0x10000, rows)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(role), b'.scamg', b'.scamd')
    off = PE32(bytes(out)).offset(SLOT, 4); out[off:off + 4] = struct.pack('<I', code_va)
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), slot=hex(SLOT), rows=len(rows),
                            gameplay_verified=False)
