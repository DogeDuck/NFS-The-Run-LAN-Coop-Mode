"""F1 start-grid alias, link side (Claude 17.11.2026 late, v2 18.11.2026 night, offline). Basis: JACK-INTRO-ANALYSE.md,
F1-UND-1-51-ABLAUF-2026-11-18.md.

Finding: story scenes address the PLAYER's car through the start-grid spawner of the solo player slot
(RaceInfo.PlayerGridPosition; 1.51: #7 af0580f8). In co-op the humans sit on #1 (574de6e2) / #2 (44ba2a91), so the
intro hero car, Jack's parenting (ParentVehicle), VehicleInteraction, NIS_CharacterCarInit, the playbook props and the
1.51 jump waypoint de1986a8.Target all resolve to a slot without a human on every client.

A link to a car spawner is resolved per client through vtable slot 0x25906C4 (ClientNFSActorSpawner VT 25906A0 +24),
native EDA3D0: `mov eax,[ecx+6C]; ret`, where +6C = [first vector entry + 0x10] (EDE9F0 / EE1EE0 keep it current).
Live 17./18.11.: links are resolved when the scene/sub-level loads (1.51: 5 hero links at once, minutes before the
jump), not when they are used. This stub replaces the slot. Native value first; it only changes the result when ALL
of these hold:
  - MODE != 0 (stats+0; 1 = only on the HOST's client (default), 2 = on every client, 3 = hybrid: the host always,
    every other client only for links resolved more than 600 m from where its car was first seen (its spawn), i.e.
    not the intro at the start but e.g. the 1.51 SEC05 jump waypoint, which live resolved ~1.8 km from the garage),
  - connected LAN client ([2888F7C]: +8 == 0, +A4 == 3),
  - MODE 1: role == HOST. v1 used online +9 IsLocalHost, which is 0 on BOTH clients with the dedicated NFSTR_Server
    (live 17.11.), so mode 1 never fired. v2 reads the launcher env THERUN_COOP_ROLE once via GetEnvironmentVariableA
    (IAT 2A8B850, same reader as qte_guest_fail_guard / host_scene_fixup): exactly "HOST" (any case) -> ROLE 2,
    anything else / missing -> ROLE 1 (no alias, fail closed). Start-Coop.ps1 (package) and
    start_local_checkpoint_test.ps1 both set HOST/GUEST. A live helper may preset ROLE (stats+0x1C) instead.
  - the current challenge GUID ([[28824E8]+10]-0x10, as .spnfix checks it) is in the slot table (start_grid_slots:
    25 story races with PlayerGridPosition >= 3) -> the race's player-slot spawner GUID,
  - own car E = [[[2888F78]+BC]+318] with vtable 254D220 and E+0x10 != 0.
Then:
  - spawner data GUID ([[ecx+14]-0x10]) == the race's player slot:
      * native value 0 or a car that is not a human's ([E_i+0x10] of every player in [[2888F78]+C0], count +8):
        return [E+0x10] (own car becomes the scene's player car); remember this spawner together with E.
      * native value is a human car (own or other; 3-4 players fill #3/#4): keep native (HUMAN counter), so every
        client keeps resolving the same human.
  - any other car spawner whose native result IS [E+0x10] (own car on its co-op slot #1/#2): return the remembered
    player-slot spawner's native value instead (slot swap, so the own car is not also animated as background/Racer
    car). Only when it was remembered with this same E in this same challenge, still has vtable 25906A0 and still
    carries the current race's player-slot GUID, and its value is not 0; otherwise native ('keep').
Review fix 18.11. (REVIEW-NACHT-2026-11-18.md finding 3): both remembered states are bound to the current challenge
data pointer C = [[28824E8]+10] (the ChallengeData asset, -0x10 = GUID):
  - START_E/START_POS (MODE 3 spawn) are kept with START_CHAL = C. A different E or C forgets the old spawn first
    (START_E = 0) and records the car's position again (the next race's start), so a guest never compares a link of
    race N+1 with the spawn of race N.
  - SPAWNER7/SPAWNER7_E with SPAWNER7_CHAL = C. Before [SPAWNER7+6C] is read the swap checks SPAWNER7_E == E,
    SPAWNER7_CHAL == C, [SPAWNER7] == 25906A0 and the spawner data GUID == the current table entry's slot. Any
    mismatch -> SPAWNER7 = 0, STALE += 1, native ('keep').
Registers and flags are preserved except EAX (the result); FPU/SSE state around the getenv call via FXSAVE.
Property/transform tracks (EF21D7 -> EF1B10) are NOT touched here, see F1-UND-1-51-ABLAUF-2026-11-18.md (track side).
Not installed, not in the package. Live A/B: start_grid_alias_live.py.
"""
import struct
import uuid
from checkpoint_humans_adapter import Code

SLOT, NATIVE = 0x25906C4, 0xEDA3D0          # ClientNFSActorSpawner VT+24 (VT 25906A0)
NATIVE_BYTES = bytes.fromhex('8b416cc3')     # EDA3D0: mov eax,[ecx+6C]; ret
ONLINE, LOCAL, CHALLENGE = 0x2888F7C, 0x2888F78, 0x28824E8
CAR_VT = 0x254D220
GETENV_IAT = 0x2A8B850                       # KERNEL32 GetEnvironmentVariableA (R2 dbf5aa0b, 0.7.14 56dfa7c9)
ENV_NAME = b'THERUN_COOP_ROLE\0'
CHALLENGE_151 = uuid.UUID('6f244028-7f50-4db1-b7c1-4ce150b0b77d')
PLAYER_SLOT_151 = uuid.UUID('af0580f8-c52a-44dc-8f88-ae9a3e1cd9e1')     # startgrid #7
HUMAN_SLOTS = (uuid.UUID('574de6e2-3fa8-45d4-a51b-c324b085dc34'), uuid.UUID('44ba2a91-e329-401e-a766-5c68c3a572dc'))
# stats layout (RW)
MODE, HERO, SWAP, KEEP, SPAWNER7, SPAWNER7_E, CALLS = 0, 4, 8, 0xC, 0x10, 0x14, 0x18
ROLE, ROLE_READS, HUMAN, NOCHAL, LASTCHAL, NAME = 0x1C, 0x20, 0x24, 0x28, 0x2C, 0x30
START_E, START_POS, START_R2, NEAR_START = 0x44, 0x48, 0x54, 0x58
START_CHAL, SPAWNER7_CHAL, STALE = 0x5C, 0x60, 0x64      # review fix 18.11.: state bound to the challenge data
STATS_SIZE = 0x70
SPAWNER_VT = 0x25906A0                                  # ClientNFSActorSpawner
OFF, HOST_ONLY, ALL_CLIENTS, HYBRID = 0, 1, 2, 3
VEHICLE_VT, POSITION = 0x2400150, 0x10A0      # V = [E+E4], position V+10A0 (pose V+1070 row 3)
START_RADIUS = 600.0
ROLE_UNREAD, ROLE_OTHER, ROLE_HOST = 0, 1, 2
MAX_PLAYERS = 8


def default_table():
    import start_grid_slots
    return start_grid_slots.table()


def table_bytes(table):
    return b''.join(c.bytes_le + s.bytes_le for c, s in table)


def emit_host_role_gate(c, fail, role=None, reads=None, name=None):
    """MODE 1 gate, ebx = stats: exact HOST role, read once from the launcher env THERUN_COOP_ROLE (fail closed).
    Shared with start_grid_track_adapter (same stats offsets unless given)."""
    role = ROLE if role is None else role
    reads = ROLE_READS if reads is None else reads
    name = NAME if name is None else name
    c.emit('837b%02x00' % role); c.branch('0f85', '_have_role')
    c.emit('81ec300200008d6c241f83e5f00fae4500')                # sub esp,230; ebp = aligned FXSAVE area; fxsave
    c.emit('8d04246a1050')                                      # lea eax,[esp]; push 10; push eax (buffer)
    c.emit('8d43%02x50' % name)                                 # lea eax,[ebx+NAME]; push eax
    c.emit('ff15'); c.data += struct.pack('<I', GETENV_IAT)
    c.emit('ff43%02x' % reads)
    c.emit('c743%02x' % role); c.data += struct.pack('<I', ROLE_OTHER)
    c.emit('83f804'); c.branch('0f85', '_role_done')            # exactly 4 characters
    c.emit('8b042425dfdfdfdf3d484f5354'); c.branch('0f85', '_role_done')  # 'HOST', case-insensitive
    c.emit('c743%02x' % role); c.data += struct.pack('<I', ROLE_HOST)
    c.label('_role_done')
    c.emit('0fae4d0081c430020000')                              # fxrstor; add esp,230
    c.label('_have_role')
    c.emit('837b%02x%02x' % (role, ROLE_HOST)); c.branch('0f85', fail)


def _code(base, stats, table, table_va):
    c = Code(base)

    def absolute(op, value):
        c.emit(op); c.data += struct.pack('<I', value)

    c.emit('8b416c')                                 # mov eax,[ecx+6C]   native result
    c.emit('9c60')                                   # pushfd; pushad     ([esp+1C] = EAX)
    absolute('ff05', stats + CALLS)
    c.emit('89ce')                                   # mov esi,ecx (spawner)
    absolute('bb', stats)                            # mov ebx,stats
    c.emit('8b13'); c.emit('85d2'); c.branch('0f84', 'out')     # edx = MODE
    absolute('a1', ONLINE); c.emit('85c0'); c.branch('0f84', 'out')
    c.emit('80780800'); c.branch('0f85', 'out')                 # not single player
    c.emit('83b8a400000003'); c.branch('0f85', 'out')           # connected
    # own car first (every mode needs it)
    absolute('a1', LOCAL); c.emit('85c0'); c.branch('0f84', 'out')
    c.emit('8b80bc00000085c0'); c.branch('0f84', 'out')
    c.emit('8bb81803000085ff'); c.branch('0f84', 'out')         # edi = own car E
    c.emit('813f'); c.data += struct.pack('<I', CAR_VT); c.branch('0f85', 'out')
    # ecx = current challenge data C (all remembered state is bound to it)
    absolute('8b0d', CHALLENGE); c.emit('85c9'); c.branch('0f84', 'out')
    c.emit('8b491085c9'); c.branch('0f84', 'out')
    # first sight of this car in this challenge: remember where it is (race start / retry spawn), used by MODE 3
    absolute('393d', stats + START_E); c.branch('0f85', 'start_new')
    absolute('390d', stats + START_CHAL); c.branch('0f84', 'start_known')
    c.label('start_new')
    absolute('c705', stats + START_E); c.data += struct.pack('<I', 0)  # forget the spawn of an old car / race
    c.emit('8b87e400000085c0'); c.branch('0f84', 'start_known') # eax = V (no vehicle yet: try again later)
    c.emit('8138'); c.data += struct.pack('<I', VEHICLE_VT); c.branch('0f85', 'start_known')
    c.emit('8ba8'); c.data += struct.pack('<I', POSITION)       # not placed yet (x = z = 0): try again later
    c.emit('0ba8'); c.data += struct.pack('<I', POSITION + 8); c.branch('0f84', 'start_known')
    for axis in range(3):
        c.emit('8ba8'); c.data += struct.pack('<I', POSITION + 4 * axis)      # mov ebp,[eax+pos]
        absolute('892d', stats + START_POS + 4 * axis)
    absolute('890d', stats + START_CHAL)
    absolute('893d', stats + START_E)
    c.label('start_known')
    c.emit('83fa02'); c.branch('0f84', 'any_client')            # MODE 2: every client
    emit_host_role_gate(c, 'not_host')                          # MODE 1/3: exact HOST role (ebx = stats)
    c.branch('e9', 'any_client')
    c.label('not_host')
    c.emit('837b%02x%02x' % (MODE, HYBRID)); c.branch('0f85', 'out')       # MODE 1: only the host
    c.label('any_client')
    # current challenge -> table entry (ebp)
    absolute('a1', CHALLENGE); c.emit('85c0'); c.branch('0f84', 'out')
    c.emit('8b401085c0'); c.branch('0f84', 'out')
    absolute('bd', table_va)                                    # mov ebp,table
    absolute('b9', max(len(table), 1))                          # mov ecx,count
    c.label('tloop')
    for i in range(4):
        c.emit('8b50%02x' % (0xF0 + 4 * i))                     # mov edx,[eax-10+4i]
        c.emit('3b55%02x' % (4 * i))                            # cmp edx,[ebp+4i]
        c.branch('0f85', 'tnext')
    c.branch('e9', 'tfound')
    c.label('tnext')
    c.emit('83c520'); c.emit('49'); c.branch('0f85', 'tloop')   # add ebp,20; dec ecx; jnz
    # diagnostics only: the 1.51 slot #7 resolved under a challenge that is not in the table (e.g. 1.5 / intro)
    c.emit('8b561485d2'); c.branch('0f84', 'out')
    for i, word in enumerate(struct.unpack('<4I', PLAYER_SLOT_151.bytes_le)):
        c.emit('817a%02x' % (0xF0 + 4 * i)); c.data += struct.pack('<I', word); c.branch('0f85', 'out')
    absolute('ff05', stats + NOCHAL)
    c.emit('8b48f0'); absolute('890d', stats + LASTCHAL)       # first dword of that challenge GUID
    c.branch('e9', 'out')
    c.label('tfound')
    c.emit('8b5f1085db'); c.branch('0f84', 'out')               # ebx = [E+10] (stats no longer in ebx)
    c.emit('8b561485d2'); c.branch('0f84', 'out')               # edx = spawner data
    for i in range(4):
        c.emit('8b4a%02x' % (0xF0 + 4 * i))                     # mov ecx,[edx-10+4i]
        c.emit('3b4d%02x' % (0x10 + 4 * i))                     # cmp ecx,[ebp+10+4i]
        c.branch('0f85', 'not_player_slot')
    # MODE 3, not the host: only links resolved far from the own spawn (e.g. 1.51 SEC05 jump waypoint)
    absolute('833d', stats + MODE); c.emit('%02x' % HYBRID); c.branch('0f85', 'slot_ok')
    absolute('833d', stats + ROLE); c.emit('%02x' % ROLE_HOST); c.branch('0f84', 'slot_ok')
    absolute('393d', stats + START_E); c.branch('0f85', 'near_start')   # spawn of this car unknown: no alias
    c.emit('8b87e400000085c0'); c.branch('0f84', 'near_start')
    c.emit('8138'); c.data += struct.pack('<I', VEHICLE_VT); c.branch('0f85', 'near_start')
    c.emit('83ec10f30f7f042483ec10f30f7f0c24')                  # save xmm0, xmm1
    for axis in range(3):
        c.emit('f30f1088'); c.data += struct.pack('<I', POSITION + 4 * axis)  # movss xmm1,[V+pos]
        absolute('f30f5c0d', stats + START_POS + 4 * axis)                   # subss xmm1,[start]
        c.emit('f30f59c9')                                                    # mulss xmm1,xmm1
        c.emit('f30f10c1' if axis == 0 else 'f30f58c1')                       # movss/addss xmm0,xmm1
    absolute('0f2f05', stats + START_R2)                                      # comiss xmm0,[R^2]
    c.emit('f30f6f0c248d642410f30f6f04248d642410')              # restore xmm1, xmm0 (lea keeps flags)
    c.branch('0f8a', 'near_start')                              # NaN: no alias
    c.branch('0f87', 'slot_ok')                                 # d^2 > R^2: far from the spawn
    c.label('near_start')
    absolute('ff05', stats + NEAR_START); c.branch('e9', 'out')
    c.label('slot_ok')
    # the race's player slot: alias unless a human already sits there
    c.emit('8b466c85c0'); c.branch('0f84', 'alias')             # eax = native value; empty -> alias
    c.emit('39d8'); c.branch('0f84', 'human')                   # already the own car
    absolute('8b0d', LOCAL)
    c.emit('8b5108'); c.emit('8b89c000000085c9'); c.branch('0f84', 'alias')   # edx = count, ecx = player table
    c.emit('83fa%02x' % MAX_PLAYERS); c.branch('0f86', 'ploop')
    c.emit('ba'); c.data += struct.pack('<I', MAX_PLAYERS)
    c.label('ploop')
    c.emit('85d2'); c.branch('0f84', 'alias')
    c.emit('8b2985ed'); c.branch('0f84', 'pnext')               # ebp = player
    c.emit('8bad1803000085ed'); c.branch('0f84', 'pnext')       # ebp = E_i
    c.emit('3b4510'); c.branch('0f84', 'human')                 # native == [E_i+10]
    c.label('pnext')
    c.emit('83c1044a'); c.branch('e9', 'ploop')                 # add ecx,4; dec edx
    c.label('human')
    absolute('ff05', stats + HUMAN); c.branch('e9', 'out')
    c.label('alias')
    absolute('8935', stats + SPAWNER7); absolute('893d', stats + SPAWNER7_E)
    absolute('a1', CHALLENGE); c.emit('8b4010'); absolute('a3', stats + SPAWNER7_CHAL)   # checked non-zero above
    c.emit('895c241c')                                          # result = [E+10]
    absolute('ff05', stats + HERO); c.branch('e9', 'out')
    c.label('not_player_slot')
    c.emit('395e6c'); c.branch('0f85', 'out')                   # this spawner natively returns the own car?
    absolute('a1', stats + SPAWNER7); c.emit('85c0'); c.branch('0f84', 'keep')
    absolute('393d', stats + SPAWNER7_E); c.branch('0f85', 'keep')   # remembered with another (old) car
    absolute('8b0d', CHALLENGE); c.emit('8b4910')                    # ecx = current challenge data (checked above)
    absolute('390d', stats + SPAWNER7_CHAL); c.branch('0f85', 'stale')   # remembered in another challenge
    c.emit('8138'); c.data += struct.pack('<I', SPAWNER_VT); c.branch('0f85', 'stale')   # still a car spawner?
    c.emit('8b501485d2'); c.branch('0f84', 'stale')              # edx = its data
    for i in range(4):
        c.emit('8b4a%02x' % (0xF0 + 4 * i))                     # mov ecx,[edx-10+4i]
        c.emit('3b4d%02x' % (0x10 + 4 * i))                     # cmp ecx,[ebp+10+4i] (current race's player slot)
        c.branch('0f85', 'stale')
    c.emit('8b406c85c0'); c.branch('0f84', 'keep')
    c.emit('8944241c')                                          # result = slot's native value
    absolute('ff05', stats + SWAP); c.branch('e9', 'out')
    c.label('stale')
    absolute('c705', stats + SPAWNER7); c.data += struct.pack('<I', 0)
    absolute('ff05', stats + STALE)
    c.label('keep')
    absolute('ff05', stats + KEEP)
    c.label('out')
    c.emit('619dc3')                                            # popad; popfd; ret
    return c.finish()


def make_code(base, stats, table=None):
    """Stub + slot table (32 bytes per race: challenge GUID, spawner GUID), table right after the code."""
    table = default_table() if table is None else list(table)
    size = len(_code(base, stats, table, 0))
    table_va = base + ((size + 15) & ~15)
    code = _code(base, stats, table, table_va)
    return code + b'\xcc' * (table_va - base - len(code)) + table_bytes(table)


def stats_init(mode=HOST_ONLY, role=ROLE_UNREAD, start_radius=START_RADIUS):
    d = bytearray(STATS_SIZE)
    struct.pack_into('<I', d, MODE, mode); struct.pack_into('<I', d, ROLE, role)
    struct.pack_into('<f', d, START_R2, start_radius * start_radius)
    d[NAME:NAME + len(ENV_NAME)] = ENV_NAME
    return bytes(d)


def patch_client(raw, mode=HOST_ONLY, table=None):
    """Appends .gridali/.gridals and points the vtable slot at the stub. Returns bytes + info, writes nothing."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    if struct.unpack('<I', pe.read(SLOT, 4))[0] != NATIVE: raise ValueError('vtable slot 25906C4 is not EDA3D0')
    if pe.read(NATIVE, 4) != NATIVE_BYTES: raise ValueError('EDA3D0 changed')
    if struct.unpack('<I', pe.read(GETENV_IAT, 4))[0] == 0: raise ValueError('getenv IAT slot empty')
    layout = {}

    def factory(code_va, data_va):
        layout.update(code=code_va, stats=data_va)
        return make_code(code_va, data_va or code_va + 0x10000, table)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode), b'.gridali', b'.gridals')
    off = PE32(bytes(out)).offset(SLOT, 4); out[off:off + 4] = struct.pack('<I', code_va)
    races = len(default_table() if table is None else table)
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), slot=hex(SLOT), mode=mode, races=races,
                            gameplay_verified=False)
