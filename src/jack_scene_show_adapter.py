"""CLIENT candidate (Claude 05.12.2026, offline, NOT live-tested; wired 05.12. under Y via client_pair_0512): the player figures
(Jack) stay visible in story scenes that start from the car, also in LAN co-op. Report: JACK-SICHTBAR-2026-12-05.md.

Finding [C] (bytes identical in R2 dbf5aa0b, 498961ae and the installed 0.7.16-TEST 5ae8b683):
  8C7BB0 = ClientBasicControllable vt+120 (vtables 247F6D8 / 2488C68). The controllable update F40A50 (vt+118, via F153B0)
  calls it for every component on every update. It decides the visibility of the figure's ANT actor (vt+184 EF4790):
    figure in a vehicle ([esi+D8] = its player, vt+C F2E050 = player has a car) and NIS byte [esi+182] == 0
        -> 11D96A0 (update unregister) + FA3650(actor, 0)                                   HIDE: runs in LAN as well
    otherwise (on foot, or NIS byte set)
        -> only if E0DE30() ([2888F7C]+8 = single player): 11D9690 + FA3650(actor, 1)       SHOW: never in a LAN client
  ClientVehicleInteractionEntity 8D3EB0 sets the NIS byte of the LOCAL figure at NIS start (0xDAC57354 -> 1) and end
  (0x88264C53 -> 0). In single player the next update shows the driver for the scene and hides it afterwards. In LAN the
  show half is gated off, so since boarding the figure stays hidden through every scene: 1.51 and 13.41 intros, NYSam end
  scene (live 05.12., players[].shown 0 with nis 1 resp. without a car). driver_nis_visibility_adapter (8C7BFB) could not
  help: it jumps into exactly that empty show half. FA3650 also switches the actor's attached meshes ([actor+350]/[+354]),
  so Jack's scene mesh on a hidden actor stays invisible as well (13.41: mesh on a living but hidden figure).
  Who shows the figure on foot in LAN at all: the ANT activation FA6810, whose E0DE30 call at FA68A6 the shipped .antfix
  (patch_story_ant_activation, 2B7E000) already answers 'yes' for a live story manager.
Patch (one site, 9 bytes at 8C7BE1 'cmp dword [esi+D8],0; je 8C7C1B' -> 'jmp stub' + 4 nop; 8C7BEA..8C7C26 become dead):
  the stub takes the native decision again and leaves through the native blocks only: HIDE 8C7C04, SHOW 8C7C2A (11D9690 +
  FA3650(actor, 1)), NOTHING 8C7C42. esi = figure, edi = actor (not 0) as at the site; uses eax/ecx/edx only.
    MODE bit 1 SHOW     the show half also in a connected LAN story client (gates as jack_mesh_rebind_adapter:
                        [2888F7C]+8 = 0 and +A4 = 3, [288239C]+4 = 2, [[28824E8]+10] != 0) = the single-player rule.
    MODE bit 2 DRIVERS  figure in a vehicle with [esi+182] = 0, but the LOCAL figure has its NIS byte (class check as 8D3EB0
                        and driver_nis_visibility_adapter) -> show instead of hide: during the local scene the other
                        players' drivers are visible too (without Q the scene hero is the first figure, often a foreign one).
    MODE 0 only counts. Single player (E0DE30 true) and everything outside a LAN story client keep the native decision.
  Normal race: every figure sits in its car with NIS byte 0 -> native hide, nothing changes. Bots have no figure.
  No flicker by construction: the decision is a pure function of (in car, own NIS byte, local NIS byte, gates); FA3650 only
  acts on a change of [actor+334]. Re-boarding / NIS end -> the native hide runs again.
Variants:
  make_code(base)              live A/B stub for stub_switch_live (page is RX: no counters, MODE 3 built in)
  patch_client(raw, mode)      stand-alone candidate: .jkshc/.jkshd, counters + MODE dword in .jkshd
  patch_experiment(raw, mode)  experiment client: same, under the client letter Y (wrapper as jack_mesh_rebind_adapter;
                               Y off -> the two original instructions, relocated), own pair .jkshc/.jkshd.
  make_wired(...)              05.12.: what experiment_switches.client builds: the same wired layout inside the shared
                               pair of client_pair_0512 (code +000, data +000, MODE experiment_switches.JACK_SHOW_MODE).
"""
import struct
from checkpoint_humans_adapter import Code
from pause_ai_adapter import absolute

FUNCTION_START, FUNCTION_END = 0x8C7BB0, 0x8C7C47           # 8C7BB0 up to and including its last 'ret 10'
SITE, SITE_SIZE = 0x8C7BE1, 9
ORIGINAL = bytes.fromhex('83bed800000000' '7431')          # cmp dword [esi+D8],0; je 8C7C1B
NATIVE_NEXT, NATIVE_SHOW_PATH = 0x8C7BEA, 0x8C7C1B          # fall-through after the site / old je target
HIDE, SHOW, NOTHING = 0x8C7C04, 0x8C7C2A, 0x8C7C42
SP_PREDICATE, SP_ARG = 0xE0DE30, 0x2888F80                  # E0DE30 ignores ecx; the native call loads [2888F80]
ANT_SHOW, ANT_GATE = 0xFA3650, 0x2888F4C                    # FA3650(actor, show) writes [actor+334]; no-op if [2888F4C]=0
VTABLE_SLOTS = (0x247F6D8, 0x2488C68)                       # vt+120 of the two figure classes -> 8C7BB0
F_PLAYER, F_NIS, A_SHOWN = 0xD8, 0x182, 0x334
ONLINE, GAME_MODE, CHALLENGE = 0x2888F7C, 0x288239C, 0x28824E8
PLAYERS, LOCAL_PLAYER, CONTROLLABLE = 0x2888F78, 0xF26530, 0xF2DF30
CLASS_LO, CLASS_HI = 0x2AA9E60, 0x2AA9E62
# the native function as shipped in every build since R2 (test_jack_scene_show_adapter compares R2/498961ae/5ae8b683)
FUNCTION = bytes.fromhex(
    '8b4424108b5424085657508b4424108bf18b4c24185152508bcee8b15a67008b168b82840100'
    '008bceffd08bf885ff746183bed80000000074318b8ed80000008b118b420cffd084c0742080'
    'be82010000007517568d4f10e8931a91006a008bcfe83aba6d005f5ec210008b0d808f8802e8'
    '0a62540084c074186a026a00566a038d4f10e8571a91006a018bcfe80eba6d005f5ec21000')
assert len(FUNCTION) == FUNCTION_END - FUNCTION_START and FUNCTION[SITE - FUNCTION_START:][:SITE_SIZE] == ORIGINAL
SHOW_BIT, DRIVERS_BIT = 1, 2
OBSERVE, SHOW_ONLY, ON = 0, SHOW_BIT, SHOW_BIT | DRIVERS_BIT
# data (RW, package variants only)
MODE, CALLS, STORY, SHOWN, WOULD_SHOW, KEPT, WOULD_KEEP, HIDDEN = range(0, 0x20, 4)
LAST_SHOWN, LAST_FIGURE, LAST_HIDDEN = 0x20, 0x24, 0x28
SW_ON, SW_OFF = 0x30, 0x34                                   # Y wrapper passes (patch_experiment)
DATA_SIZE = 0x40
NAMES = ('mode', 'calls', 'story', 'shown', 'would_show', 'kept', 'would_keep', 'hidden',
         'last_shown', 'last_figure', 'last_hidden', 'spare', 'sw_on', 'sw_off')
CODE_SECTION, DATA_SECTION = b'.jkshc', b'.jkshd'
ENTRY_SWITCH, ENTRY_NATIVE, ENTRY_STUB = 0x000, 0x040, 0x060
LETTER = 'Y'
assert len(NAMES) == DATA_SIZE // 4 - 2 and NAMES.index('sw_on') * 4 == SW_ON


def site_patch(stub):
    """9 bytes for SITE: jmp stub + 4 nop (stub_switch_live interface)."""
    return b'\xe9' + struct.pack('<i', stub - SITE - 5) + b'\x90' * (SITE_SIZE - 5)


def _gate(c):
    """Subroutine 'gate': eax = 1 in a connected LAN client in a running story challenge, else 0 (eax only)."""
    c.label('gate')
    absolute(c, 'a1', ONLINE); c.emit('85c0'); c.branch('0f84', 'gate_no')
    c.emit('80780800'); c.branch('0f85', 'gate_no')                                 # not single player
    c.emit('83b8a400000003'); c.branch('0f85', 'gate_no')                           # connected
    absolute(c, 'a1', GAME_MODE); c.emit('85c0'); c.branch('0f84', 'gate_no')
    c.emit('83780402'); c.branch('0f85', 'gate_no')                                 # story
    absolute(c, 'a1', CHALLENGE); c.emit('85c0'); c.branch('0f84', 'gate_no')
    c.emit('8b401085c0'); c.branch('0f84', 'gate_no')                               # running challenge
    c.emit('b801000000c3')
    c.label('gate_no'); c.emit('33c0c3')


def _local_nis(c):
    """Subroutine 'local_nis': eax = 1 if the LOCAL figure passes the class check of 8D3EB0 and has its NIS byte."""
    c.label('local_nis')
    absolute(c, '8b0d', PLAYERS); c.emit('85c9'); c.branch('0f84', 'nis_no')        # mov ecx,[2888F78]
    c.branch('e8', LOCAL_PLAYER); c.emit('85c0'); c.branch('0f84', 'nis_no')
    c.emit('89c1'); c.branch('e8', CONTROLLABLE); c.emit('85c0'); c.branch('0f84', 'nis_no')
    c.emit('50' '8b10' '89c1' 'ff12')                                               # push; type info = [[eax]]()
    c.emit('0fb75014'); absolute(c, '0fb70d', CLASS_LO); absolute(c, '0fb705', CLASS_HI)
    c.emit('29ca' '29c8' '39c2' '58'); c.branch('0f87', 'nis_no')                    # pop eax (local figure)
    c.emit('80b88201000000'); c.branch('0f84', 'nis_no')
    c.emit('b801000000c3')
    c.label('nis_no'); c.emit('33c0c3')


def make_code(base, data=None, mode=ON):
    """Stub entered by 'jmp' from SITE. data None: live A/B (no writes, `mode` constant); else counters and MODE in data."""
    c = Code(base)

    def count(off):
        if data is not None: absolute(c, 'ff05', data + off)

    def unless_bit(bit, label):                                     # jump to label if the MODE bit is off
        if data is None:
            if not mode & bit: c.branch('e9', label)
        else:
            absolute(c, 'f605', data + MODE); c.emit('%02x' % bit); c.branch('0f84', label)

    def transition(was, done, bit, hit, would, remember):
        """Counters only: [actor+334] == was (a real change follows) and the ANT gate is on."""
        if data is None: return
        c.emit('80bf3403000000'); c.branch('0f85' if was == 0 else '0f84', done)
        c.emit('833d'); c.data += struct.pack('<I', ANT_GATE); c.emit('00'); c.branch('0f84', done)
        if bit:
            absolute(c, 'f605', data + MODE); c.emit('%02x' % bit); c.branch('0f84', done + '_would')
        count(hit)
        if remember:
            absolute(c, '893d', data + remember)
            if remember == LAST_SHOWN: absolute(c, '8935', data + LAST_FIGURE)
        if bit:
            c.branch('e9', done)
            c.label(done + '_would'); count(would)
        c.label(done)

    count(CALLS)
    c.emit('8b8ed8000000'); c.emit('85c9'); c.branch('0f84', 'show_half')         # player of the figure
    c.emit('8b11' 'ff520c'); c.emit('84c0'); c.branch('0f84', 'show_half')         # vt+C: has a car
    c.emit('80be8201000000'); c.branch('0f85', 'show_half')                        # own NIS byte
    # in a vehicle, own NIS byte 0: native hides
    c.branch('e8', 'gate'); c.emit('85c0'); c.branch('0f84', 'hide')
    c.branch('e8', 'local_nis'); c.emit('85c0'); c.branch('0f84', 'hide_story')
    transition(0, 'kept', DRIVERS_BIT, KEPT, WOULD_KEEP, LAST_SHOWN)
    unless_bit(DRIVERS_BIT, 'hide_story')
    c.branch('e9', SHOW)
    c.label('hide_story')
    transition(1, 'hid', 0, HIDDEN, None, LAST_HIDDEN)
    c.label('hide'); c.branch('e9', HIDE)
    c.label('show_half')
    absolute(c, '8b0d', SP_ARG); c.branch('e8', SP_PREDICATE)                      # native single-player test
    c.emit('84c0'); c.branch('0f85', SHOW)
    c.branch('e8', 'gate'); c.emit('85c0'); c.branch('0f84', NOTHING)
    count(STORY)
    transition(0, 'shown', SHOW_BIT, SHOWN, WOULD_SHOW, LAST_SHOWN)
    unless_bit(SHOW_BIT, NOTHING)
    c.branch('e9', SHOW)
    _gate(c); _local_nis(c)
    return c.finish()


def data_init(mode=ON):
    d = bytearray(DATA_SIZE); struct.pack_into('<I', d, MODE, mode); return bytes(d)


def decode(raw):
    out = dict(zip(NAMES, struct.unpack_from('<%dI' % len(NAMES), raw)))
    out.pop('spare'); return out


def native_replay(base):
    """Y off: the two instructions of SITE, relocated (same flags), then back to the native fall-through."""
    c = Code(base)
    c.emit(ORIGINAL[:7].hex()); c.branch('0f84', NATIVE_SHOW_PATH); c.branch('e9', NATIVE_NEXT)
    return c.finish()


def make_wired(base, data, init, flags, bit):
    """.jkshc under Y: +000 experiment_switches.wrapper (Y on -> +060 stub, Y off -> +040 native replay)."""
    import experiment_switches as xs
    w = xs.wrapper(base + ENTRY_SWITCH, init, flags, bit, data + SW_ON, base + ENTRY_STUB, base + ENTRY_NATIVE)
    r = native_replay(base + ENTRY_NATIVE)
    if len(w) > ENTRY_NATIVE - ENTRY_SWITCH or len(r) > ENTRY_STUB - ENTRY_NATIVE: raise ValueError('wrapper too long')
    return (w + b'\xcc' * (ENTRY_NATIVE - len(w)) + r + b'\xcc' * (ENTRY_STUB - ENTRY_NATIVE - len(r)) +
            make_code(base + ENTRY_STUB, data))


def _names(pe):
    return {s['name']: pe.base + s['rva'] for s in pe.sections}


def _check_native_context(pe):
    if pe.read(FUNCTION_START, len(FUNCTION)) != FUNCTION: raise ValueError('8C7BB0 differs from the native function')
    for slot in VTABLE_SLOTS:
        if struct.unpack('<I', pe.read(slot, 4))[0] != FUNCTION_START: raise ValueError('vt+120 no longer 8C7BB0')


def check(raw):
    """'native', 'patched' (patch_client) or 'wired' (patch_experiment); raises on anything else."""
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw)); names = _names(pe)
    code, data = names.get(CODE_SECTION.decode()), names.get(DATA_SECTION.decode())
    site = pe.read(SITE, SITE_SIZE)
    if code is None:
        if site != ORIGINAL: raise ValueError('8C7BE1 is neither native nor ours')
        _check_native_context(pe)
        return 'native'
    if data is None or site != site_patch(code): raise ValueError('.jkshc present but 8C7BE1 does not jump to it')
    rest = pe.read(FUNCTION_START, len(FUNCTION))
    if rest[:SITE - FUNCTION_START] + ORIGINAL + rest[SITE - FUNCTION_START + SITE_SIZE:] != FUNCTION:
        raise ValueError('8C7BB0 changed outside the site')
    stub = make_code(code, data)
    if pe.read(code, len(stub)) == stub: return 'patched'
    import jack_mesh_rebind_adapter as jr
    wired = make_wired(code, data, *jr.expsw_switch(raw))
    if pe.read(code, len(wired)) == wired: return 'wired'
    raise ValueError('.jkshc is neither the candidate nor the wired layout')


def _append(raw, mode, factory_for):
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    if mode not in (OBSERVE, SHOW_ONLY, DRIVERS_BIT, ON): raise ValueError('mode 0..3')
    if check(raw) != 'native': raise ValueError('8C7BE1 already patched')
    out, code_va, data_va = append_sections(bytes(raw), factory_for, data_init(mode), CODE_SECTION, DATA_SECTION)
    out = bytearray(out); off = PE32(bytes(out)).offset(SITE, SITE_SIZE)
    return out, off, code_va, data_va


def patch_client(raw, mode=ON):
    """Stand-alone candidate (no switch): appends .jkshc/.jkshd, SITE -> jmp stub."""
    out, off, code_va, data_va = _append(raw, mode, lambda cva, dva: make_code(cva, dva or cva + 0x1000))
    out[off:off + SITE_SIZE] = site_patch(code_va)
    return bytes(out), dict(code=hex(code_va), data=hex(data_va), site=hex(SITE), mode=mode, gameplay_verified=False)


def patch_experiment(raw, mode=ON):
    """Experiment client (after the header move; .expsw present) -> + .jkshc/.jkshd under Y. Only the 9 site bytes change
    plus the two appended sections. Not called by experiment_switches.client (wiring is a separate, later step)."""
    import jack_mesh_rebind_adapter as jr
    init, flags, bit = jr.expsw_switch(raw)
    out, off, code_va, data_va = _append(raw, mode, lambda cva, dva: make_wired(cva, dva or cva + 0x1000, init, flags, bit))
    out[off:off + SITE_SIZE] = site_patch(code_va + ENTRY_SWITCH)
    return bytes(out), dict(code=hex(code_va), data=hex(data_va), wrapper=hex(code_va + ENTRY_SWITCH),
                            native=hex(code_va + ENTRY_NATIVE), stub=hex(code_va + ENTRY_STUB), site=hex(SITE),
                            init=hex(init), flags=hex(flags), bit=hex(bit), letter=LETTER, mode=mode,
                            counters=hex(data_va), wired=True, installed=False, gameplay_verified=False)
