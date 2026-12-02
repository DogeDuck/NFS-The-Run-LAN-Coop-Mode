"""CLIENT candidate (Claude 18.11.2026 night, offline): Jack's NIS parenting puts him into the car HE drives.

Basis: JACK-FIGUREN-2026-11-18.md. AnimationParentingEntity activate 818890 (ESI = entity):
  child query  8188BE..8188FA: link 0x47081D0F (scene hero character) -> CALL 45ACD0 at 8188E7, first object 44B9E0.
  parent query 818A18..818A6B: link 0xDA444B99 (not connected in the race intros).
  fallback     818ADA..818B7F: link 0xF3164CC1 'ParentVehicle', type 2AC03B4 -> CALL 45ACD0 at 818B17 -> [E+3C].
  [E+20] (active) is only set at 818BF0 after a resolved parent. 45ACD0 -> 45AB70 -> 459A00 resolves a link that ends
  at a spawner through the spawner's VT+24 (native EDA3D0 'mov eax,[ecx+6C]': bus of the FIRST registered entity).
Level data: ParentVehicle always ends at the start-grid spawner of the solo player slot (1.51 #7 af0580f8, 2.2 #11
72531e0e, ...); in co-op the humans sit on #1/#2, so the hero character is parented to a car no human drives.
The hero character comes from the story figure spawner b70c7597 (VT 246F290, VT+24 slot 246F2B4 = Codex' .qtelbus).

Patch (connected LAN story client only, MODE=1):
  CA  8188E7: call -> stub: CHILD_SCOPE=1, CHILD_PAWN=0, native 45ACD0, CHILD_SCOPE=0.
  CB  818B17: call -> stub: PV_SCOPE=1, native 45ACD0, PV_SCOPE=0.
  SF  slot 246F2B4 (figure spawner VT+24): previous target (.qtelbus or EDA3D0) first; inside CHILD_SCOPE the pawn of
      that spawner whose bus [p+10] equals the result (vt 247F5B8) is remembered as CHILD_PAWN. Result unchanged.
  SV  slot 25906C4 (car spawner VT+24): previous target (EDA3D0 or F1) first; inside PV_SCOPE, when CHILD_PAWN is a
      human pawn whose player q = [pawn+D8] is in the player table [2888F78]+C0 and drives car E = [q+318]
      (vt 254D220, bus [E+10] != 0), the result becomes [E+10]: Jack is parented to the car he really sits in.
  Only the ParentVehicle fallback query is scoped. The 0xDA444B99 query, props (child not a pawn), spatial/AITrajectory
  parentings (no child link) and every other link stay native. MODE=0 = observe only (counters, no change).
Effect: native hero (first registered pawn) -> that human's own car on every client; together with .qtelbus in all
modes (qtelbus_any_mode_switch, every client's hero = local pawn) each client gets its own Jack at its own wheel.
Not installed, not in the package, not live-tested. Live A/B: jack_parent_live.py.
"""
import struct
from checkpoint_humans_adapter import Code

CHILD_SITE, PV_SITE, LINK_QUERY = 0x8188E7, 0x818B17, 0x45ACD0
FIGURE_SLOT, CAR_SLOT, NATIVE_GETTER = 0x246F2B4, 0x25906C4, 0xEDA3D0
NATIVE_GETTER_BYTES = bytes.fromhex('8b416cc3')
ONLINE, PLAYERS, CHALLENGE = 0x2888F7C, 0x2888F78, 0x28824E8
BASIC_VT, CAR_VT = 0x247F5B8, 0x254D220
MAX_PAWNS, MAX_PLAYERS = 16, 8
# stats (RW)
MODE, CHILD_SCOPE, PV_SCOPE, CHILD_PAWN = 0x00, 0x04, 0x08, 0x0C
CHILD_QUERIES, PV_QUERIES, FIGURE_CALLS, PAWN_FOUND = 0x10, 0x14, 0x18, 0x1C
PV_CAR_CALLS, REDIRECTED, DECLINED, LAST_NATIVE, LAST_CAR, LAST_PAWN = 0x20, 0x24, 0x28, 0x2C, 0x30, 0x34
STATS_SIZE = 0x40
OBSERVE, ON = 0, 1
COUNTER_NAMES = ('mode', 'child_scope', 'pv_scope', 'child_pawn', 'child_queries', 'pv_queries', 'figure_calls',
                 'pawn_found', 'pv_car_calls', 'redirected', 'declined', 'last_native', 'last_car', 'last_pawn')


def call_bytes(site, target):
    return b'\xe8' + struct.pack('<i', target - site - 5)


def make_code(base, stats, prev_figure, prev_car):
    """One blob with four entry points; returns (bytes, {'CA','CB','SF','SV': address})."""
    c = Code(base)

    def a(op, value):                                   # opcode + absolute imm32 / disp32
        c.emit(op); c.data += struct.pack('<I', value)

    def scope_stub(name, site, flag, counter, clear_pawn):
        c.label(name)
        a('c605', stats + flag); c.emit('01')            # mov byte [flag],1
        if clear_pawn:
            a('c705', stats + CHILD_PAWN); c.data += bytes(4)
        a('ff05', stats + counter)                      # inc dword [counter]
        c.emit('83c404')                                 # drop the return address (site+5, re-entered below)
        c.branch('e8', LINK_QUERY)                       # native 45ACD0 with the caller's 5 stack args (ret 14h)
        a('c605', stats + flag); c.emit('00')            # mov byte [flag],0 (EAX = native result kept)
        c.branch('e9', site + 5)

    scope_stub('CA', CHILD_SITE, CHILD_SCOPE, CHILD_QUERIES, True)
    scope_stub('CB', PV_SITE, PV_SCOPE, PV_QUERIES, False)

    # SF: figure spawner VT+24, observe only
    c.label('SF')
    c.branch('e8', prev_figure)                          # eax = previous getter's result (.qtelbus / EDA3D0)
    c.emit('9c60')                                       # pushfd; pushad (EAX restored by popad)
    a('803d', stats + CHILD_SCOPE); c.emit('00'); c.branch('0f84', 'sf_out')
    a('ff05', stats + FIGURE_CALLS)
    c.emit('85c0'); c.branch('0f84', 'sf_out')
    c.emit('8b715c' '8b7960')                            # esi = begin, edi = end
    c.emit('85f6'); c.branch('0f84', 'sf_out')
    c.emit('89fa' '29f2'); c.branch('0f82', 'sf_out')    # edx = end - begin (unsigned, >= 0)
    c.emit('f7c203000000'); c.branch('0f85', 'sf_out')
    c.emit('81fa'); c.data += struct.pack('<I', 4 * MAX_PAWNS); c.branch('0f87', 'sf_out')
    c.label('sf_loop')
    c.emit('39fe'); c.branch('0f84', 'sf_out')
    c.emit('8b16' '85d2'); c.branch('0f84', 'sf_next')
    c.emit('813a'); c.data += struct.pack('<I', BASIC_VT); c.branch('0f85', 'sf_next')
    c.emit('394210'); c.branch('0f85', 'sf_next')        # cmp [edx+10],eax
    a('8915', stats + CHILD_PAWN); a('8915', stats + LAST_PAWN); a('ff05', stats + PAWN_FOUND)
    c.branch('e9', 'sf_out')
    c.label('sf_next')
    c.emit('83c604'); c.branch('e9', 'sf_loop')
    c.label('sf_out')
    c.emit('619dc3')                                     # popad; popfd; ret

    # SV: car spawner VT+24
    c.label('SV')
    c.branch('e8', prev_car)                             # eax = previous getter's result (EDA3D0 / F1 stub)
    c.emit('9c60')                                       # [esp+1C] = EAX
    a('803d', stats + PV_SCOPE); c.emit('00'); c.branch('0f84', 'sv_out')
    a('ff05', stats + PV_CAR_CALLS); a('a3', stats + LAST_NATIVE)
    a('833d', stats + MODE); c.emit('00'); c.branch('0f84', 'sv_out')        # observe only
    a('8b15', stats + CHILD_PAWN); c.emit('85d2'); c.branch('0f84', 'sv_decline')
    c.emit('813a'); c.data += struct.pack('<I', BASIC_VT); c.branch('0f85', 'sv_decline')
    c.emit('8b9ad8000000' '85db'); c.branch('0f84', 'sv_decline')          # ebx = player q of the pawn
    a('a1', ONLINE); c.emit('85c0'); c.branch('0f84', 'sv_decline')
    c.emit('80780800'); c.branch('0f85', 'sv_decline')                       # not single player
    c.emit('83b8a400000003'); c.branch('0f85', 'sv_decline')                 # connected
    a('a1', CHALLENGE); c.emit('85c0'); c.branch('0f84', 'sv_decline')
    c.emit('8b4010' '85c0'); c.branch('0f84', 'sv_decline')                  # story challenge present
    a('a1', PLAYERS); c.emit('85c0'); c.branch('0f84', 'sv_decline')
    c.emit('8b4808' '8bb0c0000000' '85f6'); c.branch('0f84', 'sv_decline')   # ecx = count, esi = table
    c.emit('83f9'); c.data += bytes([MAX_PLAYERS]); c.branch('0f86', 'sv_scan')
    c.emit('b9'); c.data += struct.pack('<I', MAX_PLAYERS)
    c.label('sv_scan')
    c.emit('85c9'); c.branch('0f84', 'sv_decline')
    c.emit('391e'); c.branch('0f84', 'sv_player')
    c.emit('83c604' '49'); c.branch('e9', 'sv_scan')
    c.label('sv_player')
    c.emit('8bbb18030000' '85ff'); c.branch('0f84', 'sv_decline')           # edi = car E = [q+318]
    c.emit('813f'); c.data += struct.pack('<I', CAR_VT); c.branch('0f85', 'sv_decline')
    c.emit('8b4710' '85c0'); c.branch('0f84', 'sv_decline')                  # bus [E+10]
    c.emit('8944241c')                                   # result = that car's bus
    a('ff05', stats + REDIRECTED); a('893d', stats + LAST_CAR)
    c.branch('e9', 'sv_out')
    c.label('sv_decline')
    a('ff05', stats + DECLINED)
    c.label('sv_out')
    c.emit('619dc3')
    code = c.finish()
    return code, {k: c.labels[k] for k in ('CA', 'CB', 'SF', 'SV')}


def stats_init(mode=ON):
    return struct.pack('<I', mode) + bytes(STATS_SIZE - 4)


def check_sites(read):
    """read(addr, n) -> bytes. Raises unless both call sites still call 45ACD0. Returns the two previous slot values."""
    for site in (CHILD_SITE, PV_SITE):
        if read(site, 5) != call_bytes(site, LINK_QUERY): raise ValueError('call site %X changed' % site)
    if read(NATIVE_GETTER, 4) != NATIVE_GETTER_BYTES: raise ValueError('EDA3D0 changed')
    prev_figure, prev_car = (struct.unpack('<I', read(s, 4))[0] for s in (FIGURE_SLOT, CAR_SLOT))
    if not prev_figure or not prev_car: raise ValueError('empty vtable slot')
    return prev_figure, prev_car


def patch_client(raw, mode=ON):
    """Appends .jkparc/.jkpard, rewires the two call sites and chains both vtable slots. Returns bytes + info."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    prev_figure, prev_car = check_sites(pe.read)
    layout = {}

    def factory(code_va, data_va):
        code, entries = make_code(code_va, data_va or code_va + 0x10000, prev_figure, prev_car)
        layout.update(code=code_va, stats=data_va, **entries)
        return code
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode), b'.jkparc', b'.jkpard')
    pe2 = PE32(bytes(out))
    for site, entry in ((CHILD_SITE, 'CA'), (PV_SITE, 'CB')):
        off = pe2.offset(site, 5); out[off:off + 5] = call_bytes(site, layout[entry])
    for slot, entry in ((FIGURE_SLOT, 'SF'), (CAR_SLOT, 'SV')):
        off = pe2.offset(slot, 4); out[off:off + 4] = struct.pack('<I', layout[entry])
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), prev_figure=hex(prev_figure), prev_car=hex(prev_car),
                            entries={k: hex(layout[k]) for k in ('CA', 'CB', 'SF', 'SV')}, mode=mode,
                            gameplay_verified=False)


def decode(raw):
    return dict(zip(COUNTER_NAMES, struct.unpack_from('<14I', raw, 0)))
