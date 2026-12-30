"""CLIENT candidate '7' (Claude 26.11.2026, OFFLINE ONLY, Experiment-only, not live-tested; wired in experiment_switches
since 27.11., this file holds the v2 = "Nachbesserung 27.11." since the 0.7.15 rebuild of 27.11. abends, formerly
tunnel1341_catchup_v2_candidate.py):
13.41 tunnel catch-up for the shipped intro_catchup WITH and WITHOUT fix M, per player.

Problem (ALTFEHLER-2026-11-26.md 13.41, [C][Emu]):
  intro_catchup (.handbk+800, 0.7.14 56dfa7c9 and Experiment 41745363, data .handbkd+200 = 2BA3200) treats the
  minimap-manager byte [[2880A0C]+4] == 0 as 'scene'. In the 13.41 subway the level hides the minimap
  (HideWidget(10), forced_hidden = 1), natively the byte drops to 0 and intro_catchup sees a 'scene' from the FIRST
  entry to the FIRST exit (UnhideAll) of any human; the follower is evaluated when the leader leaves.
  Fix M (901608, Experiment letter M) keeps that byte 1 (30 fps clamp gone) -> intro_catchup never sees the tunnel.

Part 1 - the true value next to M ([C], both builds, same bytes):
  * 901617 (10 bytes 'mov edx,[esp+0C]; mov ecx,[2880A0C]') is the common tail of the minimap path of the HUD setter
    9015E0: reached only for widget 10 (9015FF 'cmp eax,0A; jne 901627'), after the native block (0.7.14), the fixed
    block (0.7.14 + M) and BOTH Experiment M copies (.expsw+1040/+1060 end in 'jmp 901617'). ESI = widget entry
    {+0 forced_hidden, +1 requested_visible}. Patch: 'jmp S1' + 5 nop. S1 stores FORCED = [esi], REQ = [esi+1]
    (own data .t41cud, no game state), then the two original instructions, 'jmp 901621'. EFLAGS and every register
    as native. So the 'real' visibility (requested && !forced) is carried next to M in an own field, whatever M does.
  * intro_catchup reads the byte at exactly three places, each 'mov eax,[2880A0C]' (8B 05 0C 0A 88 02) followed by
    'test eax,eax': .handbk+A59 (snapback wait), +BFA (scene state machine), +DAF (frozen check), i.e. 2BA1A59,
    2BA1BFA, 2BA1DAF in 0.7.14 and in the Experiment (intro code byte-identical to intro.make_code(2BA1800, 2BA3200,
    2BA1000)). Each becomes 'call S2; nop' (6 bytes). S2 returns EAX = the real pointer, or a substitute object
    (.t41cud+40 with +4 = 0 'scene', .t41cud+48 with +4 = 1 'no scene'); every other register, EFLAGS, XMM0/XMM1
    and the stack are unchanged. intro_catchup and M stay byte-identical.
  * S2 answers with a substitute ONLY in LAN story challenge 13.41 (ea240523-..., [28824E8] VT 247A8A8, [+10]-16,
    same test as rival_leash_1341) and only while FORCED = 1 and REQ = 1 (level-hidden minimap, NOT a HUD-state hide
    of a cutscene/QTE: those keep the real byte). Outside 13.41, with THERUN_FIX_OFF containing '7', and outside
    the tunnel S2 returns exactly [2880A0C] (= native intro_catchup).

Part 2 - per player ('wer noch draussen ist, wenn der Erste einfaehrt, wird nachgeholt; wer schon drin ist, nicht'):
  The tunnel phase starts on every client with the first HideWidget(10) (first entry of any human, NetworkedClient).
  At that frame S2 finds the LEADER (review fixes 26.11. nachts): of the humans that drive forward (>= 2 m/s, velocity
  along their own nose; velocity = intro_catchup's own samples, read only) the one with no other human ahead along
  his travel direction, of several the fastest. The own car is OUT if it is not the leader, >= 60 m away from him AND
  behind him along HIS travel direction (never the follower's orientation), else IN ('schon drin').
    IN : 'no scene' for the whole phase (also without M, where the real byte is 0) -> never moved.
    OUT: 'no scene' as well (intro_catchup never evaluates the tunnel); after CATCH_MS = 4.5 s S2 itself re-checks
         (same leader car, >= 60 m, behind along his progress; waits while an intro_catchup scene runs, drops if
         intro_catchup teleported meanwhile) and calls F1A850 for the own car: (leader - his direction * 8 m * rank),
         his rotation (turned if he faces against it), velocity = his speed along that direction in [0, 90 m/s]
         (implausible: own speed, at most 90). One snapback re-check 1.5 s later, never a third teleport.
  The phase ends with the next 9015E0(10) that has forced_hidden 0 (UnhideAll at the first exit), or when the
  challenge is no longer 13.41.
  Nachbesserung 27.11. (offline): (a) the LEADER is the human nearest to the entry trigger b94ee9d7 (2268.9, 40, 661.5,
  level data) at the phase start, i.e. the one who entered first (LEADBY 1); the speed rule above is only the fallback
  when no human is within ENTRY_R = 100 m of it (LEADBY 2). (b) An UnhideAll while the own catch-up is pending (OUT,
  not released) does not end the phase; it is kept until the release, at most HOLD_MS = 12 s after its start (HOLDS,
  HOLD_OUT). Leaving 13.41 still ends it at once; IN cars and code 9 end the phase at every UnhideAll as before.
  An own car that was IN or teleported in this 13.41 run (PASSED) stays IN in every later phase. THERUN_FIX_OFF '9' (sub-code, proposal) keeps Part 1 only: 'scene' for the whole
  phase = native timing (first entry .. first exit) with M on and off.
  Level coordinates: only the entry trigger centre for the leader (Nachbesserung 27.11.); nothing else.

Part 3 - retry (29.11., OFFLINE ONLY, TUNNEL-1341-RETRY-MERGE-2026-11-29.md): the R of tunnel1341_retry_candidate (27.11.
  abends, REVIEW-2026-11-27-ABEND.md G3 / A2.5) is the subroutine retry_check of S2 (option 1 of
  TUNNEL-1341-RETRY-2026-11-27.md): no new site, no new section, same codes. S2 calls it right after its 13.41 GUID test;
  its gate_miss resets once when 13.41 is left. A retry (JUMP: every tracked human jumped within 10 s, the own jump not a
  teleport of 7 / intro_catchup) or a new challenge instance (EPOCH) resets PHASE/CLASS/RELEASED/HELD/TRIES/PASSED, so
  the next entry is a fresh phase (stale level hide: masked 'no scene' until the next real entry). An unexplained own
  jump while the own catch-up is pending moves the release by 10 s (no teleport back into the tunnel). Fields at
  .t41cud+400 (DATA_SIZE 0x600), INIT_OFFSET 0xD00 -> 0x1400. Code 7 = the original path (R never runs), code 9 = v2
  Part 1 (R off as well).
  B1 (REVIEW-2026-11-29.md, 27edae25): a double crash reset (> 100 m) or the partner's catch-up plus an own reset within
  10 s counted as a retry and reset PASSED (second catch-up in one run). Since then only a RESTART jump counts for the
  retry (>= RETRY_M = 1 km + V_MAX * dt, or onto the level start CP0 9093197a within START_R = 150 m); the 100 m jump
  only moves the own release (SUSPENDS).
  N1 (REVIEW-2026-11-29.md, Nachtrag 4330d7c0; REVIEW-NACHARBEIT-2026-11-29.md): the CP0 landing was tested only after
  the jump exceeded JUMP_M + V_MAX * dt, so >= 5 s without an intro_catchup frame hid a retry 520 m from CP0. Now a
  landing within START_R of CP0 counts for every jump > JUMP_M (100 m flat, no dt); the 1 km + V_MAX * dt branch,
  OWN_JUMPS and SUSPENDS are unchanged. Same data, same INIT_OFFSET 0x1400 (S2 grows by 0x36 bytes and ends at
  0x139D), so .t41cu stays 0x1482 and .t41cud 0x600.

Part 4 - 02.12. (OFFLINE ONLY, TUNNEL-1341-ZUGSZENE-2026-12-02.md), same codes, sites and sections:
  (L) Landing: F1A850 goes over the server; live 18:29:10 the own teleport (757.6 m) arrived after the observation that
  followed the TELEPORTS change, counted as an unexplained own jump (own_jumps 4, suspends 2) and moved the 1.5-s
  snapback check to 10 s. Now a teleport of 7 / intro_catchup stays 'explained' until the first own jump after it (its
  landing, LANDS) or LAND_MS.
  (W) Snapback watch: after the FIRST own teleport (TRIES 1) for WATCH_MS, an unexplained own jump that lands within
  JUMP_M of the place the car was teleported from (TP_POS; a scene end or the server restoring the old pose), not on
  CP0, re-opens the catch-up once (SNAPS, RELEASED 0, re-check RETRY_MS later; released or not). S2's rules decide
  (>= 60 m behind the leader along his progress, every wait as before); never a third teleport, never backwards. Other
  jumps (crash resets elsewhere, restarts) keep the old path. The phase end (UnhideAll after the release) ends the watch.
  S2 ends at 0x1525: INIT_OFFSET 0x1400 -> 0x1600, .t41cu 0x1482 -> 0x1682 (still within its 0x2000 span), .t41cud
  stays 0x600 (new fields +560..+57F, zero at start).

Part 5 - 03.12. 'One Last Shot' (OFFLINE ONLY, OLS-TEIL5-2026-12-03.md; cause and rules: ONE-LAST-SHOT-1341-2026-12-02.md),
  same codes, sites and sections: the candidate ols1341_catchup_adapter (S3, own sections, superseded) as the subroutine
  ols_check of S2 (_ols), called right after retry_check, acting only from 2BA1BFA. SM_13_41_NIS_ONELASTSHOT carries only
  start-grid #2 (human 1) to the portal; a follower in the pause menu is not caught up by intro_catchup (SAW_PAUSE), only
  by 7 in the tunnel. Part 5: 1 s after that scene (a 4-12 s HUD hide before any tunnel phase of the run) a human >= 60 m
  behind the leader (nearest to the entry, <= 350 m from the NIS locator dc9aca90) is put 8 m * rank behind him, once
  per run, not if intro_catchup teleported meanwhile; landing check 1.5 s later -> PASSED (7: IN), back at the old place
  -> 7 stays armed. Details: _ols.
  MODE (.t41cud+658) from the ONE constant OLS_MODE: OLS_OBSERVE (preset since 03.12.: count only, 7 / intro_catchup
  behave as in 4a1c4a6f register for register, test_tunnel1341_ols_part5.ObserveIsRegisterEqual), OLS_ON (teleport; to
  switch on in a build set OLS_MODE = OLS_ON, or write 1 to .t41cud+658 in RAM), OLS_OFF (nothing, counts OFF only).
  Codes 7 and 9 switch Part 5 off as well. Own fields .t41cud +600..+6FF (decode_ols, ols_layout_ok); +000..+5FF stay
  the 4a1c4a6f layout. S2 ends at 0x1E1E: INIT_OFFSET 0x1600 -> 0x1F00, .t41cu 0x1682 -> 0x1F82 (CODE_SPAN 0x2000, so
  .t41cud stays at code + 0x2000), .t41cud 0x600 -> 0x700 (same page, .gunlk does not move).

Part 6 - 05.12. 'no catch-up after One Last Shot' (OFFLINE ONLY, MISSION-1341-ZUG-SIEG-2026-12-05.md), same codes, sites and
  sections. Live 05.12. 14:09:03 intro_catchup moved the GAST to the HOST at the end of One Last Shot (5.8-s HUD hide,
  behind rule); the user wants only the jump down into the train passage (7 in the tunnel). At the end edge of a HUD
  hide that Part 5 sees (REQ 0 -> 1, OLS_MIN_HIDE_MS..OLS_MAX_HIDE_MS, no tunnel phase in this run yet), independent of
  Part 5's once-per-run state (live: the 11.2-s race intro already used it on the GAST, OLS then counted AGAIN), _block
  takes the human nearest to the NIS locator dc9aca90 (BEST); within OLS_R and intro_catchup in a scene (STATE 1) it
  sets intro_catchup's SAW_PAUSE (.handbkd+200 + CONST+44) = 1: intro_catchup ends that scene as a pause phase (state
  0, no teleport, its own rule since 17.11.); every later scene starts with SAW_PAUSE 0 as before. BLOCKS / FAR (race
  intro at CP0, 4.6 km) / IDLE (intro_catchup not in a scene). It runs inside ols_check before Part 5's decision (code 7
  and 9 off, Part 5 MODE OFF off as well); 7's tunnel catch-up is untouched. Note: Part 5 MODE ON would now catch up at
  the scene end itself (IC_DONE no longer happens), which the user does not want: keep OBSERVE.
  Own fields .t41cud +700..+73F (decode_block, block_layout_ok), B_MODE (+700) = BLOCK_MODE (preset ON; write 0 in RAM
  to switch Part 6 off). S2 grows: INIT_OFFSET 0x1F00 -> 0x1F70, .t41cu 0x1F82 -> 0x1FF2 (CODE_SPAN 0x2000 kept), .t41cud
  0x700 -> 0x740 (same page).

Own switch routine copy (fix_switches.init_code, digits 7 = bit 1, 9 = bit 2, own flags word, ready_last), so the
candidate does not depend on the Experiment's .expsw flags word. Nothing here installs, starts or writes anything
outside the returned bytes.
"""
import re
import struct
import uuid

import cutscene_ai_adapter as ai
import fix_switches as fs
import intro_catchup_adapter as intro
from cutscene_ai_adapter import Asm, EAX, ECX, EDX, EBX, ESP, EBP, ESI, EDI
from patch_cutscene_ai import append_sections
from pe_image_readonly import PE32

CODE_SECTION, DATA_SECTION = b'.t41cu', b'.t41cud'
# HUD setter 9015E0, minimap path tail (both builds, native in 0.7.14 and Experiment)
SITE = 0x901617
SITE_BYTES = bytes.fromhex('8b54240c' '8b0d0c0a8802')            # mov edx,[esp+0C]; mov ecx,[2880A0C]
RESUME = 0x901621
ANCHORS = (
    (0x9015F6, bytes.fromhex('8d34d1' '8a4d0c' '884e01' '83f80a7523')),   # lea esi,[ecx+edx*8]; mov cl,[ebp+C]; mov [esi+1],cl; cmp eax,0A; jne 901627
    (0x901621, bytes.fromhex('52e89947eeff')),                          # push edx; call 7E5DC0
    (0x7E5DC0, bytes.fromhex('8a442404884104')),                        # setter: mov al,[esp+4]; mov [ecx+4],al
    (0x9016AE, bytes.fromhex('c60201')),                                # HideWidget: forced_hidden = 1
    (0x9016D5, bytes.fromhex('c60000')),                                # UnhideAll: forced_hidden = 0
)
M_BLOCK, M_BLOCK_END = 0x901604, 0x901617                             # letter M block, ends where SITE begins
# intro_catchup (shipped in 0.7.14 and the Experiment)
HANDBK, HANDBKD = 0x2BA3000 - 0x2000, 0x2BA3000                     # .handbk 2BA1000, .handbkd 2BA3000
INTRO_CODE, INTRO_DATA = HANDBK + 0x800, HANDBKD + 0x200             # build_handback_package INTRO_OFFSET / INTRO_DATA
INTRO_READ = bytes.fromhex('8b050c0a8802')                           # mov eax,[2880A0C]
INTRO_SITES = (0x2BA1A59, 0x2BA1BFA, 0x2BA1DAF)                       # snapback wait, state machine, frozen check
MINIMAP = ai.CONTROL_OBJ
CHALLENGE, CHALLENGE_VT = 0x28824E8, 0x247A8A8
GUID_1341 = uuid.UUID('ea240523-7973-41a8-a760-78d8ee0da69e')
GETTICK_IAT = ai.CTL_GETTICK_IAT                                     # KERNEL32!GetTickCount (checked by name in the test)
CATCH_MS = 4500                                                      # > intro MIN_SCENE_MS (4000)
RETRY_MS = intro.RETRY_MS                                            # 1.5 s snapback check (as intro_catchup)
BEHIND_M = intro.BEHIND_M                                            # 60 m, intro_catchup's behind rule
GAP_M = intro.GAP_M                                                  # 8 m per rank behind the leader
V_MIN, V_MAX = 2.0, 90.0                                             # m/s: 'moving' / fixed upper bound (324 km/h)
# Nachbesserung 27.11. (a): the entry trigger b94ee9d7 (SimpleAreaTrigger, HideWidget(10), box 120 x 30 x 3, RunOnce
# False, ATPlayers), sm_13_41/layer18_sm_13_41_hud.xml Transform.trans. The human nearest to it when the first
# HideWidget(10) arrives is the one who entered first. ENTRY_R: box half diagonal (62 m) + a late HideWidget (<= 30 m).
ENTRY_1341 = (2268.868, 40.0, 661.5133)
ENTRY_R = 100.0
# Nachbesserung 27.11. (b): an UnhideAll while the own catch-up is pending (OUT, not released) keeps the phase, for at
# most HOLD_MS after its start (third UnhideAll 0x4109abde of 705f6af1 OnStreamedIn via 62f449b2, ~420 m before the entry)
HOLD_MS = 12000                                                      # >= CATCH_MS + RETRY_MS + 6 s of waits
LEAD_NONE, LEAD_ENTRY, LEAD_SPEED = 0, 1, 2                          # LEADBY: no leader / entry order / speed fallback
CODE_OFF, SUB_CODE = '7', '9'
BITS = {CODE_OFF: 1, SUB_CODE: 2}
S1_OFFSET, S2_OFFSET, INIT_OFFSET = 0x000, 0x040, 0x1F70           # 05.12. Part 6 (v2: 0xD00; 27edae25: 0x1300; B1: 0x1400; 02.12.: 0x1600; 03.12.: 0x1F00)
# 02.12. (TUNNEL-1341-ZUGSZENE-2026-12-02.md): landing of the own teleports, snapback watch after the first own teleport
LAND_MS = 2000                       # a 7 / intro_catchup teleport counts as 'explained' until its landing, at most 2 s
WATCH_MS = 20000                     # after the first own teleport: a return to the old place (within JUMP_M) -> re-check
# Retry (merged 29.11. from tunnel1341_retry_candidate, TUNNEL-1341-RETRY-2026-11-27.md option 1)
JUMP_M = 100.0                       # m: a jump at all (own release delay SUSPENDS); more than a frame of driving
# 29.11. B1 (REVIEW-2026-11-29.md): a jump counts for the RETRY only if it is a restart: >= RETRY_M (+ V_MAX * dt) or it
# lands within START_R of the level start CP0 9093197a (TeleportEntityData, layer0_sm_13_41_checkpoints.xml; 4585 m
# from the entry trigger, the finish trigger 69588854 is 520 m from it). Crash / road resets and catch-up teleports near
# the tunnel are shorter and land elsewhere.
RETRY_M = 1000.0
START_1341 = (-1812.726, 44.6754, -1428.191)
START_R = 150.0
DT_CAP_MS = 30000                    # blind time counted at most 30 s (allowance <= 2.8 km; 13.41 start <-> tunnel 4.5 km)
JUMP_WIN_MS = 10000                  # all humans must have jumped within 10 s (replication lag after the restart)
WHY_JUMP, WHY_EPOCH, WHY_GATE = 1, 2, 4
# data .t41cud (offsets +00..+40, +90 and +1C0 unchanged since the first report)
FORCED, REQ = 0x00, 0x01                                             # bytes, latest 9015E0(10)
UPDATES, CALLS, ZERO_N, ONE_N, PHASES, OUT_N, IN_N, RELEASES = range(0x04, 0x24, 4)
PHASE, CLASS, T0, RELEASED, RESULT, OWNV, GATE_MISS, OFF_N = range(0x24, 0x44, 4)
ZERO_OBJ, ONE_OBJ = 0x48, 0x50                                       # fake minimap objects: +4 = 0 / 1
PT0, HOLDS, HELD, LEADBY, ENTRYD, HOLD_OUT = range(0x58, 0x70, 4)    # Nachbesserung 27.11. (ENTRYD: float, metres)
PASSED = 0x70                                                        # own car IN or teleported in this 13.41 run
BEHIND2, ZEROF, CATCH = 0x80, 0x84, 0x88
POS0 = 0x90                                                          # own position at the phase start
TELEPORTS, ABORTS, SKIPS, RETRIES, CLAMPS = range(0xA4, 0xB8, 4)     # own catch-up results
LEAD, LEADV, OWN_IDX, WAIT, TRIES, TP0, RANK, SPEED = range(0xB8, 0xD8, 4)
OWNE, BESTS, NUM = 0xD8, 0xDC, 0xE0
VMIN, VMAX, GAPF, K1000, ONEF = range(0xE4, 0xF8, 4)                 # float constants
ENTRY_R2F, HOLD_MSD = 0xF8, 0xFC                                     # float ENTRY_R ** 2, dword HOLD_MS
DIR, DNOW, VELOUT, ZEROV, SIGN = range(0x100, 0x150, 0x10)           # leader direction (phase start / release)
MATRIX = 0x150                                                       # 4x4 teleport matrix (to 0x190)
ENTRY_POS, BESTD = 0x190, 0x1A0                                      # entry trigger centre (16 bytes), nearest d^2
HV, SPD = 0x200, 0x220                                               # per player index (<= 8): V or 0, speed
POS, FWD, VEL = 0x240, 0x2C0, 0x340                                  # per player index: 16 bytes each
# 29.11. retry fields (R of tunnel1341_retry_candidate): .t41cud + RETRY_BASE + the offsets of its .t41rtd. The slots
# free in the merge (+460 standalone OFF_N, +478/+47C, +540.. standalone entry copy) hold the B1 fields since 29.11.
RETRY_BASE = 0x400
R_CALLS, TRACKS, RESETS, RS_JUMP, RS_EPOCH, RS_GATE, WHY, OWN_JUMPS = range(RETRY_BASE + 0x00, RETRY_BASE + 0x20, 4)
SUSPENDS, RESPAWNS, INGATE, LCTRL, LCHAL, LTICK, LTP, LITP = range(RETRY_BASE + 0x20, RETRY_BASE + 0x40, 4)
NOW, R_OWNV, OWNSLOT, R_NUM, ALLOW2, EXPL, JUMPF, VMS = range(RETRY_BASE + 0x40, RETRY_BASE + 0x60, 4)
RETRYF = RETRY_BASE + 0x60                                           # B1: float RETRY_M
OWN_D2, ARM_UPD, REARM, REARMS, NEAR, FAR2, FAR_JUMPS = range(RETRY_BASE + 0x64, RETRY_BASE + 0x80, 4)   # B1: +478/+47C
JT, R_HV, R_POS = RETRY_BASE + 0x80, RETRY_BASE + 0xA0, RETRY_BASE + 0xC0   # per player index < 8: last RESTART jump tick
START_POS, START_R2F = RETRY_BASE + 0x140, RETRY_BASE + 0x150        # B1: CP0 (16 bytes), float START_R ** 2
# 02.12.: own position before the first own teleport (16 bytes); landing tick (0 none), watch tick (0 none), counters.
# All zero at start, so +400..+5FF stays the standalone .t41rtd image outside its B1 slots (RetryPatch).
TP_POS = RETRY_BASE + 0x160
LAND_T, WATCH_T, SNAPS, LANDS = range(RETRY_BASE + 0x170, RETRY_BASE + 0x180, 4)
# 03.12. Part 5 'One Last Shot' (OLS-TEIL5-2026-12-03.md): own fields .t41cud +600..+6FF, zero / constants at start.
# +000..+5FF stay the 4a1c4a6f data byte for byte (Part 5 shares only 7's gather scratch NUM/HV/SPD/POS/FWD/VEL and, in
# mode ON, the teleport scratch MATRIX/VELOUT; constants ZEROF/VMIN/VMAX/GAPF/ONEF/SIGN/ZEROV/ENTRY_POS are read only).
OLS_BASE = 0x600
O_CALLS, O_OFF, O_RUNS, O_HIDES, O_ARMS, O_SHORT, O_LONG, O_PHASE_SKIP = range(OLS_BASE + 0x00, OLS_BASE + 0x20, 4)
O_AGAIN, O_IC_DONE, O_NO_LEAD, O_NOT_OLS, O_LEAD_SELF, O_NEAR, O_OBSERVED, O_TELEPORTS = range(OLS_BASE + 0x20, OLS_BASE + 0x40, 4)
O_CLAMPS, O_LANDED, O_SNAPPED, O_V_LOST, O_LATE, O_WAITS, O_MODE, O_INGATE = range(OLS_BASE + 0x40, OLS_BASE + 0x60, 4)
O_LRESETS, O_NOW, O_HIDDEN, O_H_T0, O_IC_TP0, O_DUR, O_PENDING, O_P_T0 = range(OLS_BASE + 0x60, OLS_BASE + 0x80, 4)
O_DONE, O_SEEN_PHASE, O_VERIFY, O_V_T0, O_VOWN, O_OWNE, O_LEAD, O_OWN = range(OLS_BASE + 0x80, OLS_BASE + 0xA0, 4)
O_RANK, O_SPEED, O_ALONG, O_ENTRY_GAP, O_LEAD_LOC2, O_ENTRYD, O_DEC_MS, O_BESTD = range(OLS_BASE + 0xA0, OLS_BASE + 0xC0, 4)
O_DIR, O_TP_FROM, O_LOC = OLS_BASE + 0xC0, OLS_BASE + 0xD0, OLS_BASE + 0xE0    # 16 bytes each
O_LOC_R2F, O_BEHINDF, O_JUMP2F, O_LEADER_R2F = range(OLS_BASE + 0xF0, OLS_BASE + 0x100, 4)   # float constants
# 05.12. Part 6 (MISSION-1341-ZUG-SIEG-2026-12-05.md): no intro_catchup catch-up at the end of One Last Shot. Own fields
# .t41cud +700..+73F: B_MODE (RAM switch), counters, the last decision (BEST2 = nearest human to the NIS locator, squared
# metres; DUR = its hide in ms; IC_TP = intro_catchup's teleports when it blocked), constants INF and MAGIC at the end.
BLOCK_BASE = 0x700
B_MODE, B_EDGES, B_BLOCKS, B_FAR, B_IDLE, B_IC_TP, B_BEST2, B_DUR = range(BLOCK_BASE + 0x00, BLOCK_BASE + 0x20, 4)
B_INF, B_MAGIC = BLOCK_BASE + 0x38, BLOCK_BASE + 0x3C
BLOCK_OFF, BLOCK_ON = 0, 1
BLOCK_MODE = BLOCK_ON                # <- the switch of Part 6 in a build (BLOCK_OFF = intro_catchup as in Part 5)
BLOCK_MAGIC = b'T41B'
DATA_SIZE = 0x740                                                    # 02.12.: 0x600; 03.12. (Part 5): 0x700; 05.12. (Part 6)
CODE_SPAN = 0x2000                                                   # .t41cu: .t41cud must stay one 0x2000 span behind it
assert fs.FLAGS == 0x1C0 and fs.NAME + len(fs.ENV_NAME) <= HV and VEL + 8 * 16 <= RETRY_BASE and MATRIX + 64 <= ENTRY_POS
assert BESTD + 4 <= fs.FLAGS and PASSED + 4 <= BEHIND2 and R_POS + 8 * 16 <= START_POS and START_R2F + 4 <= TP_POS
assert LANDS + 4 <= OLS_BASE and O_LEADER_R2F + 4 <= BLOCK_BASE and O_DIR % 16 == 0
assert B_DUR + 4 <= B_INF and B_MAGIC + 4 == DATA_SIZE
# Part 5 rule constants (from the candidate ols1341_catchup_adapter, ONE-LAST-SHOT-1341-2026-12-02.md section 4)
OLS_OFF, OLS_ON, OLS_OBSERVE = 0, 1, 2                               # .t41cud+658 MODE
OLS_MODE = OLS_OBSERVE               # <- THE switch of Part 5 in a build: OLS_ON = catch up, OLS_OBSERVE = count only
OLS_LOCATOR = (2026.668, 65.45, 1082.698)       # NISLocatorData dc9aca90 of SM_13_41_NIS_ONELASTSHOT, 486.6 m before the entry
OLS_R = 350.0                        # m: the leader at the scene end (portal ~ 62f449b2, 85 m from the locator) + 1 s
OLS_LEADER_R = 2000.0                # m: leader = the human nearest to the entry b94ee9d7 within this radius
OLS_MIN_HIDE_MS, OLS_MAX_HIDE_MS = 4000, 12000  # OLS shots 1200 + 1333 + 3266 = 5799 ms; live REQ 0 for 6 s
OLS_GRACE_MS, OLS_DEADLINE_MS = 1000, 8000      # after the hide end: intro_catchup first; give up (tunnel ~6 s later)
OLS_VERIFY_MS = RETRY_MS             # 1.5 s: landing check of the own Part 5 teleport
OLS_BEHIND_M = BEHIND_M              # 60 m: both 'behind' tests (along his travel direction, farther from the entry)
OLS_JUMP_M = JUMP_M                  # 100 m: 'back at the old place' radius of the landing check
CLASS_NONE, CLASS_IN, CLASS_OUT = 0, 1, 2
COUNTERS = (('updates', UPDATES), ('calls', CALLS), ('zero', ZERO_N), ('one', ONE_N), ('phases', PHASES),
            ('out', OUT_N), ('in', IN_N), ('releases', RELEASES), ('phase', PHASE), ('class', CLASS),
            ('gate_miss', GATE_MISS), ('off', OFF_N), ('teleports', TELEPORTS), ('aborts', ABORTS),
            ('skips', SKIPS), ('retries', RETRIES), ('clamps', CLAMPS), ('lead', LEAD), ('own_idx', OWN_IDX),
            ('rank', RANK), ('tries', TRIES), ('released', RELEASED),
            ('holds', HOLDS), ('held', HELD), ('hold_out', HOLD_OUT), ('leadby', LEADBY), ('passed', PASSED),
            # 29.11. retry (.t41cud +400..): r_calls = retry_check runs (13.41, codes 7/9 not set)
            ('r_calls', R_CALLS), ('tracks', TRACKS), ('resets', RESETS), ('rs_jump', RS_JUMP), ('rs_epoch', RS_EPOCH),
            ('rs_gate', RS_GATE), ('why', WHY), ('own_jumps', OWN_JUMPS), ('suspends', SUSPENDS),
            ('respawns', RESPAWNS), ('ingate', INGATE), ('rearm', REARM), ('rearms', REARMS),
            ('far_jumps', FAR_JUMPS),                                # B1: jumps that count for the retry
            ('snaps', SNAPS), ('lands', LANDS))                      # 02.12.: snapback re-checks, own landings seen
COUNTERS_V2 = tuple((name, off) for name, off in COUNTERS if off < RETRY_BASE)   # the fields of v2 (before 29.11.)
RESET_ZERO = (PHASE, CLASS, RELEASED, HELD, TRIES, PASSED)            # 7 state that a retry reset clears
# 03.12. Part 5 (decode_ols; the candidate's names): calls = ols_check runs (2BA1BFA read, 13.41, 7/9 not set, MODE not 0)
OLS_COUNTERS = (('calls', O_CALLS), ('off', O_OFF), ('runs', O_RUNS), ('hides', O_HIDES), ('arms', O_ARMS),
                ('short', O_SHORT), ('long', O_LONG), ('phase_skip', O_PHASE_SKIP), ('again', O_AGAIN),
                ('ic_done', O_IC_DONE), ('no_lead', O_NO_LEAD), ('not_ols', O_NOT_OLS), ('lead_self', O_LEAD_SELF),
                ('near', O_NEAR), ('observed', O_OBSERVED), ('teleports', O_TELEPORTS), ('clamps', O_CLAMPS),
                ('landed', O_LANDED), ('snapped', O_SNAPPED), ('v_lost', O_V_LOST), ('late', O_LATE), ('waits', O_WAITS),
                ('mode', O_MODE), ('ingate', O_INGATE), ('hidden', O_HIDDEN), ('dur', O_DUR), ('pending', O_PENDING),
                ('done', O_DONE), ('seen_phase', O_SEEN_PHASE), ('verify', O_VERIFY), ('rank', O_RANK),
                ('dec_ms', O_DEC_MS))
# 05.12. Part 6 (decode_block): edges = OLS-like hide ends seen (window, no tunnel phase yet), blocks = intro_catchup's
# scene ended as a pause phase, far = nobody within OLS_R of the NIS locator, idle = intro_catchup not in a scene
BLOCK_COUNTERS = (('mode', B_MODE), ('edges', B_EDGES), ('blocks', B_BLOCKS), ('far', B_FAR), ('idle', B_IDLE),
                  ('ic_tp', B_IC_TP), ('dur', B_DUR))


def data_init(ols_mode=None, block_mode=None):
    """.t41cud at start. ols_mode: Part 5 MODE (None = the module constant OLS_MODE); only the dword at +658 differs.
    block_mode: Part 6 B_MODE (None = BLOCK_MODE); only the dword at +700 differs."""
    raw = bytearray(DATA_SIZE)
    raw[REQ] = 1                                                     # nothing seen yet: 'visible, not hidden'
    struct.pack_into('<I', raw, ONE_OBJ + 4, 1)
    struct.pack_into('<ffI', raw, BEHIND2, BEHIND_M ** 2, 0.0, CATCH_MS)
    struct.pack_into('<5f', raw, VMIN, V_MIN, V_MAX, GAP_M, 1000.0, 1.0)
    struct.pack_into('<4I', raw, SIGN, *(0x80000000,) * 4)
    struct.pack_into('<i', raw, LEAD, -1)
    struct.pack_into('<fI', raw, ENTRY_R2F, ENTRY_R ** 2, HOLD_MS)
    struct.pack_into('<4f', raw, ENTRY_POS, *ENTRY_1341, 0.0)
    at, name = fs.data_patch(); raw[at:at + len(name)] = name
    struct.pack_into('<ff', raw, JUMPF, JUMP_M, V_MAX / 1000.0)      # 29.11. retry: jump allowance, m per ms
    struct.pack_into('<i', raw, OWNSLOT, -1)
    struct.pack_into('<f', raw, RETRYF, RETRY_M)                     # 29.11. B1: restart jump, level start CP0
    struct.pack_into('<4ff', raw, START_POS, *START_1341, 0.0, START_R ** 2)
    struct.pack_into('<I', raw, O_MODE, OLS_MODE if ols_mode is None else ols_mode)   # 03.12. Part 5
    struct.pack_into('<ii', raw, O_LEAD, -1, -1)                                       # O_LEAD, O_OWN: none yet
    struct.pack_into('<4f', raw, O_LOC, *OLS_LOCATOR, 0.0)
    struct.pack_into('<4f', raw, O_LOC_R2F, OLS_R ** 2, OLS_BEHIND_M, OLS_JUMP_M ** 2, OLS_LEADER_R ** 2)
    struct.pack_into('<I', raw, B_MODE, BLOCK_MODE if block_mode is None else block_mode)   # 05.12. Part 6
    struct.pack_into('<f4s', raw, B_INF, 1e30, BLOCK_MAGIC)
    return bytes(raw)


def site_patch(code):
    return b'\xe9' + struct.pack('<i', code + S1_OFFSET - SITE - 5) + b'\x90' * 5


def intro_patch(site, code):
    return b'\xe8' + struct.pack('<i', code + S2_OFFSET - site - 5) + b'\x90'


def s1(base, data):
    c = Asm(base, data)
    c.emit('9c50')                                                   # pushfd; push eax
    c.emit('8a06a2'); c.imm(data + FORCED)                           # mov al,[esi]; mov [FORCED],al
    c.emit('8a4601a2'); c.imm(data + REQ)                            # mov al,[esi+1]; mov [REQ],al
    c.inc(UPDATES)
    c.emit('589d')                                                   # pop eax; popfd
    c.emit(SITE_BYTES.hex())                                         # the two original instructions
    c.branch('e9', RESUME)
    return c.finish()


class _Sse:
    """SSE helpers on an Asm (xmm registers by number; absolute data addresses)."""
    def __init__(self, c, data):
        self.c, self.d = c, data

    def rr(self, op, dst, src, imm8=None):                           # op xmm dst, xmm src
        self.c.emit(op); self.c.data.append(0xC0 | dst << 3 | src)
        if imm8 is not None: self.c.data.append(imm8)

    def ra(self, op, reg, off):                                      # op xmm reg, [data + off] (or store)
        self.c.emit(op); self.c.data.append(reg << 3 | 5); self.c.imm(self.d + off)

    def ld(self, reg, off): self.ra('0f10', reg, off)                # movups xmm, [data+off]
    def st(self, off, reg): self.ra('0f11', reg, off)                # movups [data+off], xmm
    def ldi(self, reg, base, off): self.c.mem('0f10', reg, base, self.d + off)   # movups xmm, [base + data+off]
    def sti(self, base, off, reg): self.c.mem('0f11', reg, base, self.d + off)
    def sub(self, a, b): self.rr('0f5c', a, b)
    def mul(self, a, b): self.rr('0f59', a, b)
    def mov(self, a, b): self.rr('0f28', a, b)
    def bcast(self, a): self.rr('0fc6', a, a, 0)                     # shufps a,a,0
    def cmp(self, reg, off): self.ra('0f2f', reg, off)               # comiss xmm, [data+off]

    def dot(self, a, b):
        """xmm a lane 0 = a.xyz . b.xyz (uses xmm7)."""
        self.mul(a, b); self.mov(7, a); self.rr('0fc6', 7, 7, 0x55); self.rr('f30f58', a, 7)
        self.mov(7, a); self.rr('0fc6', 7, 7, 0xAA); self.rr('f30f58', a, 7)


def _fx_enter(c):
    """Own aligned FXSAVE area on the stack (all XMM/x87/MXCSR kept around the classification and the teleport)."""
    c.emit('89e0' '81ec10020000' '83e4f0' '0fae0424' '89842400020000')   # eax=esp; sub; and; fxsave; [esp+200]=eax


def _fx_exit(c):
    c.emit('0fae0c24' '8ba42400020000')                               # fxrstor [esp]; esp = [esp+200]


def _gather(c, x):
    """Subroutine: for every player index < min(count, 8): HV = V of a human or 0, POS, FWD (V+10A0 / V+1090),
    VEL from intro_catchup's OWN velocity samples (read only: slot A - B over >= 250 ms, 0 if not sampled), SPD = |VEL|."""
    d = c.d
    c.label('gather')
    c.ldg(EAX, ai.PLAYERS); c.ld(EAX, EAX, 0x8); c.emit('83f808'); c.emit('7605'); c.movi(EAX, intro.MAXP)
    c.sta(NUM, EAX); c.mov(EBP, EAX); c.xor(EBX)
    c.label('g_loop')
    c.cmpr(EBX, EBP); c.branch('0f83', 'g_done')
    c.emit('c7049d'); c.imm(d + HV); c.imm(0)                        # HV[i] = 0
    intro.player(c, EBX, 'g_next')                                   # esi = V of a human slot (uses eax, edx)
    c.idx('89', ESI, HV)
    c.mov(EDI, EBX); c.emit('c1e704')                                # edi = i * 16
    c.mem('0f10', 0, ESI, 0x10A0); x.sti(EDI, POS, 0)
    c.mem('0f10', 0, ESI, 0x1090); x.sti(EDI, FWD, 0)
    c.emit('0f57c0')                                                 # xorps xmm0,xmm0 (no sample: 0)
    c.mov(EAX, EBX); c.emit('c1e006'); c.emit('05'); c.imm(INTRO_DATA + intro.SLOTS)   # eax = intro slot i
    c.mem('39', ESI, EAX, 0x30); c.branch('0f85', 'g_vel')          # slot tracks this car
    c.ld(ECX, EAX, 0x1C); c.mem('2b', ECX, EAX, 0x2C); c.branch('0f84', 'g_vel')        # tA - tB
    c.emit('f30f2ac9'); x.ra('f30f10', 2, K1000); x.rr('f30f5e', 2, 1); x.bcast(2)        # xmm2 = 1000 / dt
    c.mem('0f10', 0, EAX, 0x10); c.mem('0f10', 1, EAX, 0x20); x.sub(0, 1); x.mul(0, 2)
    c.label('g_vel')
    x.sti(EDI, VEL, 0); c.mem('c7', 0, EDI, d + VEL + 12); c.imm(0)
    x.mov(1, 0); x.dot(0, 1); x.rr('f30f51', 0, 0)                   # sqrtss
    c.emit('f30f11049d'); c.imm(d + SPD)                             # SPD[i]
    c.label('g_next'); c.emit('43'); c.branch('e9', 'g_loop')
    c.label('g_done'); c.emit('c3')


def _leader(c, x):
    """Subroutine (after gather): LEAD = index of the human who leads into the tunnel, DIR = his unit travel direction,
    LEADBY = how he was found.
    Entry order (Nachbesserung 27.11.): the human nearest to the centre of the entry trigger b94ee9d7, the box whose
    HideWidget(10) starts the phase, if one is closer than ENTRY_R (LEADBY 1). He is the one who entered first; speed
    and orientation do not decide, so a faster wrong-way driver behind him is never the leader. DIR = his velocity
    direction (>= V_MIN), else his forward row (no sample yet).
    Fallback, no human near the entry (other coordinates than the level data): the speed rule of 26.11. (LEADBY 2).
    Candidates drive forward (speed >= V_MIN, velocity . own forward > 0: not standing, not reversing) and have no other
    human ahead of them along their own travel direction; of several (only a last car driving the wrong way) the fastest.
    LEAD = -1 if there is none. The order is never taken from a follower's orientation."""
    d = c.d
    c.label('leader')
    c.seti(LEAD, 0xFFFFFFFF); c.seti(BESTS, 0); c.seti(LEADBY, LEAD_NONE)
    c.lda(EAX, ENTRY_R2F); c.sta(BESTD, EAX)
    c.lda(EBP, NUM); c.xor(EBX)
    c.label('e_loop')
    c.cmpr(EBX, EBP); c.branch('0f83', 'e_done')
    c.emit('833c9d'); c.imm(d + HV); c.emit('00'); c.branch('0f84', 'e_next')
    c.mov(EDI, EBX); c.emit('c1e704')
    x.ldi(0, EDI, POS); x.ld(1, ENTRY_POS); x.sub(0, 1); x.mov(1, 0); x.dot(0, 1)   # xmm0 = |pos - entry|^2
    x.cmp(0, BESTD); c.branch('0f83', 'e_next'); c.branch('0f8a', 'e_next')        # not nearer (ties: lower index), NaN
    x.ra('f30f11', 0, BESTD); c.sta(LEAD, EBX)
    c.label('e_next'); c.emit('43'); c.branch('e9', 'e_loop')
    c.label('e_done')
    c.lda(EBX, LEAD); c.test(EBX); c.branch('0f88', 'speed')
    c.seti(LEADBY, LEAD_ENTRY)
    x.ra('f30f10', 0, BESTD); x.rr('f30f51', 0, 0); x.ra('f30f11', 0, ENTRYD)      # ENTRYD = his distance (m)
    c.mov(EDI, EBX); c.emit('c1e704')
    x.ldi(4, EDI, FWD)                                               # not sampled / standing: his nose
    c.emit('f30f101c9d'); c.imm(d + SPD); x.cmp(3, VMIN); c.branch('0f82', 'e_dir')
    x.ldi(4, EDI, VEL); x.mov(5, 3); x.bcast(5); x.rr('0f5e', 4, 5)  # unit travel direction
    c.label('e_dir'); x.st(DIR, 4); c.seti(DIR + 12, 0); c.emit('c3')
    # ---- fallback: speed rule ----
    c.label('speed')
    c.seti(LEAD, 0xFFFFFFFF); c.seti(BESTS, 0)
    c.lda(EBP, NUM); c.xor(EBX)
    c.label('l_loop')
    c.cmpr(EBX, EBP); c.branch('0f83', 'l_done')
    c.emit('833c9d'); c.imm(d + HV); c.emit('00'); c.branch('0f84', 'l_next')
    c.emit('f30f101c9d'); c.imm(d + SPD)                             # xmm3 = SPD[i]
    x.cmp(3, VMIN); c.branch('0f82', 'l_next')                       # standing (or not sampled)
    c.mov(EDI, EBX); c.emit('c1e704')
    x.ldi(0, EDI, VEL); x.ldi(1, EDI, FWD); x.dot(0, 1)
    x.cmp(0, ZEROF); c.branch('0f86', 'l_next')                      # reversing / sideways
    x.ldi(4, EDI, VEL); x.mov(5, 3); x.bcast(5); x.rr('0f5e', 4, 5)  # xmm4 = unit travel direction
    c.xor(ECX)
    c.label('l_in')
    c.cmpr(ECX, EBP); c.branch('0f83', 'l_cand')
    c.cmpr(ECX, EBX); c.branch('0f84', 'l_in_next')
    c.emit('833c8d'); c.imm(d + HV); c.emit('00'); c.branch('0f84', 'l_in_next')
    c.mov(EDX, ECX); c.emit('c1e204')
    x.ldi(0, EDI, POS); x.ldi(1, EDX, POS); x.sub(0, 1); x.mov(1, 4); x.dot(0, 1)
    x.cmp(0, ZEROF); c.branch('0f82', 'l_next')                      # j is ahead of i: i does not lead
    c.label('l_in_next'); c.emit('41'); c.branch('e9', 'l_in')
    c.label('l_cand')
    x.cmp(3, BESTS); c.branch('0f86', 'l_next')
    x.ra('f30f11', 3, BESTS); c.sta(LEAD, EBX); x.st(DIR, 4); c.seti(LEADBY, LEAD_SPEED)
    c.label('l_next'); c.emit('43'); c.branch('e9', 'l_loop')
    c.label('l_done'); c.emit('c3')


def _own_index(c):
    """Subroutine (after gather): OWN_IDX = index with HV == OWNV, else -1."""
    d = c.d
    c.label('own_index')
    c.seti(OWN_IDX, 0xFFFFFFFF); c.lda(EBP, NUM); c.xor(EBX); c.lda(EAX, OWNV)
    c.label('o_loop')
    c.cmpr(EBX, EBP); c.branch('0f83', 'o_done')
    c.idx('3b', EAX, HV); c.branch('0f85', 'o_next')
    c.sta(OWN_IDX, EBX); c.branch('e9', 'o_done')
    c.label('o_next'); c.emit('43'); c.branch('e9', 'o_loop')
    c.label('o_done'); c.emit('c3')


def _retry(c, x):
    """Subroutine retry_check (29.11., R of tunnel1341_retry_candidate merged into S2, option 1 of
    TUNNEL-1341-RETRY-2026-11-27.md). Called by S2 inside its 13.41 gate (code 7 not set); S2's state is pushed
    (pushfd/pushad), so every GPR is free here; XMM/x87/MXCSR are kept by an own FXSAVE area. Code 9 (Part 1 only:
    never classified, never moved) switches R off, so 9 stays exactly v2.
    A retry in 13.41 restarts the level (RestartChallengeMessage), every car is put back, often WITHOUT a 9015E0(10):
    FORCED/PHASE/PASSED of 7 stay stale, the next entry starts no phase. Signals (no new game site):
      JUMP   every tracked human made a RESTART jump within JUMP_WIN_MS, the own car included, the own jump not
             explained by a teleport of 7 or intro_catchup (their TELEPORTS). A jump = farther than JUMP_M + V_MAX * dt
             between two observations, or a new V in his slot; a restart jump (B1, 29.11.) = farther than
             RETRY_M + V_MAX * dt, or landing within START_R of the level start CP0. N1 (29.11. abends): the CP0
             landing needs only more than JUMP_M (flat, no V_MAX * dt), so a long blind time (pause menu, loading)
             before the first frame on CP0 no longer hides a retry near the finish. F6, the own catch-up, a snapback
             or a road / crash reset of one or all cars near the tunnel are no restart jumps.
      EPOCH  [28824E8] or [[28824E8]+10] differs from the one seen before (challenge change, new 13.41 instance).
      GATE   13.41 left: S2's gate_miss resets once (INGATE).
    Reset: PHASE/CLASS/RELEASED/HELD/TRIES/PASSED 0, WAIT = CATCH_MS. Is the last known state a level hide (FORCED 1,
    stale), PHASE stays 1 with CLASS none ('no scene', never classified, never moved) until R sees the next 9015E0(10)
    with the minimap requested while a human is within ENTRY_R of the entry trigger: PHASE 0, S2 starts a fresh phase.
    False-teleport guard: an unexplained own jump (any jump, >= JUMP_M) while the own catch-up is pending moves the
    release (T0 = now, WAIT = JUMP_WIN_MS), so S2 never compares the own car at the start with the leader's stale
    replica in the tunnel.
    Tracking only from the state-machine read (2BA1BFA, [esp+28] = S2's return: pushfd/pushad + this call)."""
    d = c.d
    c.label('retry_check')
    c.emit('f605'); c.imm(d + fs.FLAGS); c.data.append(BITS[SUB_CODE]); c.branch('0f85', 'rt_ret')   # '9': R off
    c.inc(R_CALLS)
    c.ldg(ECX, CHALLENGE); c.ld(EAX, ECX, 0x10)                      # S2's gate passed: controller, challenge data
    c.cmpi(INGATE, 0); c.branch('0f85', 'rt_epoch_cmp')
    c.seti(INGATE, 1); c.sta(LCTRL, ECX); c.sta(LCHAL, EAX); c.branch('e8', 'rt_clear'); c.branch('e9', 'rt_track')
    c.label('rt_epoch_cmp')
    c.emit('3b0d'); c.imm(d + LCTRL); c.branch('0f85', 'rt_epoch')   # cmp ecx,[LCTRL]
    c.emit('3b05'); c.imm(d + LCHAL); c.branch('0f84', 'rt_track')  # cmp eax,[LCHAL]
    c.label('rt_epoch')                                              # other controller / challenge instance
    c.sta(LCTRL, ECX); c.sta(LCHAL, EAX); c.inc(RS_EPOCH); c.seti(WHY, WHY_EPOCH)
    c.branch('e8', 'rt_reset'); c.branch('e8', 'rt_clear')
    # ---- tracking: only from the state-machine read (once per intro_catchup frame, as the S2 release) ----
    c.label('rt_track')
    c.emit('817c2428'); c.imm(INTRO_SITES[1] + 5); c.branch('0f85', 'rt_ret')
    ai.lan_and_local(c, 'rt_ret')                                    # edi = E, esi = V (missing: no observation)
    c.inc(TRACKS); c.sta(R_OWNV, ESI)
    c.seti(EXPL, 0)                                                  # own teleports since the last observation
    c.lda(EAX, TELEPORTS); c.emit('3b05'); c.imm(d + LTP); c.branch('0f84', 'rt_tp1'); c.seti(EXPL, 1)
    c.label('rt_tp1'); c.sta(LTP, EAX)
    c.ldg(EAX, INTRO_DATA + intro.TELEPORTS); c.emit('3b05'); c.imm(d + LITP); c.branch('0f84', 'rt_tp2')
    c.seti(EXPL, 1)
    c.label('rt_tp2'); c.sta(LITP, EAX)
    c.emit('ff15'); c.imm(GETTICK_IAT); c.emit('85c0' '7501' '40')   # now (never 0)
    c.sta(NOW, EAX)
    # 02.12. (live 18:29:10, own_jumps 4 / own_d 757.6 m = the own teleport): F1A850 goes over the server, the position
    # arrives some frames after the TELEPORTS change. The landing stays 'explained' until the first own jump after the
    # teleport (that jump, LANDS) or LAND_MS; before, only the very next observation was explained.
    c.cmpi(EXPL, 0); c.branch('0f84', 'rt_l1'); c.sta(LAND_T, EAX)  # a teleport of 7 / intro_catchup: landing pending
    c.label('rt_l1')
    c.cmpi(LAND_T, 0); c.branch('0f84', 'rt_l3')
    c.mov(EDX, EAX); c.emit('2b15'); c.imm(d + LAND_T)               # edx = now - LAND_T
    c.emit('81fa'); c.imm(LAND_MS); c.branch('0f86', 'rt_l2')
    c.seti(LAND_T, 0); c.branch('e9', 'rt_l3')                       # not seen within LAND_MS: expired
    c.label('rt_l2'); c.seti(EXPL, 1)
    c.label('rt_l3')
    c.mov(ECX, EAX); c.emit('2b0d'); c.imm(d + LTICK); c.sta(LTICK, EAX)   # ecx = dt
    c.emit('81f9'); c.imm(DT_CAP_MS); c.emit('7605'); c.movi(ECX, DT_CAP_MS)
    _fx_enter(c)
    x.rr('f30f2a', 2, ECX); x.ra('f30f59', 2, VMS); x.mov(3, 2)      # xmm2 = xmm3 = V_MAX * dt
    x.ra('f30f58', 2, JUMPF); x.rr('f30f59', 2, 2); x.ra('f30f11', 2, ALLOW2)   # (JUMP_M + V_MAX * dt)^2
    x.ra('f30f58', 3, RETRYF); x.rr('f30f59', 3, 3); x.ra('f30f11', 3, FAR2)    # B1: (RETRY_M + V_MAX * dt)^2
    c.ldg(EAX, ai.PLAYERS); c.ld(EAX, EAX, 0x8); c.emit('83f808'); c.emit('7605'); c.movi(EAX, intro.MAXP)
    c.sta(R_NUM, EAX); c.mov(EBP, EAX); c.xor(EBX); c.seti(OWNSLOT, 0xFFFFFFFF); c.seti(NEAR, 0)
    c.label('rt_loop')
    c.cmpr(EBX, EBP); c.branch('0f83', 'rt_loop_end')
    intro.player(c, EBX, 'rt_none')                                  # esi = V of a human slot (uses eax, edx)
    c.mov(EDI, EBX); c.emit('c1e704')                                # edi = i * 16
    c.emit('3b35'); c.imm(d + R_OWNV); c.branch('0f85', 'rt_other'); c.sta(OWNSLOT, EBX)
    c.label('rt_other')
    c.idx('8b', EAX, R_HV); c.idx('89', ESI, R_HV)                   # eax = tracked V, R_HV[i] = V
    c.mem('0f10', 0, ESI, 0x10A0)                                    # xmm0 = position
    x.mov(3, 0); x.ld(4, ENTRY_POS); x.sub(3, 4); x.mov(4, 3); x.dot(3, 4); x.cmp(3, ENTRY_R2F)
    c.branch('0f87', 'rt_far'); c.branch('0f8a', 'rt_far'); c.seti(NEAR, 1)   # a human at the tunnel entry
    c.label('rt_far')
    c.test(EAX); c.branch('0f84', 'rt_new')
    c.cmpr(EAX, ESI); c.branch('0f85', 'rt_respawn')
    x.ldi(1, EDI, R_POS); x.sti(EDI, R_POS, 0)
    x.sub(0, 1); x.mov(1, 0); x.dot(0, 1)                            # xmm0 = d^2 (xmm7 scratch)
    x.cmp(0, ALLOW2); c.branch('0f86', 'rt_short')                   # within the allowance (or NaN): no jump (N1: CP0?)
    c.emit('3b35'); c.imm(d + R_OWNV); c.branch('0f85', 'rt_jump')   # another human jumped
    c.cmpi(EXPL, 0); c.branch('0f85', 'rt_landed')                   # own car: landing of a 7 / intro_catchup teleport
    c.inc(OWN_JUMPS); x.ra('f30f11', 0, OWN_D2)
    c.cmpi(PHASE, 0); c.branch('0f84', 'rt_jump')
    c.cmpi(CLASS, CLASS_OUT); c.branch('0f85', 'rt_jump')
    # 02.12. snapback watch: after the FIRST own teleport (TRIES 1, WATCH_T) the own car lands again within JUMP_M of
    # the place it was teleported from (a scene end / server that restores the old pose), not on CP0 (restart): one
    # re-check RETRY_MS later (released or not); S2's rules decide, never a third teleport. Once per teleport.
    c.cmpi(TRIES, 1); c.branch('0f85', 'rt_susp')
    c.cmpi(WATCH_T, 0); c.branch('0f84', 'rt_susp')
    c.lda(EAX, NOW); c.emit('2b05'); c.imm(d + WATCH_T); c.emit('3d'); c.imm(WATCH_MS); c.branch('0f83', 'rt_susp')
    x.ldi(1, EDI, R_POS); x.ld(2, TP_POS); x.sub(1, 2); x.mov(2, 1); x.dot(1, 2)     # xmm1 = |new - teleported from|^2
    x.ra('f30f10', 2, JUMPF); x.rr('f30f59', 2, 2)                   # xmm2 = JUMP_M^2
    x.rr('0f2f', 1, 2); c.branch('0f8a', 'rt_susp'); c.branch('0f83', 'rt_susp')   # NaN / not back at the old place
    x.ldi(1, EDI, R_POS); x.ld(2, START_POS); x.sub(1, 2); x.mov(2, 1); x.dot(1, 2)
    x.cmp(1, START_R2F); c.branch('0f82', 'rt_susp')                 # on CP0 (or NaN): a restart, no snap
    c.inc(SNAPS); c.seti(WATCH_T, 0); c.seti(RELEASED, 0)
    c.lda(EAX, NOW); c.sta(T0, EAX); c.seti(WAIT, RETRY_MS); c.branch('e9', 'rt_jump')
    # pending own catch-up: S2 re-checks only JUMP_WIN_MS after this jump (no compare against stale replicas)
    c.label('rt_susp')
    c.cmpi(RELEASED, 0); c.branch('0f85', 'rt_jump')
    c.lda(EAX, NOW); c.sta(T0, EAX); c.seti(WAIT, JUMP_WIN_MS); c.inc(SUSPENDS)
    # B1: only a restart jump counts for the retry: farther than RETRY_M + V_MAX * dt, or onto the level start CP0
    c.label('rt_jump')                                               # xmm0 = d^2 of the jump, R_POS[i] = new position
    x.cmp(0, FAR2); c.branch('0f87', 'rt_restart')
    c.label('rt_cp0')                                                # N1: also reached from rt_short
    x.ldi(1, EDI, R_POS); x.ld(2, START_POS); x.sub(1, 2); x.mov(2, 1); x.dot(1, 2)
    x.cmp(1, START_R2F); c.branch('0f83', 'rt_next'); c.branch('0f8a', 'rt_next')   # not at the start (or NaN)
    c.label('rt_restart')
    c.inc(FAR_JUMPS); c.lda(EAX, NOW); c.idx('89', EAX, JT); c.branch('e9', 'rt_next')
    # N1 (REVIEW-2026-11-29.md, Nachtrag 4330d7c0): a landing on CP0 counts without the blind-time allowance. Within
    # JUMP_M + V_MAX * dt but farther than JUMP_M (flat, no dt) and within START_R of CP0: restart jump (FAR_JUMPS, JT).
    # No OWN_JUMPS / SUSPENDS here (they stay 'farther than the allowance'); an own jump explained by a teleport of 7 /
    # intro_catchup (EXPL) is ignored as above. Driving reaches the CP0 circle only at the level start (state of 7 empty).
    c.label('rt_short')                                              # xmm0 = d^2 <= ALLOW2 (or NaN)
    x.ra('f30f10', 1, JUMPF); x.rr('f30f59', 1, 1)                   # xmm1 = JUMP_M^2
    x.rr('0f2f', 0, 1); c.branch('0f86', 'rt_next')                  # comiss xmm0,xmm1: not farther than JUMP_M (or NaN)
    c.emit('3b35'); c.imm(d + R_OWNV); c.branch('0f85', 'rt_cp0')    # another human: only the CP0 test
    c.cmpi(EXPL, 0); c.branch('0f85', 'rt_landed')                   # own car: teleport of 7 / intro_catchup
    c.branch('e9', 'rt_cp0')
    c.label('rt_landed'); c.seti(LAND_T, 0); c.inc(LANDS); c.branch('e9', 'rt_next')   # 02.12.: the landing, once
    c.label('rt_respawn'); c.inc(RESPAWNS)                           # new V in the slot: d^2 to the old car
    x.ldi(1, EDI, R_POS); x.sti(EDI, R_POS, 0); x.sub(0, 1); x.mov(1, 0); x.dot(0, 1); c.branch('e9', 'rt_jump')
    c.label('rt_new'); x.sti(EDI, R_POS, 0); c.emit('c7049d'); c.imm(d + JT); c.imm(0); c.branch('e9', 'rt_next')
    c.label('rt_none'); c.emit('c7049d'); c.imm(d + R_HV); c.imm(0)
    c.label('rt_next'); c.emit('43'); c.branch('e9', 'rt_loop')
    c.label('rt_loop_end')
    # masked after a reset (stale level hide): a new 9015E0(10) with the minimap requested while a human is at the
    # entry = the next real entry -> PHASE 0, S2 starts a fresh phase in this call; an UnhideAll -> S2 ends it itself
    c.cmpi(REARM, 0); c.branch('0f84', 'rt_a_end')
    c.lda(EAX, UPDATES); c.emit('3b05'); c.imm(d + ARM_UPD); c.branch('0f84', 'rt_a_end')
    c.sta(ARM_UPD, EAX)
    c.emit('803d'); c.imm(d + REQ); c.emit('00'); c.branch('0f84', 'rt_a_end')         # HUD-state hide: wait
    c.emit('803d'); c.imm(d + FORCED); c.emit('00'); c.branch('0f84', 'rt_a_open')
    c.cmpi(NEAR, 0); c.branch('0f84', 'rt_a_end')                    # no human at the entry: stay masked
    c.seti(PHASE, 0); c.inc(REARMS)
    c.label('rt_a_open'); c.seti(REARM, 0)
    c.label('rt_a_end')
    # ---- retry = the own car and every other tracked human jumped within JUMP_WIN_MS ----
    c.lda(EBX, OWNSLOT); c.test(EBX); c.branch('0f88', 'rt_d_end')
    c.idx('8b', EAX, JT); c.test(EAX); c.branch('0f84', 'rt_d_end')
    c.lda(EDX, NOW); c.emit('2bd0'); c.emit('81fa'); c.imm(JUMP_WIN_MS); c.branch('0f87', 'rt_d_end')
    c.xor(ECX)
    c.label('rt_d_loop')
    c.cmpr(ECX, EBP); c.branch('0f83', 'rt_retry')
    c.cmpr(ECX, EBX); c.branch('0f84', 'rt_d_next')
    c.idxc('8b', EAX, R_HV); c.test(EAX); c.branch('0f84', 'rt_d_next')   # not a tracked human: no veto
    c.idxc('8b', EAX, JT); c.test(EAX); c.branch('0f84', 'rt_d_end')      # this human did not jump: no retry
    c.lda(EDX, NOW); c.emit('2bd0'); c.emit('81fa'); c.imm(JUMP_WIN_MS); c.branch('0f87', 'rt_d_end')
    c.label('rt_d_next'); c.emit('41'); c.branch('e9', 'rt_d_loop')
    c.label('rt_retry')
    c.inc(RS_JUMP); c.seti(WHY, WHY_JUMP); c.branch('e8', 'rt_reset'); c.branch('e8', 'rt_clear_jt')
    c.label('rt_d_end')
    _fx_exit(c)
    c.label('rt_ret'); c.emit('c3')
    # ---- subroutines (keep every register; also called from S2's gate_miss) ----
    c.label('rt_reset')                                              # 7 state = nothing seen yet
    c.inc(RESETS)
    for off in RESET_ZERO: c.seti(off, 0)
    c.seti(WAIT, CATCH_MS); c.seti(REARM, 0)
    c.emit('803d'); c.imm(d + FORCED); c.emit('00'); c.branch('0f84', 'rt_rs_ret')
    # last known: level-hidden minimap (stale after the restart, A2.5). Keep S2's answer 'no scene' as before the
    # reset (PHASE 1, CLASS none: never classified, never moved) until R sees the next real entry (rearm above)
    c.seti(PHASE, 1); c.seti(REARM, 1)
    c.emit('50'); c.lda(EAX, UPDATES); c.sta(ARM_UPD, EAX); c.emit('58')
    c.label('rt_rs_ret'); c.emit('c3')
    c.label('rt_clear')                                              # forget the tracked cars (new epoch / left)
    for i in range(intro.MAXP): c.seti(R_HV + 4 * i, 0)
    c.label('rt_clear_jt')
    for i in range(intro.MAXP): c.seti(JT + 4 * i, 0)
    c.emit('c3')


def _unique_labels(c):
    """29.11.: S2 and retry_check share one label space; Code.label would silently overwrite a duplicate."""
    plain = c.label
    def label(name):
        if name in c.labels: raise ValueError('label %s defined twice' % name)
        plain(name)
    c.label = label


def s2(base, data, init, spacing=None):
    """'call S2' in place of 'mov eax,[2880A0C]': eax = real pointer or substitute; all else unchanged.
    In the 13.41 tunnel phase (code 7, not 9) S2 always answers 'no scene': intro_catchup never evaluates the tunnel.
    The catch-up of an OUT car is S2's own (review fixes 26.11. nachts): target = the leader fixed at the phase start,
    re-checked (>= 60 m, behind along his progress) right before the teleport, speed = his, within fixed bounds."""
    c = Asm(base, data)
    _unique_labels(c)
    x = _Sse(c, data)
    set_result = lambda addr: (c.emit('c705'), c.imm(data + RESULT), c.imm(addr))
    c.emit('9c60')                                                   # pushfd; pushad  (eax slot = [esp+1C])
    c.inc(CALLS)
    c.ldg(EAX, MINIMAP); c.sta(RESULT, EAX)                          # default: the real pointer
    c.branch('e8', init)                                             # own THERUN_FIX_OFF copy (keeps everything)
    c.emit('f605'); c.imm(data + fs.FLAGS); c.data.append(BITS[CODE_OFF]); c.branch('0f85', 'off')
    # ---- LAN story challenge 13.41 only ----
    c.ldg(EAX, CHALLENGE); c.test(EAX); c.branch('0f84', 'gate_miss')
    c.cmpm(EAX, 0, CHALLENGE_VT); c.branch('0f85', 'gate_miss')
    c.ld(EAX, EAX, 0x10); c.test(EAX); c.branch('0f84', 'gate_miss')
    for i, word in enumerate(struct.unpack('<4I', GUID_1341.bytes_le)):
        c.cmpm(EAX, -0x10 + 4 * i, word); c.branch('0f85', 'gate_miss')
    c.branch('e8', 'retry_check')                                    # 29.11.: retry / epoch (merged R, not with 9)
    c.branch('e8', 'ols_check')                                      # 03.12. Part 5 One Last Shot (not with 9, MODE 0)
    # ---- tunnel phase = level-hidden minimap (forced 1) while it is requested (REQ 1) ----
    c.emit('803d'); c.imm(data + FORCED); c.emit('00'); c.branch('0f85', 'forced')
    # forced 0 (an UnhideAll) ends the phase - unless the own catch-up is pending (OUT, not released): then the phase
    # is kept for at most HOLD_MS after its start (Nachbesserung 27.11.: third UnhideAll 705f6af1 ~420 m before the
    # entry). A HideWidget during the hold continues the same phase (no new classification).
    c.cmpi(PHASE, 0); c.branch('0f84', 'not_phase')
    c.cmpi(CLASS, CLASS_OUT); c.branch('0f85', 'not_phase')
    c.cmpi(RELEASED, 0); c.branch('0f85', 'not_phase')
    c.emit('ff15'); c.imm(GETTICK_IAT); c.emit('2b05'); c.imm(data + PT0)
    c.emit('3b05'); c.imm(data + HOLD_MSD); c.branch('0f83', 'hold_out')
    c.cmpi(HELD, 0); c.branch('0f85', 'forced')
    c.seti(HELD, 1); c.inc(HOLDS); c.branch('e9', 'forced')
    c.label('hold_out'); c.inc(HOLD_OUT); c.branch('e9', 'not_phase')
    c.label('forced')
    c.lda(EAX, RESULT); c.test(EAX); c.branch('0f84', 'done')        # no minimap manager: real (null)
    c.emit('803d'); c.imm(data + REQ); c.emit('00'); c.branch('0f84', 'done')   # HUD-state hide: real byte, phase kept
    c.cmpi(PHASE, 0); c.branch('0f85', 'in_phase')
    # ---- phase start: find the leader and classify the own car once ----
    c.seti(PHASE, 1); c.seti(CLASS, CLASS_NONE); c.seti(RELEASED, 0); c.seti(TRIES, 0); c.inc(PHASES)
    c.seti(WAIT, CATCH_MS); c.seti(HELD, 0); c.seti(WATCH_T, 0)
    c.emit('ff15'); c.imm(GETTICK_IAT); c.sta(T0, EAX); c.sta(PT0, EAX)
    c.emit('f605'); c.imm(data + fs.FLAGS); c.data.append(BITS[SUB_CODE]); c.branch('0f85', 'in_phase')   # '9': no class
    c.seti(CLASS, CLASS_IN)
    ai.lan_and_local(c, 'classified')                                # edi = local E, esi = local V
    c.sta(OWNV, ESI)
    c.ldg(EAX, INTRO_DATA + intro.TELEPORTS); c.sta(TP0, EAX)        # intro_catchup's own teleports so far
    _fx_enter(c)
    c.mem('0f10', 0, ESI, 0x10A0); x.st(POS0, 0)
    c.branch('e8', 'gather'); c.branch('e8', 'leader'); c.branch('e8', 'own_index')
    c.lda(EBX, LEAD); c.test(EBX); c.branch('0f88', 'c_end')         # no leader: IN
    c.lda(EDX, OWN_IDX); c.test(EDX); c.branch('0f88', 'c_end')      # own car not in the table: IN
    # Nachbesserung 27.11.: an own car that was IN (or teleported) earlier in this 13.41 run is through the entry;
    # a later phase (someone enters after the first exit) never moves it back, whatever the tunnel geometry
    c.cmpi(PASSED, 0); c.branch('0f85', 'c_end')
    c.cmpr(EBX, EDX); c.branch('0f84', 'c_pass')                     # the leader himself: IN, never moved
    c.idx('8b', EAX, HV); c.sta(LEADV, EAX)
    c.mov(EDI, EBX); c.emit('c1e704'); c.emit('c1e204')              # edi = L*16, edx = own*16
    x.ldi(0, EDI, POS); x.ldi(1, EDX, POS); x.sub(0, 1); x.mov(6, 0)  # xmm6 = leader - own
    x.mov(1, 0); x.dot(0, 1); x.cmp(0, BEHIND2); c.branch('0f82', 'c_pass')  # closer than 60 m: 'drin'
    x.mov(0, 6); x.ld(1, DIR); x.dot(0, 1); x.cmp(0, ZEROF); c.branch('0f86', 'c_pass')  # not behind along HIS travel
    c.seti(CLASS, CLASS_OUT); c.branch('e9', 'c_end')
    c.label('c_pass'); c.seti(PASSED, 1)
    c.label('c_end')
    _fx_exit(c)
    c.label('classified')
    c.cmpi(CLASS, CLASS_OUT); c.branch('0f84', 'count_out')
    c.inc(IN_N); c.branch('e9', 'in_phase')
    c.label('count_out'); c.inc(OUT_N)
    # ---- answer inside the phase ----
    c.label('in_phase')
    c.emit('f605'); c.imm(data + fs.FLAGS); c.data.append(BITS[SUB_CODE]); c.branch('0f85', 'zero')   # Part 1 only
    c.cmpi(CLASS, CLASS_OUT); c.branch('0f85', 'one')                 # IN (or LAN/own car missing): never moved
    c.cmpi(RELEASED, 1); c.branch('0f84', 'one')
    c.emit('817c2424'); c.imm(INTRO_SITES[1] + 5); c.branch('0f85', 'one')   # act only from the state-machine read
    c.emit('ff15'); c.imm(GETTICK_IAT); c.emit('2b05'); c.imm(data + T0)
    c.emit('3b05'); c.imm(data + WAIT); c.branch('0f82', 'one')
    c.emit('833d'); c.imm(INTRO_DATA + intro.STATE); c.emit('01'); c.branch('0f84', 'one')   # intro scene running: wait
    c.ldg(EAX, INTRO_DATA + intro.TELEPORTS); c.emit('3b05'); c.imm(data + TP0); c.branch('0f85', 'abort')
    ai.lan_and_local(c, 'one')                                       # edi = E, esi = V (missing this frame: wait)
    c.emit('3b35'); c.imm(data + OWNV); c.branch('0f85', 'abort')    # another own car: drop
    c.cmpb(ESI, 0xA7C, 0); c.branch('0f85', 'one'); c.cmpb(ESI, 0xA7D, 0); c.branch('0f85', 'one')   # as intro_catchup
    c.sta(OWNE, EDI)
    c.cmpi(TRIES, 0); c.branch('0f85', 'rel'); c.inc(RELEASES)
    c.label('rel')
    _fx_enter(c)
    c.branch('e8', 'gather')
    c.lda(EBX, LEAD); c.idx('8b', EAX, HV); c.emit('3b05'); c.imm(data + LEADV); c.branch('0f85', 'r_abort')
    c.lda(EDX, OWN_IDX); c.emit('8b0495'); c.imm(data + HV); c.emit('3b05'); c.imm(data + OWNV); c.branch('0f85', 'r_abort')
    c.mov(EDI, EBX); c.emit('c1e704'); c.emit('c1e204')              # edi = L*16, edx = own*16
    # d = his travel direction now if he still moves along the phase direction, else the phase direction
    x.ld(4, DIR)
    c.emit('f30f101c9d'); c.imm(data + SPD); x.cmp(3, VMIN); c.branch('0f82', 'r_dir')
    x.ldi(0, EDI, VEL); x.mov(5, 3); x.bcast(5); x.rr('0f5e', 0, 5); x.mov(6, 0)
    x.ld(1, DIR); x.dot(0, 1); x.cmp(0, ZEROF); c.branch('0f86', 'r_dir')
    x.mov(4, 6)
    c.label('r_dir'); x.st(DNOW, 4)
    # re-check right before the teleport: >= 60 m away and behind him along his progress
    x.ldi(0, EDI, POS); x.ldi(1, EDX, POS); x.sub(0, 1); x.mov(6, 0)
    x.mov(1, 0); x.dot(0, 1); x.cmp(0, BEHIND2); c.branch('0f82', 'r_skip')
    x.mov(0, 6); x.mov(1, 4); x.dot(0, 1); x.cmp(0, ZEROF); c.branch('0f86', 'r_skip')
    x.ldi(1, EDX, POS); x.st(TP_POS, 1)                              # 02.12.: where the own car is teleported from
    # speed: his speed along d (never backwards), at most V_MAX; implausible (a jump in his samples): own, at most V_MAX
    x.ldi(0, EDI, VEL); x.mov(1, 4); x.dot(0, 1); x.ra('f30f5f', 0, ZEROF)        # maxss xmm0, 0
    x.cmp(0, VMAX); c.branch('0f86', 'r_speed')
    c.lda(EAX, OWN_IDX); c.emit('f30f100485'); c.imm(data + SPD); x.ra('f30f5d', 0, VMAX)   # minss
    c.inc(CLAMPS)
    c.label('r_speed')
    x.ra('f30f11', 0, SPEED); x.bcast(0); x.mul(0, 4); x.st(VELOUT, 0); c.seti(VELOUT + 12, 0)
    # rank = 1 + humans with a lower player index than the own one, the leader not counted
    c.movi(EAX, 1); c.xor(ECX)
    c.label('r_rank')
    c.emit('3b0d'); c.imm(data + OWN_IDX); c.branch('0f83', 'r_ranked')
    c.cmpr(ECX, EBX); c.branch('0f84', 'r_rank_next')
    c.emit('833c8d'); c.imm(data + HV); c.emit('00'); c.branch('0f84', 'r_rank_next')
    c.emit('40')
    c.label('r_rank_next'); c.emit('41'); c.branch('e9', 'r_rank')
    c.label('r_ranked'); c.sta(RANK, EAX)
    # matrix = his rotation (turned by 180 degrees about up if he faces against d), position = his - d * gap * rank
    c.idx('8b', ESI, HV)
    for off in (0, 0x10, 0x20): c.mem('0f10', 0, ESI, 0x1070 + off); x.st(MATRIX + off, 0)
    x.ldi(0, EDI, FWD); x.mov(1, 4); x.dot(0, 1); x.cmp(0, ZEROF); c.branch('0f83', 'r_face')
    for off in (0, 0x20): x.ld(0, MATRIX + off); x.ra('0f57', 0, SIGN); x.st(MATRIX + off, 0)
    c.label('r_face')
    if spacing is None:
        x.rr('f30f2a', 0, EAX); x.ra('f30f59', 0, GAPF); x.bcast(0); x.mul(0, 4)
        x.ldi(1, EDI, POS); x.sub(1, 0); x.st(MATRIX + 0x30, 1)
    else:  # Unicorn candidate only, original block still the default
        c.branch('e8', spacing)
        c.test(EAX); c.branch('0f84', 'r_skip')
    c.emit('8b05'); c.imm(data + ONEF); c.emit('a3'); c.imm(data + MATRIX + 0x3C)
    c.emit('6a00' '6a01'); c.emit('68'); c.imm(data + ZEROV); c.emit('68'); c.imm(data + VELOUT)
    c.emit('68'); c.imm(data + MATRIX)
    c.lda(ECX, OWNE); c.branch('e8', intro.TELEPORT)                 # F1A850(E, matrix, lin, ang 0, timed ghost 1, 0)
    c.inc(TELEPORTS); c.seti(PASSED, 1)
    c.cmpi(TRIES, 0); c.branch('0f84', 'r_first'); c.inc(RETRIES)
    c.label('r_first')
    c.inc(TRIES); c.cmpi(TRIES, 2); c.branch('0f83', 'r_done')       # never a third teleport
    c.seti(WAIT, RETRY_MS); c.emit('ff15'); c.imm(GETTICK_IAT); c.sta(T0, EAX)   # snapback check in 1.5 s
    c.sta(WATCH_T, EAX)                                              # 02.12.: snapback watch (retry_check, WATCH_MS)
    c.branch('e9', 'r_end')
    c.label('r_skip')
    c.cmpi(TRIES, 0); c.branch('0f85', 'r_stay'); c.inc(SKIPS)        # (after a teleport: he stayed, fine)
    c.branch('e9', 'r_done')
    c.label('r_abort'); c.inc(ABORTS)
    c.label('r_done'); c.seti(WATCH_T, 0)                            # every other end closes the watch
    c.label('r_stay'); c.seti(RELEASED, 1)                           # stayed after the 1st teleport: watch stays armed
    c.label('r_end')
    _fx_exit(c)
    c.branch('e9', 'one')
    c.label('abort'); c.inc(ABORTS); c.seti(WATCH_T, 0); c.seti(RELEASED, 1)
    c.label('one'); set_result(data + ONE_OBJ); c.inc(ONE_N); c.branch('e9', 'done')
    c.label('zero'); set_result(data + ZERO_OBJ); c.inc(ZERO_N); c.branch('e9', 'done')
    c.label('off'); c.inc(OFF_N); c.branch('e9', 'done')
    c.label('gate_miss'); c.inc(GATE_MISS); c.seti(PASSED, 0)           # a new 13.41 run starts unpassed
    c.cmpi(O_INGATE, 0); c.branch('0f84', 'gm_ols')                 # 03.12. Part 5: 13.41 left, its run ends once
    c.seti(O_INGATE, 0); c.branch('e8', 'o_run_reset')
    c.label('gm_ols')
    c.cmpi(INGATE, 0); c.branch('0f84', 'not_phase')                # 29.11. GATE: 13.41 left, reset once
    c.seti(INGATE, 0); c.inc(RS_GATE); c.seti(WHY, WHY_GATE); c.branch('e8', 'rt_reset'); c.branch('e8', 'rt_clear')
    c.label('not_phase'); c.seti(PHASE, 0)
    c.label('done')
    c.lda(EAX, RESULT); c.emit('8944241c')                          # mov [esp+1C],eax (pushad eax slot)
    c.emit('619dc3')                                                 # popad; popfd; ret
    _gather(c, x); _leader(c, x); _own_index(c); _retry(c, x); _ols(c, x)
    return c.finish()


def _ols(c, x):
    """Subroutine ols_check, Part 5 'One Last Shot' (03.12., OFFLINE ONLY; ONE-LAST-SHOT-1341-2026-12-02.md, the candidate
    ols1341_catchup_adapter S3 integrated as recommended there, OLS-TEIL5-2026-12-03.md). S2 calls it right after
    retry_check, inside its 13.41 gate (code 7 not set), its state pushed: every GPR is free here, XMM/x87/MXCSR are kept
    by an own FXSAVE area. It acts only from the state-machine read 2BA1BFA ([esp+28] = S2's return), never with code 9,
    never with MODE 0 (OLS_OFF). Each client for its OWN car only:
      * OLS end = a HUD-state hide of the minimap (REQ 0 -> 1, S1) of OLS_MIN_HIDE_MS..OLS_MAX_HIDE_MS before any tunnel
        phase of this run (PHASE / FORCED never seen since the run began). Race intro, retry screen, crash cameras and
        hides after the tunnel do not arm (SHORT / LONG / PHASE_SKIP), a second hide in the same run neither (AGAIN).
      * decide once OLS_GRACE_MS after the end: intro_catchup teleported since the hide began -> IC_DONE (nothing else);
        a tunnel phase began or OLS_DEADLINE_MS passed -> LATE (7 decides). Leader = the human nearest to the entry
        b94ee9d7 within OLS_LEADER_R, his direction from intro_catchup's velocity samples (>= V_MIN) else his nose.
        He must be within OLS_R of the NIS locator, else NOT_OLS; own car the leader -> LEAD_SELF; own car < 60 m behind
        him along his direction OR < 60 m farther from the entry than he is -> NEAR; own car missing -> NO_LEAD.
      * MODE OBSERVE: OBSERVED (and ALONG / ENTRY_GAP / LEAD_LOC / DEC_MS of that decision), nothing else is written.
        MODE ON: F1A850 as 7's release (leader - dir * 8 m * rank, his rotation, his speed along dir in [0, 90 m/s]),
        LAND_T of retry_check = now (the landing is an explained own jump), OLS_VERIFY_MS later the landing check:
        away from the old place (> OLS_JUMP_M) -> LANDED and PASSED = 1 (7: IN at the tunnel, no second catch-up), back
        there -> SNAPPED (PASSED untouched: 7 catches up once in the tunnel). Never a second Part 5 teleport per run.
      * a run = RESETS of 7 unchanged and 13.41 not left (gate_miss of S2 ends it); RUNS counts the retries."""
    d = c.d
    c.label('ols_check')
    c.emit('817c2428'); c.imm(INTRO_SITES[1] + 5); c.branch('0f85', 'o_ret')   # only from the state-machine read
    c.emit('f605'); c.imm(d + fs.FLAGS); c.data.append(BITS[SUB_CODE]); c.branch('0f85', 'o_off')   # '9': off
    c.cmpi(O_MODE, OLS_OFF); c.branch('0f84', 'o_off')
    c.inc(O_CALLS)
    # ---- a new run: entering 13.41, or 7 reset its state (retry / new challenge instance) ----
    c.lda(EAX, RESETS)
    c.cmpi(O_INGATE, 0); c.branch('0f85', 'o_in')
    c.seti(O_INGATE, 1); c.sta(O_LRESETS, EAX); c.branch('e8', 'o_run_reset'); c.branch('e9', 'o_gated')
    c.label('o_in')
    c.emit('3b05'); c.imm(d + O_LRESETS); c.branch('0f84', 'o_gated')
    c.sta(O_LRESETS, EAX); c.inc(O_RUNS); c.branch('e8', 'o_run_reset')
    c.label('o_gated')
    c.emit('ff15'); c.imm(GETTICK_IAT); c.emit('85c0' '7501' '40'); c.sta(O_NOW, EAX)   # now (never 0)
    # a tunnel phase of 7 (also a masked / stale one) in this run: no OLS end afterwards
    c.cmpi(PHASE, 0); c.branch('0f85', 'o_phase')
    c.emit('803d'); c.imm(d + FORCED); c.emit('00'); c.branch('0f84', 'o_nophase')
    c.label('o_phase'); c.seti(O_SEEN_PHASE, 1)
    c.label('o_nophase')
    # ---- landing check of the own Part 5 teleport (mode ON only: VERIFY is set by the teleport) ----
    c.cmpi(O_VERIFY, 0); c.branch('0f84', 'o_v_end')
    c.lda(EAX, O_NOW); c.emit('2b05'); c.imm(d + O_V_T0); c.emit('3d'); c.imm(OLS_VERIFY_MS); c.branch('0f82', 'o_v_end')
    c.seti(O_VERIFY, 0)
    ai.lan_and_local(c, 'o_v_lost')                                  # edi = E, esi = V
    c.emit('3b35'); c.imm(d + O_VOWN); c.branch('0f85', 'o_v_lost')
    _fx_enter(c)
    c.mem('0f10', 0, ESI, 0x10A0); x.ld(1, O_TP_FROM); x.sub(0, 1); x.mov(1, 0); x.dot(0, 1)
    x.cmp(0, O_JUMP2F); c.branch('0f82', 'o_v_snap')                # within OLS_JUMP_M of the old place (or NaN)
    c.inc(O_LANDED); c.seti(PASSED, 1)                               # 7: this car is through (IN at the tunnel)
    c.branch('e9', 'o_v_fx')
    c.label('o_v_snap'); c.inc(O_SNAPPED)                            # restored: 7 stays armed for the tunnel
    c.label('o_v_fx'); _fx_exit(c); c.branch('e9', 'o_v_end')
    c.label('o_v_lost'); c.inc(O_V_LOST)
    c.label('o_v_end')
    # ---- HUD-state hide of the minimap (S1: REQ = requested of the latest 9015E0(10)) ----
    c.emit('803d'); c.imm(d + REQ); c.emit('00'); c.branch('0f85', 'o_req1')
    c.cmpi(O_HIDDEN, 0); c.branch('0f85', 'o_pend')
    c.seti(O_HIDDEN, 1); c.lda(EAX, O_NOW); c.sta(O_H_T0, EAX); c.inc(O_HIDES)
    c.ldg(EAX, INTRO_DATA + intro.TELEPORTS); c.sta(O_IC_TP0, EAX)   # intro_catchup's teleports so far
    c.branch('e9', 'o_pend')
    c.label('o_req1')
    c.cmpi(O_HIDDEN, 0); c.branch('0f84', 'o_pend')
    c.seti(O_HIDDEN, 0)
    c.lda(EAX, O_NOW); c.emit('2b05'); c.imm(d + O_H_T0); c.sta(O_DUR, EAX)
    _block(c, x)                                                     # 05.12. Part 6 (keeps eax = DUR)
    c.cmpi(O_SEEN_PHASE, 0); c.branch('0f85', 'o_h_phase')
    c.cmpi(O_DONE, 0); c.branch('0f85', 'o_h_again')
    c.cmpi(O_PENDING, 0); c.branch('0f85', 'o_pend')
    c.emit('3d'); c.imm(OLS_MIN_HIDE_MS); c.branch('0f82', 'o_h_short')
    c.emit('3d'); c.imm(OLS_MAX_HIDE_MS); c.branch('0f87', 'o_h_long')
    c.seti(O_PENDING, 1); c.lda(EAX, O_NOW); c.sta(O_P_T0, EAX); c.inc(O_ARMS); c.branch('e9', 'o_pend')
    c.label('o_h_short'); c.inc(O_SHORT); c.branch('e9', 'o_pend')
    c.label('o_h_long'); c.inc(O_LONG); c.branch('e9', 'o_pend')
    c.label('o_h_again'); c.inc(O_AGAIN); c.branch('e9', 'o_pend')
    c.label('o_h_phase'); c.inc(O_PHASE_SKIP)
    # ---- pending OLS end: decide once ----
    c.label('o_pend')
    c.cmpi(O_PENDING, 0); c.branch('0f84', 'o_ret')
    c.cmpi(O_SEEN_PHASE, 0); c.branch('0f85', 'o_late')              # the tunnel came first: 7 decides
    c.cmpi(O_HIDDEN, 0); c.branch('0f85', 'o_ret')                   # another HUD hide: wait (deadline runs on)
    c.lda(EAX, O_NOW); c.emit('2b05'); c.imm(d + O_P_T0)
    c.emit('3d'); c.imm(OLS_DEADLINE_MS); c.branch('0f87', 'o_late')
    c.emit('3d'); c.imm(OLS_GRACE_MS); c.branch('0f82', 'o_ret')
    c.sta(O_DEC_MS, EAX)                                             # ms after the hide end (decision / wait)
    c.ldg(EAX, INTRO_DATA + intro.TELEPORTS); c.emit('3b05'); c.imm(d + O_IC_TP0); c.branch('0f85', 'o_ic')
    ai.lan_and_local(c, 'o_wait')                                    # edi = E, esi = V (missing this frame: wait)
    c.cmpb(ESI, 0xA7C, 0); c.branch('0f85', 'o_wait'); c.cmpb(ESI, 0xA7D, 0); c.branch('0f85', 'o_wait')
    c.sta(O_VOWN, ESI); c.sta(O_OWNE, EDI)
    _fx_enter(c)
    c.branch('e8', 'gather')                                         # 7's scratch NUM/HV/SPD/POS/FWD/VEL (read below)
    c.seti(O_OWN, 0xFFFFFFFF); c.lda(EBP, NUM); c.xor(EBX); c.lda(EAX, O_VOWN)   # own index (own field, not OWN_IDX)
    c.label('o_oi')
    c.cmpr(EBX, EBP); c.branch('0f83', 'o_oi_end')
    c.idx('3b', EAX, HV); c.branch('0f85', 'o_oi_next')
    c.sta(O_OWN, EBX); c.branch('e9', 'o_oi_end')
    c.label('o_oi_next'); c.emit('43'); c.branch('e9', 'o_oi')
    c.label('o_oi_end')
    # leader: the human nearest to the entry trigger centre within OLS_LEADER_R (own fields, not LEAD / LEADBY / DIR)
    c.seti(O_LEAD, 0xFFFFFFFF); c.lda(EAX, O_LEADER_R2F); c.sta(O_BESTD, EAX); c.xor(EBX)
    c.label('o_e')
    c.cmpr(EBX, EBP); c.branch('0f83', 'o_e_end')
    c.emit('833c9d'); c.imm(d + HV); c.emit('00'); c.branch('0f84', 'o_e_next')
    c.mov(EDI, EBX); c.emit('c1e704')
    x.ldi(0, EDI, POS); x.ld(1, ENTRY_POS); x.sub(0, 1); x.mov(1, 0); x.dot(0, 1)   # xmm0 = |pos - entry|^2
    x.cmp(0, O_BESTD); c.branch('0f83', 'o_e_next'); c.branch('0f8a', 'o_e_next')  # not nearer (ties: lower index), NaN
    x.ra('f30f11', 0, O_BESTD); c.sta(O_LEAD, EBX)
    c.label('o_e_next'); c.emit('43'); c.branch('e9', 'o_e')
    c.label('o_e_end')
    c.lda(EDX, O_OWN); c.test(EDX); c.branch('0f88', 'o_d_nolead')   # own car not in the table
    c.lda(EBX, O_LEAD); c.test(EBX); c.branch('0f88', 'o_d_notols')  # nobody near the tunnel: not One Last Shot
    x.ra('f30f10', 0, O_BESTD); x.rr('f30f51', 0, 0); x.ra('f30f11', 0, O_ENTRYD)   # his distance to the entry (m)
    c.mov(EDI, EBX); c.emit('c1e704')                                # edi = L * 16
    x.ldi(4, EDI, FWD)                                               # not sampled / standing: his nose
    c.emit('f30f101c9d'); c.imm(d + SPD); x.cmp(3, VMIN); c.branch('0f82', 'o_dir')
    x.ldi(4, EDI, VEL); x.mov(5, 3); x.bcast(5); x.rr('0f5e', 4, 5)  # unit travel direction
    c.label('o_dir'); x.st(O_DIR, 4); c.seti(O_DIR + 12, 0)
    # the leader stands at the end of One Last Shot (portal), near its NIS locator
    x.ldi(0, EDI, POS); x.ld(1, O_LOC); x.sub(0, 1); x.mov(1, 0); x.dot(0, 1); x.ra('f30f11', 0, O_LEAD_LOC2)
    x.cmp(0, O_LOC_R2F); c.branch('0f8a', 'o_d_notols'); c.branch('0f83', 'o_d_notols')
    c.cmpr(EDX, EBX); c.branch('0f84', 'o_d_self')                   # the own car leads: never moved
    c.emit('c1e204')                                                 # edx = own * 16
    # behind him along his travel direction by at least OLS_BEHIND_M (target <= 8 m * rank behind him stays ahead)
    x.ldi(0, EDI, POS); x.ldi(1, EDX, POS); x.sub(0, 1); x.ld(1, O_DIR); x.dot(0, 1)
    x.ra('f30f11', 0, O_ALONG); x.cmp(0, O_BEHINDF); c.branch('0f82', 'o_d_near')
    # and at least OLS_BEHIND_M farther from the tunnel entry than he is (route progress)
    x.ldi(0, EDX, POS); x.ld(1, ENTRY_POS); x.sub(0, 1); x.mov(1, 0); x.dot(0, 1); x.rr('f30f51', 0, 0)
    x.ra('f30f5c', 0, O_ENTRYD); x.ra('f30f11', 0, O_ENTRY_GAP); x.cmp(0, O_BEHINDF); c.branch('0f82', 'o_d_near')
    c.cmpi(O_MODE, OLS_OBSERVE); c.branch('0f84', 'o_d_observe')     # count only: no teleport, nothing of 7 written
    # ---- teleport (7's release: target, rotation, speed) ----
    x.ldi(1, EDX, POS); x.st(O_TP_FROM, 1)
    x.ld(4, O_DIR)
    x.ldi(0, EDI, VEL); x.mov(1, 4); x.dot(0, 1); x.ra('f30f5f', 0, ZEROF)   # his speed along dir, >= 0
    x.cmp(0, VMAX); c.branch('0f86', 'o_speed')
    c.lda(EAX, O_OWN); c.emit('f30f100485'); c.imm(d + SPD); x.ra('f30f5d', 0, VMAX)   # own, <= V_MAX
    c.inc(O_CLAMPS)
    c.label('o_speed')
    x.ra('f30f11', 0, O_SPEED); x.bcast(0); x.mul(0, 4); x.st(VELOUT, 0); c.seti(VELOUT + 12, 0)
    c.movi(EAX, 1); c.xor(ECX)                                       # rank: 1 + lower humans, the leader not counted
    c.label('o_rank')
    c.emit('3b0d'); c.imm(d + O_OWN); c.branch('0f83', 'o_ranked')
    c.cmpr(ECX, EBX); c.branch('0f84', 'o_rank_next')
    c.emit('833c8d'); c.imm(d + HV); c.emit('00'); c.branch('0f84', 'o_rank_next')
    c.emit('40')
    c.label('o_rank_next'); c.emit('41'); c.branch('e9', 'o_rank')
    c.label('o_ranked'); c.sta(O_RANK, EAX)
    c.idx('8b', ESI, HV)                                             # esi = leader V
    for off in (0, 0x10, 0x20): c.mem('0f10', 0, ESI, 0x1070 + off); x.st(MATRIX + off, 0)
    x.ldi(0, EDI, FWD); x.mov(1, 4); x.dot(0, 1); x.cmp(0, ZEROF); c.branch('0f83', 'o_face')
    for off in (0, 0x20): x.ld(0, MATRIX + off); x.ra('0f57', 0, SIGN); x.st(MATRIX + off, 0)
    c.label('o_face')
    x.rr('f30f2a', 0, EAX); x.ra('f30f59', 0, GAPF); x.bcast(0); x.mul(0, 4)
    x.ldi(1, EDI, POS); x.sub(1, 0); x.st(MATRIX + 0x30, 1)
    c.emit('8b05'); c.imm(d + ONEF); c.emit('a3'); c.imm(d + MATRIX + 0x3C)
    c.emit('6a00' '6a01'); c.emit('68'); c.imm(d + ZEROV); c.emit('68'); c.imm(d + VELOUT)
    c.emit('68'); c.imm(d + MATRIX)
    c.lda(ECX, O_OWNE); c.branch('e8', intro.TELEPORT)               # F1A850(E, matrix, lin, ang 0, timed ghost 1, 0)
    c.inc(O_TELEPORTS)
    c.seti(O_VERIFY, 1); c.lda(EAX, O_NOW); c.sta(O_V_T0, EAX)
    c.sta(LAND_T, EAX)                                               # retry_check: its landing is an explained own jump
    c.branch('e9', 'o_decided')
    c.label('o_d_nolead'); c.inc(O_NO_LEAD); c.branch('e9', 'o_decided')
    c.label('o_d_notols'); c.inc(O_NOT_OLS); c.branch('e9', 'o_decided')
    c.label('o_d_self'); c.inc(O_LEAD_SELF); c.branch('e9', 'o_decided')
    c.label('o_d_near'); c.inc(O_NEAR); c.branch('e9', 'o_decided')
    c.label('o_d_observe'); c.inc(O_OBSERVED)
    c.label('o_decided'); c.seti(O_DONE, 1); c.seti(O_PENDING, 0)
    _fx_exit(c); c.emit('c3')
    c.label('o_ic'); c.inc(O_IC_DONE); c.seti(O_DONE, 1); c.seti(O_PENDING, 0); c.emit('c3')
    c.label('o_late'); c.inc(O_LATE); c.seti(O_DONE, 1); c.seti(O_PENDING, 0); c.emit('c3')
    c.label('o_wait'); c.inc(O_WAITS); c.emit('c3')
    c.label('o_off'); c.inc(O_OFF)
    c.label('o_ret'); c.emit('c3')
    c.label('o_run_reset')                                           # keeps every register (also from gate_miss)
    for off in (O_HIDDEN, O_PENDING, O_DONE, O_SEEN_PHASE, O_VERIFY): c.seti(off, 0)
    c.emit('c3')


def _block(c, x):
    """Part 6 (05.12., OFFLINE ONLY, MISSION-1341-ZUG-SIEG-2026-12-05.md), inline in ols_check at the end edge of a HUD hide
    (eax = DUR, ms; every GPR free, XMM kept by an own FXSAVE area). An OLS-like end (B_MODE on, no tunnel phase in this
    run, OLS_MIN_HIDE_MS <= DUR <= OLS_MAX_HIDE_MS) counts EDGES; the human nearest to the NIS locator (7's gather, BEST2)
    within OLS_R and intro_catchup in a scene (STATE 1) -> SAW_PAUSE = 1: intro_catchup ends this scene without a teleport
    (BLOCKS, IC_TP = its teleports then). Nobody within OLS_R -> FAR (race intro, other scenes: intro_catchup as before);
    intro_catchup not in a scene -> IDLE. Leaves eax = DUR for Part 5. No game state but intro_catchup's SAW_PAUSE."""
    d = c.d
    c.emit('833d'); c.imm(d + B_MODE); c.emit('00'); c.branch('0f84', 'b_end')          # RAM switch: off
    c.emit('833d'); c.imm(d + O_SEEN_PHASE); c.emit('00'); c.branch('0f85', 'b_end')    # after a tunnel phase: not OLS
    c.emit('3d'); c.imm(OLS_MIN_HIDE_MS); c.branch('0f82', 'b_end')
    c.emit('3d'); c.imm(OLS_MAX_HIDE_MS); c.branch('0f87', 'b_end')
    c.inc(B_EDGES); c.sta(B_DUR, EAX)
    _fx_enter(c)
    c.branch('e8', 'gather')                                         # 7's scratch NUM / HV / POS
    c.lda(EAX, B_INF); c.sta(B_BEST2, EAX); c.lda(EBP, NUM); c.xor(EBX)
    c.label('b_loop')
    c.cmpr(EBX, EBP); c.branch('0f83', 'b_loop_end')
    c.emit('833c9d'); c.imm(d + HV); c.emit('00'); c.branch('0f84', 'b_next')
    c.mov(EDI, EBX); c.emit('c1e704')
    x.ldi(0, EDI, POS); x.ld(1, O_LOC); x.sub(0, 1); x.mov(1, 0); x.dot(0, 1)       # xmm0 = |pos - locator|^2
    x.cmp(0, B_BEST2); c.branch('0f8a', 'b_next'); c.branch('0f83', 'b_next')       # not nearer, NaN
    x.ra('f30f11', 0, B_BEST2)
    c.label('b_next'); c.emit('43'); c.branch('e9', 'b_loop')
    c.label('b_loop_end')
    x.ra('f30f10', 0, B_BEST2); x.cmp(0, O_LOC_R2F)                  # nearest human within OLS_R? (flags survive fxrstor)
    _fx_exit(c)
    c.branch('0f83', 'b_far')
    c.emit('833d'); c.imm(INTRO_DATA + intro.STATE); c.emit('01'); c.branch('0f85', 'b_idle')
    c.emit('c705'); c.imm(INTRO_DATA + intro.SAW_PAUSE); c.imm(1)    # intro_catchup: this scene is a pause phase
    c.ldg(EAX, INTRO_DATA + intro.TELEPORTS); c.sta(B_IC_TP, EAX)
    c.inc(B_BLOCKS); c.branch('e9', 'b_end')
    c.label('b_far'); c.inc(B_FAR); c.branch('e9', 'b_end')
    c.label('b_idle'); c.inc(B_IDLE)
    c.label('b_end'); c.lda(EAX, O_DUR)


def block(code, data):
    data = data or code + 0x10000
    a, b = s1(code + S1_OFFSET, data), s2(code + S2_OFFSET, data, code + INIT_OFFSET)
    if len(a) > S2_OFFSET - S1_OFFSET or len(b) > INIT_OFFSET - S2_OFFSET: raise ValueError('stub overlap')
    out = a + b'\xcc' * (S2_OFFSET - len(a)) + b
    out += b'\xcc' * (INIT_OFFSET - len(out))
    out += fs.init_code(code + INIT_OFFSET, data, bits=BITS, ready_last=True)
    if len(out) > CODE_SPAN: raise ValueError('.t41cu exceeds its 0x2000 span (.t41cud would move)')
    return out


def intro_sites(read):
    """The three 'mov eax,[2880A0C]' of the shipped intro_catchup; raises if the intro code is not the shipped one."""
    expected = intro.make_code(INTRO_CODE, INTRO_DATA, HANDBK)
    got = bytearray(read(INTRO_CODE, len(expected)))
    for s in INTRO_SITES:                                            # a patched read ('call S2; nop') counts as shipped
        o = s - INTRO_CODE
        if got[o] == 0xE8 and got[o + 5] == 0x90: got[o:o + 6] = INTRO_READ
    if bytes(got) != expected: raise ValueError('intro_catchup code at 2BA1800 changed')
    if read(INTRO_DATA, len(intro.data_init())) != intro.data_init(): raise ValueError('intro_catchup data at 2BA3200 changed')
    sites = tuple(INTRO_CODE + m.start() for m in re.finditer(re.escape(INTRO_READ), expected))
    if sites != INTRO_SITES: raise ValueError('intro_catchup reads moved: %s' % [hex(s) for s in sites])
    for s in sites:
        if expected[s - INTRO_CODE + 6:s - INTRO_CODE + 8] != b'\x85\xc0': raise ValueError('no test eax,eax after %X' % s)
    return sites


def m_state(read):
    """'native' / 'patched' (0.7.14 + tunnel1341_minimap_proxy) / 'experiment' (jmp to the M wrapper)."""
    import tunnel1341_minimap_proxy_adapter as tm
    blk = read(M_BLOCK, M_BLOCK_END - M_BLOCK)
    if blk == tm.BLOCK_BYTES: return 'native'
    if blk == tm.BLOCK_BYTES.replace(tm.ORIGINAL, tm.PATCH): return 'patched'
    if blk[0] == 0xE9 and blk[5:] == b'\x90' * 14: return 'experiment'
    raise ValueError('901604 block changed')


def check(read):
    """read(address, size) -> bytes. Returns 'native' / 'patched'; raises on anything else."""
    for address, expected in ANCHORS:
        if read(address, len(expected)) != expected: raise ValueError('anchor %08X changed' % address)
    m_state(read)
    intro_sites(read)
    site = read(SITE, len(SITE_BYTES))
    reads = [read(s, 6) for s in INTRO_SITES]
    if site == SITE_BYTES and all(r == INTRO_READ for r in reads): return 'native'
    if site[0] == 0xE9 and site[5:] == b'\x90' * 5:
        code = SITE + 5 + struct.unpack('<i', site[1:5])[0] - S1_OFFSET
        if all(r == intro_patch(s, code) for s, r in zip(INTRO_SITES, reads)): return 'patched'
    raise ValueError('candidate 7 sites in a mixed state')


def patch_client(raw, ols_mode=None, block_mode=None):
    """Return (patched image, info). Input: the 0.7.14 client (with or without M) or the Experiment client.
    ols_mode: Part 5 MODE in .t41cud (None = OLS_MODE); block_mode: Part 6 B_MODE (None = BLOCK_MODE); the code is the
    same for every mode."""
    pe = PE32(bytes(raw))
    if check(pe.read) != 'native': raise ValueError('candidate 7 already applied')
    mode = OLS_MODE if ols_mode is None else ols_mode
    bmode = BLOCK_MODE if block_mode is None else block_mode
    out, code, data = append_sections(bytes(raw), block, data_init(mode, bmode), CODE_SECTION, DATA_SECTION)
    out = bytearray(out)
    p = PE32(bytes(out))
    def put(at, value):
        off = p.offset(at, len(value)); out[off:off + len(value)] = value
    put(SITE, site_patch(code))
    for s in INTRO_SITES: put(s, intro_patch(s, code))
    info = dict(code=hex(code), data=hex(data), s1=hex(code + S1_OFFSET), s2=hex(code + S2_OFFSET),
                init=hex(code + INIT_OFFSET), site=hex(SITE), intro_sites=[hex(s) for s in INTRO_SITES],
                m=m_state(pe.read), off_code=CODE_OFF, sub_code=SUB_CODE, catch_ms=CATCH_MS,
                retry=dict(data=hex(data + RETRY_BASE), jump_m=JUMP_M, win_ms=JUMP_WIN_MS),
                ols=dict(data=hex(data + OLS_BASE), mode=mode, mode_name={OLS_OFF: 'off', OLS_ON: 'on',
                         OLS_OBSERVE: 'observe'}.get(mode, '?'), ols_r=OLS_R, hide_ms=(OLS_MIN_HIDE_MS, OLS_MAX_HIDE_MS),
                         grace_ms=OLS_GRACE_MS, deadline_ms=OLS_DEADLINE_MS),
                block=dict(data=hex(data + BLOCK_BASE), mode=bmode, mode_name={BLOCK_OFF: 'off', BLOCK_ON: 'on'}.get(bmode, '?'),
                           ols_r=OLS_R, hide_ms=(OLS_MIN_HIDE_MS, OLS_MAX_HIDE_MS)))
    return bytes(out), info


def decode(raw):
    """Counters of .t41cud. A shorter raw (a v2 .t41cud of 0x400 bytes, before 29.11.) yields only the fields inside it.
    03.12.: the same keys for a 0x600 (4a1c4a6f) and a 0x700 raw; Part 5 is decode_ols."""
    d = {name: struct.unpack_from('<I', raw, off)[0] for name, off in COUNTERS if off + 4 <= len(raw)}
    d.update(forced=raw[FORCED], req=raw[REQ], flags=struct.unpack_from('<I', raw, fs.FLAGS)[0],
             entry_d=struct.unpack_from('<f', raw, ENTRYD)[0])
    if len(raw) >= OLS_BASE:
        d.update(ownslot=struct.unpack_from('<i', raw, OWNSLOT)[0], own_d=struct.unpack_from('<f', raw, OWN_D2)[0] ** 0.5)
    return d


def ols_layout_ok(raw):
    """True if raw (.t41cud, >= BLOCK_BASE bytes) carries Part 5 (03.12.): its constants at +6E0..+6FF. A 4a1c4a6f client
    (.t41cud 0x600, the rest of the page zero) or a shorter read gives False. 05.12.: Part 6 fields (+700..) not compared,
    so a 5ae8b683 client (Part 5 without Part 6) is True as well."""
    init = data_init()
    return len(raw) >= BLOCK_BASE and raw[O_LOC:BLOCK_BASE] == init[O_LOC:BLOCK_BASE]


def block_layout_ok(raw):
    """True if raw (.t41cud, >= DATA_SIZE bytes) carries Part 6 (05.12.): INF and MAGIC at +738..+73F. A 5ae8b683 client
    (Part 5 only, .t41cud 0x700, the rest of the page zero) gives False."""
    init = data_init()
    return len(raw) >= DATA_SIZE and raw[B_INF:DATA_SIZE] == init[B_INF:DATA_SIZE]


def decode_block(raw):
    """Part 6 fields of .t41cud (+700..+73F): BLOCK_COUNTERS, best (m from the NIS locator to the nearest human at the
    last OLS-like end; None before the first), mode_name. Check block_layout_ok first."""
    d = {name: struct.unpack_from('<I', raw, off)[0] for name, off in BLOCK_COUNTERS}
    best2 = struct.unpack_from('<f', raw, B_BEST2)[0]
    d.update(best=None if not d['edges'] or not 0.0 <= best2 < 1e29 else best2 ** 0.5,
             mode_name={BLOCK_OFF: 'off', BLOCK_ON: 'on'}.get(d['mode'], '?'))
    return d


def decode_ols(raw):
    """Part 5 fields of .t41cud (+600..+6FF): OLS_COUNTERS, lead / own_idx (-1 none) and the floats of the last decision:
    along (m behind the leader along his direction), entry_gap (m farther from the entry), lead_loc (leader - NIS locator,
    m), entry_d (leader - entry, m), speed (teleport speed, m/s); mode_name. Check ols_layout_ok first."""
    d = {name: struct.unpack_from('<I', raw, off)[0] for name, off in OLS_COUNTERS}
    f = lambda off: struct.unpack_from('<f', raw, off)[0]
    d.update(lead=struct.unpack_from('<i', raw, O_LEAD)[0], own_idx=struct.unpack_from('<i', raw, O_OWN)[0],
             along=f(O_ALONG), entry_gap=f(O_ENTRY_GAP), lead_loc=max(f(O_LEAD_LOC2), 0.0) ** 0.5, entry_d=f(O_ENTRYD),
             speed=f(O_SPEED), mode_name={OLS_OFF: 'off', OLS_ON: 'on', OLS_OBSERVE: 'observe'}.get(d['mode'], '?'))
    return d
