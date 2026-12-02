"""CLIENT candidate (Claude 16.11.2026, OFFLINE ONLY): release an orphaned scene 'stop' on the local human car.

Native (client DF9F7069, unchanged in installed R2-MEME dbf5aa0b, see test):
  AIControlSetter onEvent 990540:
    EnableAIControlStop (2C667533): local vehicle VT+368 = 69E2E0(1) -> V+AEB = 1, then F29820(E,1,0,..) (AI on)
    DisableAIControl    (DFC3863E): F29820(E,0,0,0), then VT+368(0) -> V+AEB = 0
  V+AEB has exactly 3 writers: 69E2E0 (the setter above) and the vehicle init/reset 69E480 / ctor 6A51F0.
  Its only reader 6924A0 (per vehicle update, from 69F706) forces throttle = 0 and brake = 1.0 while it is set.
  F29820 itself never touches AEB, and the only native F29820 callers are the two in 990540.
Coop problem (live 15.11., 10.4 -> 10.5): the GAST stood on the straight and only Select (road reset -> 69E480)
  made it drivable. Our cutscene/pause AI adapters switch AI off with F29820(E,0,0,0) only, and a scene that ends
  differently on the GAST may never send DisableAIControl. Either way AEB stays 1 with the AI off: an orphaned stop
  that natively nothing but a reset clears.
Patch: 6924A3 'cmp byte [esi+AEB],0' (7 bytes) -> stub. Fast path when AEB == 0 (every vehicle, every frame).
  Otherwise clear AEB (same byte write as native 69E2E0(0)) only if ALL hold continuously for HOLD_MS:
  LAN connected, esi is the local human's vehicle, not scene-owned (A7C/A7D), PlayerHasVehicleControl
  ([[2880A0C]+4]) != 0, native AI off (no AIPlayer or [AIPlayer+20] == 0), and the installed cutscene AI block
  sees no running scene (RUNNING == 0, QUIET >= QUIET_LIMIT, same rule as its human-input cleanup).
  Then the original compare, back to 6924AA. AI opponents, scene-held cars and singleplayer stay native.
Not live-tested. Whether the 10.5 GAST case is this stop flag must first be confirmed with control_stuck_snapshot.py.
"""
import struct
import cutscene_ai_adapter as ai
from cutscene_ai_adapter import Asm, EAX, ECX, EDX, EBX, ESP, EBP, ESI, EDI

SITE, RESUME = 0x6924A3, 0x6924AA
ORIGINAL = bytes.fromhex('80beeb0a000000')
STOP, EXTERNAL, ANIMATED = 0xAEB, 0xA7C, 0xA7D
CONTROL_OBJ, GETTICK_IAT = ai.CONTROL_OBJ, ai.CTL_GETTICK_IAT
NIGHT_DATA = 0x2B9F000                     # installed .csnstat of the cutscene AI block
HOLD_MS, GAP_MS = 1500, 250
RELEASED, CANDIDATE, LAST, SINCE, BLOCKED = 0, 4, 8, 0xC, 0x10
DATA_SIZE = 0x20


def site_patch(stub):
    return b'\xe9' + struct.pack('<i', stub - SITE - 5) + b'\x90\x90'


def make_code(base, data, night=NIGHT_DATA, hold_ms=HOLD_MS):
    c = Asm(base, data)
    c.cmpb(ESI, STOP, 0); c.branch('0f84', 'native')          # fast path: no stop flag
    c.emit('9c60')                                            # pushfd; pushad -> caller esi at [esp+4]
    ai.lan_and_local(c, 'out')                                # edi = E, esi = local V
    c.emit('3b742404'); c.branch('0f85', 'out')               # not the local human car
    c.inc(CANDIDATE)
    c.cmpb(ESI, EXTERNAL, 0); c.branch('0f85', 'block')
    c.cmpb(ESI, ANIMATED, 0); c.branch('0f85', 'block')
    c.ldg(EAX, CONTROL_OBJ); c.test(EAX); c.branch('0f84', 'block')
    c.emit('80780400'); c.branch('0f84', 'block')             # PlayerHasVehicleControl == 0
    c.emit('833d'); c.imm(night + ai.RUNNING); c.emit('00'); c.branch('0f85', 'block')
    c.ldg(EAX, night + ai.QUIET); c.emit('3b05'); c.imm(night + ai.QUIET_LIMIT); c.branch('0f82', 'block')
    c.ld(EAX, EDI, 0x7C); c.test(EAX); c.branch('0f84', 'ai_off')
    c.ld(EAX, EAX, 0x8); c.test(EAX); c.branch('0f84', 'ai_off')
    c.cmpm(EAX, 0, ai.AIPLAYER_VT); c.branch('0f85', 'block')   # unknown layout: leave native
    c.cmpb(EAX, 0x20, 0); c.branch('0f85', 'block')           # AI drives (and brakes): native hold
    c.label('ai_off')
    c.emit('ff15'); c.imm(GETTICK_IAT)                        # eax = GetTickCount (no XMM use)
    c.mov(EBX, EAX); c.emit('2b05'); c.imm(data + LAST)       # eax = now - last
    c.emit('3d'); c.imm(GAP_MS); c.branch('0f86', 'continuous')
    c.sta(SINCE, EBX)                                         # gap: start a new hold window
    c.label('continuous')
    c.sta(LAST, EBX)
    c.mov(EAX, EBX); c.emit('2b05'); c.imm(data + SINCE)
    c.emit('3d'); c.imm(hold_ms); c.branch('0f82', 'out')
    c.emit('c686'); c.imm(STOP); c.data.append(0)             # mov byte [esi+AEB],0 == native 69E2E0(0)
    c.inc(RELEASED); c.sta(SINCE, EBX)
    c.branch('e9', 'out')
    c.label('block'); c.inc(BLOCKED); c.seti(LAST, 0)
    c.label('out'); c.emit('619d')
    c.label('native'); c.data += ORIGINAL; c.branch('e9', RESUME)
    return c.finish()


def decode(raw):
    return dict(zip(('released', 'candidate_frames', 'last_tick', 'since_tick', 'blocked'), struct.unpack_from('<5I', raw)))
