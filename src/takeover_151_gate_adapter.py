"""CLIENT: the 1.51 AI takeover before the jump only for the player who is actually there (Claude 18.11.2026, offline).

Finding (data + code, F1-UND-1-51-ABLAUF-2026-11-18.md):
  SEC05 trigger 8e893789 (SimpleAreaTrigger, server only, ATPlayers, RunOnce) at (2137.2, 331.2, -2679.4),
  right row (0.967, 0, -0.253) = driving direction. Its OnEnter goes as NetworkedClient to EVERY client:
    -> CompareFloat 8bdf041f (Realm_Client, A = PlayerInfo e2c5a79a.Speed of the LOCAL player, B = 30)
         A>B: AIControlSetter 43b33da0 event 0x65663E92 (client onEvent 990540 -> 9905EF -> 9905F6: local player's AI
              controller F29820(1, 0, lock = 1)) and Delay cf5b830a -> AIWaypoint de1986a8 Activate
         A<B: EventGate 1fbb8660 -> 'Player_OnTooSlow' -> DeathState TimeUp (local rewind)
  RunOnce: the FIRST human entering decides for everybody. Live 17./18.11. (outputs/local-checkpoint-20261117-233344):
  host took over at x~2195, the guest at the same moment at x~1681 (~500 m behind), its AI crawled without target.
  A slow far-away guest would even get the TooSlow TimeUp.

Fix: vtable slot 23E3214 (CompareFloatEntity VT 23E3208 +0C, native onEvent 44B8B0, `ret 4`; the class has exactly
this one vtable) points to a stub. Only for the entity whose data GUID ([[ecx+10]-0x10], data getter 4495B0 =
`mov eax,[ecx+10]`) is 8bdf041f, with MODE bit 1 and a connected LAN client ([2888F7C] +8 == 0, +A4 == 3):
  own car V = [[[[2888F78]+BC]+318]+E4] (entity VT 254D220, vehicle VT 2400150), position V+10A0 (pose V+1070 row 3)
  |pos - CENTER|^2 <= R^2  -> native 44B8B0 (takeover, waypoint and the speed check exactly as in solo)
  otherwise                -> swallowed (`ret 4`), counter DEFERRED, position remembered.
CENTER = trigger + 40 m along the driving direction, R = 160 m, i.e. 120 m before to 200 m after the trigger: the
server view lags ~1 s, the event reaches the entering player's own client 60-90 m past the trigger (live: 58 m).
Missing car / unknown vehicle / NaN -> native (fail open). Every other CompareFloat runs native; registers, flags and
XMM0/XMM1 are preserved.
Second entry, same rule (MODE bit 2): EventGateEntity VT 23E22E0 +0C (slot 23E22EC, native 42B710: In 0x597302 /
Close 0x0CAC8853 / Open 0x7C83BEB1, open byte +14, data [ecx+10]) for EventGate d193a121, event In only. It is fed by
the second server trigger f3d51085 (NetworkedClient to all) and starts the camera/HideHUD/TimeDilation sequence
333669a7 and the audio EventSync 9b51072e. On the far client this would cut the camera and slow its time while it
drives 500 m behind. Swallowing it there only leaves the audio EventSync without that client (audio only, per
SPRUNG-1-51-PFAD.md). MODE bits: 1 = takeover gate, 2 = camera gate, default 3.
No re-dispatch: the trigger is RunOnce, so a swallowed client never gets the event again. With the 0.7.14 server
(race_first_human_finish) the race ends for all ~1 s after the first human crosses the finish 8a528f12 (88 m after
the trigger); post_finish_stop then brakes the others. Not live-tested, not in the package. Live: takeover_151_live.py.
"""
import struct
import uuid
from checkpoint_humans_adapter import Code

SLOT, NATIVE = 0x23E3214, 0x44B8B0           # CompareFloatEntity VT 23E3208 +0C onEvent
VTABLE, GETTYPE, DATA_GETTER = 0x23E3208, 0x447F70, 0x4495B0
NATIVE_HEAD = bytes.fromhex('83ec10568bf1')  # sub esp,10; push esi; mov esi,ecx
ONLINE, LOCAL = 0x2888F7C, 0x2888F78
ENTITY_VT, VEHICLE_VT = 0x254D220, 0x2400150
POSITION = 0x10A0                             # V+1070 pose, row 3 (translation)
COMPARE_GUID = uuid.UUID('8bdf041f-fafb-4ee4-8846-3051facf2be1')     # SEC05 CompareFloat 'Trigger _ Fast Enough'
TRIGGER = (2137.154, 331.2153, -2679.363)                           # SimpleAreaTrigger 8e893789
RIGHT = (0.9673756, 0.0, -0.2533464)
AHEAD, RADIUS = 40.0, 160.0
# stats layout (RW)
MODE, CALLS, MATCHED, PASSED, DEFERRED, NO_CAR = 0, 4, 8, 0xC, 0x10, 0x14
CENTER, RADIUS2, LAST = 0x20, 0x2C, 0x30     # 3 floats, float, 3 floats + d^2
CAM_MATCHED, CAM_PASSED, CAM_DEFERRED = 0x40, 0x44, 0x48
STATS_SIZE = 0x50
GATE_TAKEOVER, GATE_CAMERA = 1, 2            # MODE bits
# EventGate d193a121 (trigger f3d51085 -> camera/time-dilation sequence 333669a7, HideHUD): same far-client problem
GATE_SLOT, GATE_NATIVE, GATE_VTABLE, GATE_GETTYPE = 0x23E22EC, 0x42B710, 0x23E22E0, 0x4216E0
GATE_NATIVE_HEAD = bytes.fromhex('8b5424048b42043d02735900')   # mov edx,[esp+4]; mov eax,[edx+4]; cmp eax,In
CAMERA_GUID = uuid.UUID('d193a121-0722-4052-926b-a3f55bfc370a')


def center(ahead=AHEAD):
    return tuple(t + ahead * r for t, r in zip(TRIGGER, RIGHT))


def _gate(c, stats, p, guid, native, mode_bit, matched, passed, deferred, event_in=False):
    """One gated onEvent entry (labels prefixed p)."""
    def absolute(op, value):
        c.emit(op); c.data += struct.pack('<I', value)

    c.emit('9c60')                                   # pushfd; pushad (ECX = entity, [esp+28] = event)
    absolute('ff05', stats + CALLS)
    c.emit('8b511085d2'); c.branch('0f84', p + 'native')        # edx = data
    for i, word in enumerate(struct.unpack('<4I', guid.bytes_le)):
        c.emit('817a%02x' % (0xF0 + 4 * i)); c.data += struct.pack('<I', word); c.branch('0f85', p + 'native')
    if event_in:                                     # EventGate: only In, Open/Close stay native
        c.emit('8b44242881780402735900'); c.branch('0f85', p + 'native')
    absolute('ff05', stats + matched)
    absolute('f605', stats + MODE); c.emit('%02x' % mode_bit); c.branch('0f84', p + 'native')
    absolute('a1', ONLINE); c.emit('85c0'); c.branch('0f84', p + 'native')
    c.emit('80780800'); c.branch('0f85', p + 'native')
    c.emit('83b8a400000003'); c.branch('0f85', p + 'native')
    absolute('a1', LOCAL); c.emit('85c0'); c.branch('0f84', p + 'no_car')
    c.emit('8b80bc00000085c0'); c.branch('0f84', p + 'no_car')
    c.emit('8b801803000085c0'); c.branch('0f84', p + 'no_car')  # E
    c.emit('8138'); c.data += struct.pack('<I', ENTITY_VT); c.branch('0f85', p + 'no_car')
    c.emit('8b80e400000085c0'); c.branch('0f84', p + 'no_car')  # V
    c.emit('8138'); c.data += struct.pack('<I', VEHICLE_VT); c.branch('0f85', p + 'no_car')
    c.emit('83ec20f30f7f0424f30f7f4c2410')                      # sub esp,20; movdqu [esp],xmm0; [esp+10],xmm1
    for axis in range(3):
        off = POSITION + 4 * axis
        c.emit('f30f1088'); c.data += struct.pack('<I', off)    # movss xmm1,[eax+off]
        absolute('f30f5c0d', stats + CENTER + 4 * axis)          # subss xmm1,[center]
        absolute('f30f110d', stats + LAST + 4 * axis)            # remember position delta
        c.emit('f30f59c9')                                       # mulss xmm1,xmm1
        c.emit('f30f10c1' if axis == 0 else 'f30f58c1')          # movss / addss xmm0,xmm1
    absolute('f30f1105', stats + LAST + 12)                      # d^2
    absolute('0f2f05', stats + RADIUS2)                          # comiss xmm0,[R^2]
    c.emit('f30f6f0424f30f6f4c24108d642420')                    # restore xmm0/xmm1, lea esp,[esp+20] (flags kept)
    c.branch('0f87', p + 'far')                                  # d^2 > R^2 (NaN -> near)
    absolute('ff05', stats + passed); c.branch('e9', p + 'native')
    c.label(p + 'far')
    absolute('ff05', stats + deferred)
    c.emit('619dc20400')                                         # popad; popfd; ret 4 (swallow)
    c.label(p + 'no_car')
    absolute('ff05', stats + NO_CAR)
    c.label(p + 'native')
    c.emit('619d'); c.branch('e9', native)


def make_code(base, stats):
    """Two entries: base = CompareFloat 8bdf041f (takeover / waypoint / too-slow), camera_entry(base, stats) =
    EventGate d193a121 event In (camera + time dilation 333669a7 from trigger f3d51085)."""
    c = Code(base)
    _gate(c, stats, 'cf_', COMPARE_GUID, NATIVE, GATE_TAKEOVER, MATCHED, PASSED, DEFERRED)
    while len(c.data) % 16: c.emit('cc')
    _gate(c, stats, 'eg_', CAMERA_GUID, GATE_NATIVE, GATE_CAMERA, CAM_MATCHED, CAM_PASSED, CAM_DEFERRED, event_in=True)
    return c.finish()


def camera_entry(base, stats):
    c = Code(base); _gate(c, stats, 'cf_', COMPARE_GUID, NATIVE, GATE_TAKEOVER, MATCHED, PASSED, DEFERRED)
    return base + ((len(c.data) + 15) & ~15)


def stats_init(mode=GATE_TAKEOVER | GATE_CAMERA, ahead=AHEAD, radius=RADIUS):
    d = bytearray(STATS_SIZE)
    struct.pack_into('<I', d, MODE, mode)
    struct.pack_into('<3f', d, CENTER, *center(ahead)); struct.pack_into('<f', d, RADIUS2, radius * radius)
    return bytes(d)


def patch_client(raw, mode=GATE_TAKEOVER | GATE_CAMERA):
    """Appends .tkgate/.tkgates and points the CompareFloat and EventGate onEvent slots at the stubs."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    if struct.unpack('<I', pe.read(SLOT, 4))[0] != NATIVE: raise ValueError('vtable slot 23E3214 is not 44B8B0')
    if struct.unpack('<I', pe.read(VTABLE, 4))[0] != GETTYPE: raise ValueError('CompareFloat vtable moved')
    if pe.read(NATIVE, len(NATIVE_HEAD)) != NATIVE_HEAD: raise ValueError('44B8B0 changed')
    if pe.read(DATA_GETTER, 4) != bytes.fromhex('8b4110c3'): raise ValueError('CompareFloat data getter changed')
    if struct.unpack('<I', pe.read(GATE_SLOT, 4))[0] != GATE_NATIVE: raise ValueError('vtable slot 23E22EC is not 42B710')
    if struct.unpack('<I', pe.read(GATE_VTABLE, 4))[0] != GATE_GETTYPE: raise ValueError('EventGate vtable moved')
    if pe.read(GATE_NATIVE, len(GATE_NATIVE_HEAD)) != GATE_NATIVE_HEAD: raise ValueError('42B710 changed')
    layout = {}

    def factory(code_va, data_va):
        layout.update(code=code_va, stats=data_va)
        return make_code(code_va, data_va or code_va + 0x10000)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode), b'.tkgate', b'.tkgates')
    view = PE32(bytes(out))
    off = view.offset(SLOT, 4); out[off:off + 4] = struct.pack('<I', code_va)
    cam = camera_entry(code_va, data_va)
    off = view.offset(GATE_SLOT, 4); out[off:off + 4] = struct.pack('<I', cam)
    return bytes(out), dict(code=hex(code_va), camera=hex(cam), stats=hex(data_va), slots=[hex(SLOT), hex(GATE_SLOT)],
                            mode=mode, gameplay_verified=False)
