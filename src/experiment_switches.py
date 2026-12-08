"""0.7.15-EXPERIMENT (Claude 18.11.2026 night, topic H): tonight's fix candidates on top of the exact 0.7.14 package
images, every candidate switchable off with its own THERUN_FIX_OFF letter. Private, never published, NOT live-tested.

Client (input: build_handback_package.client_image = the 0.7.14 client 56dfa7c9):
  first .expsw/.expswd (one switch routine + one 0x40 wrapper per hooked place), then in this order:
    A  start_grid_alias_adapter   F1 v2 link side, mode HYBRID              slot 25906C4
    T  t_hero_151_candidate       1.51 jump track, mode ALL_CLIENTS         CALL EF21D7
                                  (08.12.: drop-in for start_grid_track_adapter - origin frame dropped, latch held)
    U  takeover_151_gate_adapter  1.51 takeover + camera gate (both bits)   slots 23E3214, 23E22EC
    Q  qtelbus_any_mode_switch    .qtelbus local hero in every mode         jne 2B92059
    J  jack_parent_vehicle_adapter J2, after F1 and .qtelbus                CALL 8188E7, CALL 818B17, slots 246F2B4, 25906C4
    K  scene_camera_gate_adapter  K1, the GUEST skips the 1.51 in-car shots slot 2581C2C
    E  stage_end_lan_continue     stage end in LAN: next chapter, no FE trip jmp 993654 (9 B), jmp 99C03B (7 B)
    G  racestart151_adapter       1.51 race start like solo, AFTER T:       CALL 2B8027A (G1 lanes, in .spnfix),
                                                                            CALL EF21D7 (G2 track, chains the T wrapper)
  25.11.2026 rebuild (LAUF-2026-11-25-STAND.md, binding letter plan), after G in this order:
    B  hill151_gate_adapter       1.51 hilltop scene only at the hilltop     slot 23E288C (SequenceEntity onEvent)
    Z  scene_load_hold_adapter    scene start held until the section loaded  slots 253E6D4, 253E8D4, 253E8BC, 253E8AC,
                                  (table 1.1/3.3/10.6/13.41, 10.31 observe;   CALL E60AF7 (frame)
                                  supersedes train106, which is NOT installed)
    Y  vegas352_rest_mesh_adapter 3.52 Jack mesh re-show, AFTER Z            slot 246F2B4 (chains the J wrapper),
                                                                            CALL 8D5E1D, CALL E60AF7 (chains the Z wrapper)
    M  tunnel1341_minimap_proxy   13.41 minimap manager follows requested    19-byte block 901604..901617 -> jmp wrapper
                                  visibility only (3-byte fix)              + 14 nop; fix/off = relocated block copies
    W  takeover_gate_table_adapter takeover table WITHOUT the 1.51 rows,     slots 248729C (native 990540), 23E288C (chains
                                  AFTER U, K and B (U stays the 1.51 letter) the B wrapper), 2581C2C (chains the K wrapper)
    X  track_slots_adapter        intro rows only (mode INTRO), AFTER T, G   CALL EF21D7 (chains the G wrapper)
  Each module's own patch_client runs unchanged (own checks, own sections, own defaults except F1 mode HYBRID as its
  report recommends). Afterwards the place it wrote is pointed at a wrapper:
      call routine; pushfd; test [flags],bit; jnz off; inc on; popfd; jmp <stub>
      off: inc off; popfd; jmp <exactly the previous target>
  Registers, EFLAGS and the stack are unchanged on both paths. Because every wrapper is installed right after its
  candidate, a later candidate chains to the WRAPPER (J2's previous car getter is the A wrapper): A and J switch
  independently. Q has no stub: its fix is 6 NOPs; here the 6 bytes become 'jmp wrapper; nop', the wrapper falls
  through (fix) or replays the original 'jne 2B920F1' with the restored flags of 'cmp [eax+28],3' (letter Q).
  E (task I) patches two inline instruction pairs, so 'the previous target' is a relocated copy of exactly those
  native pairs at .expsw+0x1000 ('lea ecx,[esp+0C]; call 226AB50; jmp 99365D' and 'mov ecx,esi; call 99BD80;
  jmp 99C042'). G2 is installed after T, so EF21D7 runs G wrapper -> G2 -> T wrapper -> T track -> .spnfix, and
  letter G alone falls back to the T wrapper (T and G switch independently).
  25.11.: chains through shared places, outermost first (every link is the previous wrapper, so letters stay independent):
      EF21D7   X wrapper -> X -> G wrapper -> G2 -> T wrapper -> T -> .spnfix
      23E288C  W wrapper -> W -> B wrapper -> B -> 447720        2581C2C  W wrapper -> W -> K wrapper -> K1 -> 11540A0
      E60AF7   Y wrapper -> Y frame -> Z wrapper -> Z frame -> E11B70
      246F2B4  Y wrapper -> Y slot -> J wrapper -> J2 SF -> .qtelbus
  M: the 3 bytes cannot hold a jump, so the whole native decision block 901604..901617 (no jump from outside into it,
  checked) becomes 'jmp wrapper' + nops; fix = the block as tunnel1341_minimap_proxy_adapter.patch_client left it,
  off = the native block, both relocated to .expsw+1040/+1060 (internal rel8 jumps only) followed by 'jmp 901617'.
  Bits above the low byte (B..X = 100..2000) are tested with 'test byte [flags+1],bit>>8' (same wrapper length).
Server (input: build_handback_package.server_final = the 0.7.14 server d6c61db3):
    V  vegas_qte_milestones   Fix A, .racemile rebuilt in place (custody class 6)
       HANDLER 12A3AC0 'jmp .racemile' -> wrapper: fix = rebuilt gate, off = a copy of the SHIPPED gate (same
       generator, same stats, own trampoline) at .expsv+0x1000. Reset/subworld hooks are unchanged (same stats layout).
    H  heli_outro_gather      13CE090 CALL -> wrapper: fix = .helio stub (review fix 18.11.: native 12E9BF0 only in
       challenge 11.4 4553fe47, every other race .sctele), off = Codex' .sctele group offset.
  25.11. rebuild, after H:
    I  atlas_tp_inputlock_adapter  input lock only for the entering player (2.5/3.3/12.2/12.32 rows). BELONGS TO W:
       the client takeover table frees a far partner from the AI, I gives him throttle/brake/steering back.
       jmp 1356831 -> wrapper: fix = .ipl stub, off = relocated 'cmp byte [edx+60],cl; je 1356870; jmp 1356836'
       at .expsv+2000.
    N  atlas_tp_warp_adapter       no section warp after a retry in 11.4/13.4: CALL 13E2A5C -> wrapper -> .wrp / 13E0130
    O  exit_all_table_adapter      'leave the car' for every human (3.53/10.5/10.6), LIVE TEST ONLY, recommended off:
       CALL 13E2BAE -> wrapper -> .exalltc / native selector 132AC60 (fix B vegas_qte_exit_all_adapter is not in it)
  26.11.2026 (AUTOWAHL-STAGE-ENDE-2026-11-26.md, TEAM-ZIEL-2026-11-26.md), after O:
    C  carselect_all_humans_gate   in-fiction car select (1.3, 3.53, 11.C, 12.C) goes on only after EVERY CURRENT
       human confirmed (part 2, departure=True: a human who left no longer blocks, checked at the next confirmation).
       No timeout yet: if the garage hangs, end the session and restart the server with C off.
       7 bytes at 13E7116 'jmp .csg; nop; nop' ->
       'jmp wrapper; nop; nop': fix = .csg stub (MODE .csgd+0 = 1), off = relocated native 'mov ecx,[ebx-0C];
       mov byte [ebx+0E],1; jmp 13E711D' at .expsv+2020.
    L  race_team_finish_scope      team finish: GUID table 1.2 (8f8d8f14) and 11.4 (4553fe47) ends the race for all
       when the first human finishes (counter FORCED .teamfst+0), chained BEFORE the shipped .racefin (1.51);
       05.12.: plus 13.41 (ea240523, shared win via .team4, MISSION-1341-ZUG-SIEG-2026-12-05.md):
       CALL 13CC31E -> wrapper -> .teamfin (no table hit -> jmp .racefin) / .racefin (letter L: only 1.51 as in 0.7.14)
  26.11. early (CHECKPOINT-KOOP-2026-11-26.md section 4), after L:
    1  checkpoint_coop_finish      checkpoint team finish 2.1/2.3B/4.1/6.22/9.22/12.32, ONE code for both hooks:
       CALL 13CC31E -> 1 wrapper -> .cpfin trigger (GUID table hit -> ForceEndRace 13CA160, else jmp L wrapper) /
       L wrapper (code 1 off). Chain: CALL -> 1 wrapper -> .cpfin -> L wrapper -> .teamfin -> .racefin.
       13E835A 'movss xmm1,[esi+4]' (5 B) -> 'jmp 1 wrapper': fix = .cpfin+200 time bank stub (own bank <= 0 takes
       the best positive bank of a finished / at least as far teammate), off = relocated 'movss xmm1,[esi+4];
       jmp 13E835F' at .expsv+2040. .cpfin/.cpfind are appended AFTER .expsv/.expsvd, because the trigger's
       fallback must be the L wrapper, which exists only once .expsv is placed.
    D  reserved for the client checkpoint team getter .teamcp v2 in checkpoint_coop_finish, only if needed, not wired.
       (02.12.: freed, not needed while code 1 holds; D is now the server crash guard, see the end of this list.)
  26.11. day (PAKET-EXPERIMENT-2026-11-18.md section 13: every finished candidate goes into the package), after 1:
    4  carselect_deadline_adapter  deadline 90 s for the gate C: GameMode::update 1404300 (9 B 'sub esp,3C; movss
       xmm0,[esp+40]') -> 'jmp 4 wrapper; nop x4': fix = .csdl stub (reads .csgd MASK first; with C off or MODE 0 the
       MASK stays 0 and the stub only counts CALLS), off = relocated original 9 bytes + 'jmp 1404309' at .expsv+2060.
       Own code, so the deadline alone can be switched off; without C it has no effect. .csdl/.csdld after .cpfind.
    5  convoy_spawn_adapter        start slots for humans 3/4 behind the authored roster (33 of 39 races), same 39-race
       list as the shipped S2 (.spngrid/.spnpose, reproduced from config/story-spawn-stage2-events.json before use):
       CALL 13D6446 -> 5 wrapper -> .cvgrid selector / .spngrid;  127EAA1 'jmp .spnpose; nop x4' -> 'jmp 5 wrapper;
       nop x4' -> .cvgrid+1000 matrix / .spnpose. Both hooks read the same flag, so selector and matrix always pair
       (convoy with convoy stats .cvstat, S2 with .spnstat). Humans 1/2 keep the S2 slots and poses (2-human proof:
       test_experiment_switches.ConvoySpawn on the built bytes).
  Client, 26.11. day, after X:
    2  altcode26_cooptmr_own_record  .cooptmr (98CF9C, 'jmp .cooptmr; nop') -> 'jmp 2 wrapper; nop': fix = .ac26tm
       (own record native, foreign record skipped when an own one exists, otherwise Codex' .cooptmr), off = .cooptmr.
       The wrapper keeps EFLAGS, the fix needs ZF of 'cmp [esi],eax'.
    3  altcode26b_battle_rival_guard Eliminator START filter (990A50, 'jmp .btlphg; nop') -> 'jmp 3 wrapper; nop':
       fix = .btlrg (drops only a START for the running rival with time left, else the relocated native 6 bytes),
       off = Codex' .btlphg. Bit 10000, the first above the low word ('test byte [flags+2],1').
  27.11. (PAKET-EXPERIMENT-2026-11-18.md section 15, the two reviewed candidates, both on in the preselection):
    7  tunnel1341_catchup_adapter (client, AFTER the finished wrappers: no wrapper, the candidate reads THERUN_FIX_OFF
       with its OWN routine copy, fix_switches.EXPERIMENT_CLIENT_OWN_BITS): 901617 'jmp S1' (true minimap state next to
       M into .t41cud) and the three intro_catchup reads 2BA1A59/2BA1BFA/2BA1DAF 'call S2; nop' (13.41 catch-up per
       player). Code 7 switches the whole candidate off, comparison code 9 keeps only part 1 (catch-up at the first
       exit as before). New sections .t41cu/.t41cud after .btlrgd.
    C  carselect_garage_cars_hold (server, AFTER the finished wrappers, no code of its own: both stubs test the C bit
       with the experiment switch routine and read .csgd MODE): H1 12A3AC0 'jmp V wrapper' -> 'jmp .csgc' = HEAD link
       in front of the V chain (12A3AC0 -> .csgc -> V wrapper -> .racemile / shipped copy), H2 13E1110 ServerChallenge
       SetState entry 'jmp .csgc+400; nop x3'. The 5 garage cars disappear only after the last confirmation or with the
       release (C, deadline 4, native fallbacks of C). New sections .csgc/.csgcd after .cvstat.
  27.11. abends (PAKET-EXPERIMENT-2026-11-18.md section 16):
    7  tunnel1341_catchup_adapter is the v2 ('Nachbesserung 27.11.': leader by the entry trigger, phase kept over an early
       UnhideAll while the own catch-up is pending); same sites, sections and codes.
    6  garage_unlock_native_adapter (client, AFTER 7, own routine copy, fix_switches.EXPERIMENT_CLIENT_GARAGE_BITS):
       the frame CALL E60AF7 'call Y wrapper' -> 'call .gunlk' = HEAD link in front of the Y/Z chain (E60AF7 -> 6 wrapper
       -> unlock stub -> Y wrapper -> ... -> E11B70). The garage unlock of Unlock-Coop-Garage.ps1 (same 160 writes, all
       or nothing) in the game's frame; with 6 off the wrapper jumps straight to the Y wrapper and the launcher starts
       the script as before. New sections .gunlk/.gunlkd after .t41cud.
  29.11. (QTE-SHM-VERDRAHTUNG-2026-11-29.md, SPEICHERZUGRIFFE-INS-SPIEL-PLAN-2026-11-27.md step 2):
    8  qte_shm_adapter (client, AFTER 6, own routine copy, QTE_SHM_BITS below; off in the launcher preset QEHO680F): the HUD
       mask CALL 8D2FF5 'call .qtehud' -> 'call .qteshm' = HEAD link in front of the shipped QTE mirror (8D2FF5 -> 8 wrapper
       -> mirror stub -> .qtehud -> 57B5B0). The stub opens the named page THERUN_COOP_SHM once and copies the static
       SEND/RECV fields to/from it; without the variable or on any open failure it stays on the static block. With 8 off
       the wrapper jumps straight to .qtehud (the static block only, qte_mirror_net.ps1 as before). New sections
       .qteshm/.qteshmd after .gunlkm. The bits live here, not in fix_switches (checked against every *_BITS there).
  29.11. (VERDRAHTUNG-2026-11-29.md, GARAGE-MENU-2026-11-29.md):
    6  garage_unlock_menu_adapter (client, right AFTER the E60AF7 link of 6 and BEFORE 8, no code of its own): a second
       HEAD link at the Client::update CALL E6073A 'call E5C950' -> 'call .gunlkm' (E6073A -> 6 wrapper with the .gunlk
       routine and .gunlkd flags -> pre stub -> the same unlock body -> post stub -> E5C950). E6073A runs on every update,
       in the frontend too, so code 6 also unlocks in the menu before the first stage; E60AF7 stays byte-identical.
       New section .gunlkm (code only, counters in spare .gunlkd bytes +100..+11F) after .gunlkd.
  03.12. (JACK-REBIND-VERDRAHTUNG-2026-12-03.md, JACK-ENDSZENE-2026-12-02.md), the LAST client link, AFTER the header move:
    Y  jack_mesh_rebind_adapter (client, no code of its own, follows Y with the .expsw routine and flags): HEAD link at the
       mesh onEvent base call 8D5DF9 'call 1187FF0' -> 'call .jkrbc' (Y switch -> stub .jkrbc+40: native base onEvent
       first, then for Enable of a latched hero mesh in a connected LAN story challenge count alive/missing and, by MODE,
       Hide 8D1FF0 + Show through the 8D5E1D chain = the Y wrapper). Shipped in MODE 0 (count only, JACK_REBIND_MODE
       below): every register, flag and mesh byte as without the link, only the .jkrbd counters move. With Y off the
       wrapper jumps straight to 1187FF0. New sections .jkrbc/.jkrbd after .qteshmd (2 of the 5 header slots).
Server, 29.11. (VERDRAHTUNG-2026-11-29.md, VEGAS-352-VERKEHRSHALT-2026-11-29.md), AFTER the garage cars hold:
    0  vegas352_traffic_hold_adapter (own routine copy, VEGAS_TRAFFIC_BITS below; off in the launcher preset QEHO680F):
       3.52 traffic end EventSync 98c1af74 (and 87b1506a) fires only when every current human reported, timeout 20 s.
       Two HEAD links in front of the finished chains: 12A3AC0 'jmp .csgc' -> 'jmp .v352t' (0 wrapper -> hold stub ->
       .csgc -> V wrapper -> .racemile / shipped copy) and 1404300 'jmp 4 wrapper' -> 'jmp .v352t+40' (0 wrapper ->
       tick stub -> 4 wrapper -> .csdl / replay). With 0 off both wrappers jump straight on. New sections .v352t/.v352td
       after .csgcd. The bits live here, not in fix_switches (checked against every *_BITS there and QTE_SHM_BITS).
Server, 29.11. late (GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md, GARAGE-SERVER-SHM-2026-11-29.md), AFTER code 0 (last link):
    F  garage_server_shm_adapter (own routine copy, GARAGE_SERVER_BITS below; off in the launcher preset QEHO680F): the
       three callers of the car-key getter 13EAF90 (S1 13CDC0F, S2 13D6432, S3 13D671D) 'call 13EAF90' -> 'call .garsrv'
       (F wrapper -> getter stub: wish of the human's slot from the named page THERUN_COOP_SERVER_GARAGE_SHM, else native)
       and the spawn completion 13CDFA0 'call 13EAF50' -> 'call .garsrv+40' (F wrapper -> report stub -> 13EAF50). No
       .expsv wrapper, no chain, no live tool at these four sites; 13EAF90/13EAF50 stay byte-identical (the garage window
       keeps its process-write (WPM) fallback). With F off both wrappers jump straight to 13EAF90 / 13EAF50. New sections
       .garsrv/.garsrvd after .v352td. The bits live here (checked against every *_BITS of fix_switches, 8 and 0).
Server, 02.12. late (VERDRAHTUNG-2026-12-02.md), AFTER F, in this order:
    5  story_grid_151_hero_adapter (S1, no code of its own, follows code 5 through the .expsv routine and flags, on in
       the preset QEHO680F): HEAD link at 13D6446 'call <5 wrapper>' -> 'call .h151s1' (stub -> 5 wrapper -> .cvgrid /
       .spngrid). In 1.51 LAN the story player (host_first_human: THERUN_HOST_NAME) gets the solo slot #7, every other
       race and every other caller is register-identical. New sections .h151s1/.h151s1d after .garsrvd.
    D  gamemode_lan_kick_guard_adapter (own routine copy, LAN_KICK_BITS below; ON in the preset QEHO680F): crash guard
       for the native 60 s 'ready' timeout of GameMode::update (SERVER-ABSTURZ-CHECKPOINT-2026-12-02.md, crash 1A4A5A3):
       14043AE 7 bytes -> 'jmp .lankick; nop; nop' (D wrapper -> loop guard: no Blaze session -> skip the first kick loop
       / with D off the relocated 7 bytes) and the second caller 13F2305 'call 13CAF90' -> 'call .lankick+40' (D wrapper
       -> call guard: no Blaze session -> 'ret 8' / with D off 13CAF90). No .expsv wrapper, no chain, no live tool at
       either site. New sections .lankick/.lankicd after .h151s1d, LAST link.
    05.12. (S1-NEU-2026-12-05.md): S1-neu instead of S1, same head link and code 5, only the slot: S1_TARGET_SLOT = 1
       (host on #2, the AI keeps #7; the old S1 put the host on #7 and took away his control live).
Client, 05.12. (JACK-SICHTBAR / QUIT-SELECT / S1-NEU-2026-12-05.md), AFTER the Jack rebind, LAST pair:
    client_pair_0512 = ONE shared pair .p0512c/.p0512d (2 of the 3 header slots left after the header move, 1 stays free):
       Y  jack_scene_show_adapter  8C7BE1 9 bytes -> jmp Y wrapper (.expsw routine/flags) -> show stub / native replay;
                                   JACK_SHOW_MODE 3 (show rule + drivers rule)
       -  quit_select_lan_adapter  887A60 (Quit MP -> single-player quit) and 8F79E0 (Select: own car only) in a connected
                                   LAN client; no letter left, QUIT_SELECT_MODES (1, 1) are the switch
       A  scene_swap_151_candidate vtable slot 25906C8 (ClientNFSActorSpawner vt+28, EE1FD0) -> A wrapper -> swap stub
                                   (1.51: #7 <-> #2 scene roles, the host car plays the hero) / EE1FD0; SCENE_SWAP_MODE 1
       05.12. night: parenting_child_guard 8149AB / 814A47 (PARENTING_LOOP_MODE / PARENTING_GUARD_MODE, no letter)
       06.12.: checkpoint_music_stage_adapter 5D7127 (SoundEntity::event, timed-race music only moves up a stage in a
               connected LAN client; CHECKPOINT_MUSIC_MODE 1, no letter)
       08.12.: A  scene_ai_relay_adapter vtable slots 247E9C4 / 247E9D4 (ClientVehicleInteractionEntity onEvent 8D3EB0 /
               destructor 8CA8C0) -> A wrappers -> relay (in-race NIS: the AI drives the own car when it is no scene car
               and not the F1 hero, SZENEN-KI-FUER-ALLE-2026-12-08.md) / 8D3EB0 / 8CA8C0; SCENE_AI_RELAY_MODE 0x3B
  Codes: letters A-Z and (26.11.) digits 0-9 (fix_switches.CODES); assigned digits 0 1 2 3 4 5 6 7 8 9; with F (29.11.)
  every code was taken except D (reserved); 02.12.: D is the crash guard, all 36 codes are assigned (33 in the launcher
  catalog, P R S are the hidden 0.7.14 letters); fix_switches.RESERVED is empty.
Switch routine: fix_switches.init_code (own copy, own flags word, ready_last) at +0x400 of each experiment section,
KERNEL32!GetEnvironmentVariableA through IAT 2A8B850 (checked by name in client and server). The 0.7.14 routine for
P/R/S stays untouched. Data: counters (on, off) per wrapper at +8*i, fix_switches FLAGS/READY/BUF/NAME at +1C0.
Nothing here installs, starts or writes anything outside the returned bytes.
"""
import hashlib
import struct
from checkpoint_humans_adapter import Code
from patch_cutscene_ai import append_sections
from pe_image_readonly import PE32
import fix_switches as fs

CLIENT_0714 = '56dfa7c97c617ba813113a24eb84fb3576527a7c9c3063f465f4957f1fae8108'
SERVER_0714 = 'd6c61db35405544a5e1b9a024e7e31387f08e0e5c1f17a3f57c1087f1cbcd9fc'
GETENV_IAT = fs.GETENV_IAT
GETENV_NAME = ('KERNEL32.DLL', 'GetEnvironmentVariableA')
ENTRY, INIT_OFFSET, DATA_SIZE = 0x40, 0x800, 0x200   # 25.11.: routine moved from +400 to +800 (28 client wrappers)
SHIPPED_GATE_OFFSET = 0x1000                    # server: copy of the 0.7.14 .racemile code (letter V off)
REPLAY_OFFSET = 0x1000                          # client: relocated native pairs of the two E sites (letter E off)
MINIMAP_FIX_OFFSET, MINIMAP_OFF_OFFSET = 0x1040, 0x1060   # client: relocated 901604 block, fixed / native (letter M)
INPUTLOCK_REPLAY_OFFSET = 0x2000                # server: relocated 'cmp [edx+60],cl; je' of 1356831 (letter I off)
CARSELECT_REPLAY_OFFSET = 0x2020                # server (26.11.): relocated 7 native bytes of 13E7116 (letter C off)
CHECKPOINT_BANK_REPLAY_OFFSET = 0x2040          # server (26.11. early): relocated 'movss xmm1,[esi+4]' of 13E835A (code 1 off)
DEADLINE_REPLAY_OFFSET = 0x2060                 # server (26.11. day): relocated 9 bytes of 1404300 (code 4 off)
BATTLE_SECTIONS = (b'.btlrg', b'.btlrgd')        # client (26.11. day): code 3 stub + counters
CONVOY_SECTIONS = (b'.cvgrid', b'.cvstat')       # server (26.11. day): code 5 selector (+0) and matrix (+CONVOY_MATRIX_OFFSET)
CONVOY_MATRIX_OFFSET, CONVOY_STATS_SIZE = 0x1000, 192
CLIENT_SECTIONS, SERVER_SECTIONS = (b'.expsw', b'.expswd'), (b'.expsv', b'.expsvd')
# wrapper order = entry index (client)
CLIENT_HOOKS = (('A', 'slot', 0x25906C4), ('T', 'call', 0xEF21D7), ('U', 'slot', 0x23E3214), ('U', 'slot', 0x23E22EC),
                ('Q', 'jcc', 0x2B92059), ('J', 'call', 0x8188E7), ('J', 'call', 0x818B17), ('J', 'slot', 0x246F2B4),
                ('J', 'slot', 0x25906C4), ('K', 'slot', 0x2581C2C),
                ('E', 'jmp', 0x993654), ('E', 'jmp', 0x99C03B), ('G', 'call', 0x2B8027A), ('G', 'call', 0xEF21D7),
                # 25.11. rebuild
                ('B', 'slot', 0x23E288C),
                ('Z', 'slot', 0x253E6D4), ('Z', 'slot', 0x253E8D4), ('Z', 'slot', 0x253E8BC), ('Z', 'slot', 0x253E8AC),
                ('Z', 'call', 0xE60AF7),
                ('Y', 'slot', 0x246F2B4), ('Y', 'call', 0x8D5E1D), ('Y', 'call', 0xE60AF7),
                ('M', 'jmp', 0x901604),
                ('W', 'slot', 0x248729C), ('W', 'slot', 0x23E288C), ('W', 'slot', 0x2581C2C),
                ('X', 'call', 0xEF21D7),
                # 26.11. day: '2' .cooptmr own record, '3' Eliminator START after a retry
                ('2', 'jmp', 0x98CF9C), ('3', 'jmp', 0x990A50),
                # 08.12. night: '2' also the try-again getter (CHECKPOINT-TRYAGAIN-2026-12-08.md, wrapper entry 30)
                ('2', 'call', 0x991237))
SERVER_HOOKS = (('H', 'call', 0x13CE090), ('V', 'jmp', 0x12A3AC0),
                ('I', 'jmp', 0x1356831), ('N', 'call', 0x13E2A5C), ('O', 'call', 0x13E2BAE),
                # 26.11.: C car select for every human, L team finish 1.2/11.4 (chains .racefin)
                ('C', 'jmp', 0x13E7116), ('L', 'call', 0x13CC31E),
                # 26.11. early: checkpoint team finish, AFTER L (the off target of the 1 call wrapper is the L wrapper)
                ('1', 'call', 0x13CC31E), ('1', 'jmp', 0x13E835A),
                # 26.11. day: '4' deadline for C (GameMode::update), '5' start slots humans 3/4 (both S2 places)
                ('4', 'jmp', 0x1404300), ('5', 'call', 0x13D6446), ('5', 'jmp', 0x127EAA1))
LETTERS = {
    'A': ('F1 Startplatz-Alias (Link-Seite, Hybrid); 05.12.: dazu 1.51-Szenentausch #7<->#2 (S1-neu Client, client_pair_0512); 08.12.: Szenen-KI-Relais', 'start_grid_alias_adapter'),
    'T': ('1.51 Sprung-Spur auf das eigene Auto; 08.12.: Ursprungs-Bild verworfen, Spur haelt bis zum Szenenende', 't_hero_151_candidate'),
    'U': ('1.51 KI-Uebernahme und Sprung-Kamera nur am Trigger', 'takeover_151_gate_adapter'),
    'Q': ('.qtelbus: eigene Figur in allen Modi', 'qtelbus_any_mode_switch'),
    'J': ('J2 Jack im eigenen Auto (ParentVehicle)', 'jack_parent_vehicle_adapter'),
    'K': ('K1 Gast ueberspringt die 1.51-Innenraum-Shots', 'scene_camera_gate_adapter'),
    'E': ('Stage-Ende im LAN direkt ins naechste Kapitel (kein Frontend-Umweg)', 'stage_end_lan_continue'),
    'G': ('1.51-Rennstart wie im Solo (Garagen-Ausfahrt G1, Bergkuppe G2)', 'racestart151_adapter'),
    'B': ('1.51 Huegel-Tor: Bergkuppen-Szene nur fuer den Spieler an der Kuppe', 'hill151_gate_adapter'),
    'Z': ('Szenen-Lade-Halt: Szene wartet, bis der Abschnitt geladen ist (1.1, 3.3, 10.6, 13.41; ersetzt train106)', 'scene_load_hold_adapter'),
    'Y': ('3.52 Jack-Mesh neu anzeigen, sobald die eigene Figur lokal ist (nach Z); 05.12.: dazu Jack in Szenen aus dem Auto sichtbar (client_pair_0512)', 'vegas352_rest_mesh_adapter'),
    'M': ('13.41 Tunnel: Minikarte folgt nur der Sichtbarkeit (kein 30-fps-Limit)', 'tunnel1341_minimap_proxy_adapter'),
    'W': ('KI-Uebernahme und Szene nur am Trigger, Tabelle ohne 1.51 (1.2, 2.5, 3.3, 5.1, 10.5, 12.2, 12.32; mit I)', 'takeover_gate_table_adapter'),
    'X': ('Spur-Tabelle: Intro-Spuren 2.5, 6.1, 6.21 auf das Host-Auto (nach T und G)', 'track_slots_adapter'),
    'H': ('Server: kein Gruppenversatz beim Renn-Outro', 'heli_outro_gather'),
    'V': ('Server: 3.52-Festnahme zaehlt einmal pro Lauf', 'vegas_qte_milestones'),
    'I': ('Server: Eingabesperre nur fuer den Spieler am Trigger (gehoert zu W)', 'atlas_tp_inputlock_adapter'),
    'N': ('Server: kein Abschnitts-Sprung nach einem Retry in 11.4 und 13.4', 'atlas_tp_warp_adapter'),
    'O': ('Server: Aussteigen fuer alle (3.53, 10.5, 10.6), nur Live-Test, empfohlen aus', 'exit_all_table_adapter'),
    # 26.11.: C and L (D stays reserved for the client checkpoint getter .teamcp, fix_switches.RESERVED)
    'C': ('Server: Autowahl (1.3, 3.53, 11.C, 12.C) geht erst weiter, wenn alle aktuellen Menschen bestaetigt haben; wer weggeht, blockiert nicht mehr (Freigabe bei der naechsten Meldung); Frist 90 s ueber Code 4 (mit 4 aus ohne Frist); Garagenautos verschwinden erst nach der letzten Bestaetigung oder mit der Freigabe (auch Frist 4); haengt die Garage: Sitzung beenden, Server mit C aus neu starten', 'carselect_all_humans_gate'),
    'L': ('Server: Team-Ziel 1.2, 11.4 und 13.41 (erster Mensch im Ziel beendet fuer alle, in 13.41 gewinnt der Mitspieler mit; Tabelle vor .racefin)', 'race_team_finish_scope'),
    # 26.11. early: first digit code (CHECKPOINT-KOOP-2026-11-26.md section 4)
    '1': ('Server: Team-Ziel Checkpoint 2.1/2.3B/4.1/6.22/9.22/12.32 (erster Mensch im Ziel beendet fuer alle, Zeitkonto vom Mitspieler)', 'checkpoint_coop_finish'),
    # 26.11. day: every finished candidate in the package (PAKET-EXPERIMENT-2026-11-18.md section 13)
    '2': ('Checkpoint-Timer (.cooptmr) zeigt den eigenen Satz, nicht die Zeit von Spieler 0; 08.12.: TRY-AGAIN-Urteil 991237', 'altcode26_cooptmr_own_record'),
    '3': ('Eliminator: neuer START nach Retry kommt an, verworfen wird nur der doppelte START des laufenden Gegners (Codex .btlphg)', 'altcode26b_battle_rival_guard'),
    '4': ('Server: Frist 90 s fuer die Autowahl C ab der ersten Bestaetigung, dann weiter wie nativ (ohne C wirkungslos)', 'carselect_deadline_adapter'),
    # 02.12. late: S1 (story_grid_151_hero_adapter, 1.51 host on the solo slot #7) has no code of its own, it follows 5
    # 05.12.: S1-neu (host on #2, S1_TARGET_SLOT) instead of the old S1
    '5': ('Server: Startplaetze fuer Mensch 3 und 4 hinter dem Roster (33 von 39 Rennen), Mensch 1 und 2 wie bisher; '
          'dazu 1.51: der Host bekommt im LAN Platz #2, die KI behaelt den Solo-Platz #7 (S1-neu, Erkennung ueber THERUN_HOST_NAME; '
          'Szenen ueber den Client-Tausch unter A)', 'convoy_spawn_adapter'),
    # 27.11. abends (section 16): client code of the adapter's own routine copy (fix_switches.EXPERIMENT_CLIENT_GARAGE_BITS)
    '6': ('Garagenautos im Spiel freischalten (statt Unlock-Coop-Garage.ps1; mit 6 aus startet der Launcher das Skript wie bisher)', 'garage_unlock_native_adapter'),
    # 27.11. (section 15): client codes of the candidate's own routine copy (fix_switches.EXPERIMENT_CLIENT_OWN_BITS)
    '7': ('13.41 Tunnel: Nachholen je Spieler, auch mit M (intro_catchup liest den echten Minikarten-Zustand); 08.12.: Teil 7 Pause', 'tunnel1341_catchup_adapter'),
    '9': ('13.41 Tunnel: nur Teil 1 von 7, Nachholen erst bei der ersten Ausfahrt (Vergleichscode)', 'tunnel1341_catchup_adapter'),
    # 29.11. (QTE-SHM-VERDRAHTUNG-2026-11-29.md): client code of the adapter's own routine copy (QTE_SHM_BITS below)
    '8': ('QTE-Spiegel ueber eine eigene Seite des Spiels (THERUN_COOP_SHM) statt Prozesszugriff; mit 8 aus statischer Block und qte_mirror_net.ps1 wie bisher', 'qte_shm_adapter'),
    # 29.11. (VERDRAHTUNG-2026-11-29.md): server code of the adapter's own routine copy (VEGAS_TRAFFIC_BITS below)
    '0': ('Server: 3.52 Verkehrs-Ende erst, wenn alle Menschen gemeldet haben (Frist 20 s)', 'vegas352_traffic_hold_adapter'),
    # 29.11. late (GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md): server code of the adapter's own routine copy (GARAGE_SERVER_BITS below)
    'F': ('Server: Garagenautos je Mensch aus der Seite des Garage-Fensters (THERUN_COOP_SERVER_GARAGE_SHM) statt Prozesszugriff; mit F aus schreibt das Fenster wie bisher', 'garage_server_shm_adapter'),
    # 02.12. late (VERDRAHTUNG-2026-12-02.md): server code of the adapter's own routine copy (LAN_KICK_BITS below), was reserved
    'D': ('Server: Absturz-Schutz nach einem Level-Wechsel (60 s ohne bereit: kein Blaze-Kick hinter der LAN-Sitzung, Absturz 1A4A5A3); mit D aus bleibt der native Absturz', 'gamemode_lan_kick_guard_adapter'),
}
GARAGE_SECTIONS = (b'.csgc', b'.csgcd')          # server (27.11.): carselect_garage_cars_hold, follows C
TUNNEL_SECTIONS = (b'.t41cu', b'.t41cud')        # client (27.11.): tunnel1341_catchup_adapter, codes 7 / 9
GARAGE_UNLOCK_SECTIONS = (b'.gunlk', b'.gunlkd')  # client (27.11. abends): garage_unlock_native_adapter, code 6
QTE_SHM_SECTIONS = (b'.qteshm', b'.qteshmd')     # client (29.11.): qte_shm_adapter, code 8
GARAGE_MENU_SECTION = b'.gunlkm'                 # client (29.11.): garage_unlock_menu_adapter, code 6 (no own data section)
VEGAS_TRAFFIC_SECTIONS = (b'.v352t', b'.v352td')  # server (29.11.): vegas352_traffic_hold_adapter, code 0
GARAGE_SERVER_SECTIONS = (b'.garsrv', b'.garsrvd')  # server (29.11. late): garage_server_shm_adapter, code F
HERO151_SECTIONS = (b'.h151s1', b'.h151s1d')      # server (02.12. late): story_grid_151_hero_adapter (S1), follows 5
LAN_KICK_SECTIONS = (b'.lankick', b'.lankicd')    # server (02.12. late): gamemode_lan_kick_guard_adapter, code D
JACK_REBIND_SECTIONS = (b'.jkrbc', b'.jkrbd')     # client (03.12.): jack_mesh_rebind_adapter, follows Y
# 03.12.: MODE of the Jack mesh rebind (= the initial .jkrbd+0 dword, nothing else in the build depends on it):
#   0 = count only (alive/missing at every Enable of a latched hero mesh, no behaviour change; shipped for the live probe),
#   1 = re-bind only a dead/missing target, 3 = always re-bind (moves Jack to the figure the hero link resolves to now).
# Switching to 1 or 3 later is this constant alone (test_experiment_switches.JackRebindLink proves the one-dword delta).
JACK_REBIND_MODE = 0
# 05.12. (JACK-SICHTBAR / QUIT-SELECT / S1-NEU-2026-12-05.md): the three client fixes of 05.12. in ONE shared pair
# (client_pair_0512): 2 of the 3 header slots left after the header move, 1 stays free. Each MODE is the initial dword in
# .p0512d, nothing else in the build depends on it (test_client_pair_0512 proves the one-dword deltas).
CLIENT_PAIR_0512_SECTIONS = (b'.p0512c', b'.p0512d')
JACK_SHOW_MODE = 3          # jack_scene_show_adapter: 3 = show rule + drivers rule (both), 1 show only, 2 drivers only, 0 count
QUIT_SELECT_MODES = (1, 1)  # quit_select_lan_adapter MODE_QUIT, MODE_SELECT: 1 = fix in a connected LAN client, 0 = native
SCENE_SWAP_MODE = 1         # scene_swap_151_candidate: 1 = swap #7<->#2 in 1.51, 2 = observe only, 0 = native
# 05.12. night (ABSTURZ-GAST-151-2026-12-05.md F1): guard of the parenting 'additional children' loop 814A47 in the same
# pair (parenting_child_guard, no letter): 1 = skip a child whose pose buffers are gone (the guest crash at the end of the
# 1.51 intro), 0 = native. One dword (.p0512d+300), like the other MODEs.
PARENTING_GUARD_MODE = 1
# 05.12. night (ANT-EIGENES-AUTO-151-2026-12-05.md F-K): the same loop is skipped in a connected LAN client (8149AB ->
# 814C6C): the scene cameras stay in world coordinates as in every LAN build before a813952c (the host's own car gave a
# parent matrix near the origin: camera over the bay). 1 = skip in LAN, 0 = native. One dword (.p0512d+318).
# 06.12. (live test cf59dba1): 2 = skip only on the LAN HOST (THERUN_COOP_ROLE, read once); with 1 the guest saw the empty
# street where the host car drives out, with the native loop (05.12.) the guest's scene was right. The guest runs the
# loop, the guard above catches the crash.
PARENTING_LOOP_MODE = 2
# 06.12. (CHECKPOINT-MUSIK-2026-12-06.md): timed-race music filter in the same pair (checkpoint_music_stage_adapter, no
# letter, SoundEntity::event 5D7127): a stage event of MX_TimedRace_All reaches the song only when it is higher than the
# stage already played (stage 1 = race start always, equal once after a death state), so a second player at the same
# checkpoint no longer restarts the section. 1 = filter in a connected LAN client, 2 = observe (music as before, 'dropped'
# counts what 1 would drop), 0 = native. Single player stays native. One dword (.p0512d+380), like the other MODEs.
CHECKPOINT_MUSIC_MODE = 1
# 08.12. (SZENEN-KI-FUER-ALLE-2026-12-08.md, user decision 07.12.: in-race scenes are seen by all, the AI drives the other
# humans): scene AI relay in the same pair (scene_ai_relay_adapter, under the client letter A because its HOST_HERO rule
# presumes the F1 alias; A off -> the two vtable slots go straight to the native functions). MODE bits: 1 INTRO, 2 MID,
# 4 OUTRO, 8 GHOST, 0x10 HOST_HERO, 0x20 DTOR, 0x40 LOCK, 0x80 OBSERVE; 0x3B = intro + mid-race scenes (3.1 is an intro
# row), ghost, host hero, release on destruction; 0 = native. One dword (.p0512d+400), like the other MODEs.
SCENE_AI_RELAY_MODE = 0x3B
# 05.12. (S1-NEU-2026-12-05.md 4a): S1-neu, the 1.51 host gets slot #2 (index 1) instead of the solo slot #7 (old S1 took
# away the host's control live on 05.12.); still the head link at 13D6446 under code 5. None would be the old S1 again.
S1_TARGET_SLOT = 1
# 29.11.: code 8 of qte_shm_adapter (own routine copy, own flags word in .qteshmd). Kept here instead of fix_switches.py;
# it must not collide with any code there (every *_BITS dict, RESERVED) and must be a fix_switches.CODES character.
QTE_SHM_BITS = {'8': 1}
# 29.11.: server code 0 of vegas352_traffic_hold_adapter (own routine copy, own flags word in .v352td), same rules, and it
# must not collide with QTE_SHM_BITS either.
VEGAS_TRAFFIC_BITS = {'0': 1}
# 29.11. late: server code F of garage_server_shm_adapter (own routine copy, own flags word in .garsrvd), same rules, and it
# must not collide with 8 or 0 either. It is the last free code (D stays reserved).
GARAGE_SERVER_BITS = {'F': 1}
# 02.12. late: server code D of gamemode_lan_kick_guard_adapter (own routine copy, own flags word in .lankicd), same rules;
# D was reserved until then (fix_switches.RESERVED is empty now). With D every code is taken.
LAN_KICK_BITS = {'D': 1}
_OWN_BITS = (QTE_SHM_BITS, VEGAS_TRAFFIC_BITS, GARAGE_SERVER_BITS, LAN_KICK_BITS)
_fs_codes = {k for n, v in vars(fs).items() if n.endswith('BITS') and isinstance(v, dict)
             and not any(v is own for own in _OWN_BITS) for k in v}
for _own in _OWN_BITS:
    if set(_own) & (_fs_codes | set(fs.RESERVED)) or any(len(k) != 1 or k not in fs.CODES for k in _own):
        raise ValueError('code %s collides with a fix_switches code or is not a THERUN_FIX_OFF code' % ''.join(_own))
for _i, _a in enumerate(_OWN_BITS):
    for _b in _OWN_BITS[_i + 1:]:
        if set(_a) & set(_b): raise ValueError('codes %s and %s collide' % (''.join(_a), ''.join(_b)))


def sha(raw): return hashlib.sha256(raw).hexdigest()


def rel(op, site, target): return bytes.fromhex(op) + struct.pack('<i', target - site - len(op) // 2 - 4)


def test_bit(c, flags, bit):
    """'test byte [flags+k],bit>>8k' for the byte k that holds the bit (k = 0: the 18.11. bytes)."""
    if not bit or bit & (bit - 1) or bit >= 1 << 32: raise ValueError('one bit expected')
    k = (bit.bit_length() - 1) // 8
    c.emit('f605'); c.data += struct.pack('<IB', flags + k, bit >> (8 * k))


def wrapper(base, init, flags, bit, counter, on, off):
    """Switch wrapper (43 bytes): letter set -> off, else on. Keeps all registers, EFLAGS and the stack."""
    c = Code(base)
    c.branch('e8', init)                                       # routine keeps every register and EFLAGS
    c.emit('9c'); test_bit(c, flags, bit); c.branch('0f85', 'off')
    c.emit('ff05'); c.data += struct.pack('<I', counter)
    c.emit('9d'); c.branch('e9', on)
    c.label('off'); c.emit('ff05'); c.data += struct.pack('<I', counter + 4)
    c.emit('9d'); c.branch('e9', off)
    return c.finish()


def jcc_wrapper(base, init, flags, bit, counter, resume, taken):
    """Q: fix = fall through to resume; letter set = the original 'jne taken' with the caller's restored flags."""
    c = Code(base)
    c.branch('e8', init)
    c.emit('9c'); test_bit(c, flags, bit); c.branch('0f85', 'off')
    c.emit('ff05'); c.data += struct.pack('<I', counter)
    c.emit('9d'); c.branch('e9', resume)
    c.label('off'); c.emit('ff05'); c.data += struct.pack('<I', counter + 4)
    c.emit('9d'); c.branch('0f85', taken); c.branch('e9', resume)
    return c.finish()


def stage_end_replay(base):
    """Letter E off: exactly the two native instruction pairs stage_end_lan_continue replaces, relocated, then back to
    the native continuation. Returns (bytes, offset of the 99C03B copy). esp/ecx semantics as at the sites."""
    import stage_end_lan_continue as stage
    c = Code(base)
    c.emit(stage.ORIG_A[:4].hex()); c.branch('e8', stage.QUIT_CTOR); c.branch('e9', stage.NEXT_A)    # lea ecx,[esp+0C]
    while len(c.data) % 16: c.emit('cc')
    off_b = len(c.data)
    c.emit(stage.ORIG_B[:2].hex()); c.branch('e8', stage.FE_REQUEST); c.branch('e9', stage.NEXT_B)   # mov ecx,esi
    return c.finish(), off_b


def minimap_copies(base):
    """Letter M: (fixed block, native block) of 901604..901617, relocated to the client +MINIMAP_*_OFFSET (base is the
    client +REPLAY_OFFSET), each followed by 'jmp 901617'. The block's two jumps are rel8 inside the block, so the copies
    are position independent."""
    import tunnel1341_minimap_proxy_adapter as tm
    size = tm.BLOCK_END - tm.BLOCK
    if len(tm.BLOCK_BYTES) != size or tm.BLOCK_BYTES.count(tm.ORIGINAL) != 1: raise ValueError('901604 block layout changed')
    fixed = tm.BLOCK_BYTES.replace(tm.ORIGINAL, tm.PATCH)
    at_fix, at_off = base + MINIMAP_FIX_OFFSET - REPLAY_OFFSET, base + MINIMAP_OFF_OFFSET - REPLAY_OFFSET
    return fixed + rel('e9', at_fix + size, tm.BLOCK_END), tm.BLOCK_BYTES + rel('e9', at_off + size, tm.BLOCK_END)


def client_extra(base):
    """Client +0x1000 (base): E replay pairs (+0x1000, +0x1010), M block copies (+0x1040 fixed, +0x1060 native)."""
    body = stage_end_replay(base)[0]
    fixed, native = minimap_copies(base)
    if len(body) > MINIMAP_FIX_OFFSET - REPLAY_OFFSET or len(fixed) > MINIMAP_OFF_OFFSET - MINIMAP_FIX_OFFSET:
        raise ValueError('replay overlap')
    body += b'\xcc' * (MINIMAP_FIX_OFFSET - REPLAY_OFFSET - len(body)) + fixed
    return body + b'\xcc' * (MINIMAP_OFF_OFFSET - REPLAY_OFFSET - len(body)) + native


def inputlock_replay(base):
    """Letter I off: the native 'cmp byte [edx+60],cl; je 1356870' of 1356831 relocated, then back to 1356836."""
    import atlas_tp_inputlock_adapter as ipl
    if ipl.SITE_BYTES[:3] != bytes.fromhex('384a60') or ipl.SITE_BYTES[3] != 0x74: raise ValueError('1356831 layout changed')
    if ipl.SITE + 5 + ipl.SITE_BYTES[4] != ipl.ALL or ipl.SITE + 5 != ipl.SPECIFIC: raise ValueError('1356831 targets changed')
    c = Code(base); c.emit('384a60'); c.branch('0f84', ipl.ALL); c.branch('e9', ipl.SPECIFIC)
    return c.finish()


def carselect_replay(base):
    """Letter C off: the 7 native bytes of 13E7116 (position independent) relocated, then back to 13E711D."""
    import carselect_all_humans_gate as csg
    if csg.SITE_BYTES != bytes.fromhex('8b4bf4c6430e01') or csg.SITE + len(csg.SITE_BYTES) != csg.RESUME:
        raise ValueError('13E7116 layout changed')
    c = Code(base); c.emit(csg.SITE_BYTES.hex()); c.branch('e9', csg.RESUME)
    return c.finish()


def checkpoint_bank_replay(base):
    """Code 1 off: the native 'movss xmm1,[esi+4]' of 13E835A relocated, then back to 13E835F."""
    import checkpoint_coop_finish as cp
    if cp.BANK_ORIGINAL != bytes.fromhex('f30f104e04') or cp.BANK_SITE + len(cp.BANK_ORIGINAL) != cp.BANK_RESUME:
        raise ValueError('13E835A layout changed')
    return cp.bank_replay(base)


def deadline_replay(base):
    """Code 4 off: the original 9 bytes of 1404300 ('sub esp,3C; movss xmm0,[esp+40]', position independent),
    then back to 1404309."""
    import carselect_deadline_adapter as dl
    if dl.SITE_BYTES != bytes.fromhex('83ec3cf30f10442440') or dl.SITE + len(dl.SITE_BYTES) != dl.RESUME:
        raise ValueError('1404300 layout changed')
    c = Code(base); c.emit(dl.SITE_BYTES.hex()); c.branch('e9', dl.RESUME)
    return c.finish()


def convoy_guids():
    """The 39 races of the shipped S2 (config/story-spawn-stage2-events.json, as patch_spawn_allowlist / Codex)."""
    import json, uuid
    from pathlib import Path
    rows = json.loads((Path(__file__).resolve().parent / 'config/story-spawn-stage2-events.json').read_text())['events']
    guids = tuple(uuid.UUID(r['guid']) for r in rows)
    if len(guids) != len(set(guids)) or any(int(r['event'].split('_')[0]) < 2 for r in rows): raise ValueError('S2 race list')
    return guids


def convoy_stats_init():
    """Code 5 stats (convoy_spawn_adapter layout, 192 bytes): offsets 0/8/16/24 m behind the anchor per human ordinal."""
    import convoy_spawn_adapter as cv
    d = bytearray(CONVOY_STATS_SIZE)
    for k in range(4): struct.pack_into('<4f', d, cv.OFFSET + 16 * k, 8 * k, 8 * k, 8 * k, 0)
    return bytes(d)


def convoy_code(base, stats, guids):
    """Code 5: .cvgrid = convoy selector (reserve_authored_slots=True, as S2) at +0, matrix at +CONVOY_MATRIX_OFFSET."""
    import convoy_spawn_adapter as cv
    sel = cv.selector_code(base, stats, guids, True)
    if len(sel) > CONVOY_MATRIX_OFFSET: raise ValueError('convoy selector too long')
    return sel + b'\xcc' * (CONVOY_MATRIX_OFFSET - len(sel)) + cv.matrix_code(base + CONVOY_MATRIX_OFFSET, stats, guids)


def data_init():
    d = bytearray(DATA_SIZE); at, name = fs.data_patch(); d[at:at + len(name)] = name
    return bytes(d)


def import_name(raw, va):
    """(dll, function) of the IAT slot va, from the import directory (file is not bound)."""
    pe = PE32(raw); e = struct.unpack_from('<I', raw, 0x3C)[0]; opt = e + 24
    imp = struct.unpack_from('<I', raw, opt + 96 + 8)[0]
    u = lambda rva, n=4: pe.read(pe.base + rva, n)
    i = 0
    while True:
        oft, _, _, name, ft = struct.unpack('<5I', u(imp + 20 * i, 20)); i += 1
        if not ft: break
        k = 0
        while struct.unpack('<I', u(ft + 4 * k))[0]: k += 1
        if ft <= va - pe.base < ft + 4 * k:
            thunk = struct.unpack('<I', u((oft or ft) + 4 * ((va - pe.base - ft) // 4)))[0]
            dll = u(name, 64).split(b'\0')[0].decode().upper()
            if thunk & 0x80000000: return dll, '#%d' % (thunk & 0xFFFF)
            return dll, u(thunk + 2, 64).split(b'\0')[0].decode()
    return None


class Image:
    def __init__(self, raw): self.raw = bytearray(raw); self.pe = PE32(bytes(self.raw))
    def refresh(self, raw): self.raw = bytearray(raw); self.pe = PE32(bytes(self.raw))
    def read(self, va, n): return bytes(self.raw[self.pe.offset(va, n):self.pe.offset(va, n) + n])
    def dword(self, va): return struct.unpack('<I', self.read(va, 4))[0]
    def write(self, va, data): o = self.pe.offset(va, len(data)); self.raw[o:o + len(data)] = data
    def call_target(self, site, op=0xE8):
        b = self.read(site, 5)
        if b[0] != op: raise ValueError('%X is not %02X rel32' % (site, op))
        return site + 5 + struct.unpack('<i', b[1:])[0]


def _section(raw, hooks, names, extra=b''):
    """Append the experiment section: placeholder wrappers (int3), switch routine at +0x400, extra at +0x1000."""
    letters = {letter for letter, *_ in hooks}
    bits = {k: v for k, v in (fs.EXPERIMENT_CLIENT_BITS if names == CLIENT_SECTIONS else fs.EXPERIMENT_SERVER_BITS).items()}
    if not letters <= set(bits): raise ValueError('letter without bit')

    def factory(code, data):
        data = data or code + 0x10000
        body = b'\xcc' * INIT_OFFSET + fs.init_code(code + INIT_OFFSET, data, GETENV_IAT, bits, ready_last=True)
        if len(body) > SHIPPED_GATE_OFFSET: raise ValueError('switch routine too long')
        if callable(extra): body += b'\xcc' * (SHIPPED_GATE_OFFSET - len(body)) + extra(code + SHIPPED_GATE_OFFSET, data)
        return body
    if len(hooks) * ENTRY > INIT_OFFSET or 8 * len(hooks) > fs.FLAGS: raise ValueError('too many wrappers')
    out, code, data = append_sections(bytes(raw), factory, data_init(), *names)
    return out, code, data, bits


def _finish(img, code, data, bits, plan):
    """Write the final wrappers. plan: [(letter, kind, site, on, off)] in entry order."""
    init, flags = code + INIT_OFFSET, data + fs.FLAGS
    for i, (letter, kind, site, on, off) in enumerate(plan):
        at = code + ENTRY * i
        if kind == 'jcc': w = jcc_wrapper(at, init, flags, bits[letter], data + 8 * i, on, off)
        else: w = wrapper(at, init, flags, bits[letter], data + 8 * i, on, off)
        if len(w) > ENTRY: raise ValueError('wrapper too long')
        img.write(at, w + b'\xcc' * (ENTRY - len(w)))
    return [dict(letter=l, kind=k, site=hex(s), wrapper=hex(code + ENTRY * i), fix=hex(on), off=hex(off))
            for i, (l, k, s, on, off) in enumerate(plan)]


def client(raw):
    """0.7.14 client -> experimental client. Returns (bytes, report)."""
    import start_grid_alias_adapter as f1, t_hero_151_candidate as track, takeover_151_gate_adapter as tk   # 08.12.: T
    import qtelbus_any_mode_switch as q, jack_parent_vehicle_adapter as jack, scene_camera_gate_adapter as cam
    import stage_end_lan_continue as stage, racestart151_adapter as rs
    if sha(bytes(raw)) != CLIENT_0714: raise ValueError('exact 0.7.14 client 56dfa7c9 required')
    if import_name(bytes(raw), GETENV_IAT) != GETENV_NAME: raise ValueError('client IAT 2A8B850 is not GetEnvironmentVariableA')
    out, code, data, bits = _section(raw, CLIENT_HOOKS, CLIENT_SECTIONS, extra=lambda base, _: client_extra(base))
    entry = lambda i: code + ENTRY * i
    img, plan, info = Image(out), [], {}

    def slot(i, va, stub, previous):
        if img.dword(va) != stub: raise ValueError('slot %X does not hold the new stub' % va)
        img.write(va, struct.pack('<I', entry(i))); plan.append((CLIENT_HOOKS[i][0], 'slot', va, stub, previous))

    def call(i, site, previous):
        stub = img.call_target(site); img.write(site, rel('e8', site, entry(i)))
        plan.append((CLIENT_HOOKS[i][0], 'call', site, stub, previous))

    # A: F1 link side (HYBRID: host always, other clients only far from their spawn, e.g. the 1.51 jump waypoint)
    previous = img.dword(f1.SLOT)
    img.refresh(f1.patch_client(bytes(img.raw), mode=f1.HYBRID)[0]); info['A'] = 'mode HYBRID'
    slot(0, f1.SLOT, int(_section_va(img, '.gridali')), previous)
    # T: 1.51 jump track (CALL EF21D7, previous target .spnfix 2B80000)
    previous = img.call_target(track.SITE)
    img.refresh(track.patch_client(bytes(img.raw))[0]); info['T'] = 'mode ALL_CLIENTS, t_hero_151 (origin drop, latch hold)'
    call(1, track.SITE, previous)
    # U: takeover gate, both onEvent slots
    prev_cf, prev_gate = img.dword(tk.SLOT), img.dword(tk.GATE_SLOT)
    img.refresh(tk.patch_client(bytes(img.raw))[0]); info['U'] = 'mode 3 (takeover + camera)'
    slot(2, tk.SLOT, img.dword(tk.SLOT), prev_cf); slot(3, tk.GATE_SLOT, img.dword(tk.GATE_SLOT), prev_gate)
    # Q: .qtelbus any mode (the fix itself is 6 NOPs; here 'jmp wrapper; nop')
    if img.read(q.SITE, 6) != q.ORIGINAL: raise ValueError('2B92059 is not the .qtelbus mode check')
    taken = q.SITE + 6 + struct.unpack('<i', q.ORIGINAL[2:])[0]
    img.write(q.SITE, rel('e9', q.SITE, entry(4)) + b'\x90'); plan.append(('Q', 'jcc', q.SITE, q.SITE + 6, taken))
    info['Q'] = 'every challenge mode'
    # J: J2 after F1 (its previous car getter is the A wrapper) and after .qtelbus
    prev_figure, prev_car = img.dword(jack.FIGURE_SLOT), img.dword(jack.CAR_SLOT)
    if prev_car != entry(0): raise ValueError('J2 must chain the A wrapper')
    img.refresh(jack.patch_client(bytes(img.raw))[0]); info['J'] = 'mode ON'
    call(5, jack.CHILD_SITE, jack.LINK_QUERY); call(6, jack.PV_SITE, jack.LINK_QUERY)
    slot(7, jack.FIGURE_SLOT, img.dword(jack.FIGURE_SLOT), prev_figure); slot(8, jack.CAR_SLOT, img.dword(jack.CAR_SLOT), prev_car)
    # K: K1 scene camera gate (table 1.51 only)
    previous = img.dword(cam.SLOT)
    img.refresh(cam.patch_client(bytes(img.raw))[0]); info['K'] = '1.51 table'
    slot(9, cam.SLOT, img.dword(cam.SLOT), previous)
    # E: stage end in LAN (two inline pairs -> jmp stub; off = relocated native pairs at +REPLAY_OFFSET)
    replay, replay_b = code + REPLAY_OFFSET, code + REPLAY_OFFSET + stage_end_replay(0)[1]
    if img.read(replay, len(stage_end_replay(0)[0])) != stage_end_replay(replay)[0]: raise ValueError('E replay copy mismatch')
    img.refresh(stage.patch_client(bytes(img.raw))[0]); info['E'] = 'mode 1'
    stub_e, stats_e = _section_va(img, '.stgend'), _section_va(img, '.stgendd')
    off_b = stage.make_code(stub_e, stats_e)[1]
    site_a, site_b = stage.site_patches(stub_e)
    if img.read(stage.SITE_A, len(site_a)) != site_a or img.read(stage.SITE_B, len(site_b)) != site_b:
        raise ValueError('stage end sites do not jump into .stgend')
    img.write(stage.SITE_A, rel('e9', stage.SITE_A, entry(10)) + site_a[5:]); plan.append(('E', 'jmp', stage.SITE_A, stub_e, replay))
    img.write(stage.SITE_B, rel('e9', stage.SITE_B, entry(11)) + site_b[5:]); plan.append(('E', 'jmp', stage.SITE_B, stub_e + off_b, replay_b))
    # G: 1.51 race start, AFTER T (RACESTART-1-51 report): G2 chains the T wrapper, G1 replaces .spnfix' teleport call
    if img.call_target(rs.LANE_SITE) != rs.F1A850: raise ValueError('2B8027A is not call F1A850')
    if img.call_target(rs.TRACK_SITE) != entry(1): raise ValueError('G2 must chain the T wrapper')
    img.refresh(rs.patch_client(bytes(img.raw))[0]); info['G'] = 'track HOST+GUEST, lanes on'
    call(12, rs.LANE_SITE, rs.F1A850); call(13, rs.TRACK_SITE, entry(1))
    # ---- 25.11. rebuild (binding letter plan, LAUF-2026-11-25-STAND.md) ----
    import hill151_gate_adapter as hill, scene_load_hold_adapter as slh, vegas352_rest_mesh_adapter as mesh
    import tunnel1341_minimap_proxy_adapter as tm, takeover_gate_table as tgt, takeover_gate_table_adapter as tga
    import track_slots_adapter as ts
    # B: 1.51 hilltop gate, SequenceEntity onEvent slot (native 447720; W chains it below)
    if img.dword(hill.SLOT) != hill.NATIVE: raise ValueError('23E288C must be native before B')
    img.refresh(hill.patch_client(bytes(img.raw))[0]); info['B'] = 'mode 1 (gate on)'
    slot(14, hill.SLOT, _section_va(img, '.hlgate'), hill.NATIVE)
    # Z: scene-load hold table (supersedes train106: same five places, train106 is not installed)
    z_slots = ((slh.EVSYNC_SLOT, slh.ENTRY_EVSYNC), (slh.SUB_SLOT, slh.ENTRY_SUB), (slh.STREAMED_SLOT, slh.ENTRY_STREAMED),
               (slh.INSTANCE_SLOT, slh.ENTRY_INSTANCE))
    z_prev = {va: img.dword(va) for va, _ in z_slots}
    if [z_prev[va] for va, _ in z_slots] != [slh.EVSYNC_NATIVE, slh.SUB_NATIVE, slh.STREAMED_NATIVE, slh.INSTANCE_NATIVE]:
        raise ValueError('scene-load slots are not native before Z')
    if img.call_target(slh.FRAME_SITE) != slh.FRAME_TARGET: raise ValueError('E60AF7 is not native before Z')
    img.refresh(slh.patch_client(bytes(img.raw))[0]); info['Z'] = 'mode HOLD, rows 1.1 1.1 3.3 10.6 10.31(observe) 13.41'
    zc = _section_va(img, '.slhldc')
    for i, (va, at) in enumerate(z_slots, 15): slot(i, va, zc + at, z_prev[va])
    if img.call_target(slh.FRAME_SITE) != zc + slh.ENTRY_FRAME: raise ValueError('E60AF7 does not call the Z frame stub')
    call(19, slh.FRAME_SITE, slh.FRAME_TARGET)
    # Y: 3.52 Jack mesh re-show, AFTER Z (frame chains the Z wrapper) and after J (slot chains the J wrapper)
    if mesh.SLOT != jack.FIGURE_SLOT or img.dword(mesh.SLOT) != entry(7): raise ValueError('Y must chain the J wrapper')
    if img.call_target(mesh.FRAME_SITE) != entry(19): raise ValueError('Y must chain the Z wrapper')
    if img.call_target(mesh.SHOW_SITE) != mesh.SHOW: raise ValueError('8D5E1D is not CALL 8D3D40')
    img.refresh(mesh.patch_client(bytes(img.raw))[0]); info['Y'] = 'mode ON'
    yc = _section_va(img, '.v352mc')
    slot(20, mesh.SLOT, yc + mesh.ENTRY_SLOT, entry(7))
    if img.call_target(mesh.SHOW_SITE) != yc + mesh.ENTRY_SHOW or img.call_target(mesh.FRAME_SITE) != yc + mesh.ENTRY_FRAME:
        raise ValueError('Y stubs not at their entries')
    call(21, mesh.SHOW_SITE, mesh.SHOW); call(22, mesh.FRAME_SITE, entry(19))
    # M: 13.41 minimap (3 bytes in the 19-byte block; the whole block -> jmp wrapper + nops, relocated copies)
    if tm.check(img.read) != 'native': raise ValueError('901604 block is not native before M')
    img.refresh(bytes(tm.patch_client(bytes(img.raw))))
    if tm.check(img.read) != 'patched': raise ValueError('M patch missing')
    size = tm.BLOCK_END - tm.BLOCK
    fixed, native = code + MINIMAP_FIX_OFFSET, code + MINIMAP_OFF_OFFSET
    if img.read(fixed, size) != img.read(tm.BLOCK, size) or img.read(native, size) != tm.BLOCK_BYTES:
        raise ValueError('M block copies do not match the module')
    img.write(tm.BLOCK, rel('e9', tm.BLOCK, entry(23)) + b'\x90' * (size - 5)); plan.append(('M', 'jmp', tm.BLOCK, fixed, native))
    info['M'] = 'minimap follows requested_visible'
    # W: takeover table without the 1.51 rows (U stays the 1.51 letter), AFTER U, K and B
    rows_w = [r for r in tgt.ROWS if r[0] != '1.51']
    w_slots = [tga.CLASSES[k][2] for k in tga.used_classes(rows_w)]
    w_prev = [img.dword(va) for va in w_slots]
    if w_slots != [0x248729C, hill.SLOT, cam.SLOT] or w_prev != [0x990540, entry(14), entry(9)]:
        raise ValueError('W must chain native 990540, the B wrapper and the K wrapper')
    img.refresh(tga.patch_client(bytes(img.raw), rows=rows_w)[0]); info['W'] = '%d rows without 1.51, mode 3' % len(rows_w)
    for i, va, prev in zip((24, 25, 26), w_slots, w_prev): slot(i, va, img.dword(va), prev)
    # X: track slot table, intro rows only (mode INTRO; T keeps the 1.51 jump), AFTER T and G
    if img.call_target(ts.SITE) != entry(13): raise ValueError('X must chain the G wrapper')
    # 08.12. (X-INTRO-SPUR-2026-12-08.md): plus the release follow at EF1AFF (spawner release 0x32EDC051 -> X released
    # too); idle without an X latch, so no own switch wrapper: with X off the stub only passes on to EF0EE0
    import track_slots_release_adapter as tsr
    img.refresh(tsr.patch_client_with_release(bytes(img.raw), mode=ts.INTRO)[0])
    info['X'] = 'mode INTRO (2.5, 6.1, 6.21), release follow EF1AFF'
    call(27, ts.SITE, entry(13))
    # ---- 26.11. day: '2' and '3' (PAKET-EXPERIMENT-2026-11-18.md section 13) ----
    import altcode26_cooptmr_own_record as ac26, altcode26b_battle_rival_guard as rg
    # 2: .cooptmr own checkpoint record; the module's own patch (checks the shipped .cooptmr head), then the wrapper
    old_tm = ac26.old_adapter(bytes(img.raw))
    patched, tm_info = ac26.patch_client(bytes(img.raw)); img.refresh(patched)
    if tm_info['off'] != old_tm or img.read(ac26.SITE, 6) != rel('e9', ac26.SITE, tm_info['on']) + b'\x90':
        raise ValueError('98CF9C does not jump into .ac26tm')
    img.write(ac26.SITE, rel('e9', ac26.SITE, entry(28)) + b'\x90'); plan.append(('2', 'jmp', ac26.SITE, tm_info['on'], old_tm))
    info['2'] = 'own record (.ac26tm)'
    # 3: Eliminator START filter; fix = .btlrg (native 6 bytes relocated inside), off = Codex' .btlphg
    old_bp = rg.old_target(bytes(img.raw))
    if img.read(rg.SITE, 6) != rel('e9', rg.SITE, old_bp) + b'\x90': raise ValueError('990A50 is not jmp .btlphg; nop')
    out_rg, bp_code, bp_stats = append_sections(bytes(img.raw), lambda c_va, d_va: rg.make_code(c_va, d_va or c_va + 0x10000),
                                                bytes(rg.STATS_SIZE), *BATTLE_SECTIONS)
    img.refresh(bytes(out_rg))
    if img.read(bp_code, len(rg.make_code(bp_code, bp_stats))) != rg.make_code(bp_code, bp_stats): raise ValueError('.btlrg mismatch')
    img.write(rg.SITE, rel('e9', rg.SITE, entry(29)) + b'\x90'); plan.append(('3', 'jmp', rg.SITE, bp_code, old_bp))
    info['3'] = 'current-rival filter (.btlrg)'
    # 2 (08.12. night, CHECKPOINT-TRYAGAIN-2026-12-08.md): the try-again verdict reads the own record without the late
    # ghost-bit target update; 991237 CALL 98D300 -> wrapper 30 -> .ac26tm+80 (2 off -> 98D300 native)
    import checkpoint_tryagain_fix as cpt
    patched, cpt_info = cpt.patch_in_ac26(bytes(img.raw)); img.refresh(patched)
    if img.call_target(cpt.SITE) != cpt_info['getter']: raise ValueError('991237 not on the try-again getter')
    call(30, cpt.SITE, cpt.NATIVE_GETTER)
    info['2'] = 'own record (.ac26tm) + try-again getter 991237 (.ac26tm+80)'
    if [p[0] for p in plan] != [h[0] for h in CLIENT_HOOKS] or [p[2] for p in plan] != [h[2] for h in CLIENT_HOOKS]:
        raise ValueError('wrapper order changed')
    wrappers = _finish(img, code, data, bits, plan)
    out = bytes(img.raw)
    # ---- 27.11. (section 15): '7'/'9' 13.41 catch-up per player, on the FINISHED wrappers (own routine, no wrapper) ----
    import tunnel1341_catchup_adapter as tc
    if tc.BITS != fs.EXPERIMENT_CLIENT_OWN_BITS or (tc.CODE_SECTION, tc.DATA_SECTION) != TUNNEL_SECTIONS:
        raise ValueError('tunnel1341_catchup_adapter codes/sections differ from fix_switches')
    if tc.m_state(PE32(out).read) != 'experiment': raise ValueError('901604 must hold the M wrapper jump before 7')
    out, t_info = tc.patch_client(out)
    if tc.check(PE32(out).read) != 'patched': raise ValueError('candidate 7 not applied')
    # 08.12. night (PAUSE-NACHHOLEN-1341-2026-12-08.md): Part 7 of code 7 - an intro_catchup snapback check armed while
    # the pause menu is open is void (30 bytes in ols_check; .t41cu 0x1FF2 -> 0x1FFA, routine copy +1F78, .t41cud 0x780)
    import pause1341_guard_adapter as p41
    out, p41_info = p41.patch_client(out)
    if p41.check(out) != 'patched' or tc.check(PE32(out).read) != 'patched': raise ValueError('Part 7 of code 7 not applied')
    t_info = dict(t_info, pause_guard=p41_info)
    info['7'] = 'catch-up per player (own codes 7 off, 9 part 1 only); part 7: snapback check void in the pause menu'
    # ---- 27.11. abends (section 16): '6' garage unlock in the client, HEAD link at E60AF7 in front of the Y wrapper ----
    import garage_unlock_native_adapter as gu
    if gu.BITS != fs.EXPERIMENT_CLIENT_GARAGE_BITS or (gu.CODE_SECTION, gu.DATA_SECTION) != GARAGE_UNLOCK_SECTIONS:
        raise ValueError('garage_unlock_native_adapter code/sections differ from fix_switches')
    if PE32(out).read(gu.FRAME_SITE, 5) != rel('e8', gu.FRAME_SITE, entry(22)) or gu.Y_WRAPPER != entry(22):
        raise ValueError('E60AF7 must call the Y wrapper before 6')
    out, g_info = gu.patch_client(out)
    if gu.check(out) != 'patched' or g_info['previous'] != hex(entry(22)): raise ValueError('code 6 not applied in front of Y')
    info['6'] = 'garage unlock in the client (own code 6 off -> Unlock-Coop-Garage.ps1 as before)'
    # ---- 29.11. (GARAGE-MENU-2026-11-29.md): '6' menu link, second HEAD link at E6073A (Client::update, also in the frontend) ----
    # reuses the .gunlk switch routine, flags, unlock routines and .gunlkd counters; refuses unless .gunlk is exactly the adapter's
    import garage_unlock_menu_adapter as gm
    if gm.CODE_SECTION != GARAGE_MENU_SECTION or gm.g is not gu: raise ValueError('garage_unlock_menu_adapter section differs')
    if gm.check(out) != 'native': raise ValueError('E6073A must call E5C950 before the menu link of 6')
    out, gm_info = gm.patch_client(out)
    if gm.check(out) != 'patched' or (gm_info['gunlk'], gm_info['gunlkd']) != (g_info['code'], g_info['data']) \
            or gm_info['level_link_previous'] != g_info['previous'] or gu.check(out) != 'patched':
        raise ValueError('menu link of 6 not applied on the .gunlk of this image')
    info['6'] += '; menu link E6073A (also before the first stage)'
    # ---- 29.11. (QTE-SHM-VERDRAHTUNG-2026-11-29.md): '8' QTE mirror over a named page, HEAD link at 8D2FF5 before .qtehud ----
    # 8D2FF5 has no .expsw wrapper and no live tool (test_live_tool_sites): the only previous target is the shipped stub.
    import qte_shm_adapter as qs
    if qs.BITS != QTE_SHM_BITS or (qs.CODE_SECTION, qs.DATA_SECTION) != QTE_SHM_SECTIONS:
        raise ValueError('qte_shm_adapter code/sections differ from experiment_switches')
    if qs.SITE in {h[2] for h in CLIENT_HOOKS}: raise ValueError('8D2FF5 must not carry an .expsw wrapper')
    shipped_qte, static_qte = qs.shipped(out)
    if qs.check(out) != 'native': raise ValueError('8D2FF5 must call the shipped .qtehud stub before 8')
    out, q_info = qs.patch_client(out)
    if qs.check(out) != 'patched' or q_info['previous'] != hex(shipped_qte) or q_info['static'] != hex(static_qte):
        raise ValueError('code 8 not applied in front of .qtehud')
    info['8'] = 'QTE mirror over the named page THERUN_COOP_SHM (own code 8 off -> static block, qte_mirror_net.ps1 as before)'
    # ---- 29.11. late (PE-KOPF-PLATZ-2026-11-29.md, review H2): room for more client sections. NT headers and section
    # table move from e_lfanew 0x120 to 0x80 (DOS stub kept, Rich header dropped); every byte from 0x1000 on, every VA and
    # raw pointer stays. New client pairs go AFTER this point (5 free slots; 03.12.: .jkrbc/.jkrbd take 2, 3 are left).
    import pe_header_room as hroom
    before_room = out
    out, room_info = hroom.make_header_room(out)
    if not room_info['moved'] or room_info['slots_after'] < 4 or out[0x1000:] != before_room[0x1000:]:
        raise ValueError('header room (H2) not made: %r' % (room_info,))
    # ---- 03.12. (JACK-REBIND-VERDRAHTUNG-2026-12-03.md): Jack's mesh re-bound when a scene enables it, UNDER Y (no code of
    # its own), the first pair AFTER the header move. 8D5DF9 'call 1187FF0' -> 'call .jkrbc' (Y wrapper with the .expsw
    # routine/flags -> stub .jkrbc+40 / 1187FF0 directly); the stub's Show is the CALL target of 8D5E1D = the Y wrapper.
    import jack_mesh_rebind_adapter as jr
    if (jr.CODE_SECTION, jr.DATA_SECTION) != JACK_REBIND_SECTIONS or jr.LETTER != 'Y' or jr.LETTER not in bits:
        raise ValueError('jack_mesh_rebind_adapter sections/letter differ from experiment_switches')
    if jr.SITE in {h[2] for h in CLIENT_HOOKS} or CLIENT_HOOKS[21] != ('Y', 'call', jr.SHOW_SITE):
        raise ValueError('8D5DF9 must not carry an .expsw wrapper; 8D5E1D must be the Y wrapper entry 21')
    if jr.check(out) != 'native' or jr.show_chain(out) != entry(21):
        raise ValueError('8D5DF9 must call 1187FF0 and 8D5E1D the Y wrapper before the rebind link')
    if jr.expsw_switch(out) != (code + INIT_OFFSET, data + fs.FLAGS, bits['Y']): raise ValueError('rebind link: not the Y switch')
    before_jr, lfanew = out, hroom.layout(out)['lfanew']
    out, jr_info = jr.patch_experiment(out, JACK_REBIND_MODE)
    site_off = PE32(out).offset(jr.SITE + 1, 4)
    if jr.check(out) != 'wired' or out[0x1000:site_off] != before_jr[0x1000:site_off] \
            or out[site_off + 4:len(before_jr)] != before_jr[site_off + 4:]:
        raise ValueError('rebind link changed more than the rel32 of 8D5DF9')
    if hroom.layout(out)['lfanew'] != lfanew or hroom.make_header_room(out)[0] != out:     # nothing moves after the header move
        raise ValueError('rebind link moved the PE headers')
    jr_info.update(slots_left=hroom.room(out)['slots'], chain='8D5DF9 -> Y switch (.expsw routine) -> .jkrbc+40 / 1187FF0')
    info['Y+'] = 'Jack mesh rebind 8D5DF9 under Y, mode %d (0 = count only)' % JACK_REBIND_MODE
    # ---- 05.12. (JACK-SICHTBAR / QUIT-SELECT / S1-NEU-2026-12-05.md): ONE shared pair for the three client fixes of 05.12.,
    # the LAST link (client_pair_0512): Jack visible in scenes 8C7BE1 under Y, Quit MP 887A60 / Select 8F79E0 by MODE words
    # (no letter left), 1.51 scene swap #7<->#2 at the vtable slot 25906C8 under A; 05.12. night the parenting loop
    # 8149AB / guard 814A47, 06.12. the checkpoint music filter 5D7127 (MODE words); 08.12. the scene AI relay at the two
    # vtable slots 247E9C4 / 247E9D4 under A (SCENE_AI_RELAY_MODE). None of the nine places carries an .expsw wrapper;
    # the Y and A wrappers inside the pair use the .expsw routine and flags like every Y / A wrapper.
    import client_pair_0512 as p5
    if p5.SECTIONS != CLIENT_PAIR_0512_SECTIONS or set(p5.LETTERS.values()) - set(bits):
        raise ValueError('client_pair_0512 sections/letters differ from experiment_switches')
    p5_sites = {va for va, _patch in p5.all_patches(0)}
    if p5_sites & {h[2] for h in CLIENT_HOOKS} or jr.SITE in p5_sites:
        raise ValueError('the 05.12. places must not carry an .expsw wrapper or the rebind link')
    if p5.check(out) != 'native' or p5.expsw(out) != (code + INIT_OFFSET, data + fs.FLAGS, bits['Y'], bits['A']):
        raise ValueError('05.12. places not native before the pair, or not the .expsw switch')
    before_p5 = out
    out, p5_info = p5.patch_experiment(out, JACK_SHOW_MODE, QUIT_SELECT_MODES[0], QUIT_SELECT_MODES[1], SCENE_SWAP_MODE,
                                       PARENTING_GUARD_MODE, PARENTING_LOOP_MODE, CHECKPOINT_MUSIC_MODE, SCENE_AI_RELAY_MODE)
    view = PE32(out)
    # 08.12. night: plus the orphan guard jump in .handbk (orphan_relay_guard_adapter, 13 bytes, no letter)
    import orphan_relay_guard_adapter as og
    og_site = int(p5_info['orphan_guard']['site'], 16)
    spans = sorted([(view.offset(va, len(patch)), len(patch)) for va, patch in p5.all_patches(int(p5_info['code'], 16))]
                   + [(view.offset(og_site, og.PATCH_LEN), og.PATCH_LEN)])
    pos = 0x1000
    for off, n in spans + [(len(before_p5), 0)]:
        if out[pos:off] != before_p5[pos:off]: raise ValueError('05.12. pair changed more than its nine places')
        pos = off + n
    if p5.check(out) != 'wired' or jr.check(out) != 'wired' or hroom.layout(out)['lfanew'] != lfanew \
            or hroom.make_header_room(out)[0] != out:
        raise ValueError('05.12. pair not wired (or an earlier link / the PE headers moved)')
    p5_info.update(slots_left=hroom.room(out)['slots'])
    info['Y++'] = 'Jack visible in scenes 8C7BE1 under Y, mode %d (3 = show + drivers)' % JACK_SHOW_MODE
    info['A+'] = '1.51 scene swap #7<->#2 at slot 25906C8 under A, mode %d (1 = swap, 2 = observe)' % SCENE_SWAP_MODE
    info['QS'] = 'Quit MP 887A60 / Select 8F79E0 in a LAN client, modes %d/%d (no letter, 0 = native)' % QUIT_SELECT_MODES
    info['PG'] = 'parenting child guard 814A47, mode %d (no letter, 1 = skip a child without pose, 0 = native)' % PARENTING_GUARD_MODE
    info['PL'] = 'parenting camera loop 8149AB, mode %d (no letter, 2 = skipped on the LAN host only, 1 = skipped in LAN, 0 = native)' % PARENTING_LOOP_MODE
    info['CM'] = 'checkpoint race music 5D7127, mode %d (no letter, 1 = a stage only moves up in a LAN client, 2 = observe, 0 = native)' % CHECKPOINT_MUSIC_MODE
    info['A++'] = 'scene AI relay at slots 247E9C4/247E9D4 under A, mode 0x%X (0x3B = intro + mid scenes, ghost, host hero, destructor; 0 = native)' % SCENE_AI_RELAY_MODE
    info['OG'] = 'orphan AI release %s waits while the relay owns a car (no letter; idle without A)' % p5_info['orphan_guard']['site']
    added = len(PE32(out).sections) - len(PE32(bytes(raw)).sections)
    return out, dict(sha256=sha(out), switch_code=hex(code), switch_data=hex(data), routine=hex(code + INIT_OFFSET),
                     flags=hex(data + fs.FLAGS), letters={k: bits[k] for k in bits}, wrappers=wrappers, modes=info,
                     e_replay=[hex(replay), hex(replay_b)], m_copies=[hex(code + MINIMAP_FIX_OFFSET), hex(code + MINIMAP_OFF_OFFSET)],
                     cooptmr=dict(on=hex(tm_info['on']), off=hex(old_tm), stats=hex(tm_info['stats'])), tryagain=cpt_info,
                     battle=dict(on=hex(bp_code), off=hex(old_bp), stats=hex(bp_stats)),
                     tunnel_catchup=dict(t_info, own_codes=dict(fs.EXPERIMENT_CLIENT_OWN_BITS)),
                     garage_unlock=dict(g_info, own_codes=dict(fs.EXPERIMENT_CLIENT_GARAGE_BITS)),
                     garage_menu=dict(gm_info, own_codes=dict(fs.EXPERIMENT_CLIENT_GARAGE_BITS)),
                     qte_shm=dict(q_info, own_codes=dict(QTE_SHM_BITS)), header_room=room_info, jack_rebind=jr_info,
                     client_pair_0512=p5_info, sections=[s['name'] for s in PE32(out).sections][-added:], installed=False, gameplay_verified=False)


def _section_va(img, name):
    s = [x for x in img.pe.sections if x['name'] == name]
    if len(s) != 1: raise ValueError('section %s missing' % name)
    return img.pe.base + s[0]['rva']


def shipped_gate(base, stats):
    """The 0.7.14 .racemile code (shipped class table) generated for another base address."""
    import qte_host_milestones_race as mile
    return mile.make_code(base, stats)


def server(raw):
    """0.7.14 server -> experimental server. Returns (bytes, report)."""
    import vegas_qte_milestones as vegas, heli_outro_gather as heli, qte_host_milestones_race as mile
    import atlas_tp_inputlock_adapter as ipl, atlas_tp_warp_adapter as wrp, exit_all_table_adapter as exa
    if sha(bytes(raw)) != SERVER_0714: raise ValueError('exact 0.7.14 server d6c61db3 required')
    if import_name(bytes(raw), GETENV_IAT) != GETENV_NAME: raise ValueError('server IAT 2A8B850 is not GetEnvironmentVariableA')
    first = Image(raw)
    code_sec, stat_sec = vegas.sections(first.pe)
    gate, stats = first.pe.base + code_sec['rva'], first.pe.base + stat_sec['rva']
    if first.read(gate, len(shipped_gate(gate, stats))) != shipped_gate(gate, stats): raise ValueError('.racemile is not the shipped gate')
    sctele = first.call_target(heli.SITE)
    out, v = vegas.patch_server(bytes(raw))              # V first: it pins the exact 0.7.14 hash
    out, h = heli.patch_server(out)
    out, i_info = ipl.patch_server(out)                  # 25.11.: I, N, O (each checks its native bytes itself)
    out, n_info = wrp.patch_server(out)
    out, o_info = exa.patch_server(out)
    import carselect_all_humans_gate as csg, race_team_finish_scope as scope, race_first_human_finish as rf
    racefin = _section_va(Image(out), rf.CODE_SECTION.decode())     # 26.11.: C, then L chained before .racefin
    out, c_info = csg.patch_server(out)
    out, l_info = scope.patch_server_chained(out)
    if l_info['chained'] != hex(racefin): raise ValueError('L must chain the shipped .racefin')

    def extra(base, _):
        gate_copy = shipped_gate(base, stats)
        pad = INPUTLOCK_REPLAY_OFFSET - SHIPPED_GATE_OFFSET - len(gate_copy)
        if pad < 0: raise ValueError('shipped gate copy overlaps the I replay')
        i_rep = inputlock_replay(base + INPUTLOCK_REPLAY_OFFSET - SHIPPED_GATE_OFFSET)
        if len(i_rep) > CARSELECT_REPLAY_OFFSET - INPUTLOCK_REPLAY_OFFSET: raise ValueError('I replay overlaps the C replay')
        i_rep += b'\xcc' * (CARSELECT_REPLAY_OFFSET - INPUTLOCK_REPLAY_OFFSET - len(i_rep))
        c_rep = carselect_replay(base + CARSELECT_REPLAY_OFFSET - SHIPPED_GATE_OFFSET)
        if len(c_rep) > CHECKPOINT_BANK_REPLAY_OFFSET - CARSELECT_REPLAY_OFFSET: raise ValueError('C replay overlaps the 1 replay')
        c_rep += b'\xcc' * (CHECKPOINT_BANK_REPLAY_OFFSET - CARSELECT_REPLAY_OFFSET - len(c_rep))
        b_rep = checkpoint_bank_replay(base + CHECKPOINT_BANK_REPLAY_OFFSET - SHIPPED_GATE_OFFSET)
        if len(b_rep) > DEADLINE_REPLAY_OFFSET - CHECKPOINT_BANK_REPLAY_OFFSET: raise ValueError('1 replay overlaps the 4 replay')
        b_rep += b'\xcc' * (DEADLINE_REPLAY_OFFSET - CHECKPOINT_BANK_REPLAY_OFFSET - len(b_rep))
        return (gate_copy + b'\xcc' * pad + i_rep + c_rep + b_rep
                + deadline_replay(base + DEADLINE_REPLAY_OFFSET - SHIPPED_GATE_OFFSET))
    out, code, data, bits = _section(out, SERVER_HOOKS, SERVER_SECTIONS, extra=extra)
    img = Image(out)
    if img.read(code + SHIPPED_GATE_OFFSET, len(shipped_gate(0, 0))) != shipped_gate(code + SHIPPED_GATE_OFFSET, stats):
        raise ValueError('shipped gate copy mismatch')
    i_replay = code + INPUTLOCK_REPLAY_OFFSET
    if img.read(i_replay, len(inputlock_replay(0))) != inputlock_replay(i_replay): raise ValueError('I replay copy mismatch')
    c_replay = code + CARSELECT_REPLAY_OFFSET
    if img.read(c_replay, len(carselect_replay(0))) != carselect_replay(c_replay): raise ValueError('C replay copy mismatch')
    b_replay = code + CHECKPOINT_BANK_REPLAY_OFFSET
    if img.read(b_replay, len(checkpoint_bank_replay(0))) != checkpoint_bank_replay(b_replay): raise ValueError('1 replay copy mismatch')
    d_replay = code + DEADLINE_REPLAY_OFFSET
    if img.read(d_replay, len(deadline_replay(0))) != deadline_replay(d_replay): raise ValueError('4 replay copy mismatch')
    plan = []
    helio = int(h['code'], 16)
    if img.call_target(heli.SITE) != helio or _section_va(img, heli.CODE_SECTION.decode()) != helio:
        raise ValueError('13CE090 does not call the .helio stub after heli_outro_gather')
    if h['old_target'] != hex(sctele): raise ValueError('.helio stub does not fall back to .sctele')
    img.write(heli.SITE, rel('e8', heli.SITE, code)); plan.append(('H', 'call', heli.SITE, helio, sctele))
    if img.call_target(mile.HANDLER, 0xE9) != gate: raise ValueError('handler hook does not jump into .racemile')
    img.write(mile.HANDLER, rel('e9', mile.HANDLER, code + ENTRY)); plan.append(('V', 'jmp', mile.HANDLER, gate, code + SHIPPED_GATE_OFFSET))
    # I: input lock per player (belongs to W), jmp 1356831 -> wrapper -> .ipl / relocated native compare
    ipl_code = int(i_info['code'], 16)
    if img.read(ipl.SITE, 5) != ipl.jmp_bytes(ipl.SITE, ipl_code) or _section_va(img, ipl.CODE_SECTION.decode()) != ipl_code:
        raise ValueError('1356831 does not jump into .ipl')
    img.write(ipl.SITE, rel('e9', ipl.SITE, code + 2 * ENTRY)); plan.append(('I', 'jmp', ipl.SITE, ipl_code, i_replay))
    # N: no section warp after a retry (11.4/13.4), CALL 13E2A5C -> wrapper -> .wrp / 13E0130
    wrp_code = int(n_info['code'], 16)
    if img.call_target(wrp.SITE) != wrp_code or _section_va(img, wrp.CODE_SECTION.decode()) != wrp_code:
        raise ValueError('13E2A5C does not call .wrp')
    img.write(wrp.SITE, rel('e8', wrp.SITE, code + 3 * ENTRY)); plan.append(('N', 'call', wrp.SITE, wrp_code, wrp.NATIVE))
    # O: exit for every human (live test only), CALL 13E2BAE -> wrapper -> .exalltc / native selector 132AC60
    exa_code = int(o_info['code'], 16)
    if img.call_target(exa.SITE) != exa_code or _section_va(img, '.exalltc') != exa_code: raise ValueError('13E2BAE does not call .exalltc')
    img.write(exa.SITE, rel('e8', exa.SITE, code + 4 * ENTRY)); plan.append(('O', 'call', exa.SITE, exa_code, exa.SELECTOR))
    # C: car select for every human, 13E7116 'jmp .csg; nop; nop' -> 'jmp wrapper; nop; nop' / relocated native 7 bytes
    csg_code = int(c_info['code'], 16)
    if img.read(csg.SITE, 7) != csg.site_patch(csg_code) or _section_va(img, csg.CODE_SECTION.decode()) != csg_code:
        raise ValueError('13E7116 does not jump into .csg')
    img.write(csg.SITE, rel('e9', csg.SITE, code + 5 * ENTRY) + b'\x90\x90'); plan.append(('C', 'jmp', csg.SITE, csg_code, c_replay))
    # L: team finish 1.2/11.4, CALL 13CC31E -> wrapper -> .teamfin (chains .racefin) / .racefin (1.51 only, as 0.7.14)
    l_code = l_info['code']                                          # append_adapter layout: int VA
    if img.call_target(rf.SITE) != l_code or _section_va(img, scope.TEAMFIN_CODE.decode()) != l_code:
        raise ValueError('13CC31E does not call .teamfin')
    img.write(rf.SITE, rel('e8', rf.SITE, code + 6 * ENTRY)); plan.append(('L', 'call', rf.SITE, l_code, racefin))
    # 1 (26.11. early): checkpoint team finish AFTER L, so .cpfin falls back to the L wrapper (independent switches):
    #   CALL 13CC31E -> 1 wrapper -> .cpfin -> L wrapper -> .teamfin -> .racefin;  13E835A jmp -> 1 wrapper -> bank / replay
    import checkpoint_coop_finish as cpf
    l_wrapper = code + 6 * ENTRY
    patched, cp = cpf.patch_server(bytes(img.raw))      # checks .coopchk, 13E835A native, anchors; appends .cpfin/.cpfind
    if cp['trigger_off_target'] != l_wrapper: raise ValueError('.cpfin must fall back to the L wrapper')
    img.refresh(patched)
    if img.call_target(cpf.TRIGGER_SITE) != cp['trigger'] or _section_va(img, cpf.CODE_SECTION.decode()) != cp['trigger']:
        raise ValueError('13CC31E does not call .cpfin')
    if img.call_target(cpf.BANK_SITE, 0xE9) != cp['bank']: raise ValueError('13E835A does not jump into the .cpfin bank stub')
    img.write(cpf.TRIGGER_SITE, rel('e8', cpf.TRIGGER_SITE, code + 7 * ENTRY)); plan.append(('1', 'call', cpf.TRIGGER_SITE, cp['trigger'], l_wrapper))
    img.write(cpf.BANK_SITE, rel('e9', cpf.BANK_SITE, code + 8 * ENTRY)); plan.append(('1', 'jmp', cpf.BANK_SITE, cp['bank'], b_replay))
    # ---- 26.11. day: '4' and '5' (PAKET-EXPERIMENT-2026-11-18.md section 13) ----
    # 4: deadline for C. The module patches the native 1404300 and needs the departure gate C (.csgd START_TICK/ENTITY)
    import carselect_deadline_adapter as dl
    patched, dl_info = dl.patch_server(bytes(img.raw)); img.refresh(patched)
    dl_code = int(dl_info['code'], 16)
    if img.read(dl.SITE, 9) != dl.site_patch(dl_code) or int(dl_info['gate'], 16) != _section_va(img, csg.DATA_SECTION.decode()):
        raise ValueError('1404300 does not jump into .csdl / .csdl does not read .csgd')
    img.write(dl.SITE, rel('e9', dl.SITE, code + 9 * ENTRY) + b'\x90' * 4); plan.append(('4', 'jmp', dl.SITE, dl_code, d_replay))
    # 5: start slots for humans 3/4 (convoy) next to the shipped S2; S2 must be reproduced from the same race list
    import convoy_spawn_adapter as cv, story_start_spawn_adapter as s2
    guids = convoy_guids()
    spngrid, spnstat, spnpose = (_section_va(img, n) for n in ('.spngrid', '.spnstat', '.spnpose'))
    for va, blob in ((spngrid, s2.selector_code(spngrid, spnstat, guids, True)), (spnpose, s2.matrix_code(spnpose, spnstat, guids))):
        if img.read(va, len(blob)) != blob: raise ValueError('shipped S2 is not reproduced from the 39-race list')
    if img.call_target(cv.SELECT_SITE) != spngrid or img.read(cv.MATRIX_SITE, 9) != rel('e9', cv.MATRIX_SITE, spnpose) + b'\x90' * 4:
        raise ValueError('13D6446 / 127EAA1 do not hold the shipped S2 hooks')
    out_cv, cv_code, cv_stats = append_sections(bytes(img.raw), lambda c_va, d_va: convoy_code(c_va, d_va or c_va + 0x10000, guids),
                                                convoy_stats_init(), *CONVOY_SECTIONS)
    img.refresh(bytes(out_cv))
    if img.read(cv_code, CONVOY_MATRIX_OFFSET + 0x100) != convoy_code(cv_code, cv_stats, guids)[:CONVOY_MATRIX_OFFSET + 0x100]:
        raise ValueError('.cvgrid mismatch')
    img.write(cv.SELECT_SITE, rel('e8', cv.SELECT_SITE, code + 10 * ENTRY)); plan.append(('5', 'call', cv.SELECT_SITE, cv_code, spngrid))
    img.write(cv.MATRIX_SITE, rel('e9', cv.MATRIX_SITE, code + 11 * ENTRY) + b'\x90' * 4)
    plan.append(('5', 'jmp', cv.MATRIX_SITE, cv_code + CONVOY_MATRIX_OFFSET, spnpose))
    if [p[0] for p in plan] != [h[0] for h in SERVER_HOOKS] or [p[2] for p in plan] != [h[2] for h in SERVER_HOOKS]:
        raise ValueError('server wrapper order changed')
    wrappers = _finish(img, code, data, bits, plan)
    out = bytes(img.raw)
    # ---- 27.11. (section 15): garage cars hold, AFTER the finished wrappers (switch_info decodes the C and V wrappers).
    # H1 = head link in front of the V chain at 12A3AC0, H2 = 13E1110 entry; no own code, both stubs test the C bit.
    import carselect_garage_cars_hold as gh
    if (gh.CODE_SECTION, gh.DATA_SECTION) != GARAGE_SECTIONS or gh.C_ENTRY != [h[0] for h in SERVER_HOOKS].index(gh.C_LETTER):
        raise ValueError('carselect_garage_cars_hold layout differs from SERVER_HOOKS')
    v_wrapper = [w for w in wrappers if w['letter'] == 'V'][0]['wrapper']
    out, g_info = gh.patch_server(out)
    if gh.check(out) != 'patched' or g_info['chain_next'] != v_wrapper: raise ValueError('garage hold must chain the V wrapper')
    # ---- 29.11. (VEGAS-352-VERKEHRSHALT-2026-11-29.md): '0' 3.52 traffic end waits for every human, AFTER the garage hold.
    # Head links: 12A3AC0 -> 0 wrapper -> hold stub -> .csgc (H1) and 1404300 -> 0 wrapper -> tick stub -> 4 wrapper.
    import vegas352_traffic_hold_adapter as vh
    if vh.BITS != VEGAS_TRAFFIC_BITS or (vh.CODE_SECTION, vh.DATA_SECTION) != VEGAS_TRAFFIC_SECTIONS:
        raise ValueError('vegas352_traffic_hold_adapter code/sections differ from experiment_switches')
    csgc = _section_va(Image(out), gh.CODE_SECTION.decode())
    four = [w for w in wrappers if w['letter'] == vh.DEADLINE_LETTER][0]['wrapper']
    if vh.check(out) != 'native': raise ValueError('12A3AC0 / 1404300 must hold the garage hold and the 4 wrapper before 0')
    out, t_info = vh.patch_server(out)
    if vh.check(out) != 'patched' or t_info['chain_next'] != hex(csgc) or t_info['tick_next'] != four:
        raise ValueError('code 0 not applied in front of .csgc and the 4 wrapper')
    # ---- 29.11. late (GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md): 'F' garage car keys from the window's page, LAST link.
    # S1/S2/S3 'call 13EAF90' -> F wrapper -> getter stub, 13CDFA0 'call 13EAF50' -> F wrapper -> report stub. The four
    # sites carry no .expsv wrapper and no live tool (test_live_tool_sites); the only previous targets are 13EAF90/13EAF50.
    import garage_server_shm_adapter as gs
    if gs.BITS != GARAGE_SERVER_BITS or (gs.CODE_SECTION, gs.DATA_SECTION) != GARAGE_SERVER_SECTIONS:
        raise ValueError('garage_server_shm_adapter code/sections differ from experiment_switches')
    f_sites = {site for site, _b, _a in gs.GET_SITES} | {gs.REPORT_SITE[0]}
    if f_sites & {h[2] for h in SERVER_HOOKS}: raise ValueError('the F sites must not carry an .expsv wrapper')
    if gs.check(out) != 'native': raise ValueError('13CDC0F/13D6432/13D671D/13CDFA0 must call 13EAF90/13EAF50 before F')
    out, f_info = gs.patch_server(out)
    if gs.check(out) != 'patched' or vh.check(out) != 'patched' \
            or f_info['previous'] != dict(getter=hex(gs.GETTER), setter=hex(gs.SETTER)):
        raise ValueError('code F not applied at the three getter calls and the spawn completion')
    # ---- 02.12. late (VERDRAHTUNG-2026-12-02.md): S1 = head link at 13D6446 in front of the 5 selector wrapper (code 5).
    # The stub calls the .expsv routine and tests the 5 bit itself, then always jumps to the 5 wrapper (entry 10).
    import story_grid_151_hero_adapter as s1
    if s1.SECTIONS != HERO151_SECTIONS or s1.SITE != cv.SELECT_SITE or s1.BIT5 != fs.EXPERIMENT_SERVER_BITS['5']:
        raise ValueError('story_grid_151_hero_adapter site/sections/bit differ from experiment_switches')
    if s1.check(out) != 'native': raise ValueError('13D6446 must call the 5 wrapper before S1')
    five, five_init, five_flags, five_on, five_off = s1.check_anchors(PE32(out))
    if (five, five_init, five_flags, five_on, five_off) != (code + 10 * ENTRY, code + INIT_OFFSET, data + fs.FLAGS, cv_code, spngrid):
        raise ValueError('13D6446 does not hold the 5 selector wrapper (.cvgrid / .spngrid) before S1')
    # 05.12. (S1-NEU-2026-12-05.md 4a): S1-neu instead of the old S1 (host on #7 = scripted drive, no control live 05.12.):
    # the same head link, only the slot S = S1_TARGET_SLOT (#2); the old S1 bytes are no longer built.
    out, s1_info = s1.patch_server(out, target_slot=S1_TARGET_SLOT)
    if s1.check(out) != 'patched' or s1_info['previous'] != hex(five) or s1.built_target_slot(out) != S1_TARGET_SLOT:
        raise ValueError('S1-neu not applied in front of the 5 wrapper')
    s1_info.update(wired=True)
    # ---- 02.12. late: 'D' crash guard (native 60 s ready timeout, 1A4A5A3), LAST link. 14043AE and 13F2305 carry no .expsv
    # wrapper, no chain and no live tool (test_live_tool_sites); 14043AE lies inside GameMode::update behind 1404309.
    import gamemode_lan_kick_guard_adapter as lk
    if lk.BITS != LAN_KICK_BITS or (lk.CODE_SECTION, lk.DATA_SECTION) != LAN_KICK_SECTIONS:
        raise ValueError('gamemode_lan_kick_guard_adapter code/sections differ from experiment_switches')
    d_sites = {lk.SITE, lk.CALL_SITE}
    if d_sites & {h[2] for h in SERVER_HOOKS} or any(s < vh.TICK_RESUME for s in d_sites if s >= vh.TICK_SITE):
        raise ValueError('the D sites must not carry an .expsv wrapper or touch the 1404300 head links')
    if lk.check(out) != 'native': raise ValueError('14043AE / 13F2305 must be native before D')
    out, d_info = lk.patch_server(out)
    if lk.check(out) != 'patched' or s1.check(out) != 'patched' or gs.check(out) != 'patched' or vh.check(out) != 'patched':
        raise ValueError('code D not applied at 14043AE / 13F2305 (or an earlier link moved)')
    return out, dict(sha256=sha(out), switch_code=hex(code), switch_data=hex(data), routine=hex(code + INIT_OFFSET),
                     flags=hex(data + fs.FLAGS), letters={k: bits[k] for k in bits}, wrappers=wrappers,
                     racemile=hex(gate), racestat=hex(stats), shipped_gate_copy=hex(code + SHIPPED_GATE_OFFSET),
                     sctele=hex(sctele), vegas=dict(gate_bytes=v['gate_bytes'], node=v['node']), heli=h,
                     i_replay=hex(i_replay), inputlock=i_info, warp=n_info, exit_all=o_info,
                     c_replay=hex(c_replay), carselect=c_info, racefin=hex(racefin), team_finish=l_info,
                     bank_replay=hex(b_replay), checkpoint=dict(trigger=hex(cp['trigger']), bank=hex(cp['bank']),
                                                                stats=hex(cp['stats']), off_target=hex(l_wrapper),
                                                                guids=cp['guids']),
                     d_replay=hex(d_replay), deadline=dl_info,
                     convoy=dict(selector=hex(cv_code), matrix=hex(cv_code + CONVOY_MATRIX_OFFSET), stats=hex(cv_stats),
                                 s2=dict(selector=hex(spngrid), stats=hex(spnstat), matrix=hex(spnpose)), races=len(guids)),
                     garage_cars={k: v for k, v in g_info.items() if k != 'sha256'},
                     traffic_hold=dict({k: v for k, v in t_info.items() if k not in ('sha256', 'base_sha256')},
                                       own_codes=dict(VEGAS_TRAFFIC_BITS)),
                     garage_server=dict({k: v for k, v in f_info.items() if k not in ('sha256',)},
                                        own_codes=dict(GARAGE_SERVER_BITS)),
                     hero151=dict(s1_info, chain='S1-neu .h151s1 (host on #%d) -> 5 wrapper (.expsv entry 10) -> .cvgrid / .spngrid'
                                  % (S1_TARGET_SLOT + 1)),
                     lan_kick=dict({k: v for k, v in d_info.items() if k not in ('sha256', 'base_sha256')},
                                   own_codes=dict(LAN_KICK_BITS)),
                     installed=False, gameplay_verified=False)
