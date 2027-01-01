"""Read-only live counters for the INSTALLED 0.7.15-EXPERIMENT package (Claude 18.11.2026, topic H). Never writes.

The RAM helpers of tonight (gridalias, jackparent, takeover151, scenegate) refuse this build on purpose (they expect
the native slots). This reader only opens read handles (coop_diagnostics.Reader) and finds every section by name in
the EXE on disk, so it needs no hard-coded addresses:
  per client: switch flags (letters actually off in THERUN_FIX_OFF), per wrapper fix/off counters (.expswd),
              F1 .gridals (hero/swap/keep/human/near_start/role), T .gridtrs (matched/redirect/far/no_own),
              U .tkgates (matched/passed/deferred + camera), J .jkpard (pawn_found/redirected/declined),
              K .scamd (begins/skipped/role/handover)
              E .stgendd (mode/quit_skipped/fe_skipped/quit_native/fe_native)          (task I)
              G .rs151d (track: calls/redirect/s7_guest/own_swallow/own_native/host_wait/static/track_far/outzone/
                         no_own/latch, lanes: teleports/kept/last_rank, role)        (task I)
              25.11. rebuild: B .hlgates (hilltop matched/passed/deferred), Z .slhldd (per row reports/held/released/
              init_lost), Y .v352md (fallbacks/armed/reshown/gave_up), W .tkgtas (calls/wrong_chal, per row
              matched/passed/deferred summed), X .trksls (matched/redirect/not_host/releases); M has only its
              wrapper counters
              review fixes 25.11.: Z per row stale (held entity unreadable/changed before the send) and sub_out
              (StreamOut cleared the stored sublevel), Y stale (mesh/spawner memory unreadable on retry) and replaced
              (newer fallback Show replaced the pending mesh), X rearms (new intro run after >= 8 s, host car grabbed
              again)
  server:     switch flags, H and V counters (.expsvd), milestone gate .racestat (fired/duplicates/fallback),
              H stub .heliod (native_114 = 11.4 native outro, group = .sctele in every other race),
              25.11.: I .ipld (switched/wrong_chal/no_ctx), N .wrpd (skipped/native), O .exalltd (per row armed/ejected)
              26.11.: C .csgd (mode/calls/native/waiting/released/no_sender/single/too_many/epochs/mask/humans, hits
              per row 1.3 3.53 11.C 12.C), L .teamfst (forced = 1.2/11.4 ended for all, native = passed on to
              .racefin), racefin .racefst (the shipped 1.51 .racefin, always on: forced/native; 26.11. renamed from R,
              which is the switch letter of the 13.41 rival leash)
              26.11. early: code 1 .cpfind (checkpoint team finish: forced = ForceEndRace, native = passed on to the L
              wrapper, inherited = time bank taken from a teammate, bank_native = own bank kept)
              26.11. day: code 4 .csdld (deadline for C: calls = GameMode::update frames, armed, stale, timeout,
              gated, elapsed_ms, busy, deadline_ms), code 5 .cvstat (convoy start slots: selections, matrix per
              human ordinal 0..3, fallback, reserved); client code 2 .ac26td (own_skips = foreign record skipped,
              no_own = Codex' .cooptmr), code 3 .btlrgd (dropped = START of the running rival, passed, calls)
              27.11. (section 15): client code 7 .t41cud (13.41 catch-up per player: phases/out/in/teleports/aborts/
              skips/retries/clamps/lead/..., own switch routine: switch_ready, switch_off = codes 7/9 off), server C
              garage .csgcd (garage cars hold: held/all_in/merged/fired/late/lost/drop_*/unknown/native_roster/
              pending/foreign/stale/not_row, visits). Both sections are optional: a build without them (the superseded
              41745363 / 7ff97db8) is read as before, without these rows.
              27.11. abends (section 16): client code 6 .gunlkd (garage unlock in the client: calls/checks/passes/unlocked/
              last_written/offline/not_ready/same/disabled/bad_type/bad_flags/bad_index, own switch routine:
              switch_ready, switch_off = code 6 off). Optional as well (missing in 8e4fd973 and older).
              29.11. (VERDRAHTUNG-2026-11-29.md, all optional, missing in f9c78023/e3e77294 and older):
              client code 6 menu link: the row '6' also carries m_sw_on/m_sw_off/m_passes/m_unlocked/m_fe_calls/
              m_nolevel_calls/m_first_state/m_first_level (spare .gunlkd bytes +100..+11F, only when the EXE has .gunlkm);
              client code 8 .qteshmd (QTE mirror over the game's page: calls/state/reason/open_tries/recv_copies/
              send_copies/busy/torn/last_error, own switch routine: switch_ready, switch_off = code 8 off);
              server code 0 .v352td (3.52 traffic hold: t_calls/t_armed/calls/other/single/no_sender/too_many/sw_*/
              tsw_*, per row 'end' 98c1af74 and 'tag' 87b1506a: state/held/waiting/released/timeouts/lost/late/dup/
              revisit/stale/native/elapsed/humans, own switch routine: switch_ready, switch_off = code 0 off).
              29.11. late (GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md, optional, missing in 458ebe3c and older):
              server code F .garsrvd (garage car keys from the window's page: calls/overrides/debug/helper/no_page/
              bad_offset/no_slot/ai/not_set/invalid/torn/last_slot/last_key/last_site/report_calls/reported/site_s1..s3/
              state/reason/open_tries/last_error/existed, own switch routine: switch_ready, switch_off = code F off).
              02.12. late (VERDRAHTUNG-2026-12-02.md, all optional, missing in 0c394aa6 / 498961ae-era builds without them):
              server code D .lankicd (crash guard of the 60 s ready timeout: entered = 60 s block reached with D on,
              native = Blaze session (native kick), skipped = kick loop skipped, last_vt = last foreign session VT
              (0x25b6bc8 = LAN null session), session = 'lan-null'/'other'/'', c_calls/c_native/c_skipped = second
              caller 13F2305, sw_on/sw_off = loop wrapper passes (sw_off > 0: block reached with D off = native crash
              path), own switch routine: switch_ready, switch_off = code D off); S1 .h151s1d inside the row '5' as
              '5'.hero151 (calls/off/matched/hero/other/observed/occupied/no_story/last_slot/last_ordinal, mode;
              S1 follows code 5, so no own switch state), with '5'.hero151.host_first = the counters of the shipped
              host_first_human (.storyst: calls/host_hits/native): host_hits > 0 = THERUN_HOST_NAME found the host.
              client 'intro' = the shipped intro_catchup data block .handbkd+200 (build_handback_package.INTRO_DATA):
              state (1 = scene/pause phase running), frozen, saw_sequence, saw_pause, mode, scenes, teleports,
              behind_teleports, skip_not_moved/skip_near/skip_ahead, retry_armed (snapback check waiting), retry_guard,
              snap_retries; layout_ok = the five constants of intro_catchup_adapter.data_init are where expected (else
              the block is not read). Aborts of code 7 like run 1 in 13.41 (TUNNEL-1341-ZUGSZENE-2026-12-02.md: TP0 =
              intro_catchup teleported after the phase began) are visible directly as 'intro.teleports' rising.
              05.12. (MISSION-1341-ZUG-SIEG-2026-12-05.md, optional): client row '7blk' = code 7 Part 6 (block_row: no
              intro_catchup catch-up at the end of One Last Shot; blocks +1 there, intro.teleports unchanged).
              03.12. (JACK-REBIND-VERDRAHTUNG-2026-12-03.md, optional, missing in 4a1c4a6f and older): client row
              'rebind' = .jkrbd of jack_mesh_rebind_adapter (Jack's mesh re-bound when a scene enables it; no code of its
              own, it follows Y: its switch state is 'Y' in switch.off). enables = Enable of a hero mesh (VT 2480458),
              gated = not a connected LAN story challenge, not_latched = no Show yet, alive / missing = the mesh target
              lived / was dead or none at that Enable (the probe for the 13.41 end scene NYSam), rebound/rebound_ok/
              changed = re-binds (MODE 1/3 only; the build ships MODE 0 = count only), sw_on/sw_off = Y wrapper passes,
              last_state = 1 alive / 2 missing at the LAST latched Enable (0 none yet), last_mesh/last_before/last_after
              as hex (pointers: only equal / different / zero carry information).
              05.12. (client_pair_0512, optional, missing in 5ae8b683 and older): client rows from .p0512d
              'jkshow' (JACK-SICHTBAR-2026-12-05.md, follows Y): mode (3), calls, story, shown / would_show (show rule),
              kept / would_keep (drivers rule), hidden, last_shown/last_figure/last_hidden (hex), sw_on/sw_off (Y wrapper);
              'qsel' (QUIT-SELECT-2026-12-05.md, no letter): mode_quit, mode_select, quit_redirected (Pause -> Quit went
              the single-player way), quit_native, select_local (Select = own road reset), select_native;
              'scswap' (S1-NEU-2026-12-05.md, follows A): mode (1), calls, seen, matched, swap7, swap2, observed, no_own,
              no_partner, from_cache, from_scan, stale, not_human2, human7, same, cache7/cache2/last_hero/last_bg (hex),
              sw_on/sw_off (A wrapper). Server S1-neu: '5'.hero151 as before plus skipped; last_slot 1 = host on #2.
              05.12. night: 'pcguard' (ABSTURZ-GAST-151-2026-12-05.md, no letter, only in pairs built after a813952c):
              mode (1), checked (children of the parenting camera loop passed through the guard), skipped (children
              without pose buffers, each one the guest crash of 05.12.), pose_invalid (pose flagged invalid, counted
              only), last_anim/last_comp (hex); loop_mode (1), loops_skipped (camera loop passes skipped in LAN,
              many per second during a parented scene), loops_native, last_entity (hex). An older pair shows no row.
              06.12.: 'cpmusic' (CHECKPOINT-MUSIK-2026-12-06.md, no letter, only in pairs built after 3998cb1e):
              timed-race music filter at 5D7127. mode (1 filter, 2 observe, 0 native), seen (stage events in a
              connected LAN client), passed (reached the song), dropped (same or lower stage: another player at a
              checkpoint already passed; in mode 2 counted, not dropped), native (stage events in single player / not
              connected), stage (1..4 last played), resume (1 = a death state allows the same stage once), deaths,
              entities (new music SoundEntity = fresh state), last_entity/last_passed/last_dropped (hex; the last two
              are stage event ids). An older pair shows no row.
              08.12.: 'scairelay' (SZENEN-KI-FUER-ALLE-2026-12-08.md, follows A, only in pairs built after 08.12.):
              scene AI relay at the VI slots 247E9C4/247E9D4. mode (0x3B), calls, on_seen/off_seen (NIS on/off events),
              ai_on/ai_off (own car handed to the AI / taken back), skip_hero (F1 host), skip_scene (own car is a scene
              car), skip_ai (native AI already on), skip_ext, not_lan, no_row, no_car, kind_off, disabled, stale, repeat,
              gone, dtor_rel/dtor_seen, observed, ghost_on, role (2 HOST, 1 other), last_row/last_slot, owner_e/
              owner_ent/owner_chal/ghost_v/cur_ent (hex), sw_on/sw_off and dsw_on/dsw_off (passes of its two A
              wrappers). An older pair shows no row.
Prints one JSON line whenever a value changes. Usage (after a local 2-client start with the experiment installed):
  python -I experiment_live_stats.py --session <outputs/local-checkpoint-...> [--seconds 1800]
"""
import argparse
import json
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import experiment_switches as x
import fix_switches as fs
from pe_image_readonly import PE32

CLIENT_LETTERS = [h[0] for h in x.CLIENT_HOOKS]
SERVER_LETTERS = [h[0] for h in x.SERVER_HOOKS]
CLIENT_SECTIONS = ('.expswd', '.gridals', '.gridtrs', '.tkgates', '.jkpard', '.scamd', '.stgendd', '.rs151d',
                   '.hlgates', '.slhldd', '.v352md', '.tkgtas', '.trksls', '.ac26td', '.btlrgd',
                   '.t41cud',                                     # 27.11.: code 7 (optional)
                   '.gunlkd',                                     # 27.11. abends: code 6 (optional)
                   '.gunlkm',                                     # 29.11.: code 6 menu link (optional, presence only)
                   '.qteshmd',                                    # 29.11.: code 8 (optional)
                   '.handbkd',                                    # 02.12.: intro_catchup block at +200 (optional)
                   '.jkrbd',                                      # 03.12.: Jack mesh rebind under Y (optional)
                   '.p0512d')                                     # 05.12.: shared pair Jack show / Quit-Select / swap (optional)
SERVER_SECTIONS = ('.expsvd', '.racesta', '.heliod', '.ipld', '.wrpd', '.exalltd', '.csgd', '.teamfst', '.racefst', '.cpfind',
                   '.csdld', '.cvstat',                           # 26.11. day: codes 4 and 5
                   '.csgcd',                                      # 27.11.: garage cars hold, follows C (optional)
                   '.v352td',                                     # 29.11.: code 0 (optional)
                   '.garsrvd',                                    # 29.11. late: code F (optional)
                   '.h151s1d', '.lankicd',                        # 02.12. late: S1 (follows 5) and code D (optional)
                   '.storyst')                                    # 02.12. late: host_first_human counters for S1 (optional)
# missing in the superseded 41745363 / 7ff97db8 (.gunlkd: 8e4fd973; .gunlkm/.qteshmd/.v352td: f9c78023 / e3e77294;
# .garsrvd: 458ebe3c; .h151s1d/.lankicd: 0c394aa6; .jkrbd: 4a1c4a6f; .p0512d: 5ae8b683)
OPTIONAL_SECTIONS = ('.t41cud', '.csgcd', '.gunlkd', '.gunlkm', '.qteshmd', '.v352td', '.garsrvd', '.handbkd', '.h151s1d', '.lankicd',
                     '.storyst', '.jkrbd', '.p0512d')
INTRO_DATA = 0x200                                                # build_handback_package.INTRO_DATA (checked in the test)


def sections(source, wanted):
    """source = EXE path or image bytes -> {section name: VA}."""
    pe = PE32(source if isinstance(source, (bytes, bytearray)) else Path(source).read_bytes())
    found = {s['name']: pe.base + s['rva'] for s in pe.sections}
    missing = [n for n in wanted if n not in found and n not in OPTIONAL_SECTIONS]
    if missing: raise SystemExit('not the experiment build (missing %s)' % ', '.join(missing))
    return {n: found[n] for n in wanted if n in found}


def letters_off(flags, bits):
    return ''.join(k for k, b in bits.items() if flags & b)


def switch_row(raw, letters, bits):
    counters = struct.unpack('<%dI' % (2 * len(letters)), raw[:8 * len(letters)])
    flags, ready = struct.unpack_from('<II', raw, fs.FLAGS)
    return dict(ready=ready, off=letters_off(flags, bits) if ready else None,
                wrappers=['%s:%d/%d' % (letters[i], counters[2 * i], counters[2 * i + 1]) for i in range(len(letters))])


def client_row(read, at):
    sw = switch_row(read(at['.expswd'], x.DATA_SIZE), CLIENT_LETTERS, fs.EXPERIMENT_CLIENT_BITS)
    f = struct.unpack('<26I', read(at['.gridals'], 0x68))
    t = struct.unpack('<37I', read(at['.gridtrs'], 0x94))     # 08.12.: t_hero_151 fields +58..+90 (0 on older builds)
    u = struct.unpack('<20I', read(at['.tkgates'], 0x50))
    j = struct.unpack('<14I', read(at['.jkpard'], 0x38))
    k = struct.unpack('<9I', read(at['.scamd'], 0x24))
    e = struct.unpack('<5I', read(at['.stgendd'], 0x14))
    g = read(at['.rs151d'], 0x110); gd = lambda off: struct.unpack_from('<I', g, off)[0]
    return dict(switch=sw,
                A=dict(hero=f[1], swap=f[2], keep=f[3], human=f[9], near_start=f[22], role=f[7], calls=f[6], stale=f[25]),
                T=dict(matched=t[2], redirect=t[3], far=t[4], no_own=t[5], unlatch=t[10], origin_drop=t[22], unlatch_gap=t[23],
                       state=t[28], releases=t[33], timeout=t[34], swallowed=t[35], gap_held=t[36]),
                U=dict(matched=u[2], passed=u[3], deferred=u[4], no_car=u[5], cam_matched=u[16], cam_passed=u[17], cam_deferred=u[18]),
                J=dict(child_queries=j[4], pv_queries=j[5], pawn_found=j[7], redirected=j[9], declined=j[10]),
                K=dict(begins=k[1], role=k[2], skipped=k[4], match_not_guest=k[6], handover=k[7]),
                E=dict(mode=e[0], quit_skipped=e[1], fe_skipped=e[2], quit_native=e[3], fe_native=e[4]),
                G=dict(track_mode=gd(0), calls=gd(4), redirect=gd(8), s7_guest=gd(0xC), own_swallow=gd(0x10),
                       own_native=gd(0x14), host_wait=gd(0x18), role=gd(0x1C), latch=hex(gd(0x24)), static=gd(0x2C),
                       track_far=gd(0x44), outzone=gd(0x6C), no_own=gd(0x84), lane_mode=gd(0x100), teleports=gd(0x104),
                       kept=gd(0x108), last_rank=gd(0x10C), releases=gd(0x94), trail=gd(0x98), regrab=gd(0x9C),
                       unlatch=gd(0xA0)),
                **new_client_rows(read, at))


def _train106_flags(raw):
    """Last 10.6 hold, R6 layout only. Compare cached references without following or logging them.
    same_mission_ref compares the two captured references, not the current mission or live scene readiness.
    Event ticks include equality (same millisecond, order unknown). None means no usable evidence.
    """
    import scene_load_hold_adapter as z
    if len(raw) != z.ROWS_OFF + z.ROW_SIZE * z.MAX_ROWS:
        return None
    get = lambda offset: struct.unpack_from('<I', raw, offset)[0]
    off = z.row_offset(3)
    field = lambda key: get(off + key)
    if (get(z.NROWS) != 6 or get(z.HOLD_LIMIT) != z.HOLD_MS or get(z.DROP_LIMIT) != z.DROP_MS
            or get(z.MODE) & ~(z.HOLD | z.OPTIN) or field(z.R_TRAIN_RETRY) != 1 or not field(z.R_HELD)):
        return None
    trains = z.table.rows(['10.6'])
    if len(trains) != 1:
        return None
    train = trains[0]
    if (field(z.R_FLAGS) != train['flags'] or field(z.R_EVENT) != train['event']
            or raw[off:off + z.R_FLAGS] != b''.join(train[k].bytes_le for k in ('sync', 'sub', 'challenge'))):
        return None

    pending = bool(field(z.R_PENDING_E))
    captured = bool(field(z.R_SUB_E))
    owner = field(z.R_PENDING_CHAL)
    capture = field(z.R_SUB_CHAL) if captured else 0
    start = field(z.R_PENDING_TICK)
    since = lambda stamp: (field(stamp) - start) & 0xFFFFFFFF  # GetTickCount wraps
    released = since(z.R_T_RELEASE)
    known_release = not pending and (field(z.R_REL_LOADED) or field(z.R_REL_TIMEOUT)) and released < 0x80000000
    # INIT_AFTER_HOLD counts only events while pending. A later Init can arrive after release.
    init = since(z.R_T_INIT) < 0x80000000 if field(z.R_INIT_COUNT) else None
    return dict(pending=pending, captured=captured, hold_bound=bool(owner), capture_bound=bool(capture),
                same_mission_ref=owner == capture if owner and capture else None,
                streamed_tick_since_hold=since(z.R_T_STREAMED) < 0x80000000 if field(z.R_STREAMED) else None,
                instance_tick_since_hold=since(z.R_T_INSTANCE) < 0x80000000 if field(z.R_INSTANCED) else None,
                init_while_pending=bool(field(z.R_INIT_AFTER_HOLD)), init_tick_since_hold=init,
                last_init_had_instance=bool(field(z.R_INIT_STATE) & 1) if init else None,
                release_at_or_after_limit=released >= z.HOLD_MS if known_release else None)


def new_client_rows(read, at):
    """25.11. rebuild letters (offsets from the candidate modules)."""
    import hill151_gate_adapter as hill, scene_load_hold_adapter as slh, takeover_gate_table as tgt
    import takeover_gate_table_adapter as tga, track_slots_adapter as ts, track_slots_release_adapter as tsr
    b = struct.unpack('<10I', read(at['.hlgates'], 0x28))
    z = read(at['.slhldd'], slh.ROWS_OFF + slh.ROW_SIZE * slh.MAX_ROWS); zd = lambda off: struct.unpack_from('<I', z, off)[0]
    rows = [dict(reports=zd(o + slh.R_REPORTS), held=zd(o + slh.R_HELD), loaded=zd(o + slh.R_REL_LOADED),
                 timeout=zd(o + slh.R_REL_TIMEOUT), dropped=zd(o + slh.R_DROPPED), init_lost=zd(o + slh.R_INIT_LOST),
                 stale=zd(o + slh.R_STALE), sub_out=zd(o + slh.R_SUB_OUT))
            for o in (slh.row_offset(i) for i in range(min(zd(slh.NROWS), slh.MAX_ROWS)))]
    scene = dict(mode=zd(slh.MODE), frames=zd(slh.FRAMES), wrong_chal=zd(slh.WRONG_CHAL), rows=rows)
    train = _train106_flags(z)
    if train is not None:
        scene['train106'] = train
    import vegas352_rest_mesh_adapter as mesh
    y = read(at['.v352md'], mesh.DATA_SIZE); yd = lambda off: struct.unpack_from('<I', y, off)[0]
    n_w = len([r for r in tgt.ROWS if r[0] != '1.51'])
    w = read(at['.tkgtas'], tga.ROW_STATS + 12 * n_w); wd = lambda off: struct.unpack_from('<I', w, off)[0]
    per = [struct.unpack_from('<3I', w, tga.ROW_STATS + 12 * i) for i in range(n_w)]
    xs = read(at['.trksls'], tsr.STATS_SIZE); xd = lambda off: struct.unpack_from('<I', xs, off)[0]   # 08.12.: + release follow
    return dict(B=dict(mode=b[0], calls=b[1], matched=b[2], passed=b[3], deferred=b[4], no_car=b[5],
                       pb_matched=b[6], pb_passed=b[7], pb_deferred=b[8], pb_fallback=b[9]),
                Z=scene,
                Y=dict(mode=yd(mesh.MODE), shows=yd(mesh.SHOWS), fallbacks=yd(mesh.FALLBACKS), armed=yd(mesh.ARMED),
                       reshown=yd(mesh.RESHOWN), gave_up=yd(mesh.GAVE_UP), dropped=yd(mesh.DROPPED), stale=yd(mesh.STALE),
                       replaced=yd(mesh.REPLACED)),
                W=dict(mode=wd(tga.MODE), calls=wd(tga.CALLS), no_car=wd(tga.NO_CAR), wrong_chal=wd(tga.WRONG_CHAL),
                       matched=sum(r[0] for r in per), passed=sum(r[1] for r in per), deferred=sum(r[2] for r in per)),
                X=dict(mode=xd(ts.MODE), calls=xd(ts.CALLS), matched=xd(ts.MATCHED), redirect=xd(ts.REDIRECT),
                       swallowed=xd(ts.SWALLOWED), not_host=xd(ts.NOT_HOST), releases=xd(ts.RELEASES), rearms=xd(ts.REARMS),
                       rel_matched=xd(tsr.REL_MATCHED), rel_followed=xd(tsr.REL_FOLLOWED), rel_already=xd(tsr.REL_ALREADY),
                       rel_skipped=xd(tsr.REL_SKIPPED), rel_would=xd(tsr.REL_WOULD)),
                **digit_client_rows(read, at))


def digit_client_rows(read, at):
    """26.11. day: client codes 2 (.cooptmr own record) and 3 (Eliminator START filter)."""
    import altcode26_cooptmr_own_record as ac26, altcode26b_battle_rival_guard as rg
    t = read(at['.ac26td'], ac26.STATS_SIZE); b = read(at['.btlrgd'], rg.STATS_SIZE)
    td = lambda off: struct.unpack_from('<I', t, off)[0]; bd = lambda off: struct.unpack_from('<I', b, off)[0]
    import checkpoint_tryagain_fix as cpt   # 08.12. night: try-again getter counters at .ac26td+10
    c = read(at['.ac26td'] + cpt.HOST_STATS_OFFSET, cpt.STATS_SIZE); cd = lambda off: struct.unpack_from('<I', c, off)[0]
    return {'2': dict(own_skips=td(ac26.OWN_SKIPS), no_own=td(ac26.NO_OWN),
                      try_presumed=cd(cpt.PRESUMED), try_had_data=cd(cpt.HAD_DATA), try_native=cd(cpt.NATIVE)),
            '3': dict(dropped=bd(rg.DROPPED), passed=bd(rg.PASSED), calls=bd(rg.CALLS)), **tunnel_row(read, at), **ols_row(read, at), **pause41_row(read, at), **block_row(read, at),
            **garage_unlock_row(read, at), **qte_shm_row(read, at), **intro_row(read, at), **jack_rebind_row(read, at),
            **pair0512_rows(read, at)}


def pair0512_rows(read, at):
    """05.12.: the shared pair .p0512d (client_pair_0512): 'jkshow' (Jack visible in scenes, follows Y: sw_on/sw_off are
    the passes of its Y wrapper), 'qsel' (Quit MP / Select, no letter: mode_quit/mode_select are the switch) and 'scswap'
    (1.51 scene swap #7<->#2, follows A: sw_on/sw_off of its A wrapper), 05.12. night 'pcguard' (parenting child guard,
    no letter; missing in a pair without it, i.e. mode 0 and no counts), 06.12. 'cpmusic' (checkpoint music filter, no
    letter; missing the same way in 3998cb1e and older), 08.12. 'scairelay' (scene AI relay, follows A: sw_on/sw_off and
    dsw_on/dsw_off of its two A wrappers; missing the same way in older pairs). Pointers and event ids as hex (only
    equal / different / zero)."""
    if '.p0512d' not in at: return {}
    import client_pair_0512 as p5
    d = p5.decode(read(at['.p0512d'], p5.DATA_SIZE))
    for key in ('last_shown', 'last_figure', 'last_hidden'): d['jkshow'][key] = hex(d['jkshow'][key])
    for key in ('cache7', 'cache2', 'last_hero', 'last_bg'): d['scswap'][key] = hex(d['scswap'][key])
    pg = d.get('pcguard')
    if pg is not None and not any(pg.values()): del d['pcguard']        # a813952c and older: no guard in the pair
    elif pg is not None:
        for key in ('last_anim', 'last_comp', 'last_entity'): pg[key] = hex(pg[key])
    cm = d.get('cpmusic')
    if cm is not None and not any(cm.values()): del d['cpmusic']        # 3998cb1e and older: no music filter in the pair
    elif cm is not None:
        for key in ('last_entity', 'last_passed', 'last_dropped'): cm[key] = hex(cm[key])
    sa = d.get('scairelay')
    if sa is not None and not any(sa.values()): del d['scairelay']      # pairs before 08.12.: no relay in the pair
    elif sa is not None:
        for key in ('owner_e', 'owner_ent', 'owner_chal', 'ghost_v', 'cur_ent'): sa[key] = hex(sa[key])
        sa['mode'] = hex(sa['mode'])
    return d


def jack_rebind_row(read, at):
    """03.12.: Jack mesh rebind (jack_mesh_rebind_adapter, .jkrbd). No code of its own: it follows Y (switch.off of the
    .expsw routine), so the row has no switch state; sw_on/sw_off are the passes of its Y wrapper."""
    if '.jkrbd' not in at: return {}
    import jack_mesh_rebind_adapter as jr
    d = jr.decode(read(at['.jkrbd'], jr.DATA_SIZE))
    d['last_state'] = 0 if not d['last_mesh'] else 2 if not d['last_before'] else 1     # at the last latched Enable
    for key in ('last_mesh', 'last_before', 'last_after'): d[key] = hex(d[key])
    return {'rebind': d}


def intro_row(read, at):
    """02.12.: the shipped intro_catchup (.handbkd+200, not switchable). Ticks, slots and the scene/retry times are left
    out (they change every frame); the constants decide whether the block is the expected one."""
    if '.handbkd' not in at: return {}
    import intro_catchup_adapter as ic
    raw = read(at['.handbkd'] + INTRO_DATA, ic.DATA_SIZE)
    u = lambda off: struct.unpack_from('<I', raw, off)[0]
    if raw[ic.CONST:ic.CONST + 20] != ic.data_init()[ic.CONST:ic.CONST + 20]:
        return {'intro': dict(layout_ok=0)}
    return {'intro': dict(layout_ok=1, state=u(ic.STATE), frozen=u(ic.FROZEN), saw_sequence=u(ic.SAW_SEQ),
                          saw_pause=u(ic.SAW_PAUSE), mode=u(ic.MODE), scenes=u(ic.SCENES), teleports=u(ic.TELEPORTS),
                          behind_teleports=u(ic.BEHIND_TP), skip_not_moved=u(ic.SKIP_MOVED), skip_near=u(ic.SKIP_NEAR),
                          skip_ahead=u(ic.SKIP_AHEAD), retry_armed=u(ic.RETRY_ARMED), retry_guard=u(ic.RETRY_GUARD),
                          snap_retries=u(ic.SNAP_RETRIES), skip_151=u(ic.SKIP_151))}       # 06.12.: 0 on older builds


def ols_row(read, at):
    """03.12.: code 7 Part 5 'One Last Shot' (.t41cud+600..+6FF). mode 2 = count only (preset), 1 = on, 0 = off.
    Clients built before Part 5 (.t41cud 0x600) have no layout there: layout_ok 0."""
    if '.t41cud' not in at: return {}
    import tunnel1341_catchup_adapter as tc
    try: raw = read(at['.t41cud'], tc.DATA_SIZE)
    except Exception: return {'7ols': dict(layout_ok=0)}
    if not tc.ols_layout_ok(raw): return {'7ols': dict(layout_ok=0)}
    d = tc.decode_ols(raw)
    for k in ('along', 'entry_gap', 'lead_loc', 'entry_d', 'speed'):
        if k in d: d[k] = round(d[k], 1)
    return {'7ols': dict(layout_ok=1, **d)}


def block_row(read, at):
    """05.12. (MISSION-1341-ZUG-SIEG-2026-12-05.md): code 7 Part 6 (.t41cud+700..+73F), no intro_catchup catch-up at the
    end of One Last Shot. mode 1 = on (preset), 0 = off; edges = OLS-like hide ends, blocks = intro_catchup's scene ended
    without a teleport, far / idle = not blocked (nobody near the NIS locator / intro_catchup not in a scene), best = m
    from the locator to the nearest human at the last end, dur = its hide (ms), ic_tp = intro.teleports when it blocked.
    Clients built before Part 6 (5ae8b683 and older): layout_ok 0."""
    if '.t41cud' not in at: return {}
    import tunnel1341_catchup_adapter as tc
    try: raw = read(at['.t41cud'], tc.DATA_SIZE)
    except Exception: return {'7blk': dict(layout_ok=0)}
    if not tc.block_layout_ok(raw): return {'7blk': dict(layout_ok=0)}
    d = tc.decode_block(raw)
    if d['best'] is not None: d['best'] = round(d['best'], 1)
    return {'7blk': dict(layout_ok=1, **d)}


def pause41_row(read, at):
    """08.12. night (PAUSE-NACHHOLEN-1341-2026-12-08.md): code 7 part 7, .t41cud+740 stale = intro_catchup snapback checks
    voided because the pause menu was open while they were armed. Clients without part 7 (no 'T41G' at +77C): {}."""
    if '.t41cud' not in at: return {}
    import pause1341_guard_adapter as p41
    try: raw = read(at['.t41cud'], p41.DATA_SIZE)
    except Exception: return {}
    return {'7pg': p41.decode(raw)} if p41.layout_ok(raw) else {}


def tunnel_row(read, at):
    """27.11.: code 7 (tunnel1341_catchup_adapter, .t41cud). Its own switch routine: switch_off = codes 7/9 off."""
    if '.t41cud' not in at: return {}
    import tunnel1341_catchup_adapter as tc
    raw = read(at['.t41cud'], tc.DATA_SIZE)
    d = tc.decode(raw); flags = d.pop('flags')
    ready = struct.unpack_from('<I', raw, fs.READY)[0]
    d['lead'] = struct.unpack_from('<i', raw, tc.LEAD)[0]          # -1 = no leader
    d['own_idx'] = struct.unpack_from('<i', raw, tc.OWN_IDX)[0]
    d.update(forced=raw[tc.FORCED], req=raw[tc.REQ], speed=round(struct.unpack_from('<f', raw, tc.SPEED)[0], 2),
             switch_ready=ready, switch_off=letters_off(flags, fs.EXPERIMENT_CLIENT_OWN_BITS) if ready else None)
    return {'7': d}


def garage_unlock_row(read, at):
    """27.11. abends: code 6 (garage_unlock_native_adapter, .gunlkd). Its own switch routine: switch_off = code 6 off."""
    if '.gunlkd' not in at: return {}
    import garage_unlock_native_adapter as gu
    raw = read(at['.gunlkd'], gu.DATA_SIZE)
    d = gu.decode(raw); flags, ready = d.pop('flags'), d.pop('ready')
    d.update(last_array=hex(d['last_array']), switch_ready=ready,
             switch_off=letters_off(flags, fs.EXPERIMENT_CLIENT_GARAGE_BITS) if ready else None)
    if '.gunlkm' in at:                                          # 29.11.: menu link E6073A (counters in spare .gunlkd bytes)
        import garage_unlock_menu_adapter as gm
        d.update(gm.decode(raw))
    return {'6': d}


def qte_shm_row(read, at):
    """29.11.: code 8 (qte_shm_adapter, .qteshmd). Its own switch routine: switch_off = code 8 off."""
    if '.qteshmd' not in at: return {}
    import qte_shm_adapter as qs
    d = qs.decode(read(at['.qteshmd'], qs.DATA_SIZE)); flags, ready = d.pop('flags'), d.pop('ready')
    d.update(switch_ready=ready, switch_off=letters_off(flags, x.QTE_SHM_BITS) if ready else None)
    return {'8': d}


def server_row(read, at):
    sw = switch_row(read(at['.expsvd'], x.DATA_SIZE), SERVER_LETTERS, fs.EXPERIMENT_SERVER_BITS)
    v = struct.unpack('<8I', read(at['.racesta'], 32))
    h = struct.unpack('<2I', read(at['.heliod'], 8))                 # H stub: 11.4 native / other races .sctele
    return dict(switch=sw, racemile=dict(calls=v[0], native=v[1], fired=v[3], duplicates=v[4], fallback=v[5], retries=v[6]),
                H=dict(native_114=h[0], group=h[1]), **new_server_rows(read, at))


def new_server_rows(read, at):
    """25.11. rebuild: I (belongs to W), N, O."""
    import exit_all_table_adapter as exa
    i = struct.unpack('<5I', read(at['.ipld'], 0x14))
    n = struct.unpack('<4I', read(at['.wrpd'], 0x10))
    o = read(at['.exalltd'], exa.ROWS_OFF + exa.ROW_SIZE * len(exa.ROWS)); od = lambda off: struct.unpack_from('<I', o, off)[0]
    rows = [dict(armed=od(exa.ROWS_OFF + exa.ROW_SIZE * k + exa.R_ARMED), ejected=od(exa.ROWS_OFF + exa.ROW_SIZE * k + exa.R_EJECTED))
            for k in range(len(exa.ROWS))]
    return dict(I=dict(mode=i[0], calls=i[1], switched=i[2], wrong_chal=i[3], no_ctx=i[4]),
                N=dict(mode=n[0], native=n[1], skipped=n[2], wrong_chal=n[3]),
                O=dict(mode=od(exa.MODE), calls=od(exa.CALLS), no_row=od(exa.NO_ROW), no_vehicle=od(exa.NO_VEHICLE), rows=rows),
                **team_rows(read, at))


def team_rows(read, at):
    """26.11.: C (car select for every human), L (team finish 1.2/11.4) and the shipped .racefin (key racefin, 1.51; not the switch letter R)."""
    import carselect_all_humans_gate as csg, race_first_human_finish as rf
    c = read(at['.csgd'], csg.STATS_SIZE); cd = lambda off: struct.unpack_from('<I', c, off)[0]
    ends = lambda raw: dict(forced=struct.unpack_from('<I', raw, rf.FORCED)[0], native=struct.unpack_from('<I', raw, rf.NATIVE)[0])
    return dict(C=dict(mode=cd(csg.MODE), calls=cd(csg.CALLS), native=cd(csg.NATIVE), waiting=cd(csg.WAITING),
                       released=cd(csg.RELEASED), no_sender=cd(csg.NO_SENDER), single=cd(csg.SINGLE), too_many=cd(csg.TOO_MANY),
                       epochs=cd(csg.EPOCHS), mask=cd(csg.MASK), humans=cd(csg.HUMANS),
                       shrink=cd(csg.SHRINK), revisit=cd(csg.REVISIT),            # 26.11. part 2 (REVIEW-2026-11-26-NEUBAU 3)
                       wait_ms=(cd(csg.LAST_TICK) - cd(csg.START_TICK)) & 0xFFFFFFFF if cd(csg.START_TICK) else 0,
                       hits=[cd(csg.HITS + 4 * k) for k in range(len(csg.CHALLENGES))], **garage_row(read, at)),
                L=ends(read(at['.teamfst'], 8)), racefin=ends(read(at['.racefst'], 8)), **checkpoint_row(read, at))


def garage_row(read, at):
    """27.11.: garage cars hold (carselect_garage_cars_hold, .csgcd 0xA0), part of the C row (no own code)."""
    if '.csgcd' not in at: return {}
    import carselect_garage_cars_hold as gh
    g = read(at['.csgcd'], gh.STATS_SIZE); gd = lambda off: struct.unpack_from('<I', g, off)[0]
    names = ('CALLS', 'C_OFF', 'OTHER', 'GARAGE', 'HELD', 'ALL_IN', 'MERGED', 'FIRED', 'LATE', 'LOST', 'UNKNOWN',
             'NATIVE_ROSTER', 'R_CALLS', 'DROP_VISIT', 'DROP_ABORT', 'DROP_CHAL', 'PENDING', 'PHASE_STATE', 'HUMANS',
             'MISSING', 'VISITS', 'FOREIGN', 'STALE', 'NOT_ROW')
    return dict(garage={n.lower(): gd(getattr(gh, n)) for n in names})


def checkpoint_row(read, at):
    """26.11. early: code 1 (checkpoint_coop_finish), the four .cpfind counters."""
    import checkpoint_coop_finish as cpf, race_first_human_finish as rf
    d = read(at['.cpfind'], 0x10); dd = lambda off: struct.unpack_from('<I', d, off)[0]
    return {'1': dict(forced=dd(rf.FORCED), native=dd(rf.NATIVE), inherited=dd(cpf.INHERITED), bank_native=dd(cpf.BANK_NATIVE)),
            **digit_server_rows(read, at)}


def digit_server_rows(read, at):
    """26.11. day: code 4 (.csdld, deadline for C) and code 5 (.cvstat, convoy start slots)."""
    import carselect_deadline_adapter as dl, convoy_spawn_adapter as cv
    d = read(at['.csdld'], dl.STATS_SIZE); dd = lambda off: struct.unpack_from('<I', d, off)[0]
    v = read(at['.cvstat'], x.CONVOY_STATS_SIZE); vd = lambda off: struct.unpack_from('<I', v, off)[0]
    return {'4': dict(calls=dd(dl.CALLS), armed=dd(dl.ARMED), stale=dd(dl.STALE), timeout=dd(dl.TIMEOUT), gated=dd(dl.GATED),
                      elapsed_ms=dd(dl.ELAPSED), busy=dd(dl.BUSY), deadline_ms=dd(dl.DEADLINE)),
            '5': dict(selections=vd(cv.SELECT_COUNT), matrix=[vd(cv.MATRIX_COUNTS + 4 * k) for k in range(4)],
                      fallback=vd(cv.FALLBACK), reserved=vd(cv.RESERVED), enabled=vd(cv.ENABLED), **hero151_part(read, at)),
            **traffic_hold_row(read, at), **garage_server_row(read, at), **lan_kick_row(read, at)}


def hero151_part(read, at):
    """02.12. late: S1 (story_grid_151_hero_adapter, .h151s1d) inside the row '5' (no code of its own, follows 5)."""
    if '.h151s1d' not in at: return {}
    import story_grid_151_hero_adapter as s1
    d = s1.read_stats(read(at['.h151s1d'], s1.STATS_SIZE))
    for key in ('last_player', 'last_story', 'last_chal'): d[key] = hex(d[key])    # pointers: only equal / different
    d['last_slot'] = struct.unpack('<i', struct.pack('<I', d['last_slot']))[0]
    if '.storyst' in at:                       # host_first_human (132AC60): did THERUN_HOST_NAME find the host? (S1 risk 1)
        import host_first_human_adapter as hf
        h = read(at['.storyst'], hf.ROLE + 4)           # role: 0 not read yet, 1 no/too long name (native), 2 name known
        d['host_first'] = dict(calls=struct.unpack_from('<I', h, hf.CALLS)[0], host_hits=struct.unpack_from('<I', h, hf.HOST_HITS)[0],
                               native=struct.unpack_from('<I', h, hf.NATIVE)[0], role=struct.unpack_from('<I', h, hf.ROLE)[0])
    return dict(hero151=d)


def lan_kick_row(read, at):
    """02.12. late: server code D (gamemode_lan_kick_guard_adapter, .lankicd). Its own switch routine: switch_off = code D off."""
    if '.lankicd' not in at: return {}
    import gamemode_lan_kick_guard_adapter as lk
    d = lk.decode(read(at['.lankicd'], lk.DATA_SIZE)); flags, ready = d.pop('flags'), d.pop('ready')
    vt = d['last_vt']
    d.update(last_vt=hex(vt), session='lan-null' if vt == lk.LAN_NULL_SESSION_VT else 'other' if vt else '',
             switch_ready=ready, switch_off=letters_off(flags, x.LAN_KICK_BITS) if ready else None)
    return {'D': d}


def traffic_hold_row(read, at):
    """29.11.: server code 0 (vegas352_traffic_hold_adapter, .v352td). Its own switch routine: switch_off = code 0 off."""
    if '.v352td' not in at: return {}
    import vegas352_traffic_hold_adapter as vh
    raw = read(at['.v352td'], vh.DATA_SIZE)
    d = vh.decode(raw); flags = d.pop('flags')
    ready = struct.unpack_from('<I', raw, fs.READY)[0]
    d.update(switch_ready=ready, switch_off=letters_off(flags, x.VEGAS_TRAFFIC_BITS) if ready else None)
    return {'0': d}


def garage_server_row(read, at):
    """29.11. late: server code F (garage_server_shm_adapter, .garsrvd). Its own switch routine: switch_off = code F off.
    The slot records live on the page, not in .garsrvd: the garage window shows them (Get-GarageServerSlots)."""
    if '.garsrvd' not in at: return {}
    import garage_server_shm_adapter as gs
    d = gs.decode(read(at['.garsrvd'], gs.DATA_SIZE)); flags, ready = d.pop('flags'), d.pop('ready')
    for key in ('view', 'handle', 'cur_tick'): d.pop(key, None)       # addresses / tick: no information, only noise
    d.update(last_key=hex(d['last_key']), last_site=hex(d['last_site']), switch_ready=ready,
             switch_off=letters_off(flags, x.GARAGE_SERVER_BITS) if ready else None)
    return {'F': d}


def main():
    from coop_diagnostics import Reader
    from coop_runtime_session import read_targets, DOTNET_FILETIME_EPOCH
    p = argparse.ArgumentParser(); p.add_argument('--session', type=Path, required=True)
    p.add_argument('--seconds', type=int, default=1800)
    a = p.parse_args()
    opened = []
    try:
        for file, wanted in (('host-session.json', ('HOST', 'SERVER')), ('guest-session.json', ('GAST',))):
            for t in read_targets(a.session / file):
                if t['role'] not in wanted: continue
                at = sections(t['path'], SERVER_SECTIONS if t['role'] == 'SERVER' else CLIENT_SECTIONS)
                r = Reader(t['pid'], Path(t['path']))
                if r.creation_time() + DOTNET_FILETIME_EPOCH != t['start_ticks']:
                    r.close(); raise SystemExit(t['role'] + ': PID changed')
                opened.append((t['role'], r, at)); print('# %s pid %d' % (t['role'], t['pid']), flush=True)
        last, end = None, time.monotonic() + a.seconds
        while time.monotonic() < end:
            rows = {role: (server_row if role == 'SERVER' else client_row)(r.read, at) for role, r, at in opened}
            key = json.dumps(rows)
            if key != last: print(time.strftime('%H:%M:%S'), key, flush=True); last = key
            time.sleep(1)
    finally:
        for _, r, _ in opened: r.close()


if __name__ == '__main__':
    main()
