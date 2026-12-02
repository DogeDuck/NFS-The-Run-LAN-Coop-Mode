"""CLIENT: after the own finish in co-op the car stops instead of racing on (Claude 17.11.2026 late, user idea).

Finding (data, see ZIELVERHALTEN-2026-11-17.md): the race-mode blueprints basicsprintrace3 / checkpointrace / battlemode
wire  Race.OnPlayerFinished -> PlayerFilter (Realm_Server, out 0x90DD9A40) -> AIControlSetter EnableAIControl
(0xF5CD8ECB, NetworkedClient). In solo the race ends at once, so the AI (behaviour b_race, racing speed) drives only
briefly. In co-op the race waits for the other human and the AI races on to the end of the map. Online MP uses its own
post-race behaviour b_onlinepostrace (throttle 0, brake 0.7 above 80, then speed 1); story never loads it
(CareerModeInfo.PostRaceBehaviour, GameMode 1 only). These three are the ONLY PlayerFilter -> EnableAIControl links.
Native alternative already in the setter: EnableAIControlStop (0x2C667533, used by death/busted/fail scenes):
vehicle VT+368 = 69E2E0(1) -> V+AEB = 1 (6924A0 forces throttle 0 / brake 1.0), then the same AI enable.

Client handler AIControlSetter onEvent 990540 (esi = setter, eax = event id):
  990573  cmp eax,F5CD8ECB / je 9905F6   (7 bytes)  ->  jmp stub, 2 nops
Stub: event != EnableAIControl -> 99057A (native return). Otherwise, if MODE != 0, LAN client connected
([2888F7C] +8 == 0, +A4 == 3) and the setter's data GUID ([[esi+14]-0x10]) is one of the three race-mode setters
-> 9905D4 (native EnableAIControlStop path: brake hold, then AI on); else 9905F6 (native enable).
Singleplayer, intros (Sequence -> EnableAIControl) and scene takeovers (other setters/events) stay native.
The hold ends natively with the level/outro or a vehicle reset (69E480). Our 0.7.13 orphan-stop release (6924A3)
only clears AEB while the native AI is OFF, so it leaves this hold alone. Not live-tested, not in the package.
"""
import struct
import uuid
from checkpoint_humans_adapter import Code

SITE, ORIGINAL = 0x990573, bytes.fromhex('3dcb8ecdf5747c')
NATIVE_RETURN, STOP_PATH, ENABLE_PATH = 0x99057A, 0x9905D4, 0x9905F6
ENABLE_AI, ENABLE_AI_STOP = 0xF5CD8ECB, 0x2C667533
ONLINE = 0x2888F7C
SETTERS = (uuid.UUID('0de73da8-80db-4f72-9e5e-c8c615bdd772'),    # _c4/metagame/gamemodes/basicsprintrace3
           uuid.UUID('1a6bd9de-0277-435f-95c7-6c5d82926b75'),    # _c4/metagame/gamemodes/checkpointrace
           uuid.UUID('3baffd60-ef57-44ab-883d-1c451bbcb5cf'))    # _c4/metagame/gamemodes/battlemode
MODE, CALLS, STOPS = 0, 4, 8
STATS_SIZE = 0x10


def make_code(base, stats):
    c = Code(base)

    def absolute(op, value):
        c.emit(op); c.data += struct.pack('<I', value)

    c.emit('3d'); c.data += struct.pack('<I', ENABLE_AI); c.branch('0f85', NATIVE_RETURN)
    c.emit('9c60')
    absolute('ff05', stats + CALLS)
    absolute('833d', stats + MODE); c.emit('00'); c.branch('0f84', 'enable')
    absolute('a1', ONLINE); c.emit('85c0'); c.branch('0f84', 'enable')
    c.emit('80780800'); c.branch('0f85', 'enable')
    c.emit('83b8a400000003'); c.branch('0f85', 'enable')
    c.emit('8b561485d2'); c.branch('0f84', 'enable')                 # edx = setter data
    for n, guid in enumerate(SETTERS):
        fail = 'next%d' % n
        for i, word in enumerate(struct.unpack('<4I', guid.bytes_le)):
            c.emit('817a' + bytes([0xF0 + 4 * i]).hex()); c.data += struct.pack('<I', word); c.branch('0f85', fail)
        c.branch('e9', 'stop')
        c.label(fail)
    c.branch('e9', 'enable')
    c.label('stop')
    absolute('ff05', stats + STOPS)
    c.emit('619d'); c.branch('e9', STOP_PATH)
    c.label('enable')
    c.emit('619d'); c.branch('e9', ENABLE_PATH)
    return c.finish()


def site_patch(stub):
    return b'\xe9' + struct.pack('<i', stub - SITE - 5) + b'\x90\x90'


def stats_init(mode=1):
    return struct.pack('<I', mode) + bytes(STATS_SIZE - 4)


def patch_client(raw, mode=1):
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    if pe.read(SITE, len(ORIGINAL)) != ORIGINAL: raise ValueError('990573 is not the native EnableAIControl compare')
    layout = {}

    def factory(code_va, data_va):
        layout.update(code=code_va, stats=data_va)
        return make_code(code_va, data_va or code_va + 0x10000)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode), b'.finstop', b'.finstst')
    off = PE32(bytes(out)).offset(SITE, len(ORIGINAL)); out[off:off + len(ORIGINAL)] = site_patch(code_va)
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), site=hex(SITE), mode=mode, gameplay_verified=False)
