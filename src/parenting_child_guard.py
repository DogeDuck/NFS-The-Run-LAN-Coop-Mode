"""CLIENT, experiment build (Claude 05.12.2026 night, offline, NOT live-tested): the 'additional children' loop of the
animation parenting in LAN (ABSTURZ-GAST-151-2026-12-05.md fix F1, ANT-EIGENES-AUTO-151-2026-12-05.md fix F-K).
Two stubs, one data block: (B) the loop is skipped in a connected LAN client, (A) a null guard inside the loop.

Finding (crash dump of the GUEST, 05.12.2026 22:56:30, end of the 1.51 intro): 5810F0 (re-pose an Animatable from bone N)
read [0+40+10] because the local pose buffer [+20] of the first ANT camera of parenting c3f34b5e was already gone while
the parenting was still active. Caller 814A64 in the per-entity update 813410, loop 814A34..814BE7 over the children of
field 0x0B206285 (11 ANT cameras of NFSAntCamera_Prefab 6899d746). Every other reader of an Animatable checks the 'pose
valid' byte [+40] first (580949, 8137FE, 81348C); this loop checks nothing. Until 05.12. the loop never ran in LAN (the
Jack figure in the car was always hidden, the manager left at 813802); jack_scene_show_adapter (Y) makes the figure
visible, so the camera loop runs in LAN for the first time, and the guest's cameras lost their pose before its own
shot 10 OnFinished deactivated the parenting.

Host picture (ANT-EIGENES-AUTO-151-2026-12-05.md): from shot 6 the same loop re-poses the 11 cameras as 'offset locked
at activation x P(t)', P(t) = BONE_DRIVER of the parent vehicle's mesh x the vehicle entity transform. The parent is the
host car on both clients (J/F1 on vt+24, scene swap on vt+28). On the guest (remote puppet car) P(t) is right; on the
host (its own local car) P(t) falls back towards the origin (camera ~3.3 km away over the bay, LOADING, no car). Before
a813952c the loop never ran in LAN, the cameras stayed in world coordinates (live 02.12.: the 1.51 intro looked right).

B (one place, 6 bytes, MODE word LOOP_MODE):
  8149AB  mov edx,[ebx+14]; mov esi,[ebx+10]  ->  jmp stub B; 1 nop
  stub B  LOOP_MODE 1 and a connected LAN client ([2888F7C] != 0, IsSinglePlayer +8 == 0, ConnectionState +A4 == 3):
          count, remember the parenting entity, jmp 814C6C = the native exit 814472 takes when both blend weights are
          below the threshold (same stack depth; the loop's own objects [esp+5A8] vector / [esp+EBC] are built only from
          8149B1 on and destroyed before 814C6C, so they are never built). Jack's own pose (813FCB) stays as it is.
          Otherwise (LOOP_MODE 0, single player, not connected): the two original instructions, jmp 8149B1.
          edx/esi are free (the original instructions overwrite both), flags are dead.
  Result in LAN: the scene cameras of every parenting stay in world coordinates, exactly as in every LAN build before
  a813952c, while Jack stays visible (Y). Single player is untouched.
  LOOP_MODE 2 (06.12., live test cf59dba1: the host's picture was right, the GUEST saw the empty street where the host
  car should drive out of the garage; on 05.12. with the native loop the guest's scene looked right): skip only on the
  HOST, i.e. the client whose own local car is the parent. The role is read once from the launcher env THERUN_COOP_ROLE
  (start_grid_alias_adapter.emit_host_role_gate, fail closed: anything but exactly 'HOST' runs the loop) inside
  pushad/popad (the gate uses eax/ecx/edx through GetEnvironmentVariableA and ebp for its FXSAVE area; ebx = stats
  there). A guest runs the loop natively, stub A guards it.

A (one place, 11 bytes, MODE word MODE), the backstop when the loop runs (LOOP_MODE 0 or single player):
  814A47  mov esi,[edi+0D4]; push 023EF95C ('AITrajectory')  ->  jmp stub; 6 nop
  stub    MODE 0 -> the two original instructions, jmp 814A52 (native).
          MODE 1 -> esi = [edi+D4]; skip the child (jmp 814BDD, the loop's own 'next child' target of 814A41) when esi,
          the rig [esi+194], the local pose [esi+20] or the skinning matrices [esi+24] is 0; otherwise count a pose that
          is flagged invalid ([esi+40] == 0, as 580949 would refuse it) and continue natively (push 023EF95C; jmp 814A52).
  Nothing changes in any case where the original does not crash: every skip is a case the original dereferences null.
  Stack depth at 814A47 equals the one at 814A41 (nothing pushed in between, 44B9E0 ends with ret 4); eax is free (=edi,
  overwritten by 57D9D0); flags are dead (next native flag use is after the calls).
Data (RW): MODE +0, CHECKED +4, SKIPPED +8, POSE_INVALID +C, LAST_ANIM +10, LAST_COMP +14,
  LOOP_MODE +18, LOOPS_SKIPPED +1C, LOOPS_NATIVE +20, LAST_ENTITY +24,
  ROLE +28 (0 unread, 1 other, 2 HOST), ROLE_READS +2C, NAME +30 ('THERUN_COOP_ROLE', 17 bytes).
No letter (every code is taken); the two MODE words are the switches (0 = native), set at build time. In the experiment
client it lives in the shared pair of client_pair_0512 (code +E00, stub B at +E00+LOOP_ENTRY, data +300).
"""
import struct
from checkpoint_humans_adapter import Code
import start_grid_alias_adapter as f1

SITE, ORIGINAL = 0x814A47, bytes.fromhex('8bb7d4000000685cf93e02')
SITE_SIZE = len(ORIGINAL)
NEXT, SKIP = 0x814A52, 0x814BDD
LOOP_SITE, LOOP_ORIGINAL = 0x8149AB, bytes.fromhex('8b53148b7310')
LOOP_SITE_SIZE = len(LOOP_ORIGINAL)
LOOP_NEXT, LOOP_EXIT = 0x8149B1, 0x814C6C
ONLINE = 0x2888F7C
LOOP_ENTRY = 0xC0                                   # offset of stub B in make_code
BONE_NAME, BONE_TEXT = 0x23EF95C, b'AITrajectory\0'
REPOSE, BONE_INDEX, CHILD_COMPONENT = 0x5810F0, 0x57D9D0, 0x44B9E0
# context (native in the LAN base and every experiment client up to a813952c)
CONTEXT = ((0x814A34, bytes.fromhex('6a008bcbe8a36fc3ff8bf885ff0f8496010000')),   # push 0; call 44B9E0; test edi; je 814BDD
           (0x814A52, bytes.fromhex('8bcee8778fd6ff508d84243402000050' '8bcee887c6d6ff')),  # 57D9D0 ... call 5810F0
           (0x814BDD, bytes.fromhex('83c3243b9c24ac0500000f8547feffff')),          # add ebx,24; cmp; jne 814A34
           (0x5810F0, bytes.fromhex('558bec83e4f081ec440100005356 8bf18b8694010000'.replace(' ', ''))),
           (0x57D9D0, bytes.fromhex('8b8194010000568b700c578b7808')),
           (0x44B9E0, bytes.fromhex('83790c007505' '33c0c20400')),
           (0x8149B1, bytes.fromhex('8d8c24bc0e0000')),                            # first use of the loop objects
           (0x814472, bytes.fromhex('0f87f4070000')),                              # native skip of the loop -> 814C6C
           (0x814C60, bytes.fromhex('8d8c24a8050000e8145affff' '8d8c24f8010000e8c8d5c3ff')),  # loop end / 814C6C
           (0x814C92, bytes.fromhex('5f5e5b8be55dc3')))                            # epilogue (mov esp,ebp)
MODE, CHECKED, SKIPPED, POSE_INVALID, LAST_ANIM, LAST_COMP = 0, 4, 8, 0xC, 0x10, 0x14
LOOP_MODE, LOOPS_SKIPPED, LOOPS_NATIVE, LAST_ENTITY = 0x18, 0x1C, 0x20, 0x24
ROLE, ROLE_READS, NAME = 0x28, 0x2C, 0x30                # LOOP_MODE 2: role gate (f1.emit_host_role_gate, ebx = stats)
STATS_SIZE = 0x50
OFF, ON = 0, 1
LOOP_NATIVE, LOOP_LAN_SKIP, LOOP_HOST_ONLY = 0, 1, 2
LOOP_MODES = (LOOP_NATIVE, LOOP_LAN_SKIP, LOOP_HOST_ONLY)
NAMES = ('mode', 'checked', 'skipped', 'pose_invalid', 'last_anim', 'last_comp',
         'loop_mode', 'loops_skipped', 'loops_native', 'last_entity', 'role', 'role_reads')
assert NAME + len(f1.ENV_NAME) <= STATS_SIZE


def make_code(base, stats):
    c = Code(base)

    def absolute(op, value, tail=''):
        c.emit(op); c.data += struct.pack('<I', value); c.emit(tail)
    absolute('833d', stats + MODE, '00'); c.branch('0f84', 'native')        # cmp dword [MODE],0; je native
    absolute('ff05', stats + CHECKED)
    c.emit('8bb7d4000000')                                                    # mov esi,[edi+0D4]
    c.emit('85f6'); c.branch('0f84', 'skip')                                  # test esi,esi
    c.emit('8b8694010000'); c.emit('85c0'); c.branch('0f84', 'skip')          # mov eax,[esi+194]; test eax,eax
    c.emit('837e2000'); c.branch('0f84', 'skip')                              # cmp dword [esi+20],0
    c.emit('837e2400'); c.branch('0f84', 'skip')                              # cmp dword [esi+24],0
    c.emit('807e4000'); c.branch('0f85', 'go')                                # cmp byte [esi+40],0
    absolute('ff05', stats + POSE_INVALID)                                    # counted, not skipped (observe)
    c.label('go')
    c.emit('68'); c.data += struct.pack('<I', BONE_NAME); c.branch('e9', NEXT)
    c.label('skip')
    absolute('ff05', stats + SKIPPED)
    absolute('8935', stats + LAST_ANIM)                                       # mov [LAST_ANIM],esi
    absolute('893d', stats + LAST_COMP)                                       # mov [LAST_COMP],edi
    c.branch('e9', SKIP)
    c.label('native')
    c.data += ORIGINAL; c.branch('e9', NEXT)
    if len(c.data) > LOOP_ENTRY: raise ValueError('stub A longer than LOOP_ENTRY')
    c.data += b'\xcc' * (LOOP_ENTRY - len(c.data))
    # ---- stub B at +LOOP_ENTRY: loop skip in a connected LAN client
    absolute('833d', stats + LOOP_MODE, '00'); c.branch('0f84', 'loop_native')
    absolute('8b15', ONLINE); c.emit('85d2'); c.branch('0f84', 'loop_native')     # mov edx,[online]; test edx,edx
    c.emit('807a0800'); c.branch('0f85', 'loop_native')                         # IsSinglePlayer == 0
    c.emit('83baa400000003'); c.branch('0f85', 'loop_native')                   # ConnectionState == 3
    absolute('833d', stats + LOOP_MODE, '%02x' % LOOP_HOST_ONLY); c.branch('0f85', 'loop_skip')   # mode 1: every client
    c.emit('60'); c.emit('bb'); c.data += struct.pack('<I', stats)             # pushad; mov ebx,stats
    f1.emit_host_role_gate(c, 'role_fail', role=ROLE, reads=ROLE_READS, name=NAME)
    c.emit('61'); c.branch('e9', 'loop_skip')                                  # popad (flags kept); HOST -> skip
    c.label('role_fail')
    c.emit('61'); c.branch('e9', 'loop_native')                                # popad; guest / no role -> native loop
    c.label('loop_skip')
    absolute('ff05', stats + LOOPS_SKIPPED)
    absolute('891d', stats + LAST_ENTITY)                                       # mov [LAST_ENTITY],ebx
    c.branch('e9', LOOP_EXIT)
    c.label('loop_native')
    absolute('ff05', stats + LOOPS_NATIVE)
    c.data += LOOP_ORIGINAL; c.branch('e9', LOOP_NEXT)
    return c.finish()


def site_patch(stub):
    return b'\xe9' + struct.pack('<i', stub - SITE - 5) + b'\x90' * (SITE_SIZE - 5)


def loop_site_patch(stub):
    """`stub` = start of make_code (stub B is at stub + LOOP_ENTRY)."""
    return b'\xe9' + struct.pack('<i', stub + LOOP_ENTRY - LOOP_SITE - 5) + b'\x90' * (LOOP_SITE_SIZE - 5)


def stats_init(mode=ON, loop_mode=LOOP_LAN_SKIP):
    if mode not in (OFF, ON): raise ValueError('mode 0 (native) or 1 (guard)')
    if loop_mode not in LOOP_MODES: raise ValueError('loop mode 0 (native), 1 (skip in LAN) or 2 (skip on the LAN host)')
    d = bytearray(STATS_SIZE); struct.pack_into('<I', d, MODE, mode); struct.pack_into('<I', d, LOOP_MODE, loop_mode)
    struct.pack_into('<I', d, ROLE, f1.ROLE_UNREAD); d[NAME:NAME + len(f1.ENV_NAME)] = f1.ENV_NAME
    return bytes(d)


def decode(raw):
    return dict(zip(NAMES, struct.unpack_from('<%dI' % len(NAMES), raw)))


def check_native_context(pe):
    """Raises unless both places, the loop, its exit and the called functions are the native bytes."""
    if pe.read(SITE, SITE_SIZE) != ORIGINAL: raise ValueError('814A47 is not native')
    if pe.read(LOOP_SITE, LOOP_SITE_SIZE) != LOOP_ORIGINAL: raise ValueError('8149AB is not native')
    for at, expected in CONTEXT:
        if pe.read(at, len(expected)) != expected: raise ValueError('context at %X changed' % at)
    if pe.read(BONE_NAME, len(BONE_TEXT)) != BONE_TEXT: raise ValueError("23EF95C is not 'AITrajectory'")


def site_patches(stub):
    """[(va, bytes)] of the two places for a make_code at `stub`."""
    return [(LOOP_SITE, loop_site_patch(stub)), (SITE, site_patch(stub))]


def patch_client(raw, mode=ON, loop_mode=LOOP_LAN_SKIP):
    """Stand-alone variant (own pair .pcgrd/.pcgrdd) for tests on any client; the experiment uses client_pair_0512."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    check_native_context(PE32(bytes(raw)))
    out, code_va, data_va = append_sections(bytes(raw), lambda cv, dv: make_code(cv, dv or cv + 0x10000),
                                            stats_init(mode, loop_mode), b'.pcgrd', b'.pcgrdd')
    pe = PE32(bytes(out))
    for va, patch in site_patches(code_va):
        off = pe.offset(va, len(patch)); out[off:off + len(patch)] = patch
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), sites=[hex(LOOP_SITE), hex(SITE)], mode=mode,
                            loop_mode=loop_mode, gameplay_verified=False)
