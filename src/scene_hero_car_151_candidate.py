"""CLIENT candidate (Claude 02.12.2026, offline, NOT wired, NOT in any package): the 1.51 scene hero car follows the
link alias. Report: SZENEN-AUTO-151-2026-12-02.md.

Finding [C] (498961ae, same bytes in every client since R2):
  The link resolver 459A00 asks a spawner TWO virtual getters, in this order (459A74..459AA6):
    ebp = [spawner vt+28](field, &R[+20])     ClientNFSActorSpawner: EE1FD0 'runtime field' getter
    R[+0C] = [spawner vt+24]()                EDA3D0 [+6C] (here the A/J chain: J wrapper -> J2 SV -> A wrapper -> F1)
    ebp != 0 -> done, R[+1C] = ebp.  Consumers read the object with 44B9E0: R[+20] if set, else via the owner R[+0C].
  EE1FD0 knows two field hashes (djb2-xor of the names at 2471624 / 254A940):
    0xDE595281 'RuntimeVehicle'                 -> [out] = FIRST vector entry E0 = [[spawner+5C]], returns [E0+14]
    0x940B2FD9 'RuntimeAntAnimatableComponent'  -> [out] = EE00E0(E0) (AntAnimatable of E0), returns FA35D0(it)
  Both read the vector directly, never [+6C] or vt+24. The figure spawner (VT 246F290) has vt+28 = 42B180 (always 0),
  so figures (Jack) DO resolve through vt+24 (.qtelbus, Q, J2 SF), cars with these two fields do NOT.
  1.51 intro (SM_1_5): ANT controller 97581cbb, GameStateSetter 2ae0faf5 and Shots 1-10 use #7 . 0x940B2FD9;
  NIS_CharacterCarInit, ParentVehicle (Jack) and the playbook use #7 . 0xDE595281. SM_1_51: the parentings use
  0xDE595281; only the jump waypoint (field 0) goes through vt+24.
  Live 02.12. [L]: #7 holds an AI racer (blue Camaro). A counted hero 2332 on the host (vt+24 is still called after
  vt+28), but every scene binding took E0 = the Camaro. J 'redirected 1' had no effect for the same reason.

Candidate: vtable slot 25906C8 (ClientNFSActorSpawner vt+28, native EE1FD0) -> stub (thiscall, ret 8). The stub acts
only when ALL hold:
  - MODE != 0 (1 = on, 2 = observe: count what would change, stay native),
  - field is 0xDE595281 or 0x940B2FD9, spawner vtable 25906A0, spawner data GUID == 1.51 player slot #7 (af0580f8),
    current challenge == 1.51 (6f244028), connected LAN client ([2888F7C]: +8 == 0, +A4 == 3),
  - the link getter installed at vt+24 (call [25906C4], i.e. whatever chain is there: A/J wrappers, A, J2, EDA3D0)
    returns a non-zero bus b != [spawner+6C]  (= A or J decided to alias; A off/J off/guest near start -> native),
  - b is [E+10] of a human's car E (player table [[2888F78]+C0], count +8, at most 8; E vtable 254D220),
  - E is not already the first vector entry.
  Then it calls the native getter with a one-entry stack vector [E] in place of the spawner's vector, so EE1FD0
  answers with E (RuntimeVehicle) or E's AntAnimatable component, exactly the solo semantics (player car on #7).
  Everything else: jmp EE1FD0, byte-identical. Registers, EFLAGS and ESP are preserved except EAX (the result).
Consequences [S]: the scene hero follows A's decision (HYBRID: host always, guest only far from its spawn) and Jack's
  ParentVehicle follows J2 (the car his figure drives). Side effect: the vt+24 chain runs twice per resolution (A/J
  counters about double). The native #7 car is no longer animated where the alias applies, but it still stands where
  the server spawned it (1.51: #7 spawn = garage hero spot) -> possible overlap, see the report (live check).
Switch: no own letter. It follows A and J (THERUN_FIX_OFF 'A' and 'J' -> the vt+24 chain is native -> stub native).
  Proposed wiring: extra place of letter A ('A', 'slot', 0x25906C8) in experiment_switches. Not done.
"""
import struct
import uuid
from checkpoint_humans_adapter import Code
import start_grid_alias_adapter as f1

SLOT = 0x25906C8                         # ClientNFSActorSpawner VT 25906A0 + 0x28
NATIVE = 0xEE1FD0
NATIVE_HEAD = bytes.fromhex('538b1db8bb8802558b6c2410')   # push ebx; mov ebx,[288BBB8]; push ebp; mov ebp,[esp+10]
LINK_SLOT = 0x25906C4                    # vt+24 (A/J chain in the experiment client)
SPAWNER_VT, CAR_VT = 0x25906A0, 0x254D220
FIGURE_SLOT28, FIGURE_NATIVE28 = 0x246F2B8, 0x42B180     # figure spawner vt+28: always 0 (anchor only)
RESOLVER_SITE = 0x459A7C                 # 459A00: vt+38 owner lookup, then vt+28, then vt+24
RESOLVER_BYTES = bytes.fromhex('ffd08bd885db744c8b4c24308b138b52288d47205051'
                               '8bcbffd28be88b038b50248bcbffd289470c85ed75ab')
NAME_VEHICLE, NAME_ANT = 0x2471624, 0x254A940
RUNTIME_VEHICLE, RUNTIME_ANT = 0xDE595281, 0x940B2FD9
ONLINE, LOCAL, CHALLENGE = 0x2888F7C, 0x2888F78, 0x28824E8
MAX_PLAYERS = 8
# stats (RW)
MODE, CALLS, MATCHED, SAME, REDIR_VEHICLE, REDIR_ANT, NO_CAR, ALREADY, OBSERVED, LAST_E, LAST_NATIVE = \
    0x00, 0x04, 0x08, 0x0C, 0x10, 0x14, 0x18, 0x1C, 0x20, 0x24, 0x28
STATS_SIZE = 0x40
OFF, ON, OBSERVE = 0, 1, 2
COUNTER_NAMES = ('mode', 'calls', 'matched', 'same', 'redir_vehicle', 'redir_ant', 'no_car', 'already', 'observed',
                 'last_e', 'last_native')


def name_hash(name):
    """djb2 variant of EE1FD0 (h = h*33 ^ c, start 0x1505)."""
    h = 0x1505
    for ch in name:
        h = ((h * 33) & 0xFFFFFFFF) ^ ch
    return h


def make_code(base, stats, original=NATIVE):
    c = Code(base)

    def a(op, value):
        c.emit(op); c.data += struct.pack('<I', value)

    def match_guid(modrm, guid, fail):
        for i, word in enumerate(struct.unpack('<4I', guid.bytes_le)):
            c.emit('81' + modrm + bytes([0xF0 + 4 * i]).hex()); c.data += struct.pack('<I', word)
            c.branch('0f85', fail)

    c.emit('9c60')                                   # pushfd; pushad: [esp+1C] EAX, [esp+28] field, [esp+2C] out*
    a('ff05', stats + CALLS)
    c.emit('89ce')                                   # esi = spawner
    a('bb', stats)
    c.emit('8b442428')                               # eax = field
    a('3d', RUNTIME_VEHICLE); c.branch('0f84', 'field_ok')
    a('3d', RUNTIME_ANT); c.branch('0f85', 'native')
    c.label('field_ok')
    c.emit('813e'); c.data += struct.pack('<I', SPAWNER_VT); c.branch('0f85', 'native')
    c.emit('8b561485d2'); c.branch('0f84', 'native')            # edx = spawner data
    match_guid('7a', f1.PLAYER_SLOT_151, 'native')
    a('a1', CHALLENGE); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('8b401085c0'); c.branch('0f84', 'native')
    match_guid('78', f1.CHALLENGE_151, 'native')
    a('ff05', stats + MATCHED)
    a('a1', ONLINE); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('80780800'); c.branch('0f85', 'native')               # not single player
    c.emit('83b8a400000003'); c.branch('0f85', 'native')         # connected
    c.emit('833b00'); c.branch('0f84', 'native')                 # MODE 0
    # what does the installed link getter (vt+24 chain: A/J) say for this spawner?
    c.emit('89f1'); a('ff15', LINK_SLOT)                         # mov ecx,esi; call [25906C4]
    a('bb', stats)
    c.emit('8b566c39d0'); c.branch('0f84', 'same')               # edx = native bus [S+6C]; chain == native
    c.emit('85c0'); c.branch('0f84', 'same')
    a('8b0d', LOCAL); c.emit('85c9'); c.branch('0f84', 'no_car')
    c.emit('8b5108'); c.emit('8b89c000000085c9'); c.branch('0f84', 'no_car')   # edx = count, ecx = player table
    c.emit('83fa%02x' % MAX_PLAYERS); c.branch('0f86', 'scan')
    c.emit('ba'); c.data += struct.pack('<I', MAX_PLAYERS)
    c.label('scan')
    c.emit('85d2'); c.branch('0f84', 'no_car')
    c.emit('8b2985ed'); c.branch('0f84', 'next')                 # ebp = player
    c.emit('8bad1803000085ed'); c.branch('0f84', 'next')         # ebp = E = [player+318]
    c.emit('817d00'); c.data += struct.pack('<I', CAR_VT); c.branch('0f85', 'next')
    c.emit('394510'); c.branch('0f84', 'found')                  # [E+10] == chain result
    c.label('next')
    c.emit('83c1044a'); c.branch('e9', 'scan')
    c.label('found')
    c.emit('8b465c3b4660'); c.branch('0f84', 'build')            # empty vector
    c.emit('3928'); c.branch('0f84', 'already')                  # E is already the first entry
    c.emit('8b00'); a('a3', stats + LAST_NATIVE)
    c.label('build')
    a('892d', stats + LAST_E)
    c.emit('833b%02x' % OBSERVE); c.branch('0f84', 'observe')
    c.emit('817c2428'); c.data += struct.pack('<I', RUNTIME_VEHICLE); c.branch('0f85', 'count_ant')
    a('ff05', stats + REDIR_VEHICLE); c.branch('e9', 'call')
    c.label('count_ant')
    a('ff05', stats + REDIR_ANT)
    c.label('call')
    # one-entry vector on the stack: F = esp, [F+5C] = &cell, [F+60] = &cell+4, cell = [F+68] = E
    c.emit('83ec70' '896c2468' '8d442468' '8944245c' '8d44246c' '89442460')
    c.emit('8b84249c00000050')                                   # push out*   (was [esp+2C] before sub/push)
    c.emit('8b84249c00000050')                                   # push field  (was [esp+28])
    c.emit('8d4c2408')                                           # ecx = F
    c.branch('e8', original)                                     # native getter (ret 8)
    c.emit('83c470' '8944241c' '619dc20800')                     # add esp,70; EAX slot; popad; popfd; ret 8
    c.label('observe')
    a('ff05', stats + OBSERVED); c.branch('e9', 'native')
    c.label('already')
    a('ff05', stats + ALREADY); c.branch('e9', 'native')
    c.label('no_car')
    a('ff05', stats + NO_CAR); c.branch('e9', 'native')
    c.label('same')
    a('ff05', stats + SAME)
    c.label('native')
    c.emit('619d'); c.branch('e9', original)                     # popad; popfd; jmp native vt+28
    return c.finish()


def stats_init(mode=ON):
    return struct.pack('<I', mode) + bytes(STATS_SIZE - 4)


def check_anchors(pe):
    """Raises ValueError unless the image has the bytes this candidate relies on."""
    if struct.unpack('<I', pe.read(SLOT, 4))[0] != NATIVE: raise ValueError('vtable slot 25906C8 is not EE1FD0')
    if pe.read(NATIVE, len(NATIVE_HEAD)) != NATIVE_HEAD: raise ValueError('EE1FD0 changed')
    for va, want in ((NAME_VEHICLE, RUNTIME_VEHICLE), (NAME_ANT, RUNTIME_ANT)):
        if name_hash(pe.read(va, 64).split(b'\0')[0]) != want: raise ValueError('field name at %X changed' % va)
    if pe.read(RESOLVER_SITE, len(RESOLVER_BYTES)) != RESOLVER_BYTES: raise ValueError('resolver 459A74 changed')
    if struct.unpack('<I', pe.read(FIGURE_SLOT28, 4))[0] != FIGURE_NATIVE28: raise ValueError('figure vt+28 changed')
    if struct.unpack('<I', pe.read(LINK_SLOT, 4))[0] == 0: raise ValueError('vt+24 slot empty')


def patch_client(raw, mode=ON):
    """Appends .schero/.scherod and points vt+28 of ClientNFSActorSpawner at the stub. Returns bytes + info, writes
    nothing. Needs 2 free section headers (498961ae: 5 free after pe_header_room)."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    check_anchors(pe)

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode), b'.schero', b'.scherod')
    off = PE32(bytes(out)).offset(SLOT, 4); out[off:off + 4] = struct.pack('<I', code_va)
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), slot=hex(SLOT), mode=mode,
                            link_slot=hex(struct.unpack('<I', pe.read(LINK_SLOT, 4))[0]), gameplay_verified=False)
