"""Team-Ziel / "Ziel pro Melder": Scope-Tabelle fuer .racefin und Regeltyp je Story-Challenge (Claude 26.11.2026, offline).

Belege (Bericht TEAM-ZIEL-2026-11-26.md):
  [C] Client-Siegpruefung 991150: Challenge.GameplayType (+28) != 0 -> Sieg ohne Ergebnis. Enum-Tabelle im Client
      (2B1FCF8): Race 0, Survival 1, NIS 2, OOC 3, Tutorial 4, UnrankedRace 5.
  [C] Regeltyp = 8D2140(Rennkomponente) = RuleSet-Link (Feld-Hash 2A43B229 "RuleSet") -> Entity [+14] = EntityData
      -> VT+24. Datenklassen (VTs ab 25A9B68): RuleSetEntityData 5, TimedRace 0, Checkpoint 1, SpeedTrap 2,
      Circuit 3, Battle 4. 991150 kennt nur 0 (Zeit/Platz, .team4), 1 (98D300, Datensatz je Spieler) und
      4 (990C90, globaler Battle-Zustand); 2, 3, 5 -> Verlust.
  [D] Story-Rennen: RaceInfo.RuleSet -> StoryModeRacePrefab-Schnittstelle 1CCDD8AB (basicsprintrace3 ->
      TimedRaceEntityData), EA2DFB03 (checkpointrace -> CheckpointRaceEntityData), C1D51743 (battlemode ->
      BattleRaceEntityData). PlayerRacingComplete geht im Prefab an alle drei; aktiv ist das verlinkte RuleSet.

Neue Datei. Nichts eingebaut, nichts installiert, nicht live geprueft.
"""
import os
import re
import struct
import uuid
from pathlib import Path

from checkpoint_humans_adapter import Code, story_guard

GAMEPLAY = dict(Race=0, Survival=1, NIS=2, OOC=3, Tutorial=4, UnrankedRace=5)
GAMEPLAY_ENUM_TABLE = 0x2B1FCF8            # Client: (char* name, 0, value) je 12 Byte, Reihenfolge Race..UnrankedRace
RULESET_TYPE = dict(RuleSetEntityData=5, TimedRaceEntityData=0, CheckpointRaceEntityData=1,
                    SpeedTrapRaceEntityData=2, CircuitRaceEntityData=3, BattleRaceEntityData=4)
# Client-VT der Datenklassen: (VT+00 getType-Slot, VT+24 Regeltyp-Funktion, deren Bytes)
RULESET_VTABLES = dict(
    TimedRaceEntityData=(0x25A9B90, 0x232B060, bytes.fromhex('33c0c3')),
    CheckpointRaceEntityData=(0x25A9BB8, 0x232B0E0, bytes.fromhex('b801000000c3')),
    BattleRaceEntityData=(0x25A9BE0, 0x232B190, bytes.fromhex('b804000000c3')),
    SpeedTrapRaceEntityData=(0x25A9C08, 0x232B210, bytes.fromhex('b802000000c3')),
    CircuitRaceEntityData=(0x25A9C30, 0x232B2D0, bytes.fromhex('b803000000c3')),
    RuleSetEntityData=(0x25A9B68, 0x232AFE0, bytes.fromhex('b805000000c3')))
PREFAB_RULESET = {0x1CCDD8AB: 'TimedRaceEntityData', 0xEA2DFB03: 'CheckpointRaceEntityData',
                  0xC1D51743: 'BattleRaceEntityData'}

# Alle Story-Challenges mit RaceInfo/RuleSet (Atlas-Reihenfolge): Titel, GUID, GameplayType, RuleSet, Abschluss.
# 'convert' = Ziel pro Melder (ConvertToPlayerEvent -> PlayerRacingComplete), 'runonce' = 1.51-Zieltrigger.
CHALLENGES = (
    ('1.2', '8f8d8f14', 'UnrankedRace', 'TimedRaceEntityData', 'convert'),
    ('1.51', '6f244028', 'UnrankedRace', 'TimedRaceEntityData', 'runonce'),
    ('2.2', '6e4465d5', 'Race', 'TimedRaceEntityData', ''), ('2.1', '82005267', 'Race', 'CheckpointRaceEntityData', ''),
    ('2.3A', 'ab6472b4', 'Race', 'TimedRaceEntityData', ''), ('2.3B', '7d23b109', 'Race', 'CheckpointRaceEntityData', ''),
    ('2.4', 'ae29a7bb', 'Race', 'TimedRaceEntityData', ''), ('2.5', 'a50adedb', 'Race', 'TimedRaceEntityData', ''),
    ('2.6', 'e9e7914c', 'Race', 'BattleRaceEntityData', ''), ('3.1', 'a879cf15', 'Race', 'TimedRaceEntityData', ''),
    ('3.2', '3049dba6', 'Race', 'BattleRaceEntityData', ''), ('3.3', '9a6fd91f', 'Race', 'TimedRaceEntityData', ''),
    ('3.41', '1289338c', 'Race', 'TimedRaceEntityData', ''), ('3.5', '6be7deda', 'Race', 'TimedRaceEntityData', ''),
    ('3.51', '87861d2f', 'Survival', 'TimedRaceEntityData', ''),
    ('4.3A', 'afec441b', 'Race', 'TimedRaceEntityData', ''), ('4.1', '48b37ac0', 'Race', 'CheckpointRaceEntityData', ''),
    ('5.1', '09a09070', 'Race', 'TimedRaceEntityData', ''), ('5.2', '5252017e', 'Race', 'TimedRaceEntityData', ''),
    ('5.3', '0867d82a', 'Race', 'BattleRaceEntityData', ''), ('6.1', '1fc46f13', 'Race', 'TimedRaceEntityData', ''),
    ('6.2', '3b39a225', 'Race', 'TimedRaceEntityData', ''), ('6.21', '7026f4b9', 'Race', 'TimedRaceEntityData', ''),
    ('6.22', '0658c585', 'Race', 'CheckpointRaceEntityData', ''), ('6.3', '5bccc9e0', 'Race', 'TimedRaceEntityData', ''),
    ('9.0', '1fb33f57', 'Race', 'TimedRaceEntityData', ''), ('9.1', 'd64a8d7c', 'Race', 'BattleRaceEntityData', ''),
    ('9.21', 'bb6ad963', 'Race', 'TimedRaceEntityData', ''), ('9.22', '386db773', 'Race', 'CheckpointRaceEntityData', ''),
    ('9.3', '70d54b95', 'Race', 'TimedRaceEntityData', ''), ('10.1', '39b49ce4', 'Race', 'TimedRaceEntityData', ''),
    ('10.2', 'f630307b', 'Race', 'TimedRaceEntityData', ''), ('10.3', '835f2e00', 'Race', 'BattleRaceEntityData', ''),
    ('10.31', '3e2c57e0', 'Race', 'TimedRaceEntityData', 'force'),
    ('11.0', 'c94e574a', 'Race', 'TimedRaceEntityData', ''), ('11.11', '4f52b248', 'Race', 'TimedRaceEntityData', ''),
    ('11.2', 'b5639684', 'Race', 'TimedRaceEntityData', ''), ('11.3', '8e8f09a7', 'Race', 'BattleRaceEntityData', ''),
    ('11.4', '4553fe47', 'Survival', 'TimedRaceEntityData', 'convert'),
    ('12.1', '3bf7e4df', 'Race', 'TimedRaceEntityData', ''), ('12.2', '5a5439cf', 'Race', 'TimedRaceEntityData', ''),
    ('12.31', '20f7d137', 'Race', 'TimedRaceEntityData', ''), ('12.32', '08db30ef', 'Race', 'CheckpointRaceEntityData', ''),
    ('13.1', '5d408f56', 'Race', 'TimedRaceEntityData', ''), ('13.2', '40ebc864', 'Race', 'TimedRaceEntityData', ''),
    ('13.3', 'c3991df4', 'Race', 'BattleRaceEntityData', ''), ('13.31', '3ddfa5a6', 'Race', 'TimedRaceEntityData', ''),
    ('13.4', '2d707c7e', 'Race', 'TimedRaceEntityData', ''), ('13.41', 'ea240523', 'Race', 'TimedRaceEntityData', ''),
)
# Feste Scope-GUIDs (aus dem Atlas abgeschrieben, Test vergleicht sie mit dem Atlas).
SCOPE_CONVERT = {   # Stufe 1: nicht gewertet, TimedRace, Abschluss nur fuer den Melder -> .racefin noetig
    '1.2': '8f8d8f14-7681-4fb8-a09d-040da8de425f',
    '11.4': '4553fe47-5cde-4b92-94ff-b7b9612a6631',
}
SCOPE_1_51 = {'1.51': '6f244028-7f50-4db1-b7c1-4ce150b0b77d'}   # == orphan_spawn_release_adapter.GUID
# 05.12.2026 (MISSION-1341-ZUG-SIEG-2026-12-05.md): Stufe 2 nur fuer 13.41. Gewertetes Rennen (Race, TimedRace,
# MinPosition 1). Live 05.12. kam je Lauf nur EIN Mensch ins Ziel, 13CA2F0 wartete auf den zweiten (Zeile 0.0),
# danach Retry. Mit der Tabelle beendet der erste Mensch im Ziel das Rennen fuer alle; der Client wertet den
# zweiten Menschen ueber .team4 mit dem Platz des ersten (Sieg genau dann, wenn der Erste gewinnt).
SCOPE_SHARED_WIN = {'13.41': 'ea240523-7973-41a8-a760-78d8ee0da69e'}
# Vorrat fuer eine spaetere Stufe 2 auf allen gewerteten TimedRace-Rennen (== scope('timed') ohne 1.51/1.2/11.4,
# Test vergleicht mit Atlas und scope). 10.31 endet schon ueber ForceRaceFinish (eventsync), schadet nicht.
# NICHT verdrahtet: L traegt nur L_GUIDS.
SCOPE_TIMED_RACES = {
    '2.2': '6e4465d5-c4f7-4dd6-9a96-611969216152', '2.3A': 'ab6472b4-55f5-415b-9435-2c0d25d688b3',
    '2.4': 'ae29a7bb-76ec-422d-9e82-cea570e43597', '2.5': 'a50adedb-c5ac-4489-9917-087d9e8ceb69',
    '3.1': 'a879cf15-a57a-4dfb-acf7-63c43f24e329', '3.3': '9a6fd91f-70cd-4876-8d03-413064286eb4',
    '3.41': '1289338c-c4b2-4123-83a5-f4c1ce9bff58', '3.5': '6be7deda-d431-4a04-a184-1689dd69b0d2',
    '4.3A': 'afec441b-b481-4449-a024-71e5a9181777', '5.1': '09a09070-5f2b-4c78-bcd7-0a196e687d6f',
    '5.2': '5252017e-4681-49d6-ae3d-8a85ab8ea274', '6.1': '1fc46f13-2cdc-4ae0-b7e9-0937a779dc5b',
    '6.2': '3b39a225-26ed-4fb2-9f04-bcdd7e3f7fbb', '6.21': '7026f4b9-d357-4f8d-8fe0-0ac25a41e1ee',
    '6.3': '5bccc9e0-4cb8-4584-aa6d-2b8033fb4636', '9.0': '1fb33f57-4774-43ba-a8a4-af1100c40637',
    '9.21': 'bb6ad963-2173-4e0a-b79c-0b18127592dc', '9.3': '70d54b95-9604-47a2-b16c-d0572ae6cef6',
    '10.1': '39b49ce4-6ca3-4e45-b4e9-33cbed0bcdf3', '10.2': 'f630307b-183d-4b34-85cb-5ca561db596b',
    '10.31': '3e2c57e0-ed14-47e3-b63a-805c8b53ec28', '11.0': 'c94e574a-8a86-4d08-98bd-260deec5eff1',
    '11.11': '4f52b248-96f3-4b30-81bc-b3877e5a17e8', '11.2': 'b5639684-74df-40c8-b056-85f8477b8961',
    '12.1': '3bf7e4df-48b7-4fff-8752-286c4886c927', '12.2': '5a5439cf-6b96-44fb-b3e8-a703279d60b4',
    '12.31': '20f7d137-8b4f-4b83-ab9d-90d68214e01b', '13.1': '5d408f56-f54b-4d8e-bda4-fd58884dbd1f',
    '13.2': '40ebc864-ea75-4be3-baca-12fe4de8e695', '13.31': '3ddfa5a6-654b-433b-9c13-6145985061e2',
    '13.4': '2d707c7e-7383-4558-a927-631457df7960', '13.41': 'ea240523-7973-41a8-a760-78d8ee0da69e',
}
L_SCOPE = dict(SCOPE_CONVERT, **SCOPE_SHARED_WIN)   # Tabelle des Buchstabens L: 1.2, 11.4, 13.41
L_GUIDS = tuple(L_SCOPE.values())


def rule_type(title):
    for t, _, _, ruleset, _ in CHALLENGES:
        if t == title:
            return RULESET_TYPE[ruleset]
    raise KeyError(title)


def gameplay_type(title):
    for t, _, gp, _, _ in CHALLENGES:
        if t == title:
            return GAMEPLAY[gp]
    raise KeyError(title)


def scope(level):
    """Titel je vorgeschlagener Stufe:
    'convert' 1.51 + 1.2 + 11.4 (GameplayType != 0, Client wertet Sieg ohne Ergebnis);
    'timed'   zusaetzlich alle Race-Challenges mit TimedRace (Regeltyp 0, .team4 vorhanden);
    'checkpoint' zusaetzlich Regeltyp 1 (braucht den Client-Getter dieses Moduls und Server-Pruefung vfunc D0)."""
    out = []
    for title, _, gp, ruleset, _ in CHALLENGES:
        t = RULESET_TYPE[ruleset]
        if GAMEPLAY[gp] != 0 and t == 0 and title in ('1.51', '1.2', '11.4'):
            out.append(title)
        elif level in ('timed', 'checkpoint') and GAMEPLAY[gp] == 0 and t == 0:
            out.append(title)
        elif level == 'checkpoint' and GAMEPLAY[gp] == 0 and t == 1:
            out.append(title)
    return out


# ---------------------------------------------------------------- [D] Herleitung aus den Leveldaten (nur lesen)
# 26.11. (Review Befund 1): no absolute account path in packaged sources; NFS_XML_ROOT overrides the default
XML_ROOT = Path(os.environ.get('THERUN_XML_ROOT') or os.environ.get('NFS_XML_ROOT') or Path.home() / 'Downloads' / 'XML')   # 27.11.: THERUN_XML_ROOT like the rest of the project
_LINK = re.compile(r'<LinkConnection>\s*<Source>([^<]*)</Source>\s*<Target>([^<]*)</Target>\s*'
                   r'<SourceFieldId>([^<]*)</SourceFieldId>\s*<TargetFieldId>([^<]*)</TargetFieldId>', re.S)


def _field(text):
    m = re.search(r'0x([0-9a-fA-F]{8})|\[([0-9A-Fa-f]{8})\]', text)
    return int(m.group(1) or m.group(2), 16)


def derive_from_xml(atlas_rows, root=XML_ROOT):
    """{Titel: (RuleSet-Klasse, sm_init-Blueprint)} aus storymode.xml je Level und dem StoryModeRacePrefab."""
    levels = {p.name.lower(): p for p in (root / '_c4' / 'Levels').iterdir()}
    prefab = (root / '_c4/gameplay/modes/storymoderaceprefab.xml').read_text(encoding='utf-8', errors='replace')
    # Prefab-Schnittstelle -> ReferenceObjectData -> Gamemode-Blueprint -> RuleSet-Klasse
    refs = dict(re.findall(r'<ReferenceObjectData Guid="([0-9a-f-]+)">.*?<Blueprint>\[Ebx\] ([^ ]+) ', prefab, re.S))
    iface = {}
    for s, t, sf, tf in _LINK.findall(prefab):
        if s.startswith('[InterfaceDescriptorData]') and t.startswith('[ReferenceObjectData]'):
            g = t.split()[-1]
            if g in refs and '/gamemodes/' in refs[g]:
                mode = (root / (refs[g] + '.xml')).read_text(encoding='utf-8', errors='replace')
                cls = [t2.split(']')[0][1:] for s2, t2, sf2, tf2 in _LINK.findall(mode)
                       if s2.startswith('[InterfaceDescriptorData]') and t2.split(']')[0][1:] in RULESET_TYPE
                       and _field(sf2) == _field(tf)]
                if cls:
                    iface[_field(sf)] = cls[0]
    out = {}
    for row in atlas_rows:
        title = row['title'].split(' ')[0]
        lv = levels[row['level'].lower()]
        sm = [p for p in lv.iterdir() if p.name.lower() == 'storymode.xml'][0]
        links = _LINK.findall(sm.read_text(encoding='utf-8', errors='replace'))
        for ri in row['findings']['raceinfo']:
            for s, t, sf, tf in links:
                if ri['guid'] in s and '2A43B229' in sf:
                    target = t.split('[')[-1].rstrip(']')
                    part = t.split('] ')[1].split(' [')[0] if '] ' in t else ''
                    bp = ''
                    path = _partition_file(lv, part)
                    if path:
                        m = re.search(r'<ReferenceObjectData Guid="%s">.*?<Blueprint>\[Ebx\] ([^ ]+) ' % target,
                                      path.read_text(encoding='utf-8', errors='replace'), re.S)
                        bp = m.group(1).lower() if m else ''
                    out[title] = (iface.get(_field(tf), 'unbekannt %08x' % _field(tf)), bp)
    return out, iface


_FILES = {}


def _partition_file(level_dir, partition):
    rel = partition.split('/', 3)[-1] if partition.count('/') >= 3 else partition
    if level_dir not in _FILES:
        _FILES[level_dir] = {p.relative_to(level_dir).as_posix().lower(): p for p in level_dir.glob('*/*.xml')}
    return _FILES[level_dir].get(rel.lower() + '.xml')


# ---------------------------------------------------------------- Server: .racefin mit GUID-Tabelle (Vorschlag)
def guid_table(guids):
    return b''.join(uuid.UUID(str(g)).bytes_le for g in guids)


def make_server_code(base, stats, guids, fallback=None):
    """Wie race_first_human_finish.make_code, aber die Challenge-Pruefung laeuft ueber eine GUID-Tabelle hinter dem
    Code statt ueber die feste 1.51-GUID. ECX (RaceManager) und EDI (Racer) bleiben unberuehrt, Schleife mit
    ESI/EBX/EDX (durch pushad gesichert). Leere Tabelle = immer nativ."""
    import race_first_human_finish as rf
    c = Code(base)

    def absolute(op, value):
        c.emit(op)
        c.data += struct.pack('<I', value)

    table = guid_table(guids)
    c.emit('9c60')
    story_guard(c, 'native')                                  # eax = ServerStoryModeContext
    c.emit('8b401085c0'); c.branch('0f84', 'native')          # aktuelle Challenge-Entity, GUID bei [eax-10..-1]
    c.emit('be'); table_fix = len(c.data); c.data += bytes(4)  # mov esi, Tabelle
    absolute('bb', len(guids))                                # mov ebx, Anzahl
    c.label('guid_loop')
    c.emit('85db'); c.branch('0f84', 'native')
    for i in range(4):                                        # mov edx,[eax-10+4i]; cmp edx,[esi+4i]; jne next
        c.emit('8b50' + bytes([0xF0 + 4 * i]).hex() + '3b56' + bytes([4 * i]).hex()); c.branch('0f85', 'guid_next')
    c.branch('e9', 'match')
    c.label('guid_next'); c.emit('83c6104b'); c.branch('e9', 'guid_loop')
    c.label('match')
    c.emit('85ff'); c.branch('0f84', 'native')
    c.emit('837f1400'); c.branch('0f85', 'native')            # Mensch
    c.emit('837f1807'); c.branch('0f85', 'native')            # gerade PostRace bestaetigt
    c.emit('8b91ac05000085d2'); c.branch('0f84', 'native')    # edx = RaceEntity
    c.emit('83bab800000006'); c.branch('0f85', 'native')      # Rennen Racing
    c.emit('83babc00000007'); c.branch('0f84', 'native')      # PostRace noch nicht angefordert
    absolute('ff05', stats + rf.FORCED)
    c.emit('619d'); c.branch('e9', rf.FORCE_END_RACE)
    c.label('native')
    absolute('ff05', stats + rf.NATIVE)
    c.emit('619d'); c.branch('e9', fallback or rf.ALL_HUMANS_CHECK)   # Kette: bisheriges .racefin (1.51) bzw. nativ
    code = bytearray(c.finish())
    code += b'\xcc' * (-len(code) % 16)
    struct.pack_into('<I', code, table_fix, base + len(code))
    return bytes(code + table)


def patch_server(raw, guids):
    """Vorschlag: wie race_first_human_finish.patch_server, nur mit Tabelle. Gibt Bytes + Info zurueck, schreibt nichts."""
    import race_first_human_finish as rf
    from pe_adapter import append_adapter
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    if any(s['name'] == rf.CODE_SECTION.decode() for s in pe.sections):
        raise ValueError('Server already carries .racefin')
    if pe.read(rf.SITE, 5) != rf.call_bytes(rf.SITE, rf.ALL_HUMANS_CHECK):
        raise ValueError('13CC31E is not the native CALL 13CA2F0')
    for address, expected in rf.ANCHORS:
        if pe.read(address, len(expected)) != expected:
            raise ValueError('Native race-end code changed at %x' % address)
    layout = {}

    def factory(code, stats):
        layout.update(code=code, stats=stats)
        return make_server_code(code, stats, guids)

    patched, info, _, _ = append_adapter(bytes(raw), factory, rf.CODE_SECTION, rf.DATA_SECTION)
    off = PE32(bytes(patched)).offset(rf.SITE, 1)
    patched[off:off + 5] = rf.call_bytes(rf.SITE, layout['code'])
    info.update(layout, site=hex(rf.SITE), guids=[str(g) for g in guids], gameplay_verified=False)
    return bytes(patched), info


TEAMFIN_CODE, TEAMFIN_DATA = b'.teamfin', b'.teamfst'


def patch_server_chained(raw, guids=L_GUIDS):
    """Experiment-Vorschlag (eigener Buchstabe): auf einem Server, der .racefin schon traegt (0.7.14 d6c61db3), den
    CALL 13CC31E auf .teamfin umbiegen. Tabelle trifft -> ForceEndRace, sonst JMP auf das bisherige .racefin
    (1.51 wie gehabt, sonst nativ). Aus = CALL zeigt wieder auf .racefin.
    05.12.: Standardtabelle L_GUIDS = 1.2, 11.4 und 13.41 (gemeinsamer Sieg)."""
    import race_first_human_finish as rf
    from pe_adapter import append_adapter
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    racefin = [s for s in pe.sections if s['name'] == rf.CODE_SECTION.decode()]
    if len(racefin) != 1 or any(s['name'] == TEAMFIN_CODE.decode() for s in pe.sections):
        raise ValueError('Server needs exactly one .racefin and no .teamfin')
    call = pe.read(rf.SITE, 5)
    old = rf.SITE + 5 + struct.unpack('<i', call[1:])[0]
    if call[0] != 0xE8 or old != pe.base + racefin[0]['rva']:
        raise ValueError('13CC31E does not call .racefin')
    layout = {}

    def factory(code, stats):
        layout.update(code=code, stats=stats)
        return make_server_code(code, stats, guids, fallback=old)

    patched, info, _, _ = append_adapter(bytes(raw), factory, TEAMFIN_CODE, TEAMFIN_DATA)
    off = PE32(bytes(patched)).offset(rf.SITE, 1)
    patched[off:off + 5] = rf.call_bytes(rf.SITE, layout['code'])
    info.update(layout, site=hex(rf.SITE), chained=hex(old), guids=[str(g) for g in guids], gameplay_verified=False)
    return bytes(patched), info


# ---------------------------------------------------------------- Client: Team-Getter fuer Regeltyp 1 (Entwurf)
CHECKPOINT_SITE, CHECKPOINT_GETTER = 0x991237, 0x98D300   # 991150 Modus 1: 98D300(id, out24) -> Sieg bei
                                                         # out+4 > 0 und out+10 != 0 (Datensatz je Spieler +8C..+90)
BATTLE_SITE, BATTLE_GETTER = 0x9911F7, 0x990C90           # Modus 4: globaler Zustand [+9C] == [+A0], keine Spieler-ID


def make_checkpoint_team_getter(base, stats):
    """Entwurf analog .team4: bei 2..4 geprueften Menschen und einem menschlichen Aufrufer wird die Spieler-ID durch
    die des ersten Menschen ersetzt, der in der Checkpoint-Liste [+8C..+90] (24-Byte-Saetze) einen Satz mit +4 > 0
    hat. Sonst nativ. Keine erfundenen Werte, nur die ID wird umgelenkt (wie .team4)."""
    from team_finish_dynamic_adapter import PLAYER_VTABLE
    c = Code(base)

    def absolute(op, value):
        c.emit(op)
        c.data += struct.pack('<I', value)

    c.emit('9c60')
    absolute('a1', 0x2888F7C); c.emit('85c0'); c.branch('0f84', 'native')     # gleiche Story-Pruefung wie .team4
    c.emit('80780800'); c.branch('0f85', 'native')
    c.emit('83b8a400000003'); c.branch('0f85', 'native')
    absolute('a1', 0x28824E8); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('8b401085c0'); c.branch('0f84', 'native')
    c.emit('8b48f00b48f40b48f80b48fc'); c.branch('0f84', 'native')
    absolute('a1', 0x2888F78); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('8b780883ff02'); c.branch('0f82', 'native')
    c.emit('83ff40'); c.branch('0f87', 'native')
    c.emit('8bb0c000000085f6'); c.branch('0f84', 'native')
    c.emit('31c931db')                                                          # Roster wie .team4
    c.label('roster')
    c.emit('8b048e85c0'); c.branch('0f84', 'roster_next')
    c.emit('8138'); c.data += struct.pack('<I', PLAYER_VTABLE); c.branch('0f85', 'native')
    c.emit('398834030000'); c.branch('0f85', 'native')
    c.emit('80b86002000001'); c.branch('0f84', 'roster_next')
    c.emit('80b86002000000'); c.branch('0f85', 'native')
    c.emit('4383fb04'); c.branch('0f87', 'native')
    c.label('roster_next'); c.emit('4139f9'); c.branch('0f82', 'roster')
    c.emit('83fb02'); c.branch('0f82', 'native')
    c.emit('8b4424283bc7'); c.branch('0f83', 'native')                         # Aufrufer-ID < Kapazitaet
    c.emit('8b148685d2'); c.branch('0f84', 'native')
    c.emit('80ba6002000000'); c.branch('0f85', 'native')                      # Aufrufer ist Mensch
    # ebp = Tabelle, ebx = Kapazitaet; esi/edi = [ecx+8C]/[ecx+90]
    c.emit('89f589fb8b4c24188bb18c0000008bb99000000039f7'); c.branch('0f86', 'native')
    c.emit('85f6'); c.branch('0f84', 'native')
    c.emit('89f82bc63d80040000'); c.branch('0f87', 'native')                 # hoechstens 48 Saetze
    c.emit('31d2b918000000f7f185d2'); c.branch('0f85', 'native')             # Laenge Vielfaches von 24 (edx:eax/ecx)
    c.label('record')
    c.emit('8b0639d8'); c.branch('0f83', 'record_next')
    c.emit('8b54850085d2'); c.branch('0f84', 'record_next')
    c.emit('80ba6002000000'); c.branch('0f85', 'record_next')               # nur Menschen
    c.emit('8b560485d2'); c.branch('0f8e', 'record_next')                    # +4 > 0 als Ganzzahl (xmm bleibt frei,
    c.emit('81fa0000807f'); c.branch('0f8d', 'record_next')                  # 991150 braucht xmm1 = 0), kein Inf/NaN
    c.emit('89442428'); absolute('f0ff05', stats); c.branch('e9', 'native')
    c.label('record_next'); c.emit('83c6183bf7'); c.branch('0f82', 'record')
    c.label('native'); c.emit('619d'); c.branch('e9', CHECKPOINT_GETTER)
    return c.finish()


def patch_client_checkpoint(raw):
    """Vorschlag fuer einen eigenen Buchstaben: haengt .teamcp/.teamcps an und biegt CALL 991237 um."""
    from pe_adapter import append_adapter
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    call = pe.read(CHECKPOINT_SITE, 5)
    if call != b'\xe8' + struct.pack('<i', CHECKPOINT_GETTER - CHECKPOINT_SITE - 5):
        raise ValueError('991237 is not the native CALL 98D300')
    layout = {}

    def factory(code, stats):
        layout.update(code=code, stats=stats)
        return make_checkpoint_team_getter(code, stats)

    patched, info, _, _ = append_adapter(bytes(raw), factory, b'.teamcp', b'.teamcps')
    off = PE32(bytes(patched)).offset(CHECKPOINT_SITE, 1)
    patched[off:off + 5] = b'\xe8' + struct.pack('<i', layout['code'] - CHECKPOINT_SITE - 5)
    info.update(layout, site=hex(CHECKPOINT_SITE), gameplay_verified=False)
    return bytes(patched), info
