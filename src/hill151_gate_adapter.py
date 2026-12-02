"""CLIENT: the 1.51 hilltop racestart scene only for the player who is actually at the hilltop (Claude 25.11.2026, offline).

Finding (data, jack_intro_trace.py / event_path_trace.py, see OFFENE-HYPOTHESEN-2026-11-25.md section 2):
  Server trigger 8a3b63dd (SimpleAreaTrigger, ATPlayers, RunOnce, box 1 x 10 x 50 at (-3219.5, 466.3, -972.5),
  road runs +x) OnEnter goes as NetworkedClient to EVERY client:
    -> Sequence 1a7a4a3c Start (Establishing): OnStarted -> TimeDilation 6082fc10, Cinematics_GlobalOverride (HideHUD),
       AIControlSetter 46860d74 0xF5CD8ECB (= EnableAIControl, 990540 -> 9905F6, the 'AI brake'), camera splitter,
       child racer tracks (link), 0x8032e094 -> TrafficCam 7dc76847 + PlayerCar track ea26f0f8.
    -> AudioSystemTime b9a83d27 Reset, TransformGates 9bdff642/7169958f/75842b76 0x7c7c2853 (harmless).
  Second server trigger 5b240cbf (box 5 x 10 x 60 at (-2967.1, 469.0, -988.7), 252 m further) NetworkedClient:
    -> Sequence 716361b9 Start (PlayBook: time dilation, Jack, props) -> StaticCam a873c69f -> 0x533a2eed handover
       prefab 452a12bc, 0x65945a79 -> EventSync 388d210a (release, ShowHUD for all via 0xd898644c).
    -> Stop of 7dc76847/ea26f0f8/racer tracks (447720 Stop is a no-op when the sequence is not running, [esi+34]==0),
       AIControlSetter d03bfeeb 0xDFC3863E (= DisableAIControl, gives control back: left native on purpose).
  RunOnce: the FIRST human decides for everybody. A guest far behind lost control, got the slow motion and the
  cinematic cameras while driving 500 m behind (RACESTART-1-51-2026-11-18.md section 8).

Fix: vtable slot 23E288C (SequenceEntity VT 23E2880 +0C, native onEvent 447720, `ret 4`; getType 423930 -> type
info 2A94B4C 'SequenceEntity'; data getter VT+18 = 4266C0 `mov eax,[ecx+10]`) points to a stub. Only event Start
(0x0DC0EFA5) of the entities whose data GUID ([[ecx+10]-0x10]) is 1a7a4a3c or 716361b9, MODE bit 1, connected LAN
client ([2888F7C] +8 == 0, +A4 == 3); own car V = [[[[2888F78]+BC]+318]+E4] (entity VT 254D220, vehicle VT 2400150),
position V+10A0:
  1a7a4a3c (decision): |pos - CENTER1|^2 <= R^2 -> native (scene exactly as in solo), else swallowed (`ret 4`).
     The decision (FAR 0/1) is remembered with the own car E, the challenge pointer [[28824E8]+10] and GetTickCount.
  716361b9 (follows): same E, same challenge and decision younger than WINDOW_MS -> same answer as 1a7a4a3c, so a
     client never gets the PlayBook without the establishing shot or vice versa (no half scene, no lock without
     release). Without a fresh decision: same distance rule around CENTER2 (trigger 5b240cbf).
CENTER = trigger + AHEAD (60 m) along the road, R = 180 m: 120 m before to 240 m after the trigger. The server view
lags (1.51 jump: the event reached the entering player 58 m past its trigger), hilltop speeds are higher than at the
jump. Missing car / unknown vehicle / NaN -> native (fail open). Every other sequence event runs native; registers,
flags and XMM0/XMM1 are preserved.
Interplay with racestart151_adapter G2: on the far client no racestart track runs, so EF21D7 sees no PlayerCar or
racer frames from this scene; the hold sequence 7144f37e is stopped by the ungated server path (Delay 1ac6b265).
Solo [L] shows that a not-started track emits no transform (hero animated only from 21:28:14.3, 4.6 s after the
trigger, although the #7 gate switches at the trigger).
No re-dispatch: the trigger is RunOnce, a swallowed client keeps driving and never gets the scene. The release
EventSync 388d210a is reported by the near client; the server fires Out on every report (HELI-FINALE-2026-11-18.md,
heli_native_flow_test), so the far client is not needed there. Not live-tested, not in the package.
Live: hill151_gate_live.py.
"""
import struct
import uuid
from checkpoint_humans_adapter import Code

SLOT, NATIVE = 0x23E288C, 0x447720          # SequenceEntity VT 23E2880 +0C onEvent
VTABLE, GETTYPE, DATA_GETTER = 0x23E2880, 0x423930, 0x4266C0
NATIVE_HEAD = bytes.fromhex('5156578b7c2410578bf1e8')   # push ecx; push esi; push edi; mov edi,[esp+10]; push edi; ...
OTHER_VTABLE = 0x259C9B0                     # second user of 447720 (synced server sequence), left alone
ONLINE, LOCAL, CHALLENGE = 0x2888F7C, 0x2888F78, 0x28824E8
ENTITY_VT, VEHICLE_VT = 0x254D220, 0x2400150
POSITION = 0x10A0
TICK_IAT = 0x2A8B8E4                         # KERNEL32 GetTickCount (R2 dbf5aa0b, 0.7.14 56dfa7c9)
START = 0x0DC0EFA5
ESTABLISH_GUID = uuid.UUID('1a7a4a3c-f9f3-4ba1-a17e-772617399ee7')   # Sequence 'Establishing' (trigger 8a3b63dd)
PLAYBOOK_GUID = uuid.UUID('716361b9-4c81-4db6-9033-42bddcc6323f')    # Sequence PlayBook (trigger 5b240cbf)
TRIGGER1 = (-3219.494, 466.3487, -972.4818)  # SimpleAreaTrigger 8a3b63dd, right row (1, 0, 0)
RIGHT1 = (1.0, 0.0, 0.0)
TRIGGER2 = (-2967.083, 468.9862, -988.7113)  # SimpleAreaTrigger 5b240cbf, right row (0.999, 0, -0.0436)
RIGHT2 = (0.9990482, 0.0, -0.04361939)
AHEAD, RADIUS, WINDOW_MS = 60.0, 180.0, 30000
GATE_ON = 1
# stats (RW)
MODE, CALLS, MATCHED, PASSED, DEFERRED, NO_CAR = 0, 4, 8, 0xC, 0x10, 0x14
PB_MATCHED, PB_PASSED, PB_DEFERRED, PB_FALLBACK = 0x18, 0x1C, 0x20, 0x24
DEC_E, DEC_CHAL, DEC_TICK, DEC_FAR = 0x28, 0x2C, 0x30, 0x34
CENTER1, RADIUS2, CENTER2, WINDOW = 0x40, 0x4C, 0x50, 0x5C
LAST = 0x60                                  # own car - centre (3 floats) + d^2
STATS_SIZE = 0x80


def center(trigger, right, ahead=AHEAD):
    return tuple(t + ahead * r for t, r in zip(trigger, right))


def make_code(base, stats, previous=NATIVE, establish=None, playbook=None):
    establish = establish or ESTABLISH_GUID
    playbook = playbook or PLAYBOOK_GUID
    c = Code(base)

    def a(op, value):
        c.emit(op); c.data += struct.pack('<I', value)

    c.emit('9c60')                                   # pushfd; pushad (ECX = entity, [esp+28] = event)
    a('ff05', stats + CALLS)
    c.emit('8b511085d2'); c.branch('0f84', 'native')                 # edx = data
    c.emit('8b42f0')                                                 # eax = first GUID word
    a('3d', struct.unpack('<I', establish.bytes_le[:4])[0]); c.branch('0f84', 'g1')
    a('3d', struct.unpack('<I', playbook.bytes_le[:4])[0]); c.branch('0f84', 'g2')
    c.branch('e9', 'native')
    for tag, guid, kind in (('g1', establish, 1), ('g2', playbook, 2)):
        c.label(tag)
        for i, word in enumerate(struct.unpack('<4I', guid.bytes_le)[1:], 1):
            c.emit('817a%02x' % (0xF0 + 4 * i)); c.data += struct.pack('<I', word); c.branch('0f85', 'native')
        c.emit('8b442428'); c.emit('817804'); c.data += struct.pack('<I', START); c.branch('0f85', 'native')
        c.emit('be'); c.data += struct.pack('<I', kind)               # esi = kind
        a('ff05', stats + (MATCHED if kind == 1 else PB_MATCHED))
        c.branch('e9', 'matched')
    c.label('matched')
    a('f605', stats + MODE); c.emit('%02x' % GATE_ON); c.branch('0f84', 'native')
    a('a1', ONLINE); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('80780800'); c.branch('0f85', 'native')
    c.emit('83b8a400000003'); c.branch('0f85', 'native')
    a('a1', LOCAL); c.emit('85c0'); c.branch('0f84', 'no_car')
    c.emit('8b80bc00000085c0'); c.branch('0f84', 'no_car')
    c.emit('8bb81803000085ff'); c.branch('0f84', 'no_car')          # edi = E
    c.emit('813f'); c.data += struct.pack('<I', ENTITY_VT); c.branch('0f85', 'no_car')
    c.emit('8baf' + struct.pack('<I', 0xE4).hex() + '85ed'); c.branch('0f84', 'no_car')   # ebp = V
    c.emit('817d00'); c.data += struct.pack('<I', VEHICLE_VT); c.branch('0f85', 'no_car')
    a('a1', CHALLENGE); c.emit('85c0'); c.branch('0f84', 'chal0')
    c.emit('8b4010'); c.branch('e9', 'chal_done')
    c.label('chal0'); c.emit('31c0')
    c.label('chal_done'); c.emit('89c3')                              # ebx = challenge data pointer (or 0)
    c.emit('83ec20f30f7f0424f30f7f4c2410')                           # save xmm0/xmm1 (also across GetTickCount)

    def dist(center_off):
        for axis in range(3):
            c.emit('f30f108d'); c.data += struct.pack('<I', POSITION + 4 * axis)   # movss xmm1,[ebp+10A0+4i]
            a('f30f5c0d', stats + center_off + 4 * axis)                           # subss xmm1,[centre]
            a('f30f110d', stats + LAST + 4 * axis)
            c.emit('f30f59c9')
            c.emit('f30f10c1' if axis == 0 else 'f30f58c1')
        a('f30f1105', stats + LAST + 12)
        a('0f2f05', stats + RADIUS2)                                  # comiss xmm0,[R^2]: ja = far, NaN = near

    c.emit('83fe01'); c.branch('0f85', 'follow')
    # --- 1a7a4a3c: decide and remember ---
    c.emit('ff15'); c.data += struct.pack('<I', TICK_IAT)
    a('a3', stats + DEC_TICK); a('893d', stats + DEC_E); a('891d', stats + DEC_CHAL)
    dist(CENTER1)
    c.branch('0f87', 'd_far')
    a('c705', stats + DEC_FAR); c.data += struct.pack('<I', 0)
    a('ff05', stats + PASSED); c.branch('e9', 'x_native')
    c.label('d_far')
    a('c705', stats + DEC_FAR); c.data += struct.pack('<I', 1)
    a('ff05', stats + DEFERRED); c.branch('e9', 'x_swallow')
    # --- 716361b9: follow the decision of the same car in the same challenge, else decide at trigger 5b240cbf ---
    c.label('follow')
    a('393d', stats + DEC_E); c.branch('0f85', 'fallback')
    a('391d', stats + DEC_CHAL); c.branch('0f85', 'fallback')
    c.emit('ff15'); c.data += struct.pack('<I', TICK_IAT)
    a('2b05', stats + DEC_TICK); a('3b05', stats + WINDOW); c.branch('0f83', 'fallback')
    a('833d', stats + DEC_FAR); c.emit('00'); c.branch('0f85', 'pb_far')
    c.branch('e9', 'pb_near')
    c.label('fallback')
    a('ff05', stats + PB_FALLBACK)
    dist(CENTER2)
    c.branch('0f87', 'pb_far')
    c.label('pb_near')
    a('ff05', stats + PB_PASSED); c.branch('e9', 'x_native')
    c.label('pb_far')
    a('ff05', stats + PB_DEFERRED)
    c.label('x_swallow')
    c.emit('f30f6f0424f30f6f4c24108d642420')                         # restore xmm, lea esp (flags kept)
    c.emit('619dc20400')                                             # popad; popfd; ret 4 (swallow)
    c.label('x_native')
    c.emit('f30f6f0424f30f6f4c24108d642420')
    c.branch('e9', 'native')
    c.label('no_car')
    a('ff05', stats + NO_CAR)
    c.label('native')
    c.emit('619d'); c.branch('e9', previous)
    return c.finish()


def stats_init(mode=GATE_ON, ahead=AHEAD, radius=RADIUS, window_ms=WINDOW_MS):
    d = bytearray(STATS_SIZE)
    struct.pack_into('<I', d, MODE, mode)
    struct.pack_into('<3f', d, CENTER1, *center(TRIGGER1, RIGHT1, ahead))
    struct.pack_into('<f', d, RADIUS2, radius * radius)
    struct.pack_into('<3f', d, CENTER2, *center(TRIGGER2, RIGHT2, ahead))
    struct.pack_into('<I', d, WINDOW, window_ms)
    return bytes(d)


def check(read):
    """'native', 'patched' (slot points outside the native function) or raises on unexpected bytes."""
    if struct.unpack('<I', read(VTABLE, 4))[0] != GETTYPE: raise ValueError('SequenceEntity vtable moved')
    if read(NATIVE, len(NATIVE_HEAD)) != NATIVE_HEAD: raise ValueError('447720 changed')
    if read(DATA_GETTER, 4) != bytes.fromhex('8b4110c3'): raise ValueError('SequenceEntity data getter changed')
    if struct.unpack('<I', read(VTABLE + 0x18, 4))[0] != DATA_GETTER: raise ValueError('SequenceEntity slot 6 moved')
    if read(TICK_IAT, 4) == b'\0' * 4: raise ValueError('GetTickCount IAT empty')
    return 'native' if struct.unpack('<I', read(SLOT, 4))[0] == NATIVE else 'patched'


def patch_client(raw, mode=GATE_ON):
    """Appends .hlgate/.hlgates and points the SequenceEntity onEvent slot at the stub."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    if check(pe.read) != 'native': raise ValueError('vtable slot 23E288C is not 447720')

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode), b'.hlgate', b'.hlgates')
    view = PE32(bytes(out))
    off = view.offset(SLOT, 4); out[off:off + 4] = struct.pack('<I', code_va)
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), slot=hex(SLOT), mode=mode, gameplay_verified=False)
