"""CLIENT candidate 'X release follow' (Claude 08.12.2026 night, offline, NOT live-tested). See X-INTRO-SPUR-2026-12-08.md.

Why X broke 2.5 live (07.12., X on, host car held by the intro for ~20 s, .trksls swallowed 0 / releases 0):
  [D] In 2.5 the race-start intro moves only TWO start-grid spawners with a transform (property 0xEEF4677F):
      #7 (af0580f8, PlayerCar, sequence ca5030f0 -> sm_2_5 0xba1c54dd -> racedata 0xcd815768) and
      #6 (b6a26a75, sequence 7a2ea1f3 -> 0x7178bb2e -> 0xcd815769). The 'racer tracks on #1..#12' of the atlas are the
      TimeStep float of the master sequence f79a1e2c (-> 0x63162f94 -> every spawner's 0x0BFDC58D
      ClientAnimationTimeStep), not transforms. No transform frame ever reaches the human slots #1/#2 (= X), so X's
      swallow branch can never fire (swallowed 0).
  [D] The intro releases only #7 (0x0fe546ff -> racedata 0x90a5ca46 -> spawner event 0x32EDC051) and #6
      (0xc130b004 -> 0x90a5ca47), both from f79a1e2c at 14.75 s / 14.25 s, in the same event that stops ca5030f0.
      6.1 and 6.21 also release #1/#2 (and move them with racer tracks); 2.5 does not.
  [C] Spawner event 0x32EDC051 -> EF1AC0 -> EF1AFF `call EF0EE0` releases only `this`. With X the PlayerCar frames
      registered X (EF1B10 -> EF0D80: [X+760] |= 4, entity animated), the #7 release hits the never registered #7
      (EF0EE0 tests bit 4: no-op), and nothing ever releases X: the host car stays in the animation manager after
      the last frame. X's own release detection needs a later solo frame, but the track is stopped at the same time
      (releases 0, latch still set at the reading).
  [C] The game has the missing half natively: ClientPlayerInfoEntity routes the same property to the local car's own
      spawner (808E40 -> [E+A0] -> EF1B10) AND releases it on event 0x32EDC051 (808ED0 -> 808F39 call EF0EE0 on
      [E+A0]). X copied only the first half.

Fix (this module): EF1AFF `call EF0EE0` -> `call stub` (5 bytes). The stub runs on every native spawner release
(event 0x32EDC051, game thread, the native place and moment of the solo player's release). Only when ALL hold:
  REL_MODE != OFF; X latched (.trksls LATCH_E != 0) on an INTRO row (LATCH_ROW kind 2);
  the released spawner R has VT 25906A0 and the latched row's solo spawner data GUID (2.5 #7, 6.1 #11, 6.21 #4);
  connected LAN client; current challenge data [[28824E8]+10] == LATCH_CHAL; current own car
  [[[2888F78]+BC]+318] == LATCH_E (VT 254D220); X = [E+A0] == LATCH_X, VT 25906A0, X != R, X's vector holds E;
then, if X is still registered ([X+760] bit 4): EF0EE0(X) (FXSAVE around it), REL_FOLLOWED += 1; in both cases (also
when X was released already, e.g. 6.1's own-slot release came first) X's run is closed exactly like X's own release
branch: RELEASED_E = E, RELEASED_CHAL = LATCH_CHAL, RELEASES += 1, LATCH_E = 0 (no re-grab by trailing frames; X's
8 s re-arm for a retry stays). Then always `jmp EF0EE0` with the caller's registers/flags (native release of R).
REL_MODE: 0 FOLLOW (default, zero-initialised), 1 OFF (pure pass-through), 2 COUNT_ONLY (REL_WOULD, nothing changed).
Inert without X: X off (letter wrapper bypasses the X stub), guest (X is host-only), 1.51 (SCENE row) -> LATCH_E 0 or
not INTRO -> native after 4 instructions.

Placement: NO new section. patch_client_with_release() builds X's own pair (.trkslt/.trksls) exactly like
track_slots_adapter.patch_client (same generator, same original, same stats) and adds the stub at .trkslt+0x600 and
its counters at .trksls+0x70 (X code + rows = 0x510, the section page stays 0x1000, so every later VA is unchanged).
The 0.7.17 client has one free section header left (pe_header_room), a separate pair would not fit.
Not installed, not in the package, not live-tested.
"""
import struct
from checkpoint_humans_adapter import Code
import start_grid_track_adapter as t
import track_slots_adapter as ts

SITE = 0xEF1AFF                                  # inside EF1AC0 (spawner onEvent, VT 25906A0+C via 12641B0)
EF1AC0, EF0EE0 = 0xEF1AC0, 0xEF0EE0
SITE_BYTES = b'\xe8' + struct.pack('<i', EF0EE0 - SITE - 5)              # e8 dc f3 ff ff
ANCHORS = (
    (0xEF1AC5, '817b0451c0ed32'),                # cmp [ebx+4],32EDC051 (release event) ...
    (0xEF1ACC, '7431'),                          # je EF1AFF
    (0xEF1B04, '5bc20400'),                      # after the call: pop ebx; ret 4
    (0xEF0EE6, 'f6866007000004'),                # EF0EE0: no-op unless registered (bit 4)
    (0xEF1072, '80a660070000f9'),                # EF0EE0: clears bits 2|4
    (0x808EDE, '81790451c0ed32'),                # native twin: ClientPlayerInfoEntity VT+C, event 32EDC051 ...
    (0x808F0B, '8bb0a0000000'),                  # ... X = [E+A0] ...
    (0x808F39, 'e8a27f6e00'),                    # ... call EF0EE0
)
SPAWNER_VT, ENTITY_VT = ts.SPAWNER_VT, ts.ENTITY_VT
ONLINE, LOCAL, CHALLENGE = ts.ONLINE, ts.LOCAL, ts.CHALLENGE
REGISTERED = ts.REGISTERED
RELEASE_OFFSET = 0x600                           # stub inside .trkslt (X code + rows end at 0x510)
# counters behind X's 0x70-byte stats (same section, same page)
REL_MODE, REL_CALLS, REL_MATCHED, REL_FOLLOWED = 0x70, 0x74, 0x78, 0x7C
REL_ALREADY, REL_SKIPPED, REL_WOULD, REL_LAST_X = 0x80, 0x84, 0x88, 0x8C
STATS_SIZE = 0x90
FOLLOW, OFF, COUNT_ONLY = 0, 1, 2
EBX = 3                                          # r/m field of [ebx+disp]


def _m(reg, off):
    """ModRM + displacement for [ebx+off] with the given reg field (disp8 below 0x80)."""
    if off < 0x80:
        return bytes([0x40 | reg << 3 | EBX, off]).hex()
    return (bytes([0x80 | reg << 3 | EBX]) + struct.pack('<I', off)).hex()


def make_code(base, xs, original=EF0EE0):
    """Release-follow stub at `base`; xs = X's stats (.trksls); CALL target at EF1AFF, thiscall ecx = released spawner."""
    if ts.STATS_SIZE > REL_MODE: raise ValueError('X stats grew into the release counters')
    c = Code(base)

    def absolute(op, value):
        c.emit(op); c.data += struct.pack('<I', value)

    c.emit('9c60')                                   # pushfd; pushad ([esp+18] = ECX = R)
    absolute('bb', xs)                               # ebx = X stats
    c.emit('ff' + _m(0, REL_CALLS))
    c.emit('83' + _m(7, REL_MODE) + '%02x' % OFF); c.branch('0f84', 'native')
    c.emit('8b' + _m(7, ts.LATCH_E)); c.emit('85ff'); c.branch('0f84', 'native')          # edi = latched E
    c.emit('8b' + _m(2, ts.LATCH_ROW)); c.emit('85d2'); c.branch('0f84', 'native')        # edx = latched row
    c.emit('837a%02x%02x' % (ts.R_KIND, ts.INTRO)); c.branch('0f85', 'native')             # INTRO rows only
    c.emit('89ce')                                   # esi = R
    c.emit('813e'); c.data += struct.pack('<I', SPAWNER_VT); c.branch('0f85', 'native')
    c.emit('8b4e1485c9'); c.branch('0f84', 'native')                                       # ecx = R's data
    for i in range(4):                               # R's data GUID == the row's solo spawner
        c.emit('8b41%02x' % (0xF0 + 4 * i)); c.emit('3b42%02x' % (ts.R_SPAWNER + 4 * i)); c.branch('0f85', 'native')
    c.emit('ff' + _m(0, REL_MATCHED))
    absolute('a1', ONLINE); c.emit('85c0'); c.branch('0f84', 'skip')                       # connected LAN client
    c.emit('80780800'); c.branch('0f85', 'skip')
    c.emit('83b8a400000003'); c.branch('0f85', 'skip')
    absolute('a1', CHALLENGE); c.emit('85c0'); c.branch('0f84', 'skip')                    # same challenge instance
    c.emit('8b4010'); c.emit('3b' + _m(0, ts.LATCH_CHAL)); c.branch('0f85', 'skip')
    absolute('a1', LOCAL); c.emit('85c0'); c.branch('0f84', 'skip')                        # same own car
    c.emit('8b80bc00000085c0'); c.branch('0f84', 'skip')
    c.emit('3bb818030000'); c.branch('0f85', 'skip')
    c.emit('813f'); c.data += struct.pack('<I', ENTITY_VT); c.branch('0f85', 'skip')
    c.emit('8b87a0000000'); c.emit('3b' + _m(0, ts.LATCH_X)); c.branch('0f85', 'skip')     # X = [E+A0] == LATCH_X
    c.emit('8138'); c.data += struct.pack('<I', SPAWNER_VT); c.branch('0f85', 'skip')
    c.emit('39f0'); c.branch('0f84', 'skip')                                               # X != R
    c.emit('8b485c8b5060')                                                                 # ecx = begin, edx = end
    c.label('vscan')
    c.emit('39d1'); c.branch('0f84', 'skip')
    c.emit('3939'); c.branch('0f84', 'have_x')
    c.emit('83c104'); c.branch('e9', 'vscan')
    c.label('have_x')
    c.emit('f680' + struct.pack('<I', REGISTERED).hex() + '04'); c.branch('0f84', 'already')
    c.emit('83' + _m(7, REL_MODE) + '%02x' % COUNT_ONLY); c.branch('0f84', 'would')
    c.emit('89' + _m(0, REL_LAST_X))
    c.emit('89e581ec0002000083e4f00fae0424')         # mov ebp,esp; sub esp,200; and esp,-10; fxsave [esp]
    c.emit('89c1'); c.branch('e8', EF0EE0)           # EF0EE0(X): the native release, as 808F39 does it
    c.emit('0fae0c2489ec')                           # fxrstor [esp]; mov esp,ebp
    c.emit('ff' + _m(0, REL_FOLLOWED))
    c.label('mark')                                  # close X's run like X's own release branch
    c.emit('89' + _m(7, ts.RELEASED_E))
    c.emit('8b' + _m(0, ts.LATCH_CHAL)); c.emit('89' + _m(0, ts.RELEASED_CHAL))
    c.emit('ff' + _m(0, ts.RELEASES))
    c.emit('c7' + _m(0, ts.LATCH_E) + '00000000')
    c.branch('e9', 'native')
    c.label('already')
    c.emit('ff' + _m(0, REL_ALREADY))
    c.emit('83' + _m(7, REL_MODE) + '%02x' % COUNT_ONLY); c.branch('0f85', 'mark')
    c.branch('e9', 'native')
    c.label('would')
    c.emit('ff' + _m(0, REL_WOULD)); c.branch('e9', 'native')
    c.label('skip')
    c.emit('ff' + _m(0, REL_SKIPPED))
    c.label('native')
    c.emit('619d'); c.branch('e9', original)        # popad; popfd; jmp EF0EE0 (release of R, untouched)
    return c.finish()


def stats_init(mode=ts.INTRO, release_mode=FOLLOW, role=None):
    d = bytearray(ts.stats_init(mode) if role is None else ts.stats_init(mode, role))
    d += bytes(STATS_SIZE - len(d))
    struct.pack_into('<I', d, REL_MODE, release_mode)
    return bytes(d)


def release_original(pe):
    if pe.read(SITE, 5) != SITE_BYTES: raise ValueError('EF1AFF is not call EF0EE0')
    return EF0EE0


def check_anchors(pe):
    for va, hexbytes in ANCHORS:
        if pe.read(va, len(hexbytes) // 2) != bytes.fromhex(hexbytes):
            raise ValueError('anchor %X changed' % va)


def combined_code(code_va, data_va, original):
    x = ts.make_code(code_va, data_va, original)
    if len(x) > RELEASE_OFFSET: raise ValueError('X code reaches the release stub')
    rel = make_code(code_va + RELEASE_OFFSET, data_va, EF0EE0)
    out = x + b'\xcc' * (RELEASE_OFFSET - len(x)) + rel
    if len(out) > 0x1000: raise ValueError('.trkslt would grow past one page')
    return out


def patch_client_with_release(raw, mode=ts.INTRO, release_mode=FOLLOW):
    """track_slots_adapter.patch_client + release follow at EF1AFF, same two sections (.trkslt/.trksls)."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    original = ts.original_target(pe)
    if pe.read(ts.SITE - 2, 2) != bytes.fromhex('8bcb'): raise ValueError('EF21D5 is not mov ecx,ebx')
    if pe.read(ts.EF1B10, 6) != bytes.fromhex('83ec14535557'): raise ValueError('EF1B10 changed')
    if pe.read(t.PLAYERINFO_PROPERTY + 7, 6) != bytes.fromhex('81387f67f4ee'): raise ValueError('808E40 changed')
    release_original(pe); check_anchors(pe)

    def factory(code_va, data_va):
        return combined_code(code_va, data_va or code_va + 0x10000, original)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode, release_mode), b'.trkslt', b'.trksls')
    view = PE32(bytes(out))
    off = view.offset(ts.SITE, 5); out[off:off + 5] = t.site_call(ts.SITE, code_va)
    off = view.offset(SITE, 5); out[off:off + 5] = t.site_call(SITE, code_va + RELEASE_OFFSET)
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), site=hex(ts.SITE), original=hex(original), mode=mode,
                            rows=[(r[0], r[1]) for r in ts.TRACKS], release=hex(code_va + RELEASE_OFFSET),
                            release_site=hex(SITE), release_original=hex(EF0EE0), release_mode=release_mode,
                            gameplay_verified=False)
