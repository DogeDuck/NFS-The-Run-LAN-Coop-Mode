"""F1 start-grid alias, TRACK side, only the 1.51 jump (Claude 18.11.2026 night, offline). See F1-UND-1-51-ABLAUF-2026-11-18.md.

Finding [D][C]:
  The jump sequence d2ceb322 (SEC05, 6 TransformPartPropertyTracks 'PlayerCar_01', started by the outro c069b44c)
  drives property 0xEEF4677F of the start-grid spawner #7 (af0580f8) through TransformGate 49286fb6 In2.
  Spawner VT+4 EF1EE0 -> at EF21D7 `call EF1B10` (in every shipped client `call 2B80000`, Codex' .spnfix, which only
  intercepts #1/#2 and otherwise jumps to EF1B10). EF1B10(spawner, transform): [+760] |= 2, EF0D80(1) (every vector
  entry -> animated, VT+298(1); spawner registered once in the animation manager [288B990] +1C, bit 4), then every
  entry gets the transform (vt+138/+144/+140). In co-op no human sits on #7, so the jump animates nobody.
  The game itself has a local-player route for the same property: ClientPlayerInfoEntity (VT 24702F8) VT+4 808E40:
  property 0xEEF4677F -> local player [[2888F78]+BC] -> F2E090 (car entity E = [player+318], type-checked) ->
  [E+0xA0] = the car's OWN spawner (type-checked) -> EF1B10(own spawner, transform). The same native function on a
  real spawner that holds the own car, so registration and release in the animation manager stay native.

Fix: EF21D7 `call 2B80000` -> `call <stub>` (5 bytes). Stub, thiscall like EF1B10 (ecx = spawner, [esp+4] = transform):
  MODE != 0 (1 = HOST role only, launcher env as in start_grid_alias_adapter; 2 = every client, default),
  connected LAN client, challenge 1.51, spawner data GUID == af0580f8 (#7),
  own car E (VT 254D220), V = [E+E4] (VT 2400150),
  first time for this E: V position within RADIUS of the 1.51 finish 8a528f12 (the racestart PlayerCar tracks at the
  garage, ~4.5 km away, stay native: there .spnfix owns #1/#2); afterwards latched for this E (the jump flies the car
  out of the sphere, it must not fall back mid-animation),
  X = [E+A0] with VT 25906A0 (ClientNFSActorSpawner), X != ecx, X's vector [+5C..+60] contains E
  -> jmp EF1B10 with ecx = X (bypasses .spnfix: its #1/#2 branch would release the animation again).
  Otherwise -> jmp <original target> (2B80000 / EF1B10), byte-identical behaviour.
Review fix 18.11. (REVIEW-NACHT-2026-11-18.md finding 7): the latch is bound to E AND the challenge data pointer
  C = [[28824E8]+10] (LATCH_CHAL) and only holds while the own car stays within LATCH_RADIUS (1200 m) of the finish.
  A new car entity, another challenge instance or a car farther away (wreckretry / restart puts it back at the garage
  4.5 km or the hilltop racestart 5.5 km away) clears it (UNLATCH counter), so the racestart PlayerCar tracks after a
  retry stay native even with the same E.
Not installed, not in the package, not live-tested. Live: start_grid_alias_live.py --track.
"""
import struct
import uuid
from checkpoint_humans_adapter import Code
import start_grid_alias_adapter as f1

SITE = 0xEF21D7
EF1B10 = 0xEF1B10
SPNFIX = 0x2B80000
ONLINE, LOCAL, CHALLENGE = 0x2888F7C, 0x2888F78, 0x28824E8
ENTITY_VT, VEHICLE_VT, SPAWNER_VT = 0x254D220, 0x2400150, 0x25906A0
POSITION, OWN_SPAWNER = 0x10A0, 0xA0
PLAYERINFO_PROPERTY = 0x808E40                # native local-player route (anchor)
FINISH_151 = (2223.459, 336.2622, -2705.508)  # SimpleAreaTrigger 8a528f12
RADIUS = 250.0
# stats layout (RW). ROLE/ROLE_READS/NAME at the F1 offsets so emit_host_role_gate can be shared.
MODE, CALLS, MATCHED, REDIRECT, FAR, NO_OWN, LATCH_E = 0, 4, 8, 0xC, 0x10, 0x14, 0x18
ROLE, ROLE_READS = f1.ROLE, f1.ROLE_READS     # 0x1C, 0x20
LATCH_CHAL, UNLATCH = 0x24, 0x28              # review fix 18.11.: latch bound to the challenge data, cleared count
CENTER, RADIUS2 = 0x44, 0x50                  # after NAME (0x30 + 17 bytes)
LATCH_R2 = 0x54
LATCH_RADIUS = 1200.0                         # garage 4.5 km, hilltop racestart 5.5 km from the finish
NAME = f1.NAME
STATS_SIZE = 0x60
OFF, HOST_ONLY, ALL_CLIENTS = 0, 1, 2


def make_code(base, stats, original=SPNFIX):
    c = Code(base)

    def absolute(op, value):
        c.emit(op); c.data += struct.pack('<I', value)

    def match_guid(modrm, guid, fail):
        for i, word in enumerate(struct.unpack('<4I', guid.bytes_le)):
            c.emit('81' + modrm + bytes([0xF0 + 4 * i]).hex()); c.data += struct.pack('<I', word)
            c.branch('0f85', fail)

    c.emit('9c60')                                   # pushfd; pushad ([esp+18] = ECX)
    absolute('ff05', stats + CALLS)
    c.emit('89ce')                                   # esi = spawner
    c.emit('8b561485d2'); c.branch('0f84', 'native')            # edx = spawner data
    match_guid('7a', f1.PLAYER_SLOT_151, 'native')
    absolute('a1', CHALLENGE); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('8b401085c0'); c.branch('0f84', 'native')
    match_guid('78', f1.CHALLENGE_151, 'native')
    absolute('ff05', stats + MATCHED)
    absolute('bb', stats)
    c.emit('8b1385d2'); c.branch('0f84', 'native')              # edx = MODE
    absolute('a1', ONLINE); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('80780800'); c.branch('0f85', 'native')
    c.emit('83b8a400000003'); c.branch('0f85', 'native')
    c.emit('83fa01'); c.branch('0f85', 'any_client')
    f1.emit_host_role_gate(c, 'native', ROLE, ROLE_READS, NAME)
    c.label('any_client')
    absolute('a1', LOCAL); c.emit('85c0'); c.branch('0f84', 'no_own')
    c.emit('8b80bc00000085c0'); c.branch('0f84', 'no_own')
    c.emit('8bb81803000085ff'); c.branch('0f84', 'no_own')      # edi = E
    c.emit('813f'); c.data += struct.pack('<I', ENTITY_VT); c.branch('0f85', 'no_own')
    def distance_check(r2, fail):
        # eax = V; d^2 = |V position - finish|^2 vs [stats+r2]; far or NaN -> fail (xmm0/xmm1 preserved)
        c.emit('83ec10f30f7f0424')                              # sub esp,10; movdqu [esp],xmm0
        c.emit('83ec10f30f7f0c24')                              # sub esp,10; movdqu [esp],xmm1
        for axis in range(3):
            c.emit('f30f1088'); c.data += struct.pack('<I', POSITION + 4 * axis)   # movss xmm1,[eax+pos]
            absolute('f30f5c0d', stats + CENTER + 4 * axis)                       # subss xmm1,[center]
            c.emit('f30f59c9')                                                     # mulss xmm1,xmm1
            c.emit('f30f10c1' if axis == 0 else 'f30f58c1')                        # movss/addss xmm0,xmm1
        absolute('0f2f05', stats + r2)                                             # comiss xmm0,[R^2]
        c.emit('f30f6f0c248d642410f30f6f04248d642410')          # restore xmm1, xmm0 (lea keeps flags)
        c.branch('0f87', fail)                                  # d^2 > R^2
        c.branch('0f8a', fail)                                  # NaN (PF): fail closed

    absolute('393d', stats + LATCH_E); c.branch('0f85', 'fresh')         # not latched for this car
    absolute('8b0d', CHALLENGE); c.emit('8b4910')               # ecx = challenge data (checked above)
    absolute('390d', stats + LATCH_CHAL); c.branch('0f85', 'unlatch')    # latched in another challenge instance
    c.emit('8b87e400000085c0'); c.branch('0f84', 'unlatch')     # eax = V
    c.emit('8138'); c.data += struct.pack('<I', VEHICLE_VT); c.branch('0f85', 'unlatch')
    distance_check(LATCH_R2, 'unlatch')                         # still near the jump (in flight)
    c.branch('e9', 'own_spawner')                               # latched: keep redirecting for this car
    c.label('unlatch')
    absolute('c705', stats + LATCH_E); c.data += struct.pack('<I', 0)
    absolute('ff05', stats + UNLATCH)
    c.label('fresh')
    c.emit('8b87e400000085c0'); c.branch('0f84', 'no_own')      # eax = V
    c.emit('8138'); c.data += struct.pack('<I', VEHICLE_VT); c.branch('0f85', 'no_own')
    distance_check(RADIUS2, 'far')                              # first time: within RADIUS of the finish
    c.label('own_spawner')
    c.emit('8b87a000000085c0'); c.branch('0f84', 'no_own')      # eax = X = [E+A0]
    c.emit('8138'); c.data += struct.pack('<I', SPAWNER_VT); c.branch('0f85', 'no_own')
    c.emit('39f0'); c.branch('0f84', 'no_own')                  # X == this spawner
    c.emit('8b505c8b4860')                                      # edx = begin, ecx = end
    c.label('vscan')
    c.emit('39ca'); c.branch('0f84', 'no_own')                  # E not in X's vector
    c.emit('393a'); c.branch('0f84', 'found')
    c.emit('83c204'); c.branch('e9', 'vscan')
    c.label('found')
    absolute('893d', stats + LATCH_E)
    absolute('8b0d', CHALLENGE); c.emit('8b4910'); absolute('890d', stats + LATCH_CHAL)   # ecx free, eax = X
    absolute('ff05', stats + REDIRECT)
    c.emit('89442418')                                          # ECX slot = X
    c.emit('619d'); c.branch('e9', EF1B10)
    c.label('far')
    absolute('ff05', stats + FAR); c.branch('e9', 'native')
    c.label('no_own')
    absolute('ff05', stats + NO_OWN)
    c.label('native')
    c.emit('619d'); c.branch('e9', original)
    return c.finish()


def stats_init(mode=ALL_CLIENTS, role=f1.ROLE_UNREAD, radius=RADIUS, latch_radius=LATCH_RADIUS):
    d = bytearray(STATS_SIZE)
    struct.pack_into('<I', d, MODE, mode); struct.pack_into('<I', d, ROLE, role)
    d[NAME:NAME + len(f1.ENV_NAME)] = f1.ENV_NAME
    struct.pack_into('<3f', d, CENTER, *FINISH_151); struct.pack_into('<f', d, RADIUS2, radius * radius)
    struct.pack_into('<f', d, LATCH_R2, latch_radius * latch_radius)
    return bytes(d)


def site_call(site, target):
    return b'\xe8' + struct.pack('<i', target - site - 5)


def original_target(pe):
    b = pe.read(SITE, 5)
    if b[0] != 0xE8: raise ValueError('EF21D7 is not a CALL')
    target = SITE + 5 + struct.unpack('<i', b[1:])[0]
    if target not in (SPNFIX, EF1B10): raise ValueError('EF21D7 calls %x, expected .spnfix or EF1B10' % target)
    return target


def patch_client(raw, mode=ALL_CLIENTS):
    """Appends .gridtrk/.gridtrs and turns the CALL at EF21D7 into a CALL to the stub. Returns bytes + info."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    original = original_target(pe)
    if pe.read(SITE - 2, 2) != bytes.fromhex('8bcb'): raise ValueError('EF21D5 is not mov ecx,ebx')
    if pe.read(EF1B10, 6) != bytes.fromhex('83ec14535557'): raise ValueError('EF1B10 changed')
    if pe.read(PLAYERINFO_PROPERTY + 7, 6) != bytes.fromhex('81387f67f4ee'): raise ValueError('808E40 changed')
    layout = {}

    def factory(code_va, data_va):
        layout.update(code=code_va, stats=data_va)
        return make_code(code_va, data_va or code_va + 0x10000, original)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode), b'.gridtrk', b'.gridtrs')
    off = PE32(bytes(out)).offset(SITE, 5); out[off:off + 5] = site_call(SITE, code_va)
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), site=hex(SITE), original=hex(original), mode=mode,
                            gameplay_verified=False)
