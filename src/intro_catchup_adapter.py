"""CLIENT candidate (Claude 16.11.2026, OFFLINE ONLY): after a race intro every frozen player continues right behind
the scene car, with its speed (user 16.11.: 'mit der selben Geschwindigkeit an der selben Stelle wie der Typ von der
Cutscene', otherwise the scene car gets a ~10 s head start, e.g. 13.4x).

Native facts (client DF9F7069 / R2-MEME / 0.7.13):
  F1A850 (thiscall E, matrix*, linear velocity*, angular velocity*, bool timedGhost, byte) builds the same teleport
  message the server sends (matrix, +40 lin vel, +50 ang vel, +60 seq [E+460], +64 ghost) and sends it to the server
  (E936F0/E933F0); the server applies it with 12E9BF0 and replicates it back (F1EA50 -> F1CDE0, 6475F0 = lin vel).
  Codex' shipped 1.51 recovery already uses F1A850 for the local car.  Vehicle V (VT 2400150): VT+38 = &V+1070
  (4x4 world matrix, row2 forward, row3 position = V+10A0).  Client players: [2888F78] +BC local, +8 count, +C0 table;
  player VT 254F020, +260 bot, +318 entity E (VT 254D220), [E+E4] = V.  Scene state from the installed night block
  (RUNNING/QUIET at 2B9F000), PlayerHasVehicleControl = [[2880A0C]+4].
Rule (each client decides only for ITS OWN car, LAN only):
  scene begins (RUNNING > 0): remember every human car's position; 'frozen' = 1. A scene with a real AnimationSequence
  uses both rules. Live 16.11. the R2 night block saw NO sequence/ANT at all (13.41 intro, 10.5): then a scene counts
  only if control was gone >= 4 s, and only the strict behind rule applies (>= 60 m behind the scene car).
  any scene frame with control != 0 -> frozen = 0 (this player could drive during the scene).
  Rule 2 for those players (13.41 mini cutscene: HOST 'nicht mitgenommen, oben gegen die Wand'): only if they end
  >= BEHIND_M away AND behind the scene car along its forward axis. A player level with or ahead of it is never moved.
  scene ended (RUNNING == 0 and QUIET >= END_QUIET), once: if frozen, the human car that moved most during the
  scene moved >= MIN_MOVE_M and this car is >= MIN_GAP_M away from it -> F1A850(E, its matrix with position minus
  forward * GAP_M * rank, its measured velocity, 0, timed ghost 1, 0). rank = 1 + other frozen humans with a lower
  player slot. Velocity = position delta over >= 250 ms (Havok velocity layout not used).
Snapback guard: RETRY_MS after our own teleport (no scene running) the car is checked once; if it is again >= MIN_MOVE_M
away from the scene car (user: GAST snapped back after server teleports) it is teleported once more, never a third time.
Not live-tested. Combine with the snapback probe on the first test.
"""
import struct
import uuid
import cutscene_ai_adapter as ai
from cutscene_ai_adapter import Asm, EAX, ECX, EDX, EBX, ESP, EBP, ESI, EDI

TELEPORT = 0xF1A850
NIGHT_DATA = 0x2B9F000
PLAYER_VT = 0x254F020
MIN_MOVE_M, MIN_GAP_M, GAP_M, END_QUIET, SAMPLE_MS = 40.0, 30.0, 8.0, 2, 250
BEHIND_M = 60.0                     # rule 2: could drive, but ended this far BEHIND the scene car (13.41 tunnel)
MAXP = 8
# data
STATE, FROZEN, SAW_SEQ, TELEPORTS, SCENES, SKIP_MOVED, SKIP_NEAR, LAST_TICK = range(0, 0x20, 4)
SLOTS, SLOT = 0x40, 0x40            # per player slot: start xyz +0, A xyz +10, A tick +1C, B xyz +20, B tick +2C, V +30
MATRIX, VEL, ZERO = SLOTS + MAXP * SLOT, SLOTS + MAXP * SLOT + 0x40, SLOTS + MAXP * SLOT + 0x50
CONST = ZERO + 0x10                 # floats: min_move^2, min_gap^2, gap, 1000.0, behind^2
MODE, SKIP_AHEAD, BEHIND_TP = CONST + 0x20, CONST + 0x24, CONST + 0x28
RETRY_ARMED, RETRY_SLOT, RETRY_TICK, RETRY_GUARD, SNAP_RETRIES = (CONST + x for x in (0x2C, 0x30, 0x34, 0x38, 0x3C))
SCENE_T, MIN_SCENE_MS = CONST + 0x40, 4000   # live 16.11.: R2 night block never sees sequences/ANT, only control loss
SAW_PAUSE = CONST + 0x44                     # live 17.11.: a pause menu also drops control; never a scene
PAUSE_DATA, PAUSE_ACTIVE = 0x2B85000, 0      # installed pause helper (pause_ai_adapter ACTIVE)
RETRY_MS = 1500                     # snapback check: one re-teleport if still >= MIN_MOVE_M from the scene car
SKIP_151 = CONST + 0x48                      # 06.12.: scene ends in 1.51 skipped (make_code skip_151)
DATA_SIZE = CONST + 0x4C
CHALLENGE = 0x28824E8                        # [[CHALLENGE]+10] = challenge data, its GUID at -0x10
CHALLENGE_151 = uuid.UUID('6f244028-7f50-4db1-b7c1-4ce150b0b77d')


def data_init():
    raw = bytearray(DATA_SIZE)
    struct.pack_into('<5f', raw, CONST, MIN_MOVE_M ** 2, MIN_GAP_M ** 2, GAP_M, 1000.0, BEHIND_M ** 2)
    return bytes(raw)


def dist2(c, a_reg, a_off, b_reg, b_off):
    """xmm0 = squared xyz distance of the two float triples (uses xmm0, xmm1)."""
    c.mem('0f10', 0, a_reg, a_off)                      # movups xmm0,[a]
    c.mem('0f10', 1, b_reg, b_off)                      # movups xmm1,[b]
    c.emit('0f5cc1')                                    # subps xmm0,xmm1
    c.emit('0f59c0')                                    # mulps xmm0,xmm0
    c.emit('0f28c8')                                    # movaps xmm1,xmm0
    c.emit('0fc6c955')                                  # shufps xmm1,xmm1,0x55 (y)
    c.emit('f30f58c1')                                  # addss xmm0,xmm1
    c.emit('0f28c8'); c.emit('0fc6c9aa')               # z
    c.emit('f30f58c1')


def scene_branch(c, night, scene, no_scene):
    """A scene is active if the night block counts one (sequence/ANT) OR PlayerHasVehicleControl == 0.
    Own control-loss detection since 17.11.: the night block's CFG_CONTROL rule ('control lost -> AI on') caused the
    13.41 train-tunnel AI takeover live and is switched off (config 15 -> 7), so RUNNING no longer counts it."""
    c.emit('833d'); c.imm(night + ai.RUNNING); c.emit('00'); c.branch('0f85', scene)
    c.ldg(EAX, ai.CONTROL_OBJ); c.test(EAX); c.branch('0f84', no_scene)
    c.emit('80780400'); c.branch('0f84', scene)
    c.branch('e9', no_scene)


def player(c, index_reg, fail):
    """index in index_reg (ebx) -> esi = V of a human player slot, edx = player; else jump fail. Uses eax."""
    c.ldg(EAX, ai.PLAYERS); c.ld(EAX, EAX, 0xC0); c.test(EAX); c.branch('0f84', fail)
    c.emit('8b1498'); c.test(EDX); c.branch('0f84', fail)              # edx = [eax+ebx*4]
    c.cmpm(EDX, 0, PLAYER_VT); c.branch('0f85', fail)
    c.cmpb(EDX, 0x260, 0); c.branch('0f85', fail)
    c.ld(EAX, EDX, 0x318); c.test(EAX); c.branch('0f84', fail)
    c.cmpm(EAX, 0, ai.ENTITY_VT); c.branch('0f85', fail)
    c.ld(ESI, EAX, 0xE4); c.test(ESI); c.branch('0f84', fail)
    c.cmpm(ESI, 0, ai.VEHICLE_VT); c.branch('0f85', fail)


def make_code(base, data, next_frame, night=NIGHT_DATA, pause_data=PAUSE_DATA, skip_151=False, spacing=None, retry_limit=None, rollback_check=None, early=False):
    """skip_151 (06.12.2026, live 14:48:56 / 14:53:24): in 1.51 the experiment's G1 already puts every car on its lane at
    the intro end; a catch-up teleport on top (plus the snapback retry) moved the car again, the game then rewound it
    to the checkpoint (reason 0) and the server's 1.51 mode left it black. With skip_151 a scene end in the 1.51
    challenge ([[28824E8]+10], GUID 6f244028) never teleports (counter SKIP_151); every other race is unchanged and a
    missing challenge fails open (old behaviour)."""
    c = Asm(base, data)
    def slot_addr():                                                 # edi = data + SLOTS + ebx*0x40
        c.mov(EDI, EBX); c.emit('c1e706'); c.emit('81c7'); c.imm(data + SLOTS)
    c.emit('9c60fc')
    ai.lan_and_local(c, 'out')                                       # edi = local E, esi = local V
    c.ldg(EAX, ai.PLAYERS); c.ld(EAX, EAX, 0x8); c.emit('83f808'); c.emit('7605'); c.movi(EAX, MAXP)
    c.mov(EBP, EAX)                                                  # ebp = player count (<= 8)
    c.emit('ff15'); c.imm(ai.CTL_GETTICK_IAT); c.sta(LAST_TICK, EAX)
    # ---- velocity samples for every human car (A = newest >= 250 ms old window, B = previous) ----
    c.xor(EBX)
    c.label('sample')
    c.cmpr(EBX, EBP); c.branch('0f83', 'sampled')
    player(c, EBX, 'sample_next')
    slot_addr()
    c.ld(EAX, EDI, 0x30); c.cmpr(EAX, ESI); c.branch('0f84', 'same_car')
    c.st(EDI, 0x30, ESI); c.lda(EAX, LAST_TICK); c.st(EDI, 0x1C, EAX); c.st(EDI, 0x2C, EAX)   # new car: reset window
    c.mem('0f10', 0, ESI, 0x10A0); c.mem('0f11', 0, EDI, 0x10); c.mem('0f11', 0, EDI, 0x20)
    c.branch('e9', 'sample_next')
    c.label('same_car')
    c.lda(EAX, LAST_TICK); c.emit('2b471c'); c.emit('3d'); c.imm(SAMPLE_MS); c.branch('0f82', 'sample_next')
    c.mem('0f10', 0, EDI, 0x10); c.mem('0f11', 0, EDI, 0x20); c.ld(EAX, EDI, 0x1C); c.st(EDI, 0x2C, EAX)   # B = A
    c.mem('0f10', 0, ESI, 0x10A0); c.mem('0f11', 0, EDI, 0x10); c.lda(EAX, LAST_TICK); c.st(EDI, 0x1C, EAX)
    c.label('sample_next'); c.emit('43'); c.branch('e9', 'sample')
    c.label('sampled')
    ai.lan_and_local(c, 'out')                                       # restore edi = E, esi = V
    # ---- snapback check: RETRY_MS after our teleport, once ----
    c.cmpi(RETRY_ARMED, 1); c.branch('0f85', 'sm')
    scene_branch(c, night, 'sm', 'retry_go')                         # wait while a scene / input lock lasts
    c.label('retry_go')
    c.lda(EAX, LAST_TICK); c.emit('2b05'); c.imm(data + RETRY_TICK)
    if rollback_check is None:
        c.emit('3d'); c.imm(RETRY_MS)
    else:
        c.branch('e8', rollback_check)  # same length, CF means defer or cancel
    c.branch('0f82', 'sm')
    c.seti(RETRY_ARMED, 0)
    c.emit('57'); c.emit('56'); c.lda(EBX, RETRY_SLOT); c.emit('53'); c.emit('6a00')   # same stack layout as the scan
    player(c, EBX, 'retry_none')                                     # esi = scene car V
    c.ld(EAX, ESP, 8); dist2(c, ESI, 0x10A0, EAX, 0x10A0)
    c.emit('0f2f05'); c.imm(data + CONST if retry_limit is None else retry_limit); c.branch('0f82', 'retry_none')        # stayed with the scene car
    c.inc(SNAP_RETRIES); c.seti(RETRY_GUARD, 1); c.branch('e9', 'rule_ok')
    c.label('retry_none'); c.emit('83c410')
    c.label('sm')
    ai.lan_and_local(c, 'out')
    # ---- scene state machine ----
    scene_branch(c, night, 'scene_now', 'no_scene')
    c.label('scene_now')
    c.cmpi(STATE, 1); c.branch('0f84', 'in_scene')
    c.seti(STATE, 1); c.seti(FROZEN, 1); c.seti(SAW_SEQ, 0); c.seti(SAW_PAUSE, 0); c.inc(SCENES)
    c.lda(EAX, LAST_TICK); c.sta(SCENE_T, EAX)
    c.xor(EBX)                                                       # remember start positions
    c.label('start_pos')
    c.cmpr(EBX, EBP); c.branch('0f83', 'in_scene')
    c.emit('56'); player(c, EBX, 'start_skip'); slot_addr(); c.mem('0f10', 0, ESI, 0x10A0); c.mem('0f11', 0, EDI, 0)
    c.label('start_skip'); c.emit('5e43'); c.branch('e9', 'start_pos')
    c.label('in_scene')
    c.emit('833d'); c.imm(pause_data + PAUSE_ACTIVE); c.emit('00'); c.branch('0f84', 'no_pause')
    c.seti(SAW_PAUSE, 1)                                             # pause menu was open in this phase
    c.label('no_pause')
    c.emit('833d'); c.imm(night + ai.CUR_N); c.emit('00'); c.branch('0f84', 'no_seq')
    c.seti(SAW_SEQ, 1)                                               # a real AnimationSequence ran
    c.label('no_seq')
    ai.lan_and_local(c, 'out')
    c.ldg(EAX, ai.CONTROL_OBJ); c.test(EAX); c.branch('0f84', 'out')
    c.emit('80780400'); c.branch('0f84', 'out')
    c.seti(FROZEN, 0); c.branch('e9', 'out')                         # could drive during the scene
    c.label('no_scene')
    c.cmpi(STATE, 1); c.branch('0f85', 'out')
    c.ldg(EAX, night + ai.QUIET); c.emit('83f8'); c.data.append(END_QUIET); c.branch('0f82', 'out')
    c.seti(STATE, 0)
    c.lda(EAX, FROZEN); c.emit('83f001'); c.sta(MODE, EAX)          # MODE 0 = frozen rule, 1 = behind rule
    c.cmpi(SAW_PAUSE, 1); c.branch('0f84', 'out')                    # pause phases never teleport
    if skip_151:                                                     # 06.12.: 1.51 scene ends belong to G1
        c.ldg(EAX, CHALLENGE); c.emit('85c0'); c.branch('0f84', 'not_151')
        c.emit('8b401085c0'); c.branch('0f84', 'not_151')
        for i, word in enumerate(struct.unpack('<4I', CHALLENGE_151.bytes_le)):
            c.emit('8178' + bytes([0xF0 + 4 * i]).hex()); c.imm(word); c.branch('0f85', 'not_151')
        c.inc(SKIP_151); c.branch('e9', 'out')
        c.label('not_151')
    c.cmpi(SAW_SEQ, 1); c.branch('0f84', 'scene_ok')
    # No sequence seen (live 16.11.: also true for real intros). Count it only if control was gone >= 4 s,
    # and then only with the strict behind rule (>= 60 m behind the scene car). Short wrecks/countdowns: never.
    c.lda(EAX, LAST_TICK); c.emit('2b05'); c.imm(data + SCENE_T); c.emit('3d'); c.imm(MIN_SCENE_MS); c.branch('0f82', 'out')
    c.seti(MODE, 1)
    c.label('scene_ok')
    c.cmpb(ESI, 0xA7C, 0); c.branch('0f85', 'out'); c.cmpb(ESI, 0xA7D, 0); c.branch('0f85', 'out')
    # ---- find the scene car: max displacement among the other humans ----
    c.emit('57'); c.mov(EAX, ESI); c.emit('50')                     # [esp] = local V, [esp+4] = local E
    c.emit('6aff'); c.emit('6a00')                                   # [esp] = best d2 (float 0), [esp+4] = best index -1
    c.xor(EBX)
    c.label('scan')
    c.cmpr(EBX, EBP); c.branch('0f83', 'scanned')
    player(c, EBX, 'scan_next')
    c.ld(EAX, ESP, 8); c.cmpr(ESI, EAX); c.branch('0f84', 'scan_next')            # local car
    slot_addr(); dist2(c, ESI, 0x10A0, EDI, 0)                                    # moved during scene
    c.emit('0f2f0424'); c.branch('0f86', 'scan_next')                             # comiss xmm0,[esp]; jbe
    c.emit('f30f110424'); c.emit('895c2404')
    c.label('scan_next'); c.emit('43'); c.branch('e9', 'scan')
    c.label('scanned')
    c.emit('f30f100424'); c.emit('0f2f05'); c.imm(data + CONST); c.branch('0f82', 'too_small')   # best < min_move^2
    c.ld(EBX, ESP, 4); player(c, EBX, 'too_small')                                 # esi = scene car V
    c.ld(EAX, ESP, 8); dist2(c, ESI, 0x10A0, EAX, 0x10A0)
    c.emit('0f2f05'); c.imm(data + CONST + 4); c.branch('0f82', 'too_near')
    c.cmpi(MODE, 1); c.branch('0f85', 'rule_ok')
    c.emit('0f2f05'); c.imm(data + CONST + 16); c.branch('0f82', 'too_near')    # behind rule: >= 60 m away
    c.ld(EAX, ESP, 8); c.mem('0f10', 0, EAX, 0x10A0); c.mem('0f10', 1, ESI, 0x10A0); c.emit('0f5cc1')   # local - scene
    c.mem('0f10', 1, ESI, 0x1090); c.emit('0f59c1')                                 # * scene forward
    c.emit('0f28c8'); c.emit('0fc6c955'); c.emit('f30f58c1'); c.emit('0f28c8'); c.emit('0fc6c9aa'); c.emit('f30f58c1')
    c.emit('0f2f05'); c.imm(data + ZERO); c.branch('0f83', 'ahead')                  # >= 0: level or ahead -> never
    c.inc(BEHIND_TP)
    c.label('rule_ok')
    # rank = 1 + other humans (not scene car, not local) with a lower slot than the local player
    c.ldg(EAX, ai.PLAYERS); c.ld(EAX, EAX, 0xBC); c.mov(EDX, EAX)                  # edx = local player
    c.emit('6a01')                                                                 # [esp] = rank
    c.xor(ECX)
    c.label('rank')
    c.cmpr(ECX, EBP); c.branch('0f83', 'ranked')
    c.ldg(EAX, ai.PLAYERS); c.ld(EAX, EAX, 0xC0); c.emit('8b0488'); c.cmpr(EAX, EDX); c.branch('0f84', 'ranked')
    c.cmpr(ECX, EBX); c.branch('0f84', 'rank_next')
    c.test(EAX); c.branch('0f84', 'rank_next'); c.cmpm(EAX, 0, PLAYER_VT); c.branch('0f85', 'rank_next')
    c.cmpb(EAX, 0x260, 0); c.branch('0f85', 'rank_next'); c.emit('ff0424')
    c.label('rank_next'); c.emit('41'); c.branch('e9', 'rank')
    c.label('ranked')
    # matrix = scene car matrix; position -= forward * gap * rank
    for off in range(0, 64, 16): c.mem('0f10', 0, ESI, 0x1070 + off); c.emit('0f1105'); c.imm(data + MATRIX + off)
    c.emit('f30f2a0424'); c.emit('f30f5905'); c.imm(data + CONST + 8)           # xmm0 = rank*gap
    c.emit('0fc6c000'); c.emit('0f100d'); c.imm(data + MATRIX + 0x20)           # xmm1 = forward
    c.emit('0f59c8'); c.emit('0f1015'); c.imm(data + MATRIX + 0x30)             # xmm2 = position
    c.emit('0f5cd1'); c.emit('0f1115'); c.imm(data + MATRIX + 0x30)
    c.emit('c705'); c.imm(data + MATRIX + 0x3C); c.data += struct.pack('<f', 1.0)
    if spacing is not None:  # offline candidate, no change to default code or data
        c.branch('e8', spacing)
        c.test(EAX); c.branch('0f85', 'free_space')
        c.emit('83c404'); c.seti(RETRY_GUARD, 0); c.branch('e9', 'scan_done')
        c.label('free_space')
    # velocity = (A - B) * 1000 / (tA - tB), w = 0
    slot_addr()
    c.ld(EAX, EDI, 0x1C); c.emit('2b472c'); c.test(EAX); c.branch('0f84', 'zero_vel')
    c.emit('f30f2ac8'); c.emit('f30f1005'); c.imm(data + CONST + 12); c.emit('f30f5ec1')   # xmm0 = 1000/dt
    c.emit('0fc6c000'); c.mem('0f10', 1, EDI, 0x10); c.mem('0f10', 2, EDI, 0x20); c.emit('0f5cca'); c.emit('0f59c8')
    c.emit('0f110d'); c.imm(data + VEL); c.seti(VEL + 12, 0); c.branch('e9', 'call_tp')
    c.label('zero_vel'); c.seti(VEL, 0); c.seti(VEL + 4, 0); c.seti(VEL + 8, 0); c.seti(VEL + 12, 0)
    c.label('call_tp')
    c.emit('83c404')                                                               # drop rank
    c.emit('6a006a01'); c.emit('68'); c.imm(data + ZERO); c.emit('68'); c.imm(data + VEL); c.emit('68'); c.imm(data + MATRIX)
    c.ld(ECX, ESP, 0x20); c.branch('e8', TELEPORT)                                 # ecx = local E (5 args + d2/idx/V)
    c.inc(TELEPORTS)
    c.cmpi(RETRY_GUARD, 1); c.branch('0f84', 'no_arm')
    if rollback_check is not None:
        c.ld(EAX, ESP, 8)
        c.sta(DATA_SIZE + 4, EAX)  # local V
        c.sta(DATA_SIZE + 8, ESI)  # scene V
        if early:
            c.seti(DATA_SIZE + 12, 0)
    c.seti(RETRY_ARMED, 1); c.sta(RETRY_SLOT, EBX); c.lda(EAX, LAST_TICK); c.sta(RETRY_TICK, EAX)
    c.branch('e9', 'scan_done')
    c.label('no_arm'); c.seti(RETRY_GUARD, 0); c.branch('e9', 'scan_done')
    c.label('ahead'); c.inc(SKIP_AHEAD); c.branch('e9', 'scan_done')
    c.label('too_near'); c.inc(SKIP_NEAR); c.branch('e9', 'scan_done')
    c.label('too_small'); c.inc(SKIP_MOVED)
    c.label('scan_done'); c.emit('83c410')
    c.label('out'); c.emit('619d'); c.branch('e9', next_frame)
    return c.finish()


def decode(raw):
    names = ('state', 'frozen', 'saw_sequence', 'teleports', 'scenes', 'skip_not_moved', 'skip_near', 'last_tick')
    d = dict(zip(names, struct.unpack_from('<8I', raw)))
    if len(raw) >= DATA_SIZE: d.update(skip_ahead=struct.unpack_from('<I', raw, SKIP_AHEAD)[0], behind_teleports=struct.unpack_from('<I', raw, BEHIND_TP)[0],
                                        snapback_retries=struct.unpack_from('<I', raw, SNAP_RETRIES)[0],
                                        skip_151=struct.unpack_from('<I', raw, SKIP_151)[0])
    return d
