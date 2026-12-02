"""Scene-load hold table (Claude 25.11.2026, offline): atlas finding 4 'Szene vor Laden' (1.1, 3.3, 3.52, 10.31, 10.6,
13.41), generalisation of train106_sync_hold_adapter. Rows are keyed by challenge GUID; consumed by
scene_load_hold_adapter.py. Analysis: SZENEN-LADEN-UND-AUSSTEIGEN-2026-11-25.md section 1.

Mechanism [C] (client R2 = 0.7.14): ClientSubLevelEntity onEvent E115E0 handles itself only 0x1A8BE1AD (bundle check
119FD00 -> OnLoaded C8DFC762 at once, else 0x798DF8C9 + request 119E7D0), StreamIn D27BC17E, Load 0476BA6E and
StreamOut 21F3F677. EVERY other event (Init 7C8238FF, Start 0DC0EFA5, End-like C57A08B7, ...) is forwarded to the
instance [+28] and silently dropped while +28 == 0 (E116E7). A row is only useful when the event that the EventSync
Out delivers is such a forwarded event AND the target sublevel is loaded server-side (the client does not load it
itself, its instance follows the server load with its own delay).

Row: (challenge, challenge GUID, EventSync GUID, sublevel SubWorldReference GUID, bundle, forwarded event, flags, why)
flags: HOLD = hold by default (else observe only, hold opt-in via stats MODE bit OPTIN), CHAL = also require the
current client challenge [[28824E8]+10] GUID == row challenge (fail open = native when it differs).
The 10.6 row equals train106_sync_hold_adapter (same GUIDs, HOLD, no challenge check -> identical behaviour).
"""
import uuid

HOLD, CHAL = 1, 2
INIT, START, END_C57A = 0x7C8238FF, 0x0DC0EFA5, 0xC57A08B7

ROWS = (
    ('1.1', 'dca99193-0c92-9a2f-9c89-283f74eaef22', '96170ef3-da96-4275-bac2-92ce984b75d5',
     '2b293537-a393-4f9c-b5c5-a7a174fa8c03', 'SM_1_1_CCESCAPE', START, HOLD | CHAL,
     'CCINTRO branchlogic OnFinished -> EventSync -> [NCS] CCINTRO OnFinished -> [CS] CCESCAPE Start. CCESCAPE Load only '
     '[Server] at CCINTRO OnStreamedIn. Live 08.11.: one client without world/figures/camera in the prologue QTE.'),
    ('1.1', 'dca99193-0c92-9a2f-9c89-283f74eaef22', '9f86561c-70fb-41b3-9509-a93e09bbeddb',
     'fd51cc4e-00ca-4f24-9107-a90eac83c520', 'SM_1_1_CCOUTRO', START, HOLD | CHAL,
     'CCESCAPE OnSuccess -> EventSync -> [NCS] CCESCAPE OnFinished -> [CS] CCOUTRO Start. CCOUTRO Load only [Server] at '
     'CCESCAPE OnStreamedIn (one scene of lead).'),
    ('3.3', '9a6fd91f-70cd-4876-8d03-413064286eb4', 'cb990407-7207-44f5-b923-f6c49e1d6bdc',
     'f353366f-2ddf-43df-9c03-81eeb1cda524', 'SM_3_3_NIS_POLICECHASE', INIT, HOLD | CHAL,
     'Police-start sequence d5268e0c -> EventGate -> EventSync -> [S] sec1 -> splitter edc922f2 -> [NC] Init. StreamIn '
     '[Server] at SM_3_3 OnStreamedIn (race start, long lead): hold practically never triggers.'),
    ('10.6', '1c32c269-918f-413b-9067-cc6fbc582125', '844ba05f-68db-4f51-8b2a-7add5eee1baf',
     '68ff50fa-16d9-44dc-8bd8-c7af64788ba6', 'SM_10_6_INTRO', INIT, HOLD,
     'train106: Fade OnDone -> EventSync -> [NCS] e407ab61 -> [C] Init. Load only [Server] (b087b242 0x4b62c178); the '
     'challenge start that leads to the report follows the SERVER load (gate e3c6c8ed): shortest lead of all rows.'),
    ('10.31', '3e2c57e0-ed14-47e3-b63a-805c8b53ec28', '01367bb5-a886-4320-82a4-e6eb176e7aa4',
     '857a8e46-a3e2-44d3-a7d3-da52b6cc4e96', 'SM_10_4_INTRO', INIT, CHAL,
     'Race-end outro -> EventSync -> [S] gate dd3896fb -> [NCS] SM_10_4 0xe550167b -> select f7abd0b5 -> [CS] Init. The '
     'same Out also ends the race (ForceRaceFinish) and streams SM_10_4 in; SM_10_4_INTRO streams in [Server] only after '
     'SM_10_4 OnStreamedIn. If 10.4 was not pre-streamed, holding cannot help and would delay the race end by 10 s: '
     'observe only, hold opt-in after the live measurement.'),
    ('13.41', 'ea240523-7973-41a8-a760-78d8ee0da69e', '9274384f-86a1-48a2-ab5a-8e342f2ec494',
     '9860cd34-0008-4da7-956b-1a0a1c0e2c5c', 'SM_13_41_NIS_SWORDFISH', INIT, HOLD | CHAL,
     'Race-end outro -> EventSync -> [NCS] SM_13_41 0x1d93d007 -> [C] Init (sequence faaea948 Start). Load [Server] at '
     'FINALRACEINTRO OnStreamedIn (race start, long lead).'),
)

EXCLUDED = (
    ('3.52', 'd92d87bd-af0a-4ee7-ad4a-1ea69c416d31', '1d4d224c-f0a4-4359-8b09-151bc83c5a5f', 'SM_3_52_FENCE', 0x1A8BE1AD,
     'Not the Init-drop: 0x1A8BE1AD is handled by E115E0 itself (bundle check, OnLoaded C8DFC762, no +28). FENCE is '
     'streamed in at the INTRO tag (9fbd5868), long before. 1d4d224c is the custody sync: with Fix A (vegas_qte_milestones, '
     'ANY_HUMAN) the server fires it once, a held report released later would be swallowed, so holding can never deliver '
     'a post-load Out; it would only delay the pull for the slower human.'),
    ('10.31', '3e2c57e0-ed14-47e3-b63a-805c8b53ec28', '01367bb5-a886-4320-82a4-e6eb176e7aa4', 'SM_10_4_M10_HELI',
     0x1A8BE1AD, 'Same native wait (0x1A8BE1AD -> OnLoaded -> [C] Init by the sublevel itself, i.e. after its own load).'),
    ('13.41', 'ea240523-7973-41a8-a760-78d8ee0da69e', '3cef0fb7-543a-49d2-be3f-25d26c0ca02b', 'SM_13_41_NIS_SWORDFISH',
     END_C57A, 'Challenge OnTransition -> EventSync -> [NC] 0xc57a08b7 = scene END (sequence Stop, cinebots End). The same '
     'Out drives the stage-end transition (UIGraph, RaceInfo Deactivate, streaming focus). Without an instance there is no '
     'scene to end; holding would only delay the transition for everybody.'),
)


def rows(include=None):
    """Rows as dicts with uuid objects; include = iterable of challenge names (None = all)."""
    out = []
    for name, chal, sync, sub, bundle, event, flags, why in ROWS:
        if include is not None and name not in include: continue
        out.append(dict(name=name, challenge=uuid.UUID(chal), sync=uuid.UUID(sync), sub=uuid.UUID(sub), bundle=bundle,
                        event=event, flags=flags, why=why))
    return out


def atlas_pairs(atlas):
    """(debug, challenge GUID, EventSync GUID, sublevel, event) of every atlas scene_init entry."""
    return sorted((c['debug'], c['guid'], s[0], s[1], int(s[2], 16)) for c in atlas['challenges']
                  for s in c['findings']['sync']['scene_init'])


def coverage(atlas):
    """Every atlas scene_init entry must be a row or an exclusion (raises otherwise). Returns (rows, excluded)."""
    have = {(r[1], r[2], r[4], r[5]) for r in ROWS} | {(e[1], e[2], e[3], e[4]) for e in EXCLUDED}
    missing = [p for p in atlas_pairs(atlas) if (p[1], p[2], p[3], p[4]) not in have]
    if missing: raise ValueError('atlas scene_init without a decision: %r' % missing)
    return len(ROWS), len(EXCLUDED)
