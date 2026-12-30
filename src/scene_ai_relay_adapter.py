"""CLIENT candidate (Claude 08.12.2026 night, offline, NOT live-tested, NOT wired): scene AI relay.
SZENEN-KI-FUER-ALLE-2026-12-08.md, user decision 07.12.: "Wenn Cutscenes ingame kommen, soll die KI die Autosteuerung
fuer die anderen Spieler uebernehmen" and "Ja, alle sehen sie".

Problem (3.1 live 07.12., inventory szenen_ki_inventar.py): client-local in-race NIS scenes (ANT/VehicleInteraction,
no AIControlSetter) are played by EVERY client (NetworkedClient Init, client cameras), but only the scene car (start-grid
slot of the solo game, F1 alias -> host car on the host) is animated. The other human keeps full control, drives blind
under the scene camera and can collide.

Mechanism: ClientVehicleInteractionEntity (VT 247E9B8) is the one entity every such scene sends 'NIS on' (0xDAC57354)
at its start and 'NIS off' (0x88264C53) at its end (native 8D3EB0 only sets/clears [figure+182]). The relay wraps the
vtable slot onEvent (247E9C4, native 8D3EB0) and, optionally, the scalar deleting destructor (247E9D4, native 8CA8C0).
The wrapper never swallows: every event goes on to the previous slot value with the original registers and stack.

  NIS on, all of: MODE != 0; entity enabled ([ent+8] bit 15, as native 8D3EC7); connected LAN client ([2888F7C] != 0,
    byte +8 == 0, +A4 == 3); row match on (current challenge GUID [C-10h], C = [[28824E8]+10]; VI data GUID
    [[ent+14]-10h]); the row's kind bit is set in MODE; not the F1 hero (row HERO and MODE HOST_HERO and role HOST);
    own car E = [[[2888F78]+BC]+318] (VT 254D220) with V = [E+E4] (VT 2400150); V not externally/animation
    controlled (bytes V+A7C/V+A7D == 0); own start-grid slot (spawner [E+A0], VT 25906A0, data GUID [[X+14]-10h])
    not in the row's scene-slot mask; native AI not already active ([[E+7C]+8] VT 258F018, byte +20 == 0).
    Then (unless MODE OBSERVE): a stale owner is released first; owner := (E, entity, challenge); optional ghost
    (691CC0(1) when V+AE3 == 0); AI on F29820(E, 1, 0, lock) like the native AIControlSetter 'Enable' (990540).
  NIS off from the owning entity, or destruction of the owning entity (MODE DTOR): release = owner cleared; when E is
    still the local car: F29820(E, 0, 0, 0) unconditionally (cancels an unacknowledged enable as well); ghost off
    691CC0(0) when we set it and it is still set, then the native 3 s after-run 691C70(1) (as cutscene_ai_adapter).

MODE bits (data +0, build time; 0 = fully native): 1 INTRO, 2 MID, 4 OUTRO, 8 GHOST, 0x10 HOST_HERO, 0x20 DTOR,
  0x40 LOCK (AI enable with input lock), 0x80 OBSERVE (count only, change nothing). DEFAULT 0x3B = INTRO|MID|GHOST|
  HOST_HERO|DTOR. OUTRO stays off: after the finish the native finish AI may already drive; LOCK off (1.51 live:
  native AI without lock drove the guest car).
Role: start_grid_alias_adapter.emit_host_role_gate (THERUN_COOP_ROLE, read once, fail closed = not HOST).
Data: stats +000 (STATS_SIZE), start grid GUIDs +GRID (12 x 16), rows +TABLE (64 bytes each, kind 0 terminates):
  +00 challenge GUID (bytes_le), +10 VI data GUID, +20 kind (1/2/4), +24 slot mask (bit n = slot #n), +28 flags
  (1 HERO), +2C row index.
08.12. wired under the client letter A (make_wired: two .expsw switch wrappers in front of the relay, A off -> the previous
slot values directly) as a part of the shared pair client_pair_0512 (code +1000, data +400); HOST_HERO presumes F1 (A).
Stand-alone: make_code/slot_patches/patch_client (tests on a client with 2 free section headers).
"""
import json
import struct
import uuid
from pathlib import Path

from checkpoint_humans_adapter import Code
import start_grid_alias_adapter as f1
import start_grid_slots as sgs

EVENT_SLOT, DTOR_SLOT = 0x247E9C4, 0x247E9D4
NATIVE_EVENT, NATIVE_DTOR = 0x8D3EB0, 0x8CA8C0
VI_VT = 0x247E9B8
NIS_ON, NIS_OFF = 0xDAC57354, 0x88264C53
ONLINE, LOCAL, CHALLENGE = 0x2888F7C, 0x2888F78, 0x28824E8
ENTITY_VT, VEHICLE_VT, SPAWNER_VT, AIPLAYER_VT = 0x254D220, 0x2400150, 0x25906A0, 0x258F018
SET_AI, SET_GHOST, SET_TIMED_GHOST = 0xF29820, 0x691CC0, 0x691C70
EXT_CTRL, ANIM_CTRL, GHOST_FLAG = 0xA7C, 0xA7D, 0xAE3
# native context the relay relies on (installed client 0.7.17-TEST and the LAN base)
CONTEXT = ((NATIVE_EVENT, bytes.fromhex('81ec9c000000' '56' '8bb424a4000000' '57' '56' '8bf9' 'e829418b00')),
           (0x8D3EC7, bytes.fromhex('8b4708c1e80fa8010f84fc010000' '8b46043d5473c5da')),
           (0x8D3EF0, bytes.fromhex('3d534c2688')),
           (0x8D40D1, bytes.fromhex('5f5e81c49c000000c20400')),
           (NATIVE_DTOR, bytes.fromhex('568bf1c706b8e94702')),
           (0x8CA8E1, bytes.fromhex('c20400')),
           (SET_GHOST, bytes.fromhex('8a442404' '8881e30a0000' 'c20400')))

INTRO, MID, OUTRO, GHOST, HOST_HERO, DTOR, LOCK, OBSERVE = 1, 2, 4, 8, 0x10, 0x20, 0x40, 0x80
DEFAULT_MODE = INTRO | MID | GHOST | HOST_HERO | DTOR            # 0x3B
HERO = 1

(MODE, CALLS, ON_SEEN, OFF_SEEN, NOT_LAN, NO_ROW, NO_CAR, SKIP_SCENE, SKIP_HERO, SKIP_AI, SKIP_EXT, AI_ON, AI_OFF,
 STALE, DTOR_REL, OWNER_E, OWNER_ENT, OWNER_CHAL) = range(0, 0x48, 4)
ROLE, ROLE_READS, NAME = 0x48, 0x4C, 0x50                         # disp8 for f1.emit_host_role_gate (ebx = stats)
LAST_ROW, LAST_SLOT, GHOST_V, GHOST_ON, KIND_OFF, OBSERVED, CUR_ENT = range(0x64, 0x80, 4)
REPEAT, GONE, DISABLED, DTOR_SEEN = 0x80, 0x84, 0x88, 0x8C
SW_ON, SW_OFF, DSW_ON, DSW_OFF = 0x90, 0x94, 0x98, 0x9C            # wired: passes of the two A wrappers (on, off)
STATS_SIZE = 0xA0
GRID = STATS_SIZE
TABLE = GRID + 12 * 16
ROW_SIZE = 0x40
assert NAME + len(f1.ENV_NAME) <= LAST_ROW
NAMES = ('mode', 'calls', 'on_seen', 'off_seen', 'not_lan', 'no_row', 'no_car', 'skip_scene', 'skip_hero', 'skip_ai',
         'skip_ext', 'ai_on', 'ai_off', 'stale', 'dtor_rel', 'owner_e', 'owner_ent', 'owner_chal', 'role', 'role_reads')
NAMES2 = ('last_row', 'last_slot', 'ghost_v', 'ghost_on', 'kind_off', 'observed', 'cur_ent', 'repeat', 'gone',
          'disabled', 'dtor_seen', 'sw_on', 'sw_off', 'dsw_on', 'dsw_off')
DTOR_ENTRY = 0x480                                                # offset of the destructor wrapper in make_code

EAX, ECX, EDX, EBX, ESP, EBP, ESI, EDI = range(8)

# Baked default table (generated by rows_from_inventory() from outputs/szenen-ki-inventar.json, 08.12.2026).
# (debug, scene, challenge GUID, VI data GUID, kind, scene slots, hero)
DEFAULT_ROWS = (
    ('2.2', 'sm_1_2a_nis_gettovegas', '6e4465d5-c4f7-4dd6-9a96-611969216152', 'fca3c7e0-4222-426f-9401-8d774cb26da4', INTRO, (2, 3, 4, 5, 6, 7, 8, 9, 10, 11), True),
    ('3.1', 'sm_3_1_nis_vegastop50', 'a879cf15-a57a-4dfb-acf7-63c43f24e329', '3c9725fa-d0c2-496e-a5c0-674ddc0cb56c', INTRO, (9, 10, 11), True),
    ('3.41', 'sm_3_41_nis_chicagotop50', '1289338c-c4b2-4123-83a5-f4c1ce9bff58', 'e4a5a261-fe18-4d92-a5f5-a979097ce7af', OUTRO, (3,), True),
    ('3.41', 'sm_3_41_nis_gasstation', '1289338c-c4b2-4123-83a5-f4c1ce9bff58', '8b01b894-b7f1-4e3d-9a67-860a98bd3af9', INTRO, (1, 2, 3), True),
    ('4.1', 'sm_4_1_nis_rivalheadlights', '48b37ac0-34f5-4ea6-8461-9890325a5099', '811a5795-3421-4dee-a7c6-c29860ea1a32', INTRO, (1,), False),
    ('5.3', 'sm_5_3_nis_policeactivity', '0867d82a-d812-4359-aa70-249b29892fce', 'eacb1bbf-13d1-458c-b69b-c74628211489', INTRO, (1, 2, 3, 4, 5), False),
    ('6.3', 'sm_6_3_nis_avalanche', '5bccc9e0-4cb8-4584-aa6d-2b8033fb4636', '3bf55b3c-a2d8-4677-9178-d137094caddc', INTRO, (1, 2), False),
    ('10.3', 'sm_10_3_nis_gettony', '835f2e00-f84f-4075-abd7-bec6fc878902', 'e02f9133-1a9f-4bb2-b9ee-55dc5b1fba24', OUTRO, (1, 2, 3, 4, 5), False),
    ('10.3', 'sm_10_3_nis_rival1shoots', '835f2e00-f84f-4075-abd7-bec6fc878902', 'e2a2db5d-eb83-40ad-9fd9-1883e218bf43', INTRO, (1, 2, 3, 4, 5), False),
    ('11.4', 'sm_11_4_nis_postheli', '4553fe47-5cde-4b92-94ff-b7b9612a6631', '876183cf-b8da-4552-8484-8091b3328759', MID, (1,), False),
    ('13.1', 'sm_13_1_nis_finalleg', '5d408f56-f54b-4d8e-bda4-fd58884dbd1f', 'e33f8fae-9758-4e76-ab93-0d2046b919ce', INTRO, (2,), False),
    ('13.41', 'sm_13_41_nis_finalraceintro', 'ea240523-7973-41a8-a760-78d8ee0da69e', '46415cb3-47dd-4302-8fa1-96fdf9a26563', INTRO, (1, 2), False),
    ('13.41', 'sm_13_41_nis_onelastshot', 'ea240523-7973-41a8-a760-78d8ee0da69e', '2605d3a2-efdc-4096-b854-466ff049e5ab', MID, (1, 2), False),
    ('13.41', 'sm_13_41_nis_swordfish', 'ea240523-7973-41a8-a760-78d8ee0da69e', '3f6b3f6b-b45c-4739-8974-2bf3a41edad3', OUTRO, (1, 2), False),
)
EXCLUDED = {'1.51': 'eigene native KI im Intro (Racer2) und 1.51-Sonderfixes (racestart151, scene_swap)',
            'sm_3_3_nis_policechase': 'nativer NetworkedClient-AIControlSetter in sm_3_3_sec1 (W+I aus genuegt)',
            'sm_13_41_nis_nysam': 'VI-Fahrzeug an keinen Startplatz gebunden (Maske leer), Bindung pruefen'}


def _kind(start):
    if 'Rennintro' in start: return INTRO
    if 'Outro' in start: return OUTRO
    return MID


def rows_from_inventory(path='outputs/szenen-ki-inventar.json'):
    """Relay rows from the inventory: in-race scenes with a VehicleInteraction whose need is the relay, minus EXCLUDED.
    HERO = the VI vehicle sits on the solo player slot AND F1 aliases that slot (start_grid_slots.SLOTS, slot >= 3)."""
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    f1_slots = {str(chal): slot for _, chal, slot, _ in sgs.SLOTS}
    out = []
    for r in data['rows']:
        if not (r.get('in_race') and r.get('vi') and r['need'].startswith('Relais')): continue
        if r['debug'] in EXCLUDED or r['scene'] in EXCLUDED: continue
        slots = tuple(sorted(int(k[1:]) for k in r['slots']))
        vi_slots = [int(k[1:]) for k, v in r['slots'].items() if 'VehicleInteraction' in v]
        hero = bool(vi_slots) and f1_slots.get(r['challenge']) in vi_slots
        for vi in r['vi']:
            out.append((r['debug'], r['scene'], r['challenge'], vi['guid'], _kind(r['start']), slots, hero))
    return tuple(out)


def _mem(op, reg, base, disp):
    """op r32,[base+disp] / op [base+disp],r32 (reg may be a /digit); base != esp."""
    assert base != ESP
    if -0x80 <= disp < 0x80:
        return op + '%02x' % (0x40 | reg << 3 | base) + struct.pack('<b', disp).hex()
    return op + '%02x' % (0x80 | reg << 3 | base) + struct.pack('<i', disp).hex()


def make_code(base, stats, prev_event=NATIVE_EVENT, prev_dtor=NATIVE_DTOR, *, pause_data=None):
    c = Code(base)

    def a32(op, value, tail=''):
        c.emit(op); c.data += struct.pack('<I', value); c.emit(tail)

    def inc(off): c.emit(_mem('ff', 0, EBX, off))
    def st(reg, off): c.emit(_mem('89', reg, EBX, off))
    def ld(reg, off): c.emit(_mem('8b', reg, EBX, off))
    def seti(off, value): c.emit(_mem('c7', 0, EBX, off)); c.data += struct.pack('<I', value)
    def count_out(label, off): c.label(label); inc(off); c.branch('e9', 'out')

    def if_paused(reg, dest, tag):
        if pause_data is None: return
        import pause_ai_adapter as pause
        a32('833d', pause_data + pause.ACTIVE, '00'); c.branch('0f84', tag)
        a32('3b' + ('2d' if reg == EBP else '3d'), pause_data + pause.ENTITY)
        c.branch('0f84', dest)
        c.label(tag)

    # ---------------- onEvent wrapper (thiscall ecx = entity, [esp+4] = event, ret 4 by the chained native)
    c.emit('9c60')                                       # pushfd; pushad: ecx at [esp+18], event at [esp+28]
    a32('bb', stats)                                     # mov ebx,stats
    inc(CALLS)
    c.emit('833b00'); c.branch('0f84', 'out')            # MODE 0: native
    c.emit('8b742418'); st(ESI, CUR_ENT)                 # esi = entity
    c.emit('8b442428'); c.emit('85c0'); c.branch('0f84', 'out')
    c.emit('8b4004')                                     # eax = event id
    a32('3d', NIS_ON); c.branch('0f84', 'on')
    a32('3d', NIS_OFF); c.branch('0f84', 'off')
    c.label('out')
    c.emit('619d')                                       # popad; popfd
    c.branch('e9', prev_event)

    c.label('off')
    inc(OFF_SEEN)
    ld(EAX, CUR_ENT); c.emit(_mem('3b', EAX, EBX, OWNER_ENT)); c.branch('0f85', 'out')
    c.emit('85c0'); c.branch('0f84', 'out')
    c.branch('e8', 'release'); c.branch('e9', 'out')

    c.label('on')
    inc(ON_SEEN)
    c.emit('f6460980'); c.branch('0f84', 'disabled')     # entity enabled bit 15 ([esi+8])
    a32('a1', ONLINE); c.emit('85c0'); c.branch('0f84', 'not_lan')
    c.emit('80780800'); c.branch('0f85', 'not_lan')      # IsSinglePlayer == 0
    c.emit('83b8a400000003'); c.branch('0f85', 'not_lan')  # ConnectionState == 3
    a32('8b0d', CHALLENGE); c.emit('85c9'); c.branch('0f84', 'no_row')
    c.emit('8b4910'); c.emit('85c9'); c.branch('0f84', 'no_row')   # ecx = C
    c.emit('8b4614'); c.emit('85c0'); c.branch('0f84', 'no_row')   # eax = VI data
    a32('bf', stats + TABLE)                             # edi = first row
    c.label('row_loop')
    c.emit('837f2000'); c.branch('0f84', 'no_row')       # kind 0: end of table
    for i in range(4):
        c.emit(_mem('8b', EDX, ECX, -0x10 + 4 * i)); c.emit(_mem('3b', EDX, EDI, 4 * i)); c.branch('0f85', 'row_next')
    for i in range(4):
        c.emit(_mem('8b', EDX, EAX, -0x10 + 4 * i)); c.emit(_mem('3b', EDX, EDI, 0x10 + 4 * i)); c.branch('0f85', 'row_next')
    c.branch('e9', 'row_found')
    c.label('row_next')
    c.emit('83c740'); c.branch('e9', 'row_loop')         # add edi,40h
    c.label('row_found')
    c.emit('8b572c'); st(EDX, LAST_ROW)
    c.emit('8b5720'); c.emit('8513'); c.branch('0f84', 'kind_off')   # test [MODE],kind
    c.emit('f6472801'); c.branch('0f84', 'not_hero')     # row HERO?
    c.emit('f60310'); c.branch('0f84', 'not_hero')       # MODE HOST_HERO?
    f1.emit_host_role_gate(c, 'not_hero', role=ROLE, reads=ROLE_READS, name=NAME)   # clobbers eax/ecx/edx/ebp
    inc(SKIP_HERO); c.branch('e9', 'out')
    c.label('not_hero')
    # own car: ebp = E, esi = V (edi = row)
    a32('a1', LOCAL); c.emit('85c0'); c.branch('0f84', 'no_car')
    c.emit('8b80bc00000085c0'); c.branch('0f84', 'no_car')
    c.emit('8ba81803000085ed'); c.branch('0f84', 'no_car')
    c.emit('817d00'); c.data += struct.pack('<I', ENTITY_VT); c.branch('0f85', 'no_car')
    c.emit(_mem('8b', ESI, EBP, 0xE4)); c.emit('85f6'); c.branch('0f84', 'no_car')
    c.emit('813e'); c.data += struct.pack('<I', VEHICLE_VT); c.branch('0f85', 'no_car')
    c.emit(_mem('80', 7, ESI, EXT_CTRL) + '00'); c.branch('0f85', 'skip_ext')      # cmp byte [esi+A7C],0
    c.emit(_mem('80', 7, ESI, ANIM_CTRL) + '00'); c.branch('0f85', 'skip_ext')     # cmp byte [esi+A7D],0
    # already ours (same scene entity, same car): nothing to do
    c.emit(_mem('3b', EBP, EBX, OWNER_E)); c.branch('0f85', 'not_repeat')
    ld(EAX, CUR_ENT); c.emit(_mem('3b', EAX, EBX, OWNER_ENT)); c.branch('0f85', 'not_repeat')
    inc(REPEAT); c.branch('e9', 'out')
    c.label('not_repeat')
    # own start-grid slot -> ecx (0 = none); edi = the row's scene-slot mask from here on, esi = scratch
    c.emit('8b7f24')                                                      # mov edi,[edi+24h]
    c.emit(_mem('8b', EAX, EBP, 0xA0)); c.emit('85c0'); c.branch('0f84', 'slot_none')
    c.emit('8138'); c.data += struct.pack('<I', SPAWNER_VT); c.branch('0f85', 'slot_none')
    c.emit('8b4014'); c.emit('85c0'); c.branch('0f84', 'slot_none')       # eax = spawner data
    a32('ba', stats + GRID); c.emit('31c9')                               # edx = grid cursor, ecx = 0
    c.label('slot_loop')
    c.emit('41'); c.emit('83f90c'); c.branch('0f87', 'slot_none')        # inc ecx; cmp ecx,12; ja
    for i in range(4):
        c.emit(_mem('8b', ESI, EAX, -0x10 + 4 * i)); c.emit(_mem('3b', ESI, EDX, 4 * i)); c.branch('0f85', 'slot_next')
    c.branch('e9', 'slot_found')
    c.label('slot_next')
    c.emit('83c210'); c.branch('e9', 'slot_loop')        # add edx,10h
    c.label('slot_none')
    c.emit('31c9')
    c.label('slot_found')
    st(ECX, LAST_SLOT)
    c.emit('85c9'); c.branch('0f84', 'not_scene')
    c.emit('0fa3cf'); c.branch('0f82', 'skip_scene')     # bt edi,ecx: own slot is a scene slot (animated natively)
    c.label('not_scene')
    # native AI already active (mission setter, finish AI): not ours
    c.emit('8b457c'); c.emit('85c0'); c.branch('0f84', 'ai_free')
    c.emit('8b4008'); c.emit('85c0'); c.branch('0f84', 'ai_free')
    c.emit('8138'); c.data += struct.pack('<I', AIPLAYER_VT); c.branch('0f85', 'ai_free')
    if pause_data is None:
        c.emit('80782000'); c.branch('0f85', 'skip_ai')
    else:
        # A confirmed request can span two scene instances. Keep the existing
        # ghost and AI only for this challenge, pawn and our own ghosted vehicle.
        c.emit('80782000'); c.branch('0f84', 'ai_free')
        c.emit(_mem('3b', EBP, EBX, OWNER_E)); c.branch('0f85', 'check_pause')
        a32('a1', CHALLENGE); c.emit('8b4010')
        c.emit(_mem('3b', EAX, EBX, OWNER_CHAL)); c.branch('0f85', 'check_pause')
        c.emit(_mem('8b', ESI, EBP, 0xE4))
        c.emit(_mem('3b', ESI, EBX, GHOST_V)); c.branch('0f85', 'check_pause')
        c.emit(_mem('80', 7, ESI, GHOST_FLAG) + '00'); c.branch('0f84', 'check_pause')
        c.emit('f60380'); c.branch('0f85', 'out')
        ld(EAX, CUR_ENT); st(EAX, OWNER_ENT); inc(STALE); c.branch('e9', 'out')
        c.label('check_pause')
        if_paused(EBP, 'ai_free', 'no_pause_at_start')
        c.branch('e9', 'skip_ai')
    c.label('ai_free')
    c.emit('f60380'); c.branch('0f84', 'act')           # OBSERVE?
    inc(OBSERVED); c.branch('e9', 'out')
    c.label('act')
    c.emit(_mem('83', 7, EBX, OWNER_E) + '00'); c.branch('0f84', 'take')   # cmp dword [OWNER_E],0
    inc(STALE); c.branch('e8', 'release')               # another scene/car still owned: release it first
    c.label('take')
    st(EBP, OWNER_E); ld(EAX, CUR_ENT); st(EAX, OWNER_ENT)
    a32('a1', CHALLENGE); c.emit('8b4010'); st(EAX, OWNER_CHAL)
    c.emit('f60308'); c.branch('0f84', 'ghost_done')    # MODE GHOST?
    c.emit(_mem('8b', ESI, EBP, 0xE4))                   # esi = V (checked above)
    c.emit(_mem('80', 7, ESI, GHOST_FLAG) + '00'); c.branch('0f85', 'ghost_done')   # already ghost: not ours
    c.emit('6a01'); c.emit('8bce'); c.branch('e8', SET_GHOST)
    st(ESI, GHOST_V); inc(GHOST_ON)
    c.label('ghost_done')
    if_paused(EBP, 'out', 'no_pause_at_request')
    c.emit('31c0'); c.emit('f60340'); c.emit('0f95c0')   # eax = MODE LOCK ? 1 : 0
    c.emit('50'); c.emit('6a00'); c.emit('6a01')         # push lock; push 0; push 1 (native Enable order)
    c.emit('8bcd'); c.branch('e8', SET_AI)               # ecx = E; F29820 (ret C)
    inc(AI_ON); c.branch('e9', 'out')

    count_out('disabled', DISABLED)
    count_out('not_lan', NOT_LAN)
    count_out('no_row', NO_ROW)
    count_out('kind_off', KIND_OFF)
    count_out('no_car', NO_CAR)
    count_out('skip_ext', SKIP_EXT)
    count_out('skip_scene', SKIP_SCENE)
    count_out('skip_ai', SKIP_AI)

    # ---------------- release (ebx = stats; clobbers eax/ecx/edx/esi/edi, keeps ebx/ebp)
    c.label('release')
    ld(EDI, OWNER_E); c.emit('85ff'); c.branch('0f84', 'rel_ret')
    seti(OWNER_E, 0); seti(OWNER_ENT, 0)
    a32('a1', LOCAL); c.emit('85c0'); c.branch('0f84', 'rel_gone')
    c.emit('8b80bc00000085c0'); c.branch('0f84', 'rel_gone')
    c.emit('3bb818030000'); c.branch('0f85', 'rel_gone')            # still the local car?
    # 08.12. night (LAUFZEIT-PRUEFUNG-2026-12-08.md point 3): the remembered E must still be a vehicle entity (level
    # teardown can leave a dangling [player+318]); a freed or reused block counts as gone, no native call on it
    c.emit(_mem('81', 7, EDI, 0) + struct.pack('<I', ENTITY_VT).hex()); c.branch('0f85', 'rel_gone')
    if_paused(EDI, 'release_ghost', 'no_pause_at_end')
    c.emit('6a006a006a00'); c.emit('8bcf'); c.branch('e8', SET_AI)  # F29820(E,0,0,0): AI off / cancel the request
    inc(AI_OFF)
    c.label('release_ghost')
    ld(ESI, GHOST_V); c.emit('85f6'); c.branch('0f84', 'rel_ret')
    seti(GHOST_V, 0)
    c.emit(_mem('3b', ESI, EDI, 0xE4)); c.branch('0f85', 'rel_ret')  # same vehicle?
    # (no own VT check of V: E is a live entity above and [E+E4] is still this vehicle)
    c.emit(_mem('80', 7, ESI, GHOST_FLAG) + '00'); c.branch('0f84', 'rel_timed')   # cleared by someone else: leave it
    c.emit('6a00'); c.emit('8bce'); c.branch('e8', SET_GHOST)
    c.label('rel_timed')
    c.emit('6a01'); c.emit('8bce'); c.branch('e8', SET_TIMED_GHOST) # native 3 s after-run
    c.label('rel_ret')
    c.emit('c3')
    c.label('rel_gone')
    inc(GONE); seti(GHOST_V, 0); c.emit('c3')

    dtor = _dtor_offset(pause_data)
    if len(c.data) > dtor: raise ValueError('onEvent wrapper longer than DTOR_ENTRY (%X)' % len(c.data))
    c.data += b'\xcc' * (dtor - len(c.data))
    # ---------------- destructor wrapper (thiscall ecx = entity, [esp+4] = flags, ret 4 by the chained native)
    c.emit('9c60'); a32('bb', stats)
    c.emit('833b00'); c.branch('0f84', 'd_out')
    c.emit('f60320'); c.branch('0f84', 'd_out')          # MODE DTOR?
    c.emit('8b442418'); c.emit('85c0'); c.branch('0f84', 'd_out')
    c.emit(_mem('3b', EAX, EBX, OWNER_ENT)); c.branch('0f85', 'd_out')
    inc(DTOR_REL); c.branch('e8', 'release')
    c.label('d_out')
    inc(DTOR_SEEN)
    c.emit('619d'); c.branch('e9', prev_dtor)
    return c.finish()


def row_bytes(rows):
    out = bytearray()
    for i, (_, _, chal, vi, kind, slots, hero) in enumerate(rows):
        mask = 0
        for n in slots:
            if not 1 <= n <= 12: raise ValueError('slot %r' % n)
            mask |= 1 << n
        out += uuid.UUID(chal).bytes_le + uuid.UUID(vi).bytes_le
        out += struct.pack('<4I', kind, mask, HERO if hero else 0, i) + bytes(ROW_SIZE - 0x30)
    return bytes(out + bytes(ROW_SIZE))                 # terminator (kind 0)


def stats_init(mode=DEFAULT_MODE, rows=None, role=f1.ROLE_UNREAD):
    if mode & ~0xFF: raise ValueError('MODE bits 0..7')
    rows = DEFAULT_ROWS if rows is None else rows
    d = bytearray(TABLE)
    struct.pack_into('<I', d, MODE, mode); struct.pack_into('<I', d, ROLE, role)
    d[NAME:NAME + len(f1.ENV_NAME)] = f1.ENV_NAME
    for i, g in enumerate(sgs.STARTGRID_ORDER):
        d[GRID + 16 * i:GRID + 16 * i + 16] = g.bytes_le
    return bytes(d) + row_bytes(rows)


def data_size(rows=None):
    return len(stats_init(rows=rows))


def decode(raw):
    out = dict(zip(NAMES, struct.unpack_from('<%dI' % len(NAMES), raw)))
    out.update(zip(NAMES2, struct.unpack_from('<%dI' % len(NAMES2), raw, LAST_ROW)))
    return out


def check_native_context(pe):
    """Raises unless both vtable slots hold the native functions and the code the relay relies on is native."""
    for slot, native in ((EVENT_SLOT, NATIVE_EVENT), (DTOR_SLOT, NATIVE_DTOR)):
        value = struct.unpack('<I', pe.read(slot, 4))[0]
        if value != native: raise ValueError('vtable slot %X = %X, expected native %X' % (slot, value, native))
    if struct.unpack('<I', pe.read(VI_VT, 4))[0] == 0: raise ValueError('VI vtable empty')
    for at, expected in CONTEXT:
        if pe.read(at, len(expected)) != expected: raise ValueError('context at %X changed' % at)


def slot_patches(code_va, dtor=True):
    """[(va, 4 bytes)] for the two vtable slots; `code_va` = start of make_code."""
    out = [(EVENT_SLOT, struct.pack('<I', code_va))]
    if dtor: out.append((DTOR_SLOT, struct.pack('<I', code_va + DTOR_ENTRY)))
    return out


def patch_client(raw, mode=DEFAULT_MODE, rows=None):
    """Stand-alone variant (own pair .scair/.scaird, 2 free section headers needed) for tests on a client that has
    them; the installed 0.7.17-TEST client has only 1 free header slot -> wire it as a part of a shared pair."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    check_native_context(PE32(bytes(raw)))
    out, code_va, data_va = append_sections(bytes(raw), lambda cv, dv: make_code(cv, dv or cv + 0x10000),
                                            stats_init(mode, rows), b'.scair', b'.scaird')
    pe = PE32(bytes(out))
    for va, patch in slot_patches(code_va):
        off = pe.offset(va, 4); out[off:off + 4] = patch
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), slots=[hex(EVENT_SLOT), hex(DTOR_SLOT)],
                            mode=hex(mode), gameplay_verified=False)


# ---------------------------------------------------------------- 08.12.2026: wiring under the client letter A
LETTER = 'A'
ENTRY_SWITCH, ENTRY_DTOR_SWITCH, ENTRY_STUB = 0x000, 0x040, 0x080   # wired layout (make_wired)
WIRED_SIZE = ENTRY_STUB + DTOR_ENTRY + 0x80                          # upper bound of make_wired (asserted)


def _dtor_offset(pause_data):
    # Private wired variant only. Keep both public wrapper entry points fixed.
    return DTOR_ENTRY + (0x100 if pause_data is not None else 0)


def make_wired(base, stats, init, flags, bit, prev_event=NATIVE_EVENT, prev_dtor=NATIVE_DTOR, *, pause_data=None):
    """Wired layout: +000 onEvent A wrapper, +040 destructor A wrapper (experiment switch routine `init`, flags dword
    `flags`, the A `bit`; counters SW_ON/SW_OFF and DSW_ON/DSW_OFF in the stats): A on -> the relay (+080 onEvent,
    +080+DTOR_ENTRY destructor), A off -> the previous slot values directly (same stack/registers, nothing counted
    by the relay)."""
    import experiment_switches as xs                     # the usual wrapper form (read-only use)
    out = bytearray()
    for entry, counter, on, off in ((ENTRY_SWITCH, SW_ON, base + ENTRY_STUB, prev_event),
                                    (ENTRY_DTOR_SWITCH, DSW_ON, base + ENTRY_STUB + _dtor_offset(pause_data), prev_dtor)):
        w = xs.wrapper(base + entry, init, flags, bit, stats + counter, on, off)
        out += b'\xcc' * (entry - len(out)) + w
        if len(out) > entry + 0x40: raise ValueError('switch wrapper too long')
    out += b'\xcc' * (ENTRY_STUB - len(out)) + make_code(base + ENTRY_STUB, stats, prev_event, prev_dtor, pause_data=pause_data)
    if len(out) > ENTRY_STUB + _dtor_offset(pause_data) + 0x80: raise ValueError('wired relay longer than WIRED_SIZE')
    return bytes(out)


def wired_slot_patches(code_va):
    """[(va, 4 bytes)] of the two vtable slots for a make_wired at `code_va` (they point at the A wrappers)."""
    return [(EVENT_SLOT, struct.pack('<I', code_va + ENTRY_SWITCH)), (DTOR_SLOT, struct.pack('<I', code_va + ENTRY_DTOR_SWITCH))]


NATIVE_SLOTS = {EVENT_SLOT: struct.pack('<I', NATIVE_EVENT), DTOR_SLOT: struct.pack('<I', NATIVE_DTOR)}


def wiring_notes():
    return """Wired 08.12. in client_pair_0512 (RELAY_CODE +1000, RELAY_DATA +400):
  code  make_wired(code + 0x1000, data + 0x400, init, flags, A bit): A wrappers +1000 (onEvent) / +1040 (destructor),
        relay +1080 (onEvent) / +1080+DTOR_ENTRY (destructor)
  data  stats_init(experiment_switches.SCENE_AI_RELAY_MODE) at +400 (data_size() bytes; wrapper counters +90..+9C)
  slots wired_slot_patches(code + 0x1000): 247E9C4 -> +1000, 247E9D4 -> +1040 (4-byte vtable pointers, .rdata)
  check check_native_context(pe) before wiring; switch = letter A (with F1), MODE word = behaviour (0 = native)."""
