"""CLIENT (Claude 06.12.2026, offline, NOT live-tested): the timed-race music (checkpoint races) only moves UP a stage.
Report: CHECKPOINT-MUSIK-2026-12-06.md.

Finding (live 06.12., user): in a LAN checkpoint race ("Zeitrennen") the music jumps to the next section when the first
player passes a checkpoint. When the second (third, fourth) player passes the SAME checkpoint, the section starts again
from the beginning for everybody.

Cause [D][C]:
  [D] All six checkpoint races (2.1, 2.3B, 4.1, 6.22, 9.22, 12.32) use one music prefab,
      _c4/Sound/Music/Timed_Race_All/MX_TimedRace_All_SongPrefab (f2c5e7ca). Its interface events go to ONE SoundEntity
      (43a850c1) as the song events STAGE_1..STAGE_4 (0xB9FBB8F3, 0x2C9646D4, 0x3D26EA39, 0x861CABD5). In storymode.xml of
      2.1/2.3B/9.22/12.32 the OnHit of each _c4/Gameplay/RaceCheckpoint instance is connected to the stage events with
      TargetType NetworkedClient (4.1 and 6.22: the same through a SubWorld interface). Checkpoint order -> stage:
      2,3,4,4 (6.22: 2,3,3,4,4); stage 1 is the race start (local start event, 9.22: the rule set's OnStarted).
  [C] RaceCheckpoint fires OnHit from ServerPlayerObjectiveEntity (event 13DFFC0, vt 25BA100 +0C): one bit per player
      ([+44]), Hit(player) clears that player's bit (13DFE30) and fires OnHit WITH that player. So OnHit comes once per
      player and checkpoint. It must: the same OnHit activates the next checkpoint for exactly that player (Server
      connection to the next RaceCheckpoint, 'Activate' 0xF746D397 with the player, handler 13DFCD0 sets the bit).
      Being NetworkedClient, every OnHit also reaches the music of every client -> the stage event is sent again, the
      SoundEntity forwards it again (SoundEntity::event 5D7100, vt 23F5B40 +0C, forward at 5D71EA instance->vt+0(id))
      and the section restarts. A player who is behind even sends a LOWER stage.
  Not on the server: suppressing the later OnHit would break the per-player checkpoint chain; the NetworkedClient send
  is generic. The four stage hashes occur in no other XML of the game (only in this prefab), so a filter on exactly
  these event ids in SoundEntity::event touches no other sound.

Rule (MODE 1, connected LAN client only): a stage event reaches the song only if its stage is HIGHER than the stage
already played; stage 1 (race start / restart) always passes and resets to 1; a new SoundEntity resets the state. After
a death state of that entity (DeathState start 0x71F6EF99 / reset 0x5C57EBBF from deathstatetreatment_prefab) the next
stage event may also be EQUAL: the prefab's EventGates re-fire the current stage on 'resume' (0xB1389FE3), natively.
Every client gets the networked events in the server's order, so all clients play the same stage sequence.
Deviation from solo: the native data sends the SAME stage again at the last checkpoint(s) (2,3,4,4); in LAN that repeat
is dropped too (it is indistinguishable on the client from another player's pass). Single player stays native.

Place (6 bytes):
  5D7127  mov eax,[ebx+4]; mov edi,[esi+10]  ->  jmp stub; nop
  stub    the two original instructions; eax = event id stays; ecx/edx/flags are dead here (every path from 5D712D writes
          ecx/edx before reading them, 5D71EA 'push ecx' only reserves the argument slot); ebx/esi/ebp/edi kept.
          Not a stage / death id -> jmp 5D712D (native, Enable/Disable/Start/... untouched).
          Drop -> jmp 5D7243 (the function's own epilogue 'pop edi/esi/ebp/ebx/ecx; ret 4', same stack depth as at 5D7127,
          the same exit the native code takes for a disabled entity at 5D718C).
  LAN gate as parenting_child_guard stub B: [2888F7C] != 0, IsSinglePlayer [+8] == 0, ConnectionState [+A4] == 3.
Data (RW): MODE +0, SEEN +4, PASSED +8, DROPPED +C, NATIVE +10, STAGE +14, RESUME +18, LAST_ENTITY +1C,
  LAST_PASSED +20, LAST_DROPPED +24, DEATHS +28, ENTITIES +2C.
Modes: 0 native, 1 filter in a connected LAN client, 2 observe (LAN: everything passes, DROPPED counts what MODE 1 would
drop, the state evolves as in MODE 1).
No letter (every code is taken): the MODE word is the switch, set at build time. Wired 06.12. in the shared pair of
client_pair_0512 (code +500, data +380, experiment_switches.CHECKPOINT_MUSIC_MODE = 1; not live-tested).
patch_client is the stand-alone variant (own pair .cpmusc/.cpmusd) for tests on a client with free section headers.
"""
import struct
from checkpoint_humans_adapter import Code

SITE, ORIGINAL = 0x5D7127, bytes.fromhex('8b43048b7e10')
SITE_SIZE = len(ORIGINAL)
NEXT, SKIP = 0x5D712D, 0x5D7243
EVENT_FN, VTABLE, VT_EVENT = 0x5D7100, 0x23F5B40, 0x0C           # SoundEntity::event, SoundEntity vt, slot of event()
ONLINE = 0x2888F7C
STAGE_1, STAGE_2, STAGE_3, STAGE_4 = 0xB9FBB8F3, 0x2C9646D4, 0x3D26EA39, 0x861CABD5
STAGES = (STAGE_1, STAGE_2, STAGE_3, STAGE_4)                    # song events of MX_TimedRace_All, index + 1 = stage
DEATH_START, DEATH_RESET = 0x71F6EF99, 0x5C57EBBF
EV_START, EV_STOP, EV_ENABLE, EV_DISABLE = 0x0DC0EFA5, 0x7C89BB7D, 0x8BA423E4, 0xF90216B1
MUSIC_PREFAB = 'f2c5e7ca-0bd2-4867-b0b2-44a105ec2cb4'
# context: SoundEntity::event up to the site, the compare after it, the forward and the epilogue (native in the LAN base
# and in every experiment client up to cf59dba1)
CONTEXT = ((0x5D7100, bytes.fromhex('515355568bf18b4e345785c974108b018b5028ffd2c64424130184c07505c644241300'
                                    '8b5c2418')),
           (NEXT, bytes.fromhex('3de423a48b750c')),                                  # cmp eax,Enable; jne 5D7140
           (0x5D7188, bytes.fromhex('807e38000f84b1000000')),                         # disabled -> 5D7243
           (0x5D71EA, bytes.fromhex('8b5304518bc489108b4e348b018b10ffd2')),           # instance->vt+0(id)
           (SKIP, bytes.fromhex('5f5e5d5b59c20400')))
MODE, SEEN, PASSED, DROPPED, NATIVE, STAGE, RESUME, LAST_ENTITY = 0, 4, 8, 0xC, 0x10, 0x14, 0x18, 0x1C
LAST_PASSED, LAST_DROPPED, DEATHS, ENTITIES = 0x20, 0x24, 0x28, 0x2C
STATS_SIZE = 0x40
OFF, ON, OBSERVE = 0, 1, 2
MODES = (OFF, ON, OBSERVE)
NAMES = ('mode', 'seen', 'passed', 'dropped', 'native', 'stage', 'resume', 'last_entity',
         'last_passed', 'last_dropped', 'deaths', 'entities')
SECTIONS = (b'.cpmusc', b'.cpmusd')


def make_code(base, stats):
    c = Code(base)

    def absolute(op, value, tail=''):
        c.emit(op); c.data += struct.pack('<I', value); c.emit(tail)

    def cmp_eax(value, label):
        c.emit('3d'); c.data += struct.pack('<I', value); c.branch('0f84', label)
    c.data += ORIGINAL                                                       # mov eax,[ebx+4]; mov edi,[esi+10]
    for stage, value in enumerate(STAGES, 1):
        cmp_eax(value, 'st%d' % stage)
    cmp_eax(DEATH_START, 'death'); cmp_eax(DEATH_RESET, 'death')
    c.branch('e9', NEXT)                                                     # any other event: native
    for stage in (1, 2, 3, 4):
        c.label('st%d' % stage)
        c.emit('ba'); c.data += struct.pack('<I', stage)                    # mov edx,stage
        if stage < 4: c.branch('e9', 'stage')
    c.label('stage')
    absolute('833d', stats + MODE, '00'); c.branch('0f84', 'native')        # MODE 0
    absolute('8b0d', ONLINE); c.emit('85c9'); c.branch('0f84', 'native')     # mov ecx,[online]; test ecx,ecx
    c.emit('80790800'); c.branch('0f85', 'native')                          # IsSinglePlayer == 0
    c.emit('83b9a400000003'); c.branch('0f85', 'native')                    # ConnectionState == 3
    absolute('ff05', stats + SEEN)
    absolute('3b35', stats + LAST_ENTITY); c.branch('0f84', 'same')         # cmp esi,[LAST_ENTITY]
    absolute('8935', stats + LAST_ENTITY)                                   # new SoundEntity: fresh state
    absolute('c705', stats + STAGE, '00000000')
    absolute('c705', stats + RESUME, '00000000')
    absolute('ff05', stats + ENTITIES)
    c.label('same')
    c.emit('83fa01'); c.branch('0f84', 'pass')                              # stage 1 (race start) always
    absolute('3b15', stats + STAGE); c.branch('0f87', 'pass')                # higher -> pass
    c.branch('0f82', 'drop')                                                # lower -> drop
    absolute('833d', stats + RESUME, '00'); c.branch('0f85', 'pass')        # equal: only right after a death state
    c.label('drop')
    absolute('ff05', stats + DROPPED)
    absolute('a3', stats + LAST_DROPPED)                                    # mov [LAST_DROPPED],eax
    absolute('833d', stats + MODE, '%02x' % OBSERVE); c.branch('0f84', 'go')  # observe: pass, state unchanged
    c.branch('e9', SKIP)                                                    # epilogue of 5D7100, ret 4
    c.label('pass')
    absolute('8915', stats + STAGE)
    absolute('c705', stats + RESUME, '00000000')
    absolute('ff05', stats + PASSED)
    absolute('a3', stats + LAST_PASSED)
    c.label('go')
    c.branch('e9', NEXT)
    c.label('native')
    absolute('ff05', stats + NATIVE)
    c.branch('e9', NEXT)
    c.label('death')                                                        # death state of the tracked entity
    absolute('833d', stats + MODE, '00'); c.branch('0f84', NEXT)
    absolute('3b35', stats + LAST_ENTITY); c.branch('0f85', NEXT)
    absolute('c705', stats + RESUME, '01000000')
    absolute('ff05', stats + DEATHS)
    c.branch('e9', NEXT)
    return c.finish()


def site_patch(stub):
    return b'\xe9' + struct.pack('<i', stub - SITE - 5) + b'\x90' * (SITE_SIZE - 5)


def site_patches(stub):
    return [(SITE, site_patch(stub))]


def stats_init(mode=ON):
    if mode not in MODES: raise ValueError('mode 0 (native), 1 (filter in LAN) or 2 (observe)')
    d = bytearray(STATS_SIZE); struct.pack_into('<I', d, MODE, mode)
    return bytes(d)


def decode(raw):
    return dict(zip(NAMES, struct.unpack_from('<%dI' % len(NAMES), raw)))


def check_native_context(pe):
    """Raises unless the place, SoundEntity::event around it and its vtable slot are native."""
    if pe.read(SITE, SITE_SIZE) != ORIGINAL: raise ValueError('5D7127 is not native')
    for at, expected in CONTEXT:
        if pe.read(at, len(expected)) != expected: raise ValueError('context at %X changed' % at)
    if struct.unpack('<I', pe.read(VTABLE + VT_EVENT, 4))[0] != EVENT_FN:
        raise ValueError('SoundEntity vt+0C is not 5D7100')


def stage_of(event_id):
    """1..4 for a stage event of MX_TimedRace_All, else 0."""
    return STAGES.index(event_id) + 1 if event_id in STAGES else 0


def model(events, mode=ON, lan=True):
    """Python model of the stub for a sequence of (entity, event id): returns (forwarded ids, state dict).
    The Unicorn tests compare the real function + stub against this model."""
    st = dict(stage=0, resume=0, entity=0, passed=0, dropped=0, native=0, deaths=0)
    out = []
    for entity, ev in events:
        k = stage_of(ev)
        if ev in (DEATH_START, DEATH_RESET) and mode != OFF and entity == st['entity'] and entity:
            st['resume'] = 1; st['deaths'] += 1
        if not k:
            out.append(ev); continue
        if mode == OFF or not lan:
            st['native'] += 1; out.append(ev); continue
        if entity != st['entity']:
            st.update(entity=entity, stage=0, resume=0)
        if k == 1 or k > st['stage'] or (k == st['stage'] and st['resume']):
            st.update(stage=k, resume=0); st['passed'] += 1; out.append(ev)
        else:
            st['dropped'] += 1
            if mode == OBSERVE: out.append(ev)
    return out, st


def patch_client(raw, mode=ON):
    """Stand-alone variant (own pair .cpmusc/.cpmusd) for tests on a client with free section headers; the experiment
    client has none left (live debug took the last one), it needs a shared pair (report, section 'Verdrahtung')."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    check_native_context(PE32(bytes(raw)))
    out, code_va, data_va = append_sections(bytes(raw), lambda cv, dv: make_code(cv, dv or cv + 0x10000),
                                            stats_init(mode), *SECTIONS)
    pe = PE32(bytes(out))
    for va, patch in site_patches(code_va):
        off = pe.offset(va, len(patch)); out[off:off + len(patch)] = patch
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), sites=[hex(SITE)], mode=mode,
                            gameplay_verified=False)
