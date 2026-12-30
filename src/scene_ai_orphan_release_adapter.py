"""CLIENT candidate (Claude 16.11.2026, OFFLINE ONLY): give the car back when a scene switched native AI on
for the local human and the matching DisableAIControl never arrives on this client.

Authored data (Level_3000_ChicagoDowntown, extracted 16.11.):
  10.5 SEC1: SimpleAreaTrigger.OnEnter --NetworkedClient--> AIControlSetter EnableAIControl (every client!)
             Sequence a606aaad.<end event 6aaa471e> --Client--> AIControlSetter DisableAIControl
  10.5 SEC4: SimpleAreaTrigger.OnEnter --NetworkedClient--> EnableAIControl
             Sequence b679578d.OnStarted --Client--> DisableAIControl; that sequence is started by an EventSync.
  So the switch-on reaches every client over the network, the switch-off only comes from a client-local sequence.
  If that sequence does not run on the GAST (EventSync/first-bus problem), the GAST keeps native AI: the car stands
  or drives itself, with AI handling, until Pause->Resume (night pause helper calls F29820(E,0,0,0)) or Select.
  Bug register 15.11.: 'nach kurzen Cutscenes bleibt zeitweise KI-Steuerung aktiv'; live 10.4->10.5 GAST until Select.
Native AIControlSetter 990540 DisableAIControl = F29820(E,0,0,0) + local vehicle VT+368(0) (V+AEB = 0).
  F29820 has no other native caller; AIPlayer [[E+7C]+8] (VT 258F018) byte +20 = AI active.
Patch: the client frame site E6072E (installed: CALL night frame 2B9D000) -> CALL stub; stub tail-jumps to the
  installed night frame, so the night block runs unchanged after it. Release (exactly the native Disable path for
  the local car) only when ALL hold continuously for ORPHAN_MS:
  LAN connected, local car not scene-owned (A7C/A7D), PlayerHasVehicleControl != 0, native AI active,
  the night block sees no running scene (RUNNING == 0, QUIET >= QUIET_LIMIT) and owns no AI (ENGAGED == 0),
  the pause helper owns no AI (ACTIVE == 0). After a release it waits RETRY_MS for the asynchronous AI-off
  before it may try again (counted as 'retries').
Not live-tested. Confirm the case first with control_stuck_snapshot.py (expect ai_active 1, no scene, control 1).
"""
import struct
import cutscene_ai_adapter as ai
from cutscene_ai_adapter import Asm, EAX, ECX, EDX, EBX, ESP, EBP, ESI, EDI
import pause_ai_adapter as pause

SITE = ai.FRAME_SITE                       # E6072E, 5-byte CALL
NIGHT_FRAME = 0x2B9D000                    # installed R2 / R2-MEME night block 'frame' entry
NIGHT_DATA = 0x2B9F000
PAUSE_DATA = 0x2B85000
STOP = 0xAEB
ORPHAN_MS, RETRY_MS, GAP_MS = 6000, 10000, 500
RELEASED, RETRIES, SINCE, LAST, PENDING_E, PENDING_T, BLOCKED, CANDIDATE = range(0, 0x20, 4)
DATA_SIZE = 0x20


def call_patch(stub):
    return b'\xe8' + struct.pack('<i', stub - SITE - 5)


def make_code(base, data, night_frame=NIGHT_FRAME, night=NIGHT_DATA, pause_data=PAUSE_DATA, orphan_ms=ORPHAN_MS, *, continuity=False):
    c = Asm(base, data)
    c.emit('9c60fc')                                         # pushfd; pushad; cld (native calls below)
    ai.lan_and_local(c, 'block' if continuity else 'out')                                 # edi = E, esi = V
    c.cmpb(ESI, 0xA7C, 0); c.branch('0f85', 'block')
    c.cmpb(ESI, 0xA7D, 0); c.branch('0f85', 'block')
    c.ldg(EAX, ai.CONTROL_OBJ); c.test(EAX); c.branch('0f84', 'block')
    c.emit('80780400'); c.branch('0f84', 'block')
    c.emit('833d'); c.imm(night + ai.RUNNING); c.emit('00'); c.branch('0f85', 'block')
    c.ldg(EAX, night + ai.QUIET); c.emit('3b05'); c.imm(night + ai.QUIET_LIMIT); c.branch('0f82', 'block')
    c.emit('833d'); c.imm(night + ai.ENGAGED); c.emit('00'); c.branch('0f85', 'block')
    c.emit('833d'); c.imm(pause_data + pause.ACTIVE); c.emit('00'); c.branch('0f85', 'block')
    c.ld(EAX, EDI, 0x7C); c.test(EAX); c.branch('0f84', 'idle')
    c.ld(EAX, EAX, 0x8); c.test(EAX); c.branch('0f84', 'idle')
    c.cmpm(EAX, 0, ai.AIPLAYER_VT); c.branch('0f85', 'block')
    c.cmpb(EAX, 0x20, 0); c.branch('0f84', 'idle')            # AI off: nothing to give back
    c.inc(CANDIDATE)
    c.emit('ff15'); c.imm(ai.CTL_GETTICK_IAT); c.mov(EBX, EAX)
    if continuity:
        # Private experiment only: revalidate even a pending retry after a scene.
        from orphan_continuity_candidate import emit_window
        emit_window(c, orphan_ms)
    else:
        c.lda(EAX, PENDING_E); c.cmpr(EAX, EDI); c.branch('0f85', 'window')
        c.mov(EAX, EBX); c.emit('2b05'); c.imm(data + PENDING_T)
        c.emit('3d'); c.imm(RETRY_MS); c.branch('0f82', 'out')    # waiting for the asynchronous AI-off
        c.inc(RETRIES); c.branch('e9', 'release')
        c.label('window')
        c.mov(EAX, EBX); c.emit('2b05'); c.imm(data + LAST)
        c.emit('3d'); c.imm(GAP_MS); c.branch('0f86', 'continuous')
        c.sta(SINCE, EBX)
        c.label('continuous'); c.sta(LAST, EBX)
        c.mov(EAX, EBX); c.emit('2b05'); c.imm(data + SINCE)
        c.emit('3d'); c.imm(orphan_ms); c.branch('0f82', 'out')
    c.label('release')                                         # native DisableAIControl for the local car
    c.emit('6a006a006a00'); c.mov(ECX, EDI); c.branch('e8', ai.SET_AI)   # F29820(E,0,0,0), RET C
    c.emit('c686'); c.imm(STOP); c.data.append(0)              # == VT+368(0) = 69E2E0(0)
    c.inc(RELEASED); c.sta(PENDING_E, EDI); c.sta(PENDING_T, EBX); c.sta(SINCE, EBX)
    c.branch('e9', 'out')
    c.label('idle'); c.seti(PENDING_E, 0); c.seti(LAST, 0); c.branch('e9', 'invalidate' if continuity else 'out')
    c.label('block'); c.inc(BLOCKED); c.seti(LAST, 0)
    if continuity:
        c.label('invalidate'); c.seti(DATA_SIZE, 0)  # clear tracked car on block or idle
    c.label('out'); c.emit('619d'); c.branch('e9', night_frame)
    return c.finish()


def decode(raw):
    names = ('released', 'retries', 'since', 'last', 'pending_entity', 'pending_tick', 'blocked', 'candidate_frames')
    return dict(zip(names, struct.unpack_from('<8I', raw)))
