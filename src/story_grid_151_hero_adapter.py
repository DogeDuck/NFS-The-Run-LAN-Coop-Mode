"""S1 (SERVER, Claude 02.12.2026, offline, NOT live-tested): in 1.51 the story player (the HOST, via the shipped
host_first_human / THERUN_HOST_NAME) gets the solo start slot P (#7), the other human keeps the native LAN slot (#1, the
alley racer), the AI fills #2..#6 and #8. Report: SZENEN-AUTO-151-S1-2026-12-02.md (background SZENEN-AUTO-151-2026-12-02.md,
ALTFEHLER-2026-11-26.md section 2).
Wired on 02.12.2026 late (VERDRAHTUNG-2026-12-02.md): experiment_switches.server applies it right after code F (before
code D) as the HEAD link at 13D6446 in front of the code 5 selector wrapper; formerly story_grid_151_hero_candidate.py,
which stays as an import alias (same module object). It has no code of its own: server code 5 switches it off together
with the convoy start slots ('-FixOff ...5' = exactly the 0.7.15-TEST bytes path for two humans). On in the preset QEHO680F.

Native [C] (server 0c394aa6, every address byte-identical to 0.7.14 except the hooks named here):
  13D6320 grid build (race manager state 2), EBX = race manager, settings = [esp+28] (13E23A0):
      pref = LAN ([28A3228]+1A03 == 0) ? 0 : [mgr+5CC]-1, capped to [mgr+5C8]-1.
      Human list: [28E6884]+20..24, bots skipped, inserted by 13CC1A0 sorted by key 13F5410 (0 outside one mode, then
      every new human goes to the FRONT: ordinal 0 = the human who joined last [S], live 02.12. host id 1 on #1 and
      CHICAGO 08.11. guest id 1 on the S2 slot). Per human (ordinal [esp+1C], node [esp+18], player EDI = [node+8]):
          13D6446 call 13DAD50(pref)      today: call <code 5 wrapper 2BAA280> -> .cvgrid / .spngrid -> 13DAD50
      13DAD50(pref): first free slot >= pref in the bitmap [settings+48] (0 if none, even when taken).
      Then the AI: 13D6608 call 13DAD50(0) for every AI racer: the AI takes the first free slots from #1.
  1.51 (MaxPlayers 7, PlayerGridPosition 7) is not in the S2/convoy list (config/story-spawn-stage2-events.json,
  stage1_excluded): humans #1/#2, AI #3..#8, so the 5th AI sits on the solo slot #7 = the scene hero (blue Camaro).

Candidate: head link in front of the code 5 wrapper, nothing else changes (no pose hook: 127EAA1 stays as it is, a
1.51 slot keeps its own authored transform, so the hero spawns where the solo hero spawns, in the garage):
  13D6446 'call <5 wrapper>' -> 'call .h151s1'. The stub calls the experiment switch routine (keeps every register and
  EFLAGS) and tests the code 5 bit; 5 in THERUN_FIX_OFF -> jmp <5 wrapper> unchanged. Otherwise, only if ALL hold:
      MODE (.h151s1d+0) != 0; return address 13D644B (the native call site); incoming pref 0 (LAN default);
      [28A3228]+1A03 == 0 (LAN); story context [28E5C80] VT 25B6D50 with challenge GUID 1.51 (6f244028-...);
      EBX == [28E5C90] (the story race manager); EDI != 0 and EDI == [caller node +8] (the loop's player);
      settings ECX with a dword grid [+24..+28] of 1..64 entries; S = min([mgr+5CC], [mgr+5C8]) - 1 >= 1 and < grid;
      bitmap [settings+48] present and slot S free; story player = 132AC60(ecx = [28A3220]) != 0 and == EDI.
  MODE 1: the pushed pref becomes S (13DAD50 then returns S). MODE 2: observe only (counters, native pref).
  Every other case: native pref, counters only. The stub ends with 'popad; popfd; jmp <5 wrapper>', so the code 5
  wrapper, .cvgrid/.spngrid (1.51 is not listed there: native call 13DAD50 with the pushed pref) and the RET 4 stay
  exactly as today. Registers, EFLAGS and the stack reach the 5 wrapper unchanged except the one pushed argument.
  132AC60 is the call the grid builder itself makes for the story-player message (13D64F3, outside LAN) and that 44
  server call sites use; with host_first_human it returns the non-bot player named THERUN_HOST_NAME (Start-Coop.ps1:
  nickname, start_local_checkpoint_test.ps1: CoopHost), else the first non-bot of [mgr+78..7C] (list order).
  It only increments its own counters (.storyst) and reads the variable once (FXSAVE inside).

05.12.2026 (S1-NEU-2026-12-05.md): the old S1 (host ON #7) took away the host's control live (scripted drive of the
  spawner #7). experiment_switches.server now builds S1-neu instead: patch_server(..., target_slot=S1_TARGET_SLOT = 1),
  host on #2, the AI keeps #7; the client half is scene_swap_151_candidate (under A, client_pair_0512). Same head link,
  same code 5; built_target_slot(raw) tells the variants apart. target_slot=None still gives the old bytes (tests only).
Code: no letter of its own (all codes are taken; D became the crash guard on 02.12.). It runs under server code 5 ('start slots'):
  5 in THERUN_FIX_OFF switches convoy AND this off. With 2 humans '5 off' is byte-for-byte the shipped S2 for humans
  1/2 (test_experiment_switches.ConvoySpawn), so '-FixOff ...5' is the exact A/B for S1. MODE in the data section
  (1 on, 2 observe, 0 off) is for a RAM helper or a later build.
Counters (.h151s1d): +04 calls (5 on), +08 off (5 off), +0C matched (1.51 LAN context), +10 hero (pref set),
  +14 other (the other human), +18 observed (mode 2), +1C occupied (slot taken / no bitmap / grid too small),
  +20 no_story (132AC60 returned 0), +24 last_slot, +28 last_player, +2C last_story, +30 last_ordinal (loop ordinal of
  the story player), +34 last_chal (challenge data pointer).
"""
import struct
import uuid
from checkpoint_humans_adapter import Code

SITE, RETURN = 0x13D6446, 0x13D644B
SELECT_NATIVE = 0x13DAD50
STORY_PLAYER = 0x132AC60                  # ServerPlayerManager first human; JMP .storyst with host_first_human
PLAYER_MANAGER, WORLD, STORY_CTX, STORY_MGR = 0x28A3220, 0x28A3228, 0x28E5C80, 0x28E5C90
STORY_CTX_VT = 0x25B6D50
GUID_151 = uuid.UUID('6f244028-7f50-4db1-b7c1-4ce150b0b77d')
BIT5 = 0x200                              # fix_switches.EXPERIMENT_SERVER_BITS['5']
SECTIONS = (b'.h151s1', b'.h151s1d')
OFF, ON, OBSERVE = 0, 1, 2
MODE, CALLS, OFFC, MATCHED, HERO, OTHER, OBSERVED, OCCUPIED, NO_STORY = 0, 4, 8, 0x0C, 0x10, 0x14, 0x18, 0x1C, 0x20
LAST_SLOT, LAST_PLAYER, LAST_STORY, LAST_ORDINAL, LAST_CHAL = 0x24, 0x28, 0x2C, 0x30, 0x34
SKIPPED = 0x38                            # S1-neu only: another human moved past slot k (never counts in the shipped S1)
STATS_SIZE = 0x40
NAMES = dict(mode=MODE, calls=CALLS, off=OFFC, matched=MATCHED, hero=HERO, other=OTHER, observed=OBSERVED,
             occupied=OCCUPIED, no_story=NO_STORY, last_slot=LAST_SLOT, last_player=LAST_PLAYER,
             last_story=LAST_STORY, last_ordinal=LAST_ORDINAL, last_chal=LAST_CHAL, skipped=SKIPPED)

# Native context the stub relies on (checked in check_anchors).
ANCHORS = {
    0x13D6423: bytes.fromhex('8b4424188b7808'),          # mov eax,[esp+18] (node); mov edi,[eax+8] (player)
    0x13D6437: bytes.fromhex('8b5424148b6c2428528bcd89442428'),   # edx = pref [esp+14]; ebp = settings; push edx;
                                                                   # ecx = settings; [esp+28] = car key
    RETURN: bytes.fromhex('8b4d488bf0'),                 # mov ecx,[ebp+48]; mov esi,eax (selected slot)
    0x13D652A: bytes.fromhex('8b4c24188b010174241c'),    # next node; add [esp+1C],esi (ordinal += 1)
    0x13D6343: bytes.fromhex('8a80031a0000'),            # LAN byte +1A03
    0x13D6351: bytes.fromhex('8b8bcc050000'),            # [mgr+5CC] PlayerGridPosition
    0x13D6364: bytes.fromhex('8b83c8050000'),            # [mgr+5C8] MaxPlayers
    0x13D6604: bytes.fromhex('6a008bcde8'),              # AI: push 0; mov ecx,ebp; call 13DAD50
    SELECT_NATIVE: bytes.fromhex('8b442404568b71282b712457c1fe02'),
}
STORY_NATIVE_HEAD = bytes.fromhex('8b517c8b4978')


def absolute(c, op, value):
    c.emit(op); c.data += struct.pack('<I', value)


def make_code(base, stats, five_wrapper, init, flags, guid=GUID_151, target_slot=None):
    """Head link for 'call <five_wrapper>' at 13D6446. init/flags: experiment switch routine and its flags dword.
    target_slot (S1-neu, Claude 05.12.2026, S1-NEU-2026-12-05.md): None = the shipped bytes (S = min(P, M) - 1 = #7);
    k (1..31) = the story player gets grid index k instead (k = 1: #2, so the AI keeps #7 and the client scene swap
    scene_swap_151_candidate gives the #7 scene role to the human on #2). Every other gate and counter stays the same;
    in addition another human whose native pick would be k (3/4 humans, loop step before the story player) gets pref
    k+1 (counter +38 skipped), so k stays free."""
    if BIT5 >> 8 != 2: raise ValueError('code 5 bit moved')
    if target_slot is not None and not 1 <= target_slot < 32: raise ValueError('target_slot 1..31 (0 is the native pref)')
    c = Code(base)
    c.branch('e8', init)                                  # routine keeps all registers and EFLAGS
    c.emit('9c')
    c.emit('f605'); c.data += struct.pack('<IB', flags + 1, BIT5 >> 8)
    c.branch('0f85', 'off')
    c.emit('9d')
    c.emit('9c60')                                        # pushfd; pushad: [esp+24] ret, [esp+28] pref
    absolute(c, 'ff05', stats + CALLS)
    absolute(c, '833d', stats + MODE); c.emit('00'); c.branch('0f84', 'native')
    c.emit('817c2424'); c.data += struct.pack('<I', RETURN); c.branch('0f85', 'native')
    c.emit('837c242800'); c.branch('0f85', 'native')     # LAN default pref 0 only
    absolute(c, 'a1', WORLD); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('80b8031a000000'); c.branch('0f85', 'native')  # +1A03 == 0: LAN
    absolute(c, 'a1', STORY_CTX); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('8138'); c.data += struct.pack('<I', STORY_CTX_VT); c.branch('0f85', 'native')
    c.emit('8b401085c0'); c.branch('0f84', 'native')     # challenge data, GUID at -0x10
    for i, word in enumerate(struct.unpack('<4I', guid.bytes_le)):
        c.emit('8178' + bytes([0xF0 + 4 * i]).hex()); c.data += struct.pack('<I', word); c.branch('0f85', 'native')
    absolute(c, '3b1d', STORY_MGR); c.branch('0f85', 'native')
    absolute(c, 'a3', stats + LAST_CHAL)
    absolute(c, 'ff05', stats + MATCHED)
    c.emit('85ff'); c.branch('0f84', 'native')            # EDI = player of this loop step
    c.emit('8b44244485c0'); c.branch('0f84', 'native')    # caller [esp+18] = list node
    c.emit('3b7808'); c.branch('0f85', 'native')          # EDI == [node+8]
    c.emit('89ce85f6'); c.branch('0f84', 'native')        # esi = settings
    c.emit('8b4e282b4e24'); c.branch('0f82', 'native')
    c.emit('f6c103'); c.branch('0f85', 'native')
    c.emit('c1e902'); c.branch('0f84', 'native')          # ecx = grid entries
    c.emit('83f940'); c.branch('0f87', 'native')
    if target_slot is None:
        c.emit('8b83cc05000085c0'); c.branch('0f84', 'native')
        c.emit('8b93c805000085d2'); c.branch('0f84', 'native')
        c.emit('484a39d0'); c.branch('0f86', 'clamped')   # S = min(P, M) - 1
        c.emit('89d0')
        c.label('clamped')
        c.emit('85c0'); c.branch('0f84', 'native')        # solo slot #1: nothing to move
    else:
        c.emit('b8'); c.data += struct.pack('<I', target_slot)   # S = k (S1-neu)
    c.emit('39c8'); c.branch('0f83', 'occupied')          # S outside the grid
    c.emit('8b564885d2'); c.branch('0f84', 'occupied')    # bitmap
    c.emit('0fa302'); c.branch('0f82', 'occupied')        # bt [edx],eax: slot S taken
    c.emit('89c5')                                        # ebp = S (popad restores ebp)
    absolute(c, '8b0d', PLAYER_MANAGER); c.emit('85c9'); c.branch('0f84', 'no_story')
    c.branch('e8', STORY_PLAYER)                          # eax = story player (host_first_human: the host)
    absolute(c, 'a3', stats + LAST_STORY)
    c.emit('85c0'); c.branch('0f84', 'no_story')
    c.emit('39f8'); c.branch('0f85', 'other')
    absolute(c, '892d', stats + LAST_SLOT)
    absolute(c, '893d', stats + LAST_PLAYER)
    c.emit('8b442448'); absolute(c, 'a3', stats + LAST_ORDINAL)   # caller [esp+1C]: the story player's loop ordinal
    absolute(c, '833d', stats + MODE); c.emit('01'); c.branch('0f85', 'observe')
    c.emit('896c2428')                                    # pushed pref = S
    absolute(c, 'ff05', stats + HERO); c.branch('e9', 'native')
    c.label('observe'); absolute(c, 'ff05', stats + OBSERVED); c.branch('e9', 'native')
    c.label('other'); absolute(c, 'ff05', stats + OTHER)
    if target_slot is not None:
        # S1-neu: another human (loop step before the story player) whose native pick 13DAD50(0) = first free slot
        # would be k gets pref k+1, so k stays free for the story player (3/4 humans, host joined first = last step).
        absolute(c, '833d', stats + MODE); c.emit('01'); c.branch('0f85', 'native')
        c.emit('8b564885d2'); c.branch('0f84', 'native')  # edx = bitmap (esi = settings, kept by 132AC60)
        c.emit('8b02f7d00fbcc0'); c.branch('0f84', 'native')   # eax = first free slot (bsf ~[bitmap])
        c.emit('39e8'); c.branch('0f85', 'native')         # == k (ebp)?
        c.emit('8d4501' '89442428')                        # pushed pref = k + 1
        absolute(c, 'ff05', stats + SKIPPED)
    c.branch('e9', 'native')
    c.label('no_story'); absolute(c, 'ff05', stats + NO_STORY); c.branch('e9', 'native')
    c.label('occupied'); absolute(c, 'ff05', stats + OCCUPIED)
    c.label('native')
    c.emit('619d')
    c.branch('e9', five_wrapper)
    c.label('off')
    absolute(c, 'ff05', stats + OFFC)
    c.emit('9d')
    c.branch('e9', five_wrapper)
    return c.finish()


def stats_init(mode=ON):
    if mode not in (OFF, ON, OBSERVE): raise ValueError('mode 0, 1 or 2')
    return struct.pack('<I', mode) + bytes(STATS_SIZE - 4)


def five_wrapper_parts(pe, wrapper):
    """Parse the code 5 selector wrapper (experiment_switches.wrapper): returns (init, flags_dword, on, off)."""
    b = pe.read(wrapper, 0x2B)
    if (b[0] != 0xE8 or b[5] != 0x9C or b[6:8] != b'\xf6\x05' or b[12] != BIT5 >> 8 or b[13:15] != b'\x0f\x85'
            or b[0x13:0x15] != b'\xff\x05' or b[0x19:0x1B] != b'\x9d\xe9' or b[0x1F:0x21] != b'\xff\x05'
            or b[0x25:0x27] != b'\x9d\xe9'):
        raise ValueError('%X is not the code 5 wrapper' % wrapper)
    init = wrapper + 5 + struct.unpack_from('<i', b, 1)[0]
    flags = struct.unpack_from('<I', b, 8)[0] - 1
    on = wrapper + 0x1F + struct.unpack_from('<i', b, 0x1B)[0]
    off = wrapper + 0x2B + struct.unpack_from('<i', b, 0x27)[0]
    return init, flags, on, off


def check_anchors(pe):
    """Raises ValueError unless the image has the bytes this candidate relies on. Returns the 5 wrapper parts."""
    for va, want in ANCHORS.items():
        if pe.read(va, len(want)) != want: raise ValueError('native bytes at %X changed' % va)
    b = pe.read(SITE, 5)
    if b[0] != 0xE8: raise ValueError('13D6446 is not a call')
    wrapper = SITE + 5 + struct.unpack('<i', b[1:])[0]
    if wrapper == SELECT_NATIVE: raise ValueError('13D6446 calls 13DAD50 directly: no code 5 wrapper (not 0.7.15)')
    head = pe.read(STORY_PLAYER, 6)
    if head != STORY_NATIVE_HEAD and head[0] != 0xE9: raise ValueError('132AC60 is neither native nor host_first_human')
    if SELECT_NATIVE != 0x13D6608 + 5 + struct.unpack('<i', pe.read(0x13D6609, 4))[0]:
        raise ValueError('AI selector call moved')
    return (wrapper,) + five_wrapper_parts(pe, wrapper)


def check(raw):
    """'native' (13D6446 calls the code 5 wrapper, no .h151s1) | 'patched' (13D6446 calls .h151s1, whose stub ends in a
    code 5 wrapper) | raises."""
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    own = [s for s in pe.sections if s['name'] == SECTIONS[0].decode()]
    b = pe.read(SITE, 5)
    if b[0] != 0xE8: raise ValueError('13D6446 is not a call')
    target = SITE + 5 + struct.unpack('<i', b[1:])[0]
    if not own:
        check_anchors(pe)
        return 'native'
    code = pe.base + own[0]['rva']
    if target != code: raise ValueError('.h151s1 present but 13D6446 does not call it')
    for va, want in ANCHORS.items():
        if pe.read(va, len(want)) != want: raise ValueError('native bytes at %X changed' % va)
    return 'patched'


def patch_server(raw, mode=ON, target_slot=None):
    """Appends .h151s1/.h151s1d and points 13D6446 at the stub. Returns (bytes, info); writes nothing.
    target_slot: see make_code (None = the shipped S1, bytes unchanged)."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    if any(s['name'] in (SECTIONS[0].decode(), SECTIONS[1].decode()) for s in pe.sections):
        raise ValueError('server already carries .h151s1')
    wrapper, init, flags, on, off = check_anchors(pe)

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000, wrapper, init, flags, target_slot=target_slot)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode), *SECTIONS)
    o = PE32(bytes(out)).offset(SITE, 5)
    out[o:o + 5] = b'\xe8' + struct.pack('<i', code_va - SITE - 5)
    info = dict(code=hex(code_va), stats=hex(data_va), site=hex(SITE), previous=hex(wrapper),
                init=hex(init), flags=hex(flags), five_on=hex(on), five_off=hex(off), mode=mode,
                guid=str(GUID_151), code_off='5', wired=True, installed=False, gameplay_verified=False)
    if target_slot is not None: info.update(target_slot=target_slot, wired=False)   # S1-neu stand-alone (experiment_switches sets wired)
    return bytes(out), info


def built_target_slot(raw, candidates=range(1, 32)):
    """Which variant .h151s1 holds: None (the shipped S1, #7) or the target_slot k it was built with. Raises unless
    13D6446 calls .h151s1 and the code equals make_code for one variant (5 wrapper, routine and flags of this image)."""
    from pe_image_readonly import PE32
    if check(raw) != 'patched': raise ValueError('no S1 head link')
    pe = PE32(bytes(raw))
    names = {s['name']: pe.base + s['rva'] for s in pe.sections}
    code, stats = names[SECTIONS[0].decode()], names[SECTIONS[1].decode()]
    for k in (None,) + tuple(candidates):
        n = len(make_code(code, stats, 0, 0, 0, target_slot=k))   # the length does not depend on the addresses
        five = code + n + struct.unpack('<i', pe.read(code + n - 4, 4))[0]     # last instruction: jmp <5 wrapper>
        try:
            init, flags, _on, _off = five_wrapper_parts(pe, five)
        except ValueError:
            continue
        if pe.read(code, n) == make_code(code, stats, five, init, flags, target_slot=k): return k
    raise ValueError('.h151s1 is neither the shipped S1 nor an S1-neu variant')


def read_stats(blob):
    return {k: struct.unpack_from('<I', blob, v)[0] for k, v in NAMES.items()}
