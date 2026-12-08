"""CLIENT, experiment build (Claude 05.12.2026, offline, NOT live-tested): ONE shared section pair .p0512c/.p0512d for the
three client fixes finished offline on 05.12. (JACK-SICHTBAR-2026-12-05.md, QUIT-SELECT-2026-12-05.md, S1-NEU-2026-12-05.md).

Why one pair: after the header move (pe_header_room, e_lfanew 0x80) the experiment client 5ae8b683 has 3 free section
headers (.jkrbc/.jkrbd took 2 of 5). Three stand-alone pairs would need 6. Moving the headers further to e_lfanew 0x40
would give only one more slot and drop the DOS stub (virus-scanner risk), so the three modules share one code and one
data section here: 2 slots used, 1 stays free. Each part is the module's own generator; only the base addresses differ
from its stand-alone variant (the module tests cover the behaviour, test_client_pair_0512 the layout and the wiring).

Layout:
  code +000  jack_scene_show_adapter.make_wired   Y wrapper (.expsw routine/flags, Y bit) -> stub +060 / native replay +040
       +400  quit_select_lan_adapter.make_code    stub A (Quit MP 887A60) at +400, stub B (Select 8F79E0) at +400+off_b
       +500  checkpoint_music_stage_adapter.make_code  06.12.: timed-race music only moves UP a stage in a connected LAN
                                                  client (CHECKPOINT-MUSIK-2026-12-06.md); in the gap after Quit/Select
                                                  (+4D3) and before the swap (+800), 0x172 bytes -> +672
       +800  scene_swap_151_candidate.make_wired  A wrapper (.expsw routine/flags, A bit) -> swap stub +840 / EE1FD0
       +E00  parenting_child_guard.make_code      05.12. night: null guard (+E00) and LAN loop skip (+E00+LOOP_ENTRY;
                                                  06.12.: LOOP_MODE 2 = only on the host, role gate inside)
       +1000 scene_ai_relay_adapter.make_wired    08.12. (SZENEN-KI-FUER-ALLE-2026-12-08.md): A wrappers +1000 (onEvent) /
                                                  +1040 (destructor) -> relay +1080 / +1080+DTOR_ENTRY, A off -> 8D3EB0 /
                                                  8CA8C0; the code section grows to 0x2000 (ends at +1543)
  data +000  .jkshd layout: MODE +0 (experiment_switches.JACK_SHOW_MODE), counters, sw_on/sw_off +30/+34
       +100  .qseld layout: MODE_QUIT +0, MODE_SELECT +4 (experiment_switches.QUIT_SELECT_MODES), counters, FrontEnd path
       +200  .scswapd layout: MODE +0 (experiment_switches.SCENE_SWAP_MODE), counters, sw_on/sw_off +50/+54
       +300  guard layout: MODE +0 (experiment_switches.PARENTING_GUARD_MODE), checked, skipped, pose_invalid, last_*,
             LOOP_MODE +18 (experiment_switches.PARENTING_LOOP_MODE), loops_skipped, loops_native, last_entity
       +380  music layout (06.12.): MODE +0 (experiment_switches.CHECKPOINT_MUSIC_MODE), seen, passed, dropped, native,
             stage, resume, last_entity, last_passed, last_dropped, deaths, entities (0x40 -> +3C0)
       +400  relay layout (08.12.): MODE +0 (experiment_switches.SCENE_AI_RELAY_MODE), counters, owner, role gate, A wrapper
             passes +90/+94 (onEvent) / +98/+9C (destructor), start grid GUIDs +A0, scene rows +160 (-> +920)
Places (nothing else changes below the old end of the image):
  8C7BE1 (9 bytes)  'cmp dword [esi+D8],0; je 8C7C1B' -> jmp +000 + 4 nop   (Jack visible in scenes, follows Y)
  887A60 (5 bytes)  'push 88h' -> jmp +400                                   (Quit MP -> single-player quit, MODE_QUIT)
  8F79E0 (9 bytes)  'push 1; mov ecx,esi; call 8ECA70' -> jmp +400+off_b + 4 nop (Select: own car only, MODE_SELECT)
  slot 25906C8      ClientNFSActorSpawner vt+28 EE1FD0 -> +800               (1.51 scene swap #7<->#2, follows A)
  8149AB (6 bytes)  'mov edx,[ebx+14]; mov esi,[ebx+10]' -> jmp +EC0 + 1 nop (05.12. night: the parenting camera loop
                    is skipped in a connected LAN client, cameras stay in world coordinates as before a813952c;
                    ANT-EIGENES-AUTO-151-2026-12-05.md F-K: host picture over the bay, guest crash path)
  814A47 (11 bytes) 'mov esi,[edi+D4]; push 23EF95C' -> jmp +E00 + 6 nop     (05.12. night: guest crash at the end of
                    the 1.51 intro, ABSTURZ-GAST-151-2026-12-05.md F1; skips a child whose pose buffers are gone;
                    backstop when the loop runs)
  5D7127 (6 bytes)  'mov eax,[ebx+4]; mov edi,[esi+10]' -> jmp +500 + 1 nop   (06.12.: SoundEntity::event 5D7100; a stage
                    event of MX_TimedRace_All reaches the song only when it is higher than the stage already played, so a
                    second player at the same checkpoint no longer restarts the section; CHECKPOINT-MUSIK-2026-12-06.md)
  08.12., the two relay slots (relay_patches, kept apart from the seven places of site_patches):
  slot 247E9C4      ClientVehicleInteractionEntity vt+0C onEvent 8D3EB0 -> +1000 A wrapper -> relay (NIS on: AI for the own
                    car when it is no scene car and not the F1 hero; NIS off: AI off) / 8D3EB0; never swallows an event
  slot 247E9D4      ClientVehicleInteractionEntity vt+1C destructor 8CA8C0 -> +1040 A wrapper -> release of the owning
                    entity, then 8CA8C0 / 8CA8C0
Switches: THERUN_FIX_OFF=Y -> the two relocated original instructions of 8C7BE1 (together with the other Y fixes);
  THERUN_FIX_OFF=A -> EE1FD0 directly (together with the F1 alias of A); Quit/Select has no letter (every code is taken):
  its two MODE words are the switch (0 = native), set at build time. Loop skip and guard have no letter either (MODE
  words, 0 = native); the loop is only reached in LAN since Y shows Jack, the guard only skips what the native code
  would dereference as null, so both stay on with Y off as well. The music filter has no letter either (MODE word: 0
  native, 1 filter, 2 observe); single player and an unconnected client stay native in every mode.
  08.12.: THERUN_FIX_OFF=A -> both relay slots go straight to 8D3EB0 / 8CA8C0 (the relay's HOST_HERO rule presumes the F1
  alias of A); SCENE_AI_RELAY_MODE is the behaviour word (0x3B = intro + mid-race scenes, ghost, host hero, destructor).
None of the seven places carries an .expsw wrapper or a leased live tool (test_live_tool_sites); the two relay slots
neither (test_client_pair_0512.Layout checks them against the same tool list).
"""
import struct
import jack_scene_show_adapter as jk
import quit_select_lan_adapter as qs
import scene_swap_151_candidate as sw
import parenting_child_guard as pg
import checkpoint_music_stage_adapter as cm
import scene_ai_relay_adapter as sr
import orphan_relay_guard_adapter as og

SECTIONS = CODE_SECTION, DATA_SECTION = (b'.p0512c', b'.p0512d')
JACK_CODE, QSEL_CODE, SWAP_CODE, GUARD_CODE = 0x000, 0x400, 0x800, 0xE00
JACK_DATA, QSEL_DATA, SWAP_DATA, GUARD_DATA = 0x000, 0x100, 0x200, 0x300
CPMUS_CODE, CPMUS_DATA = 0x500, 0x380        # 06.12.: gap +4D3..+800 (Quit/Select ends at +4D3); data behind the guard
RELAY_CODE, RELAY_DATA = 0x1000, 0x400       # 08.12.: scene AI relay behind the guard (code section 0x2000), data behind music
RELAY_END = RELAY_DATA + sr.data_size()
# 08.12. night: the 6-s orphan AI release (.handbk) blocks while the relay owns a car (orphan_relay_guard_adapter,
# gap 1 of KI-RUECKGABE-W-AUS-2026-12-08.md): guard code behind the relay, one counter behind the relay data
ORPHAN_CODE, ORPHAN_DATA = 0x1C00, (RELAY_END + 0xF) & ~0xF
DATA_SIZE = ORPHAN_DATA + 0x10
LETTERS = dict(jack=jk.LETTER, swap=sw.LETTER, relay=sr.LETTER)     # 'Y', 'A', 'A'; Quit/Select, guard, music: none
JACK_MODES, QUIT_SELECT_VALUES, SWAP_MODES = (jk.OBSERVE, jk.SHOW_ONLY, jk.DRIVERS_BIT, jk.ON), (0, 1), (sw.OFF, sw.ON, sw.OBSERVE)
GUARD_MODES, LOOP_MODES, CPMUS_MODES = (pg.OFF, pg.ON), pg.LOOP_MODES, cm.MODES
assert jk.DATA_SIZE <= QSEL_DATA - JACK_DATA and qs.STATS_SIZE <= SWAP_DATA - QSEL_DATA
assert sw.WIRED_STATS_SIZE <= GUARD_DATA - SWAP_DATA and pg.STATS_SIZE <= CPMUS_DATA - GUARD_DATA
assert CPMUS_DATA + cm.STATS_SIZE <= RELAY_DATA


def expsw(raw):
    """(init, flags, Y bit, A bit) of an experiment client: jack_mesh_rebind_adapter.expsw_switch refuses anything but the
    exact .expsw switch routine for fix_switches.EXPERIMENT_CLIENT_BITS."""
    import jack_mesh_rebind_adapter as jr, fix_switches as fs
    init, flags, y_bit = jr.expsw_switch(raw)
    bits = dict(fs.EXPERIMENT_CLIENT_BITS)
    if y_bit != bits[jk.LETTER]: raise ValueError('Y bit differs')
    return init, flags, y_bit, bits[sw.LETTER]


def parts(base, data, init, flags, y_bit, a_bit, orphan=None):
    """[(code offset, bytes)] of the six parts (in build order; make_code lays them out by offset); with orphan =
    (site, block) of the .handbk orphan stub (og.locate) also the orphan guard (08.12. night)."""
    out = [(JACK_CODE, jk.make_wired(base + JACK_CODE, data + JACK_DATA, init, flags, y_bit)),
            (QSEL_CODE, qs.make_code(base + QSEL_CODE, data + QSEL_DATA)[0]),
            (SWAP_CODE, sw.make_wired(base + SWAP_CODE, data + SWAP_DATA, init, flags, a_bit)),
            (GUARD_CODE, pg.make_code(base + GUARD_CODE, data + GUARD_DATA)),
            (CPMUS_CODE, cm.make_code(base + CPMUS_CODE, data + CPMUS_DATA)),
            (RELAY_CODE, sr.make_wired(base + RELAY_CODE, data + RELAY_DATA, init, flags, a_bit))]   # 08.12.: under A
    if orphan:
        out.append((ORPHAN_CODE, og.make_code(base + ORPHAN_CODE, orphan[0], orphan[1], data + RELAY_DATA + sr.OWNER_E,
                                              data + ORPHAN_DATA)))
    return out


def make_code(base, data, init, flags, y_bit, a_bit, orphan=None):
    out = b''
    for off, blob in sorted(parts(base, data, init, flags, y_bit, a_bit, orphan), key=lambda p: p[0]):
        if len(out) > off: raise ValueError('part before +%X is too long' % off)
        out += b'\xcc' * (off - len(out)) + blob
    return out


def data_init(jack_mode=jk.ON, quit_mode=1, select_mode=1, swap_mode=sw.ON, guard_mode=pg.ON, loop_mode=pg.LOOP_LAN_SKIP,
              cpmus_mode=cm.ON, relay_mode=sr.DEFAULT_MODE):
    if jack_mode not in JACK_MODES or quit_mode not in QUIT_SELECT_VALUES or select_mode not in QUIT_SELECT_VALUES \
            or swap_mode not in SWAP_MODES or guard_mode not in GUARD_MODES or loop_mode not in LOOP_MODES \
            or cpmus_mode not in CPMUS_MODES or not 0 <= relay_mode <= 0xFF:
        raise ValueError('modes: Jack 0..3, Quit/Select 0/1, swap 0..2, guard 0/1, loop 0..2, music 0..2, relay 0..FF')
    d = bytearray(DATA_SIZE)
    for off, blob in ((JACK_DATA, jk.data_init(jack_mode)), (QSEL_DATA, qs.stats_init(quit_mode, select_mode)),
                      (SWAP_DATA, sw.wired_stats_init(swap_mode)), (GUARD_DATA, pg.stats_init(guard_mode, loop_mode)),
                      (CPMUS_DATA, cm.stats_init(cpmus_mode)), (RELAY_DATA, sr.stats_init(relay_mode))):
        d[off:off + len(blob)] = blob
    return bytes(d)


def site_patches(code):
    """[(va, bytes)] of the seven places for a pair whose code section starts at `code` (the relay slots: relay_patches)."""
    qa, qb = qs.site_patches(code + QSEL_CODE)
    return [(jk.SITE, jk.site_patch(code + JACK_CODE + jk.ENTRY_SWITCH)), (qs.SITE_A, qa), (qs.SITE_B, qb),
            (sw.SLOT, struct.pack('<I', code + SWAP_CODE + sw.ENTRY_SWITCH))] + pg.site_patches(code + GUARD_CODE) \
        + cm.site_patches(code + CPMUS_CODE)


def relay_patches(code):
    """08.12.: [(va, 4 bytes)] of the two vtable slots of the scene AI relay (247E9C4 onEvent, 247E9D4 destructor -> its
    A wrappers). Kept apart from site_patches (the seven places listed in test_live_tool_sites)."""
    return sr.wired_slot_patches(code + RELAY_CODE)


def all_patches(code):
    """Every place the pair writes outside its own sections: the seven places, then the two relay slots."""
    return site_patches(code) + relay_patches(code)


NATIVE_BYTES = {jk.SITE: jk.ORIGINAL, qs.SITE_A: qs.ORIG_A, qs.SITE_B: qs.ORIG_B, sw.SLOT: struct.pack('<I', sw.NATIVE),
                pg.SITE: pg.ORIGINAL, pg.LOOP_SITE: pg.LOOP_ORIGINAL, cm.SITE: cm.ORIGINAL}
RELAY_NATIVE_BYTES = dict(sr.NATIVE_SLOTS)                           # 08.12.: 247E9C4 -> 8D3EB0, 247E9D4 -> 8CA8C0


class _NativeView:
    """Read view that shows the native bytes at the seven places and the two relay slots (to re-check the modules'
    context when wired)."""
    def __init__(self, pe): self.pe = pe

    def read(self, va, n):
        b = bytearray(self.pe.read(va, n))
        for at, orig in {**NATIVE_BYTES, **RELAY_NATIVE_BYTES}.items():
            lo, hi = max(va, at), min(va + n, at + len(orig))
            if lo < hi: b[lo - va:hi - va] = orig[lo - at:hi - at]
        return bytes(b)


def _context(view):
    """Raises unless the seven places, the two relay slots and the bytes the six modules rely on are native in `view`."""
    if view.read(jk.SITE, jk.SITE_SIZE) != jk.ORIGINAL: raise ValueError('8C7BE1 is not native')
    jk._check_native_context(view)
    qs.check_sites(view)
    sw.check_anchors(view)
    pg.check_native_context(view)
    cm.check_native_context(view)
    sr.check_native_context(view)                                    # 08.12.: both vtable slots native, VI onEvent native


def _names(pe):
    return {s['name']: pe.base + s['rva'] for s in pe.sections}


def check(raw):
    """'native' (no pair, the seven places, the relay slots and their context native) | 'wired' (pair present, the seven
    places and the two relay slots point into it, code = make_code with the image's .expsw switch, context native) |
    raises."""
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw)); names = _names(pe)
    code, data = (names.get(n.decode()) for n in SECTIONS)
    if code is None and data is None:
        _context(pe)
        return 'native'
    if code is None or data is None: raise ValueError('only one section of the pair present')
    for va, patch in all_patches(code):
        if pe.read(va, len(patch)) != patch: raise ValueError('%X does not point into %s' % (va, CODE_SECTION.decode()))
    _context(_NativeView(pe))
    blob = make_code(code, data, *expsw(raw))
    if pe.read(code, len(blob)) != blob: raise ValueError('%s is not the expected layout' % CODE_SECTION.decode())
    return 'wired'


def patch_experiment(raw, jack_mode=jk.ON, quit_mode=1, select_mode=1, swap_mode=sw.ON, guard_mode=pg.ON,
                     loop_mode=pg.LOOP_LAN_SKIP, cpmus_mode=cm.ON, relay_mode=sr.DEFAULT_MODE):
    """Experiment client (after the header move, .expsw present) -> + .p0512c/.p0512d, the seven places and (08.12.) the
    two relay slots. Returns (bytes, info); writes nothing."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    if check(raw) != 'native': raise ValueError('pair already present')
    init, flags, y_bit, a_bit = expsw(raw)
    orphan = og.locate(raw)                                   # 08.12. night: (site, block) in .handbk
    blob = data_init(jack_mode, quit_mode, select_mode, swap_mode, guard_mode, loop_mode, cpmus_mode, relay_mode)
    out, code, data = append_sections(bytes(raw), lambda cv, dv: make_code(cv, dv or cv + 0x10000, init, flags, y_bit, a_bit, orphan),
                                      blob, *SECTIONS)
    pe = PE32(bytes(out))
    for va, patch in all_patches(code) + [(orphan[0], og.site_patch(orphan[0], code + ORPHAN_CODE))]:
        off = pe.offset(va, len(patch)); out[off:off + len(patch)] = patch
    off_b = qs.make_code(0, 0)[1]
    return bytes(out), dict(
        code=hex(code), data=hex(data), sections=[s.decode() for s in SECTIONS], init=hex(init), flags=hex(flags),
        jack=dict(letter=jk.LETTER, bit=hex(y_bit), site=hex(jk.SITE), wrapper=hex(code + JACK_CODE + jk.ENTRY_SWITCH),
                  stub=hex(code + JACK_CODE + jk.ENTRY_STUB), native=hex(code + JACK_CODE + jk.ENTRY_NATIVE),
                  counters=hex(data + JACK_DATA), mode=jack_mode),
        quit_select=dict(letter=None, site_a=hex(qs.SITE_A), site_b=hex(qs.SITE_B), stub_a=hex(code + QSEL_CODE),
                         stub_b=hex(code + QSEL_CODE + off_b), stats=hex(data + QSEL_DATA), quit_mode=quit_mode,
                         select_mode=select_mode),
        scene_swap=dict(letter=sw.LETTER, bit=hex(a_bit), slot=hex(sw.SLOT), previous=hex(sw.NATIVE),
                        wrapper=hex(code + SWAP_CODE + sw.ENTRY_SWITCH), stub=hex(code + SWAP_CODE + sw.ENTRY_STUB),
                        stats=hex(data + SWAP_DATA), mode=swap_mode),
        parenting_guard=dict(letter=None, site=hex(pg.SITE), stub=hex(code + GUARD_CODE), stats=hex(data + GUARD_DATA),
                             mode=guard_mode, loop_site=hex(pg.LOOP_SITE), loop_stub=hex(code + GUARD_CODE + pg.LOOP_ENTRY),
                             loop_mode=loop_mode),
        checkpoint_music=dict(letter=None, site=hex(cm.SITE), stub=hex(code + CPMUS_CODE), stats=hex(data + CPMUS_DATA),
                              mode=cpmus_mode),
        scene_ai_relay=dict(letter=sr.LETTER, bit=hex(a_bit), slots=[hex(sr.EVENT_SLOT), hex(sr.DTOR_SLOT)],
                            previous=[hex(sr.NATIVE_EVENT), hex(sr.NATIVE_DTOR)],
                            wrappers=[hex(code + RELAY_CODE + sr.ENTRY_SWITCH), hex(code + RELAY_CODE + sr.ENTRY_DTOR_SWITCH)],
                            stub=hex(code + RELAY_CODE + sr.ENTRY_STUB),
                            dtor_stub=hex(code + RELAY_CODE + sr.ENTRY_STUB + sr.DTOR_ENTRY), stats=hex(data + RELAY_DATA),
                            mode=hex(relay_mode), rows=len(sr.DEFAULT_ROWS)),
        orphan_guard=dict(letter=None, site=hex(orphan[0]), block=hex(orphan[1]), stub=hex(code + ORPHAN_CODE),
                          owner=hex(data + RELAY_DATA + sr.OWNER_E), counter=hex(data + ORPHAN_DATA)),
        wired=True, installed=False, gameplay_verified=False)


def decode(blob):
    """Data section bytes (at least DATA_SIZE) -> {'jkshow': .., 'qsel': .., 'scswap': .., 'pcguard': .., 'cpmusic': ..,
    'scairelay': ..} (raw counter values; a data section of an older pair without the guard / the music filter / the
    relay gives no 'pcguard' / 'cpmusic' / 'scairelay' when it is shorter; read from a page, an older pair shows zeros
    there)."""
    out = dict(jkshow=jk.decode(blob[JACK_DATA:JACK_DATA + jk.DATA_SIZE]),
               qsel=qs.decode(blob[QSEL_DATA:QSEL_DATA + qs.STATS_SIZE]),
               scswap=sw.read_wired_stats(blob[SWAP_DATA:SWAP_DATA + sw.WIRED_STATS_SIZE]))
    if len(blob) >= GUARD_DATA + pg.STATS_SIZE: out['pcguard'] = pg.decode(blob[GUARD_DATA:GUARD_DATA + pg.STATS_SIZE])
    if len(blob) >= CPMUS_DATA + cm.STATS_SIZE: out['cpmusic'] = cm.decode(blob[CPMUS_DATA:CPMUS_DATA + cm.STATS_SIZE])
    if len(blob) >= RELAY_DATA + sr.STATS_SIZE: out['scairelay'] = sr.decode(blob[RELAY_DATA:RELAY_DATA + sr.STATS_SIZE])
    if len(blob) >= ORPHAN_DATA + 4: out['orphanguard'] = dict(relay_blocked=struct.unpack_from('<I', blob, ORPHAN_DATA)[0])
    return out
