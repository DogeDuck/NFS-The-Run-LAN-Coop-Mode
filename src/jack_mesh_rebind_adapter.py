"""CLIENT candidate (Claude 02.12.2026, OFFLINE ONLY, not wired, not built): Jack's NIS mesh is re-bound when a scene
enables it, so it sits on the CURRENT hero figure instead of the one (or none) it was bound to at section stream-in.
See JACK-ENDSZENE-2026-12-02.md.

Finding (13.41 end scene SM_13_41_NIS_NYSAM, live 02.12.):
  [D] Jack's mesh in all 13.41 scenes is ONE ExternalAnimatableMesh c7785fee (char_hero_diner_mesh, sm_13_41 actors
      schematic). Its link F6654D74 -> interface 0x855727C5 -> StoryMode_Init_Prefab -> nfsstorymodespawnprefab ->
      BasicControllableSpawn b70c7597 (story hero figure, same as 1.51/2.2/3.52).
      Show (D5EB06EF) comes ONLY from interface event 0x8AB42DA2 = storymode loop of 0xD33539E3 = SEC1 OnStreamedIn
      (Server, networked to the clients) - i.e. once per race start / retry. The scenes (FinalRaceIntro 0xCF6CF579,
      Swordfish 0x1D93D007, NYSam 0xDD92C186, SEC3 0xB080142A) only send Enable (8BA423E4); EventSyncs send Disable.
  [L] Y's 'shows' counter (every call at 8D5E1D, ungated) = 1 at 18:20:45 and 2 at 18:26:42 (retry) on both clients,
      no Show at the NYSam start 18:34:28.
  [C] ClientExternalAnimatableMeshEntity (VT 2480458): onEvent 8D5DF0 -> base 1187FF0 (Enable/Disable) first, then
      Show -> 8D3D40 (latch [m+28]; resolves F6654D74 once, weak handle [m+20], live target T = [[m+20]]-350,
      FA69A0 attach), Hide -> 8D1FF0 (FA6A10 detach, latch 0). Enable (1187FF0 -> vt+60 = E11130) never re-binds.
      The story spawner getter (slot 246F2B4) gives .qtelbus' local figure only in OOC mode 3 (or with Q), else
      EDA3D0 = [+6C] first figure. So the mesh stays on whatever the SEC1 Show found: the first figure, a figure that
      a retry replaced, or nothing - for the whole level.
Patch (connected LAN story client only):
  E  CALL 1187FF0 at 8D5DF9 (inside the mesh onEvent, used by no other class) -> stub: native base onEvent first
     (unchanged), then for Enable on a mesh (VT 2480458) whose Show latch is set:
       target dead/none          -> MISSING+1; MODE bit 1: Hide (native 8D1FF0) + Show (current 8D5E1D chain)
       target alive              -> ALIVE+1;   MODE bit 2: same re-bind (moves Jack to the figure the hero link
                                    resolves to NOW, e.g. the local figure when Q is on)
     MODE 0 only counts (observe). Counters + last mesh/target before/after for the live probe.
  The Show goes through the CALL target found at 8D5E1D (native 8D3D40 or Y's switch/stub chain), so Y keeps seeing
  every Show. Hide/Show are the engine's own functions; no event, figure, ownership or network write.
Not live-tested. Needs a fix letter (all are taken; suggestion: fold into Y 'Jack-Mesh neu anzeigen').

Wired on 03.12.2026 (JACK-REBIND-VERDRAHTUNG-2026-12-03.md, offline): experiment_switches.client applies patch_experiment as
the LAST client link, AFTER the header move (pe_header_room), under the client letter Y (no code of its own). Layout of
.jkrbc then: +000 the usual experiment_switches.wrapper (calls the .expsw switch routine, tests the Y bit in the .expswd
flags word, counts SW_ON/SW_OFF in spare .jkrbd bytes): Y on -> +040 the stub above (make_code), Y in THERUN_FIX_OFF ->
jmp 1187FF0 = exactly the native call. Shipped in MODE 0 (count only: experiment_switches.JACK_REBIND_MODE); MODE 1 or 3
later is that one constant (= the .jkrbd+0 initial byte). patch_client (stand-alone candidate, no switch) stays as it was.
"""
import struct
from checkpoint_humans_adapter import Code
from pause_ai_adapter import absolute

SITE, BASE_EVENT = 0x8D5DF9, 0x1187FF0
SITE_CALL = b'\xe8' + struct.pack('<i', BASE_EVENT - SITE - 5)
SHOW_SITE, SHOW, HIDE = 0x8D5E1D, 0x8D3D40, 0x8D1FF0
MESH_VT, ENABLE = 0x2480458, 0x8BA423E4
LATCH, HANDLE, TARGET_BIAS = 0x28, 0x20, 0x350
ONLINE, GAME_MODE, CHALLENGE = 0x2888F7C, 0x288239C, 0x28824E8
OBSERVE, MISSING_ONLY, ON = 0, 1, 3
# data (RW)
MODE, ENABLES, GATED, NOT_LATCHED, ALIVE, MISSING, REBOUND, REBOUND_OK = range(0, 0x20, 4)
LAST_MESH, LAST_BEFORE, LAST_AFTER, CHANGED = range(0x20, 0x30, 4)
SW_ON, SW_OFF = 0x30, 0x34                     # 03.12. wiring: Y switch passes (on -> stub, off -> 1187FF0), spare bytes
DATA_SIZE = 0x40
NAMES = ('mode', 'enables', 'gated', 'not_latched', 'alive', 'missing', 'rebound', 'rebound_ok',
         'last_mesh', 'last_before', 'last_after', 'changed', 'sw_on', 'sw_off')
# 03.12. wiring under Y (experiment_switches.JACK_REBIND_SECTIONS / JACK_REBIND_MODE)
CODE_SECTION, DATA_SECTION = b'.jkrbc', b'.jkrbd'
ENTRY_SWITCH, ENTRY_STUB = 0x000, 0x040
LETTER = 'Y'
assert SW_ON == CHANGED + 4 and SW_OFF == SW_ON + 4 and SW_OFF + 4 <= DATA_SIZE and len(NAMES) == SW_OFF // 4 + 1


def _target(c, miss):
    """ebx = mesh -> eax = live target entity ([[m+20]]-350, the test of 8D1FF9..8D200B), else jump miss."""
    c.emit('8b4320'); c.emit('85c0'); c.branch('0f84', miss)
    c.emit('8b00'); c.emit('85c0'); c.branch('0f84', miss)
    c.emit('3d'); c.data += struct.pack('<I', TARGET_BIAS); c.branch('0f84', miss)
    c.emit('2d'); c.data += struct.pack('<I', TARGET_BIAS)


def make_code(base, data, show_target=SHOW):
    c = Code(base)
    c.emit('53'); c.emit('89cb')                                   # push ebx; ebx = mesh (this)
    c.emit('ff742408'); c.branch('e8', BASE_EVENT)                 # native base onEvent(event), thiscall, ret 4
    c.emit('9c60')
    c.emit('8b44242c')                                             # eax = event (pushad+pushfd+ebx+ret = 2C)
    c.emit('817804'); c.data += struct.pack('<I', ENABLE); c.branch('0f85', 'out')
    c.emit('813b'); c.data += struct.pack('<I', MESH_VT); c.branch('0f85', 'out')
    absolute(c, 'ff05', data + ENABLES)
    absolute(c, 'a1', ONLINE); c.emit('85c0'); c.branch('0f84', 'gated')          # connected LAN client
    c.emit('80780800'); c.branch('0f85', 'gated')
    c.emit('83b8a400000003'); c.branch('0f85', 'gated')
    absolute(c, 'a1', GAME_MODE); c.emit('85c0'); c.branch('0f84', 'gated')       # story (hud.guard)
    c.emit('83780402'); c.branch('0f85', 'gated')
    absolute(c, 'a1', CHALLENGE); c.emit('85c0'); c.branch('0f84', 'gated')       # running story challenge
    c.emit('8b401085c0'); c.branch('0f84', 'gated')
    c.emit('807b2800'); c.branch('0f84', 'not_latched')                           # no Show yet: native Show binds
    absolute(c, '891d', data + LAST_MESH)
    _target(c, 'missing')
    absolute(c, 'a3', data + LAST_BEFORE); absolute(c, 'ff05', data + ALIVE)
    absolute(c, 'f605', data + MODE); c.emit('02'); c.branch('0f84', 'out')
    c.branch('e9', 'rebind')
    c.label('missing')
    absolute(c, 'c705', data + LAST_BEFORE); c.data += bytes(4); absolute(c, 'ff05', data + MISSING)
    absolute(c, 'f605', data + MODE); c.emit('01'); c.branch('0f84', 'out')
    c.label('rebind')
    c.emit('89d9'); c.branch('e8', HIDE)                           # detach (if any), latch 0
    c.emit('89d9'); c.branch('e8', show_target)                    # resolve the hero link again and attach
    absolute(c, 'ff05', data + REBOUND)
    _target(c, 'after_none')
    absolute(c, 'a3', data + LAST_AFTER); absolute(c, 'ff05', data + REBOUND_OK)
    absolute(c, '3b05', data + LAST_BEFORE); c.branch('0f84', 'out')
    absolute(c, 'ff05', data + CHANGED); c.branch('e9', 'out')
    c.label('after_none')
    absolute(c, 'c705', data + LAST_AFTER); c.data += bytes(4); c.branch('e9', 'out')
    c.label('not_latched'); absolute(c, 'ff05', data + NOT_LATCHED); c.branch('e9', 'out')
    c.label('gated'); absolute(c, 'ff05', data + GATED)
    c.label('out'); c.emit('619d5bc20400')                         # popad; popfd; pop ebx; ret 4
    return c.finish()


def data_init(mode=ON):
    d = bytearray(DATA_SIZE); struct.pack_into('<I', d, MODE, mode); return bytes(d)


def decode(raw):
    return dict(zip(NAMES, struct.unpack_from('<%dI' % len(NAMES), raw)))


def _exec_target(pe, va):
    for s in pe.sections:
        lo = pe.base + s['rva']
        if lo <= va < lo + max(s['virtual_size'], s['size']):
            return bool(s['flags'] & 0x20000000)
    return False


def show_chain(raw):
    """CALL target at 8D5E1D: native 8D3D40 or a stub in an appended executable section (Y, switch wrapper)."""
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw)); b = pe.read(SHOW_SITE, 5)
    if b[0] != 0xE8: raise ValueError('8D5E1D is not a CALL')
    target = SHOW_SITE + 5 + struct.unpack('<i', b[1:])[0]
    if target != SHOW and not (target >= 0x2B00000 and _exec_target(pe, target)):
        raise ValueError('8D5E1D target unknown: %x' % target)
    return target


def _check_native_context(pe):
    if pe.read(SITE, 5) != SITE_CALL: raise ValueError('8D5DF9 is not CALL 1187FF0 (already patched?)')
    if pe.read(0x8D3E40, 4) != bytes.fromhex('c6472801') or pe.read(0x8D2029, 4) != bytes.fromhex('c6462800'):
        raise ValueError('mesh latch writes changed (mesh_show_ready?)')
    if struct.unpack('<I', pe.read(MESH_VT + 0xC, 4))[0] != 0x8D5DF0: raise ValueError('mesh onEvent moved')


def patch_client(raw, mode=ON):
    """Appends .jkrbc/.jkrbd and points CALL 8D5DF9 at the stub. Refuses a changed site or mesh latch writes."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    _check_native_context(pe)
    target = show_chain(raw)
    layout = {}

    def factory(code_va, data_va):
        layout.update(code=code_va)
        return make_code(code_va, data_va or code_va + 0x10000, target)
    out, code_va, data_va = append_sections(bytes(raw), factory, data_init(mode), b'.jkrbc', b'.jkrbd')
    out = bytearray(out); view = PE32(bytes(out))
    off = view.offset(SITE, 5); out[off:off + 5] = b'\xe8' + struct.pack('<i', code_va - SITE - 5)
    return bytes(out), dict(code=hex(code_va), data=hex(data_va), show_target=hex(target), mode=mode,
                            gameplay_verified=False)


# ---------------------------------------------------------------- 03.12.2026: wiring under the client letter Y
def make_wired(base, data, show_target, init, flags, bit):
    """.jkrbc under Y: +000 switch wrapper (experiment switch routine `init`, flags dword `flags`, the Y `bit`; counters
    SW_ON/SW_OFF in .jkrbd): Y on -> +040 make_code, Y off -> jmp 1187FF0 (the native call, same stack and registers)."""
    import experiment_switches as xs                     # the usual wrapper form (read-only use)
    w = xs.wrapper(base + ENTRY_SWITCH, init, flags, bit, data + SW_ON, base + ENTRY_STUB, BASE_EVENT)
    if len(w) > ENTRY_STUB - ENTRY_SWITCH: raise ValueError('switch wrapper too long')
    return w + b'\xcc' * (ENTRY_STUB - ENTRY_SWITCH - len(w)) + make_code(base + ENTRY_STUB, data, show_target)


def _names(pe):
    return {s['name']: pe.base + s['rva'] for s in pe.sections}


def expsw_switch(raw):
    """(init, flags, bit) of the letter Y in an experiment client: the .expsw switch routine at +INIT_OFFSET (refused unless
    it is exactly fix_switches.init_code for EXPERIMENT_CLIENT_BITS), the .expswd flags word and the Y bit."""
    import experiment_switches as xs, fix_switches as fs
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw)); names = _names(pe)
    code, data = (names.get(n.decode()) for n in xs.CLIENT_SECTIONS)
    if code is None or data is None: raise ValueError('no .expsw/.expswd: not an experiment client')
    init, bits = code + xs.INIT_OFFSET, dict(fs.EXPERIMENT_CLIENT_BITS)
    routine = fs.init_code(init, data, xs.GETENV_IAT, bits, ready_last=True)
    if pe.read(init, len(routine)) != routine: raise ValueError('.expsw+%X is not the experiment switch routine' % xs.INIT_OFFSET)
    return init, data + fs.FLAGS, bits[LETTER]


def check(raw):
    """'native' (8D5DF9 calls 1187FF0, no .jkrbc), 'patched' (stand-alone candidate: .jkrbc = make_code) or 'wired'
    (.jkrbc = make_wired with the .expsw switch of Y); raises on anything else."""
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw)); names = _names(pe)
    b = pe.read(SITE, 5)
    if b[0] != 0xE8: raise ValueError('8D5DF9 is not a CALL')
    target = SITE + 5 + struct.unpack('<i', b[1:])[0]
    code, data = names.get(CODE_SECTION.decode()), names.get(DATA_SECTION.decode())
    if code is None:
        if target != BASE_EVENT: raise ValueError('8D5DF9 calls %X, not 1187FF0' % target)
        return 'native'
    if target != code or data is None: raise ValueError('.jkrbc present but 8D5DF9 does not call it')
    show = show_chain(raw)
    stub = make_code(code, data, show)
    if pe.read(code, len(stub)) == stub: return 'patched'
    wired = make_wired(code, data, show, *expsw_switch(raw))
    if pe.read(code, len(wired)) == wired: return 'wired'
    raise ValueError('.jkrbc is neither the candidate nor the wired layout')


def patch_experiment(raw, mode=OBSERVE):
    """Experiment client (experiment_switches.client, after the header move) -> + .jkrbc/.jkrbd under Y. Only the rel32 of
    8D5DF9 changes, plus the two appended sections. `mode` = .jkrbd MODE (experiment_switches.JACK_REBIND_MODE)."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    if mode not in (OBSERVE, MISSING_ONLY, ON): raise ValueError('mode 0 (count only), 1 (missing only) or 3 (always)')
    if check(raw) != 'native': raise ValueError('8D5DF9 already patched')
    pe = PE32(bytes(raw))
    _check_native_context(pe)
    init, flags, bit = expsw_switch(raw)
    target = show_chain(raw)

    def factory(code_va, data_va):
        return make_wired(code_va, data_va or code_va + 0x10000, target, init, flags, bit)
    out, code_va, data_va = append_sections(bytes(raw), factory, data_init(mode), CODE_SECTION, DATA_SECTION)
    out = bytearray(out); view = PE32(bytes(out))
    off = view.offset(SITE, 5); out[off:off + 5] = b'\xe8' + struct.pack('<i', code_va + ENTRY_SWITCH - SITE - 5)
    return bytes(out), dict(code=hex(code_va), data=hex(data_va), wrapper=hex(code_va + ENTRY_SWITCH),
                            stub=hex(code_va + ENTRY_STUB), site=hex(SITE), previous=hex(BASE_EVENT), show_target=hex(target),
                            init=hex(init), flags=hex(flags), bit=hex(bit), letter=LETTER, mode=mode,
                            counters=hex(data_va), wired=True, installed=False, gameplay_verified=False)
