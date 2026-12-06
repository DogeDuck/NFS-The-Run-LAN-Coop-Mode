"""S1-neu CLIENT half (Claude 05.12.2026, offline, NOT live-tested; wired 05.12. under A, see Switch): in 1.51 the scene roles of
start slot #7 (solo hero, af0580f8) and #2 (44ba2a91) are swapped on every client, so the intro and end scenes show the
human on #2 (with the server half story_grid_151_hero_adapter target_slot=1: the HOST) as the hero, while the AI racer
keeps the spawner #7 (and its race logic) and gets the #2 background role. Report: S1-NEU-2026-12-05.md.

Why not S1 (host ON #7): spawner #7 is an NFSAIActorSpawner (RacerGTRBlueprint, TakeControlOnTransformChange,
ReturnControlOnIdle, racedata Speed 20). Whatever car sits there gets the PlayerCar tracks (TakeControl EF1B10 with the
input lock [Einstieg+38] and physics off), the intro ANT control and no .spnfix release (OWNERS are #1/#2 only).
Live 05.12.: host on #7 = scripted drive, no control, AI brakes and wobbles until the pause. This candidate leaves the
spawners and their cars alone and only changes which car a scene LINK of #7/#2 resolves to.

Finding [C] (SZENEN-AUTO-151-2026-12-02.md, scene_hero_car_151_candidate): every scene car binding of 1.51 goes through
the link resolver 459A00 -> spawner vt+28 (EE1FD0) with field RuntimeVehicle (0xDE595281: first vector entry) or
RuntimeAntAnimatableComponent (0x940B2FD9: its ANT component). Intro SM_1_5: #7 GameStateSetter 2ae0faf5 / AntController
97581cbb / Shots / NIS_CharacterCarInit f52d796d / Jack's ParentVehicle / playbook; #2 GameStateSetter 99ffa3f6,
AntController 473d81cb, Parked=1 ea656085. A one-sided redirect (#7 -> host car, #2 native) would hand the host car BOTH
animations (hero AND parked background car): hence the swap.

Candidate: vtable slot 25906C8 (ClientNFSActorSpawner vt+28, native EE1FD0) -> stub (thiscall, ret 8). Same slot as
scene_hero_car_151_candidate (C1): the two exclude each other (check_anchors wants EE1FD0 in the slot).
  1. Spawner VT 25906A0 and data GUID #7 or #2 (any field): remember the spawner (+38 cache7 / +3C cache2), count seen.
  2. Only field RuntimeVehicle/RuntimeAnt, challenge 1.51 (6f244028), connected LAN client ([2888F7C] +8 == 0,
     +A4 == 3), MODE != 0 (1 on, 2 observe).
  3. Own car = first vector entry of this spawner (VT 254D220), else native (no_own).
  4. Partner car (the other slot's car):
       a) cached partner spawner (VT and GUID re-checked), its first vector entry (VT 254D220), accepted only if the car
          is live: [car+A0] == that spawner (despawn EF0BF0 clears +A0) or the car is in the player table; else stale;
       b) else the client player table [[2888F78]+C0] (count +8, at most 8): a car whose spawner back pointer [E+A0]
          has VT 25906A0 and the partner GUID (that spawner is cached then).
     Nothing found: native (no_partner). [E+A0] is [C] for the local car, [S] for foreign cars
     (S1-CLIENT-HAERTUNG-2026-12-03.md); path a) does not need it once both spawners were seen.
  5. The car on #2 must be a human (table entry VT 254F020, [car] == [p+318], bot byte +260 == 0) and the car on #7
     must not be (an old S1 host on #7, or two humans: native). partner == own: native (same).
  6. MODE 1: call the native getter with a one-entry stack vector [partner] (the C1 technique), so EE1FD0 answers with
     the partner car or its ANT component. MODE 2: count observed, record last_hero/last_bg, stay native.
  Registers, EFLAGS and ESP are preserved except EAX (the result), on every path.
Expected effect [S]: on all clients the host car (on #2) plays the hero (garage, Jack in it, shot10 release), the
  Camaro plays the parked #2 car and is released by #2's AntController; the host keeps normal control except during
  the ANT animation itself (as the solo hero). Not covered here: the PlayerCar_01 jump track at the end (racedata,
  spawner-side EF1B10, not a link field) -> plan T-Held in S1-NEU-2026-12-05.md.
Switch: patch_client = stand-alone candidate (MODE in .scswapd only). Wired 05.12.2026 (S1-NEU-2026-12-05.md section 6):
  make_wired = a further place of the client letter A (no code of its own): +000 experiment_switches.wrapper with the
  .expsw routine/flags and the A bit (A on -> +040 swap stub, A off -> EE1FD0 directly), counters SW_ON/SW_OFF behind the
  stats (WIRED_STATS_SIZE). experiment_switches.client applies it inside the shared pair of client_pair_0512.
Counters (.scswapd): +04 calls, +08 seen, +0C matched, +10 swap7 (#7 -> human of #2), +14 swap2 (#2 -> car of #7),
  +18 observed, +1C no_own, +20 no_partner, +24 from_cache, +28 from_scan, +2C stale (cache rejected), +30 not_human2,
  +34 human7, +38 cache7, +3C cache2, +40 last_hero, +44 last_bg, +48 same; wired only: +50 sw_on, +54 sw_off.
"""
import struct
from checkpoint_humans_adapter import Code
import scene_hero_car_151_candidate as sh
import start_grid_alias_adapter as f1

SLOT, NATIVE = sh.SLOT, sh.NATIVE
SPAWNER_VT, CAR_VT, PLAYER_VT = sh.SPAWNER_VT, sh.CAR_VT, 0x254F020
BOT, CAR_OF_PLAYER, SPAWNER_OF_CAR = 0x260, 0x318, 0xA0
RUNTIME_VEHICLE, RUNTIME_ANT = sh.RUNTIME_VEHICLE, sh.RUNTIME_ANT
ONLINE, LOCAL, CHALLENGE, MAX_PLAYERS = sh.ONLINE, sh.LOCAL, sh.CHALLENGE, sh.MAX_PLAYERS
SLOT7, SLOT2 = f1.PLAYER_SLOT_151, f1.HUMAN_SLOTS[1]
SECTIONS = (b'.scswap', b'.scswapd')
OFF, ON, OBSERVE = 0, 1, 2
NAMES = ('mode', 'calls', 'seen', 'matched', 'swap7', 'swap2', 'observed', 'no_own', 'no_partner', 'from_cache',
         'from_scan', 'stale', 'not_human2', 'human7', 'cache7', 'cache2', 'last_hero', 'last_bg', 'same')
(MODE, CALLS, SEEN, MATCHED, SWAP7, SWAP2, OBSERVED, NO_OWN, NO_PARTNER, FROM_CACHE, FROM_SCAN, STALE, NOT_HUMAN2,
 HUMAN7, CACHE7, CACHE2, LAST_HERO, LAST_BG, SAME) = range(0, 4 * len(NAMES), 4)
STATS_SIZE = 0x50
# 05.12.: wired under the client letter A (make_wired)
LETTER = 'A'
ENTRY_SWITCH, ENTRY_STUB = 0x000, 0x040
SW_ON, SW_OFF = STATS_SIZE, STATS_SIZE + 4                   # A wrapper passes, behind the stand-alone stats
WIRED_STATS_SIZE = 0x60
WIRED_NAMES = NAMES + ('sw_on', 'sw_off')                   # sw_on/sw_off at SW_ON/SW_OFF (+4C is spare)
assert 4 * len(NAMES) <= SW_ON


def make_code(base, stats, original=NATIVE):
    c = Code(base)

    def a(op, value, tail=''):
        c.emit(op); c.data += struct.pack('<I', value); c.emit(tail)

    def match_guid(modrm, guid, fail):
        for i, word in enumerate(struct.unpack('<4I', guid.bytes_le)):
            c.emit('81' + modrm + bytes([0xF0 + 4 * i]).hex()); c.data += struct.pack('<I', word)
            c.branch('0f85', fail)

    def partner_guid(fail, done):
        """edx = spawner data; edi = partner cache address (cache2: partner is #2, cache7: partner is #7)."""
        a('81ff', stats + CACHE2); c.branch('0f85', done + '_p7')
        match_guid('7a', SLOT2, fail); c.branch('e9', done)
        c.label(done + '_p7')
        match_guid('7a', SLOT7, fail)
        c.label(done)

    def table(reg_count, reg_table, empty):
        """reg_count = count (<= 8), reg_table = [[2888F78]+C0]; jumps to empty when there is none."""
        c.emit({'ecx': '8b0d', 'eax': 'a1'}[reg_table]); c.data += struct.pack('<I', LOCAL)
        c.emit({'ecx': '85c9', 'eax': '85c0'}[reg_table]); c.branch('0f84', empty)
        c.emit({('edx', 'ecx'): '8b5108' '8b89c0000000' '85c9', ('edx', 'eax'): '8b5008' '8b80c0000000' '85c0'}
               [reg_count, reg_table]); c.branch('0f84', empty)
        c.emit('83fa%02x' % MAX_PLAYERS); c.branch('0f86', empty + '_n')
        c.emit('ba'); c.data += struct.pack('<I', MAX_PLAYERS)
        c.label(empty + '_n')

    c.emit('9c60')                                   # pushfd; pushad: [esp+1C] EAX, [esp+28] field, [esp+2C] out*
    a('ff05', stats + CALLS)
    c.emit('89ce')                                   # esi = spawner
    c.emit('813e'); c.data += struct.pack('<I', SPAWNER_VT); c.branch('0f85', 'native')
    c.emit('8b561485d2'); c.branch('0f84', 'native')             # edx = spawner data (GUID at -10)
    match_guid('7a', SLOT7, 'not7')
    a('8935', stats + CACHE7); a('bf', stats + CACHE2)           # remember #7; partner = #2
    c.branch('e9', 'seen')
    c.label('not7')
    match_guid('7a', SLOT2, 'native')
    a('8935', stats + CACHE2); a('bf', stats + CACHE7)           # remember #2; partner = #7
    c.label('seen')
    a('ff05', stats + SEEN)
    c.emit('8b442428')                                           # eax = field
    a('3d', RUNTIME_VEHICLE); c.branch('0f84', 'field_ok')
    a('3d', RUNTIME_ANT); c.branch('0f85', 'native')
    c.label('field_ok')
    a('a1', CHALLENGE); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('8b401085c0'); c.branch('0f84', 'native')
    match_guid('78', f1.CHALLENGE_151, 'native')
    a('a1', ONLINE); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('80780800'); c.branch('0f85', 'native')               # not single player
    c.emit('83b8a400000003'); c.branch('0f85', 'native')         # connected
    a('ff05', stats + MATCHED)
    a('833d', stats + MODE, '00'); c.branch('0f84', 'native')
    # own car: first vector entry of this spawner
    c.emit('8b465c3b4660'); c.branch('0f84', 'no_own')
    c.emit('8b2885ed'); c.branch('0f84', 'no_own')               # ebp = own car
    c.emit('817d00'); c.data += struct.pack('<I', CAR_VT); c.branch('0f85', 'no_own')
    # partner a): the cached partner spawner
    c.emit('8b1f85db'); c.branch('0f84', 'scan')                 # ebx = [edi]
    c.emit('813b'); c.data += struct.pack('<I', SPAWNER_VT); c.branch('0f85', 'stale')
    c.emit('8b531485d2'); c.branch('0f84', 'stale')
    partner_guid('stale', 'cache_guid')
    c.emit('8b4b5c3b4b60'); c.branch('0f84', 'stale')            # ecx = vector, empty?
    c.emit('8b0985c9'); c.branch('0f84', 'stale')                # ecx = partner car
    c.emit('8139'); c.data += struct.pack('<I', CAR_VT); c.branch('0f85', 'stale')
    c.emit('3999a0000000'); c.branch('0f84', 'cache_ok')         # [car+A0] == spawner: live
    c.emit('89c8'); c.branch('e8', 'classify')
    c.emit('85c0'); c.branch('0f84', 'stale')                    # not in the player table either
    c.label('cache_ok')
    a('ff05', stats + FROM_CACHE); c.branch('e9', 'have')
    c.label('stale')
    a('ff05', stats + STALE)
    # partner b): a car of the player table whose spawner back pointer is the partner spawner
    c.label('scan')
    table('edx', 'eax', 'no_partner')
    c.label('sloop')
    c.emit('85d2'); c.branch('0f84', 'no_partner')
    c.emit('8b0885c9'); c.branch('0f84', 'snext')                # ecx = player
    c.emit('8b891803000085c9'); c.branch('0f84', 'snext')        # ecx = [player+318]
    c.emit('8139'); c.data += struct.pack('<I', CAR_VT); c.branch('0f85', 'snext')
    c.emit('8b99a000000085db'); c.branch('0f84', 'snext')        # ebx = [car+A0]
    c.emit('813b'); c.data += struct.pack('<I', SPAWNER_VT); c.branch('0f85', 'snext')
    c.emit('52')                                                 # keep the count
    c.emit('8b531485d2'); c.branch('0f84', 'spop')
    partner_guid('spop', 'scan_guid')
    c.emit('5a' '891f')                                          # pop edx; [edi] = ebx (cache the partner)
    a('ff05', stats + FROM_SCAN); c.branch('e9', 'have')
    c.label('spop')
    c.emit('5a')
    c.label('snext')
    c.emit('83c0044a'); c.branch('e9', 'sloop')
    # ecx = partner car, ebx = partner spawner, ebp = own car, esi = own spawner, edi = partner cache address
    c.label('have')
    c.emit('39e9'); c.branch('0f84', 'same')
    c.emit('51')                                                 # [esp] = partner car
    a('81ff', stats + CACHE2); c.branch('0f85', 'own_is_2')
    c.emit('89c8'); c.branch('e8', 'classify')                   # own #7: car on #2 = partner
    c.emit('83f801'); c.branch('0f85', 'not_human2_pop')
    c.emit('89e8'); c.branch('e8', 'classify')                   # car on #7 = own
    c.emit('83f801'); c.branch('0f84', 'human7_pop')
    c.branch('e9', 'decided')
    c.label('own_is_2')
    c.emit('89e8'); c.branch('e8', 'classify')                   # car on #2 = own
    c.emit('83f801'); c.branch('0f85', 'not_human2_pop')
    c.emit('8b0424'); c.branch('e8', 'classify')                 # car on #7 = partner
    c.emit('83f801'); c.branch('0f84', 'human7_pop')
    c.label('decided')
    c.emit('59')                                                 # ecx = partner car
    a('81ff', stats + CACHE2); c.branch('0f85', 'rec_bg')
    a('890d', stats + LAST_HERO); c.branch('e9', 'recorded')
    c.label('rec_bg')
    a('890d', stats + LAST_BG)
    c.label('recorded')
    a('833d', stats + MODE, '%02x' % OBSERVE); c.branch('0f84', 'observe')
    a('81ff', stats + CACHE2); c.branch('0f85', 'count2')
    a('ff05', stats + SWAP7); c.branch('e9', 'call')
    c.label('count2')
    a('ff05', stats + SWAP2)
    c.label('call')
    c.emit('89cd')                                               # ebp = partner car
    # one-entry vector on the stack: F = esp, [F+5C] = &cell, [F+60] = &cell+4, cell = [F+68] = partner
    c.emit('83ec70' '896c2468' '8d442468' '8944245c' '8d44246c' '89442460')
    c.emit('8b84249c00000050')                                   # push out*
    c.emit('8b84249c00000050')                                   # push field
    c.emit('8d4c2408')                                           # ecx = F
    c.branch('e8', original)                                     # native getter (ret 8)
    c.emit('83c470' '8944241c' '619dc20800')                     # add esp,70; EAX slot; popad; popfd; ret 8
    c.label('observe'); a('ff05', stats + OBSERVED); c.branch('e9', 'native')
    c.label('not_human2_pop'); c.emit('59'); a('ff05', stats + NOT_HUMAN2); c.branch('e9', 'native')
    c.label('human7_pop'); c.emit('59'); a('ff05', stats + HUMAN7); c.branch('e9', 'native')
    c.label('same'); a('ff05', stats + SAME); c.branch('e9', 'native')
    c.label('no_own'); a('ff05', stats + NO_OWN); c.branch('e9', 'native')
    c.label('no_partner'); a('ff05', stats + NO_PARTNER)
    c.label('native')
    c.emit('619d'); c.branch('e9', original)                     # popad; popfd; jmp native vt+28
    # classify(eax = car) -> eax 0 not in the player table, 1 human, 2 bot; keeps ebx, ecx, edx
    c.label('classify')
    c.emit('535152')
    table('edx', 'ecx', 'c_none')
    c.label('c_loop')
    c.emit('85d2'); c.branch('0f84', 'c_none')
    c.emit('8b1985db'); c.branch('0f84', 'c_next')               # ebx = player
    c.emit('813b'); c.data += struct.pack('<I', PLAYER_VT); c.branch('0f85', 'c_next')
    c.emit('398318030000'); c.branch('0f85', 'c_next')           # [player+318] == car?
    c.emit('80bb6002000000'); c.branch('0f85', 'c_bot')          # bot byte
    c.emit('b801000000'); c.branch('e9', 'c_ret')
    c.label('c_bot'); c.emit('b802000000'); c.branch('e9', 'c_ret')
    c.label('c_next'); c.emit('83c1044a'); c.branch('e9', 'c_loop')
    c.label('c_none'); c.emit('31c0')
    c.label('c_ret'); c.emit('5a595bc3')
    return c.finish()


def stats_init(mode=ON):
    if mode not in (OFF, ON, OBSERVE): raise ValueError('mode 0, 1 or 2')
    return struct.pack('<I', mode) + bytes(STATS_SIZE - 4)


def check_anchors(pe):
    """Raises ValueError unless the image has the bytes this candidate relies on (the same as C1)."""
    sh.check_anchors(pe)


def patch_client(raw, mode=ON):
    """Appends .scswap/.scswapd and points vt+28 of ClientNFSActorSpawner at the stub. Returns bytes + info, writes
    nothing. Needs 2 free section headers."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    if any(s['name'] in (SECTIONS[0].decode(), SECTIONS[1].decode()) for s in pe.sections):
        raise ValueError('client already carries .scswap')
    check_anchors(pe)

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode), *SECTIONS)
    off = PE32(bytes(out)).offset(SLOT, 4); out[off:off + 4] = struct.pack('<I', code_va)
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), slot=hex(SLOT), mode=mode, wired=False,
                            installed=False, gameplay_verified=False)


def read_stats(blob):
    return {k: struct.unpack_from('<I', blob, 4 * i)[0] for i, k in enumerate(NAMES)}


# ---------------------------------------------------------------- 05.12.2026: wiring under the client letter A
def make_wired(base, stats, init, flags, bit):
    """Wired layout: +000 switch wrapper (experiment switch routine `init`, flags dword `flags`, the A `bit`; counters
    SW_ON/SW_OFF in the stats): A on -> +040 make_code, A off -> jmp EE1FD0 (the native getter, same stack/registers)."""
    import experiment_switches as xs                     # the usual wrapper form (read-only use)
    w = xs.wrapper(base + ENTRY_SWITCH, init, flags, bit, stats + SW_ON, base + ENTRY_STUB, NATIVE)
    if len(w) > ENTRY_STUB - ENTRY_SWITCH: raise ValueError('switch wrapper too long')
    return w + b'\xcc' * (ENTRY_STUB - ENTRY_SWITCH - len(w)) + make_code(base + ENTRY_STUB, stats)


def wired_stats_init(mode=ON):
    return stats_init(mode) + bytes(WIRED_STATS_SIZE - STATS_SIZE)


def read_wired_stats(blob):
    out = read_stats(blob)
    out.update(sw_on=struct.unpack_from('<I', blob, SW_ON)[0], sw_off=struct.unpack_from('<I', blob, SW_OFF)[0])
    return out
