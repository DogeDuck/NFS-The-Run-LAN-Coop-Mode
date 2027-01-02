"""Release candidate 0.7.14 (Claude 16.-18.11.2026; 0.7.13-HANDBACK + post-finish stop + ghost without blink): R2-MEME2 + Codex' QTE transport/lobby fixes + car handback.

Client: installed R2 client dbf5aa0b (night block unchanged) + section .handbk/.handbkd with
  scene_ai_orphan_release_adapter (CALL E6072E -> stub -> installed night frame) and
  orphan_stop_release_adapter (6924A3 -> stub). No sequence gate (live 15.11.: neither cause nor fix of 13.41).
Server: R2-MEME2 server b31d7b34 + Codex' two host milestones for the 1.2 train scene (qte_host_milestones_race).
Scripts: Codex' 0.7.12 lobby/launcher changes and the two fixed QTE transport bugs (package_tools).
No installation, no game access, no publishing. Gameplay status stays 'unverified' until a live test.
"""
from pathlib import Path
import json, shutil, struct, zipfile
import build_offline_selection_package as sel
from build_test_package import sha, delta, apply, reverse_apply
from build_release_077_candidate import load, write, verify_manifest
from patch_cutscene_ai import append_sections
from pe_image_readonly import PE32
import scene_ai_orphan_release_adapter as orphan
import orphan_stop_release_adapter as stop
import lanes_151_adapter as lanes
import intro_catchup_adapter as intro
import cutscene_ai_adapter as ai
import pause_respect_151_adapter as pause151
import manual_retry_arg_fix as retryfix
import rival_leash_1341_adapter as rival
import fix_switches
import partner_key_adapter as partner
import bridge_roadblock_owner as roadblock
import race_first_human_finish as racefin
import post_finish_stop_adapter as finishstop
import ghost_noblink_adapter as ghostnb
import package_privacy as privacy          # 26.11.: build lock (Review 26.11. Befund 1)
NIGHT_DATA = 0x2B9F000          # installed R2 night block data (.csnstat)

ROOT = Path(__file__).resolve().parent
SOURCE = sel.SOURCE
import os
# THERUN_PKG_VERSION=0.7.14-TEST builds the public release flavour (no 'private candidate' banner) into its own folder.
VERSION = os.environ.get('THERUN_PKG_VERSION', '0.7.14-HANDBACK-CANDIDATE')
PUBLIC = VERSION.endswith('-TEST')
# 18.11. night (topic H): THERUN_PKG_VERSION=0.7.15-EXPERIMENT adds tonight's candidates on top of the exact 0.7.14
# images (experiment_switches), each switchable off by THERUN_FIX_OFF. Private, never published, own output folder.
# 25.11. rebuild: client letters B Z Y M W X, server I N O, launcher switches (fix_switch_launcher_edits, experiment only).
EXPERIMENT = VERSION.endswith('-EXPERIMENT')
# 02.12.2026 (RELEASE-0.7.15-TEST-BAU.md): the public pre-release 0.7.15-TEST is the experiment content live-tested on
# 02.12. (identical EXE bytes 498961ae/0c394aa6, same launcher switches and preselection, same edit modules, Setup.exe and
# direct-update deltas), but with public version, documentation and report flags. SWITCHES = the package carries the
# switchable 0.7.15 fixes (package-manifest.json fix_switches=true); EXPERIMENT stays the private flavour only.
# 03.12.2026 (RELEASE-BAU-ALLGEMEIN-2026-12-03.md): every public pre-release with the switchable fixes is one entry here,
# oldest first; its docs are RELEASE-NOTES-<version>-DE/EN.md (project root) and PUBLIC_DOC_TEXTS (further down).
#   published       date of the GitHub release; None = draft (a later release takes only published ones into its history)
#   images          client/server SHA-256 as published: the next release gets a direct-update delta from them
#                   (patches/<side>-v0_7_15-upgrade.json for 0.7.16-TEST)
#   experiment      the previous experiment its '-exp0715-upgrade' delta starts from; None = PREVIOUS_EXPERIMENT at build
#                   time. Pin it when the release is published, so that a rebuild gives the same deltas.
#   same_images_as, live_tested_as   OFFLINE-STATUS.json (live_tested_as None: not live-tested yet)
PUBLIC_SWITCH_RELEASES = {
    '0.7.15-TEST': dict(published='2026-12-02',
                        images={'client': '498961aea51813c2b387e4cbab6b224f5d347ce8ad156ee292c4272a6c073456',
                                'server': '0c394aa6f687b3608170d437e6667e6ad274c2d664cb89eca0c4bdda650c96d9'},
                        # built ceab33d..64583a8: PREVIOUS_EXPERIMENT was the experiment installed 29.11. 18:39
                        experiment={'client': '4330d7c0073724eaf653df8ef33adbd86feaa06b473aa1ac01f9c167811528e4',
                                    'server': '458ebe3ca5086db420f37d1eb9eca79874373228fc8b52471698c79da1582533'},
                        same_images_as='0.7.15-EXPERIMENT',
                        live_tested_as='0.7.15-EXPERIMENT, 2026-12-02, two local clients on one PC'),
    # 03.12.: server code D, S1 under 5, code 7 landing window, launcher L1/L2 and garage G1; published 03.12. late
    # (setup cc95ecbe, zip 464d1143, mirror commit 4893595), NOT live-tested. The build used PREVIOUS_EXPERIMENT
    # 498961ae/0c394aa6 as its '-exp0715-upgrade' source (same images as 0.7.15-TEST, so that delta was left out).
    '0.7.16-TEST': dict(published='2026-12-03',
                        images={'client': '5ae8b683afeb3cfa47bcf6f6284221ed8fe1c7494cc04bc7cce00843166ad04a',
                                'server': '098176751fbf96aa23d9961f7dfdff0ca3cfb775ed5af3aace692159750083c5'},
                        experiment={'client': '498961aea51813c2b387e4cbab6b224f5d347ce8ad156ee292c4272a6c073456',
                                    'server': '0c394aa6f687b3608170d437e6667e6ad274c2d664cb89eca0c4bdda650c96d9'},
                        same_images_as='0.7.15-EXPERIMENT', live_tested_as=None),
    # 06.12.: 1.51 black screen fixes, camera loop on the host only + guard, Jack visible, Quit/Select, S1-neu, 13.41 L/7.6,
    # checkpoint music filter, setup with the LAN base, launcher tooltips (RELEASE-NOTES-0.7.17-TEST-DE/EN.md). The 1.51
    # fixes ran live (partly through live switches in cf59dba1); the built EXEs are checked offline only.
    # Published 06.12. (setup abd60c98, zip 7abfe2ab, mirror commit 51f8c4a). The build used PREVIOUS_EXPERIMENT
    # cf59dba1/79b74f3e as its '-exp0715-upgrade' source.
    '0.7.17-TEST': dict(published='2026-12-06',
                        images={'client': '5507e4f99cd14338f3d22c93f2e3a1323cda4a610950ee92ca02a147068ab60a',
                                'server': '57479c86820f9159ccfcb5218d054aac667267bcfd35869fdf7c5b0f06353e75'},
                        experiment={'client': 'cf59dba189e5320a85984cb9954d89dfb2718b5fbd0775340623a3fb724b981a',
                                    'server': '79b74f3e70d45751a23273738348fcf9d3b92feb1560b1405b42bb05ff52bf9e'},
                        same_images_as='0.7.15-EXPERIMENT', live_tested_as=None),
    # 08.12.: the night build 07./08.12. (ABSCHLUSS-2026-12-08.md): preset QEWHIO680F (W and I off, X on) with the one-time
    # FixPreset takeover, X lets go with the 2.5 intro release, 2 TRY AGAIN, A relay for in-race scenes, 7 13.41 part 7,
    # T t_hero_151, 6 region cache, helper hardening (RELEASE-NOTES-0.7.18-TEST-DE/EN.md). Same images as the experiment
    # eb6bbf64/57479c86; nothing of it live-tested. Published 08.12. evening (setup 8367d802, zip 56bb3161, mirror commit
    # f2e6719), installed the same evening through the launcher updater of 0.7.17-TEST. The build used PREVIOUS_EXPERIMENT
    # cf59dba1/79b74f3e as its '-exp0715-upgrade' source.
    '0.7.18-TEST': dict(published='2026-12-08',
                        images={'client': 'eb6bbf64767adea4ef1ee14ba9a8d8f928b9813b67ef0df50c22cbb33d27d51c',
                                'server': '57479c86820f9159ccfcb5218d054aac667267bcfd35869fdf7c5b0f06353e75'},
                        experiment={'client': 'cf59dba189e5320a85984cb9954d89dfb2718b5fbd0775340623a3fb724b981a',
                                    'server': '79b74f3e70d45751a23273738348fcf9d3b92feb1560b1405b42bb05ff52bf9e'},
                        same_images_as='0.7.15-EXPERIMENT', live_tested_as=None),
    # 08.12. (docs/superpowers/specs/2026-12-08-paketordner-launcher-design.md): tidy package folder, TheRunCoop-Starter.exe
    # without a console, game logo, three launcher tools (RELEASE-NOTES-0.7.19-TEST-DE/EN.md). Game images as 0.7.18-TEST.
    # Pin images/experiment when it is published.
    '0.7.19-TEST': dict(published=None, images=None, experiment=None, same_images_as='0.7.18-TEST', live_tested_as=None),
    # 10.12. (docs/superpowers/specs/2026-12-10-launcher-einstellungen-design.md, stage A): everything of the never published
    # 0.7.19-TEST plus the launcher settings (assists, photo mode, borderless, host favorites, connection test, statistics)
    # and the honest "Undo last installation" button (RELEASE-NOTES-0.7.20-TEST-DE/EN.md). Game images as 0.7.18-TEST.
    # Published 10.12. at night (setup 0090eeda, zip afff776f, mirror commit 13a6ad0), installed through the launcher updater;
    # NOT live-tested. The build used PREVIOUS_EXPERIMENT cf59dba1/79b74f3e as its '-exp0715-upgrade' source.
    '0.7.20-TEST': dict(published='2026-12-10',
                        images={'client': 'eb6bbf64767adea4ef1ee14ba9a8d8f928b9813b67ef0df50c22cbb33d27d51c',
                                'server': '57479c86820f9159ccfcb5218d054aac667267bcfd35869fdf7c5b0f06353e75'},
                        experiment={'client': 'cf59dba189e5320a85984cb9954d89dfb2718b5fbd0775340623a3fb724b981a',
                                    'server': '79b74f3e70d45751a23273738348fcf9d3b92feb1560b1405b42bb05ff52bf9e'},
                        same_images_as='0.7.18-TEST', live_tested_as=None),
    # 12.12. (docs/superpowers/specs/2026-12-12-paket-aufraeumen-design.md): tidy package (folders app, docs, licenses,
    # diagnostics; no .cmd files, no build/test code, no internal notes), every function stays
    # (RELEASE-NOTES-0.7.21-TEST-DE/EN.md). Game images as 0.7.18-TEST.
    # Published 14.12. (setup c92db3e8, setup zip 340af4ce, zip 08b712f2, mirror commit bd60c17). The build used
    # PREVIOUS_EXPERIMENT cf59dba1/79b74f3e as its '-exp0715-upgrade' source.
    # 14.12.: live-tested before the release on one PC: real update 0.7.20 -> 0.7.21 through the installed 0.7.20 updater,
    # launcher/garage/diagnostics menu, host start with lobby, server and driving. Not tested: two players, a fresh
    # install through the new setup, "Undo last installation".
    '0.7.21-TEST': dict(published='2026-12-14',
                        images={'client': 'eb6bbf64767adea4ef1ee14ba9a8d8f928b9813b67ef0df50c22cbb33d27d51c',
                                'server': '57479c86820f9159ccfcb5218d054aac667267bcfd35869fdf7c5b0f06353e75'},
                        experiment={'client': 'cf59dba189e5320a85984cb9954d89dfb2718b5fbd0775340623a3fb724b981a',
                                    'server': '79b74f3e70d45751a23273738348fcf9d3b92feb1560b1405b42bb05ff52bf9e'},
                        same_images_as='0.7.18-TEST',
                        live_tested_as='0.7.21-TEST, 2026-12-14, update from 0.7.20-TEST with its updater, then host alone '
                                       'on one PC (lobby, server, driving); no two-player session'),
    # GitHub d91e1c7 on 2026-12-30. Published client/server and direct experiment upgrade source.
    '0.7.22-TEST': dict(published='2026-12-30',
                        images={'client': '7eec862c7f932e3935b04f444b542fd84bcb332d030d0ae3d366dc349c50f29b',
                                'server': '74cd742c85aa64c44e435407008680fc36e4fa8c6dffdc953fb98e29e1a88dec'},
                        experiment={'client': 'cf59dba189e5320a85984cb9954d89dfb2718b5fbd0775340623a3fb724b981a',
                                    'server': '79b74f3e70d45751a23273738348fcf9d3b92feb1560b1405b42bb05ff52bf9e'},
                        same_images_as='0.7.22 pre-release gameplay (7eec862c / 74cd742c)',
                        live_tested_as='2026-12-30, same game builds and car selection with two clients on one PC, '
                                       'different cars confirmed in 3.3. Public lobby timer tested offline.'),
    '0.7.23-TEST': dict(published='2027-01-01',
                        images={'client': '926e6a42f3f94c35ae50ba070292787b0a5752522b4b17880d3c70063d6319b7',
                                'server': 'c2d85ff73808702f4b5f787a04b5e2deff3c534708721ffeb3fbbe0ac99c6b70'},
                        experiment={'client': 'cf59dba189e5320a85984cb9954d89dfb2718b5fbd0775340623a3fb724b981a',
                                    'server': '79b74f3e70d45751a23273738348fcf9d3b92feb1560b1405b42bb05ff52bf9e'},
                        same_images_as='0.7.23 pre-release gameplay with the 6.3 intro setting',
                        live_tested_as='2027-01-01, two local clients with the 6.3 setting applied in memory. '
                                       'Public installer tested offline. Two separate PCs still untested.'),
    '0.7.24-TEST': dict(published='2027-01-01',
                        images={'client': '4b26f5220d4891aa06e5a18cdcbff67f0f54bfba23d4cc48b19006dc97a5029e',
                                'server': 'c2d85ff73808702f4b5f787a04b5e2deff3c534708721ffeb3fbbe0ac99c6b70'},
                        experiment={'client': 'cf59dba189e5320a85984cb9954d89dfb2718b5fbd0775340623a3fb724b981a',
                                    'server': '79b74f3e70d45751a23273738348fcf9d3b92feb1560b1405b42bb05ff52bf9e'},
                        same_images_as='0.7.24 preview client with 0.7.23 server',
                        live_tested_as='2027-01-01, local preview installation and launcher checks. '
                                       'Community Patch 1.2.0 detected locally. Multiplayer driving with this build unverified.'),
    '0.7.25-TEST': dict(published='2027-01-02',
                        images={'client': '4b26f5220d4891aa06e5a18cdcbff67f0f54bfba23d4cc48b19006dc97a5029e',
                                'server': 'c2d85ff73808702f4b5f787a04b5e2deff3c534708721ffeb3fbbe0ac99c6b70'},
                        experiment={'client': 'cf59dba189e5320a85984cb9954d89dfb2718b5fbd0775340623a3fb724b981a',
                                    'server': '79b74f3e70d45751a23273738348fcf9d3b92feb1560b1405b42bb05ff52bf9e'},
                        same_images_as='0.7.24-TEST',
                        live_tested_as='2027-01-02, three local clients with the new argument reached the menus '
                                       'twice using 0.7.24 images. VPN, racing and four players unverified.'),
    '0.7.26-TEST': dict(published=None,
                        images={'client': '4b26f5220d4891aa06e5a18cdcbff67f0f54bfba23d4cc48b19006dc97a5029e',
                                'server': 'c2d85ff73808702f4b5f787a04b5e2deff3c534708721ffeb3fbbe0ac99c6b70'},
                        experiment={'client': 'cf59dba189e5320a85984cb9954d89dfb2718b5fbd0775340623a3fb724b981a',
                                    'server': '79b74f3e70d45751a23273738348fcf9d3b92feb1560b1405b42bb05ff52bf9e'},
                        same_images_as='0.7.25-TEST',
                        live_tested_as='2027-01-02, 0.7.25 three-player server stalled at capacity during staging. '
                                       'Default capacity restored on both sides. Three- and four-player races pending.'),
}
# 06.12.: the releases published before the setup brought the LAN base (05.12.); a rebuild of them stays as published.
# 0.7.17-TEST and every later release are published WITH it, so the published flag alone must not drop the bundle.
PUBLISHED_WITHOUT_LAN_BASE = ('0.7.15-TEST', '0.7.16-TEST')
SWITCH_RELEASES = tuple(PUBLIC_SWITCH_RELEASES)
SWITCHES = EXPERIMENT or VERSION in SWITCH_RELEASES
RELEASE = PUBLIC_SWITCH_RELEASES.get(VERSION)      # None for the experiment, 0.7.14 and every other version
NUMBER = VERSION.split('-')[0]
# 03.12.: THERUN_PKG_OUTDIR = another parent folder for a probe build (e.g. a scratch folder): DEST = <folder>/TheRun-Coop-v<VERSION>.
# Never a project folder outputs/release-* or outputs/experiment-* (published/installed packages; verify writes next to DEST).
OUTDIR = os.environ.get('THERUN_PKG_OUTDIR')
if OUTDIR:
    _out, _outputs = Path(OUTDIR).resolve(), (ROOT / 'outputs').resolve()
    if _out.is_relative_to(_outputs) and _out != _outputs and _out.relative_to(_outputs).parts[0].startswith(('release-', 'experiment-')):
        raise ValueError('THERUN_PKG_OUTDIR must not be a project outputs/release-* or outputs/experiment-* folder')
DEST = (Path(OUTDIR).resolve() if OUTDIR else
        ROOT / ('outputs/release-' + NUMBER if PUBLIC else 'outputs/experiment-' + NUMBER if EXPERIMENT else 'outputs/handback-' + NUMBER)) / ('TheRun-Coop-v' + VERSION)
# 12.12. (v0.7.21, package_tidy_step): the flat tree right before the tidy step, kept as the check copy for verify. One folder
# deeper than a package, so it is neither in the zip nor found by a `<folder>/TheRun-Coop-v*` search. Older versions: unused.
CLASSIC = DEST.parent / 'classic' / DEST.name
R2_CLIENT = 'dbf5aa0bff66153ddc9d9bd568f9bf8df666c49a457a21707cf3f204a11080d3'
STOP_OFFSET, STOP_DATA = 0x400, 0x40
INTRO_OFFSET, INTRO_DATA = 0x800, 0x200          # live-confirmed 16./17.11.: E6072E -> intro -> orphan -> night
PARTNER_OFFSET, PARTNER_DATA = 0x1400, 0x180     # 17.11.: B1 key 'Zum Partner' (chain head at E6072E)
RACE_FIRST_HUMAN_151 = True   # 17.11. (RE): server waits for every human before PostRace; in 1.51 the first human ends it
WRECK_RETRY_151 = True   # 17.11. Nutzer: Unfall in 1.51 -> Neustart fuer alle wie in jedem anderen Rennen (S3 wreck_retry)
INTRO_SKIP_151 = True    # 06.12.: intro_catchup never teleports at a 1.51 scene end (G1 places the cars; live black screens)
REWIND_RETRY_151 = True  # 06.12. Nutzer ('kannste auch einbauen'): auch die Checkpoint-Ruecksetzung (Grund 0) -> Neustart statt Schwarzbild
# Both only on top of the switch images (final_images -> fixes_151_on_switch_images): their blocks belong to the exact
# 0.7.14 layer (56dfa7c9/d6c61db3) that experiment_switches requires byte for byte, so 0.7.14 itself stays unchanged.
ROADBLOCK_OFFSET, ROADBLOCK_DATA = 0x1C00, 0x500   # 17.11.: 1.51 bridge owner fallback (live-confirmed run 4), chained at 2B9000F
PARTNER_WINDOW_FILES = ('Coop-PartnerCore.ps1', 'Partner-Fenster.ps1', 'Partner-Fenster.cmd', 'Partner-Fenster.vbs')   # B2
RIVAL_OFFSET = 0x600                            # 17.11.: 13.41 only, no rival warning / distance fail
PAUSE151_OFFSET = 0x780                         # live 17.11.: 1.51 release skips while pause/night own the AI


def handback_block(code, data):
    data = data or code + 0x10000
    a = orphan.make_code(code, data)
    if len(a) > STOP_OFFSET: raise ValueError('orphan stub too long')
    b = stop.make_code(code + STOP_OFFSET, data + STOP_DATA)
    if len(b) > RIVAL_OFFSET - STOP_OFFSET: raise ValueError('stop stub too long')
    sw = lambda letter: fix_switches.switch(code + fix_switches.INIT_OFFSET, data, letter)   # B4: THERUN_FIX_OFF
    r = rival.make_code(code + RIVAL_OFFSET, switch=sw('R'))
    if len(r) > PAUSE151_OFFSET - RIVAL_OFFSET: raise ValueError('rival stub too long')
    c = pause151.make_code(code + PAUSE151_OFFSET, switch=sw('P'))
    if len(c) > INTRO_OFFSET - PAUSE151_OFFSET: raise ValueError('1.51 pause stub too long')
    block = a + b'\xcc' * (STOP_OFFSET - len(a)) + b
    block = block + b'\xcc' * (RIVAL_OFFSET - len(block)) + r
    block = block + b'\xcc' * (PAUSE151_OFFSET - len(block)) + c
    block = block + b'\xcc' * (INTRO_OFFSET - len(block)) + intro.make_code(code + INTRO_OFFSET, data + INTRO_DATA, code)
    if len(block) > fix_switches.INIT_OFFSET: raise ValueError('intro code overlaps the switch routine')
    block = block + b'\xcc' * (fix_switches.INIT_OFFSET - len(block)) + fix_switches.init_code(code + fix_switches.INIT_OFFSET, data)
    if len(block) > PARTNER_OFFSET: raise ValueError('switch routine overlaps the partner key stub')
    if PARTNER_DATA + partner.DATA_SIZE > fix_switches.FLAGS: raise ValueError('partner data overlaps the switch flags')
    block = block + b'\xcc' * (PARTNER_OFFSET - len(block)) + partner.make_code(code + PARTNER_OFFSET, data + PARTNER_DATA, code + INTRO_OFFSET)
    if len(block) > ROADBLOCK_OFFSET: raise ValueError('partner key stub overlaps the roadblock fallback')
    return block + b'\xcc' * (ROADBLOCK_OFFSET - len(block)) + roadblock.make_code(code + ROADBLOCK_OFFSET, data + ROADBLOCK_DATA)


def handback_data():
    """Initial .handbkd: zero prefix (stats, lanes, switch flags) with the switch variable name, then intro data."""
    prefix = bytearray(INTRO_DATA); at, name = fix_switches.data_patch(); prefix[at:at + len(name)] = name
    out = bytes(prefix) + intro.data_init()
    if len(out) > ROADBLOCK_DATA: raise ValueError('intro data overlaps the roadblock stats')
    return out + bytes(ROADBLOCK_DATA - len(out) + 0x20)                      # roadblock fallback stats (8 counters)


def client_image(raw):
    if sha(raw) != R2_CLIENT: raise ValueError('Exact R2 client required')
    # Review 17.11. (C1): in 1.51 only the real reset/Select key (8ECA70 arg 1) starts the shared retry;
    # the automatic road reset (arg 0) runs native again. Replaces .spnfix+0x400 in place, hook unchanged.
    # B4: the retry fix needs the switch routine address -> learn the (deterministic) .handbk/.handbkd addresses first.
    _, code0, data0 = append_sections(raw, handback_block, handback_data(), b'.handbk', b'.handbkd')
    raw = retryfix.patch_client(raw, switch=fix_switches.switch(code0 + fix_switches.INIT_OFFSET, data0, 'S'))
    p = PE32(raw)
    if p.read(orphan.SITE, 5) != orphan.call_patch(orphan.NIGHT_FRAME): raise ValueError('Night frame call changed')
    if p.read(stop.SITE, 7) != stop.ORIGINAL: raise ValueError('Stop site changed')
    if p.read(lanes.SITE, len(lanes.ORIGINAL)) != lanes.ORIGINAL: raise ValueError('1.51 lane code changed')
    if lanes.DATA_END > INTRO_DATA: raise ValueError('lane data overlaps intro data')
    if p.read(pause151.SITE, 13) != pause151.ORIGINAL: raise ValueError('1.51 orphan release site changed')
    if p.read(rival.SITE, 10) != rival.ORIGINAL: raise ValueError('CompareFloat site changed')
    if p.read(roadblock.INNER_SITE, 5) != roadblock.call_bytes(roadblock.INNER_SITE, roadblock.owner.TARGET): raise ValueError('heli hook inner CALL changed')
    out, code, data = append_sections(raw, handback_block, handback_data(), b'.handbk', b'.handbkd')
    if (code, data) != (code0, data0): raise ValueError('handback section addresses moved after the retry patch')
    sel.patch_at(out, orphan.SITE, orphan.call_patch(code + PARTNER_OFFSET))   # partner key -> intro -> orphan -> night
    sel.patch_at(out, stop.SITE, stop.site_patch(code + STOP_OFFSET))
    for offset, value in lanes.data_bytes(p, data): sel.patch_at(out, data + offset, value)
    sel.patch_at(out, lanes.SITE, lanes.site_bytes(data + lanes.TABLE_OFFSET))
    # Live 17.11.: the night block's CFG_CONTROL rule ('control lost >= 1.5 s -> native AI on') caused the 13.41
    # train-tunnel AI takeover (bisected live: off -> passage drivable). Keep the block, drop only that rule.
    night_cfg = NIGHT_DATA + ai.CONFIG
    if struct.unpack('<I', p.read(night_cfg, 4))[0] != 15: raise ValueError('night config not as installed')
    sel.patch_at(out, night_cfg, struct.pack('<I', 15 & ~ai.CFG_CONTROL))
    # Live 17.11.: Codex' 1.51 orphan recovery switched the pause-menu AI off again after every mid-race cutscene.
    sel.patch_at(out, pause151.SITE, pause151.site_patch(code + PAUSE151_OFFSET))
    # 17.11.: 13.41 only - the RivalRace_DistanceCheck limits (500/700 m) see the rival right next to you.
    sel.patch_at(out, rival.SITE, rival.site_patch(code + RIVAL_OFFSET))
    # Live 17.11. (run 4): the replicated 1.51 roadblock objects get the loaded SEC05 as owner -> no 4CD08B at the bridge.
    sel.patch_at(out, roadblock.INNER_SITE, roadblock.call_bytes(roadblock.INNER_SITE, code + ROADBLOCK_OFFSET))
    # 0.7.14 (live-confirmed 17./18.11.): stop after the own finish instead of the AI racing on; ghost without blink, 7 s.
    out, finish = finishstop.patch_client(bytes(out))
    out, ghost = ghostnb.patch_client(out)
    return out, dict(post_finish_stop=finish, ghost_no_blink=ghost, code=hex(code), data=hex(data), orphan_ai_stats=hex(data), stop_stats=hex(data + STOP_DATA),
                            lanes_151_table=hex(data + lanes.TABLE_OFFSET), lanes_151=4,
                            night_control_rule=False, pause_ai_151_respected=True, retry_151_select_only=True, rival_1341_off=True, fix_switches='THERUN_FIX_OFF: P R S', partner_key='THERUN_PARTNER_KEY, default F6', partner_code=hex(code + PARTNER_OFFSET), roadblock_owner=hex(code + ROADBLOCK_OFFSET), roadblock_stats=hex(data + ROADBLOCK_DATA),intro_catchup=True, intro_code=hex(code + INTRO_OFFSET), intro_stats=hex(data + INTRO_DATA),
                            scene_ai_orphan_release=True, orphan_stop_release=True, sequence_gate=False, gameplay_verified=False)


NOTES = {
 'de': """# Release-Kandidat 0.7.14

Live mit zwei lokalen Clients getestet (16.–18.11.): 10.4-QTE → 10.5 ohne Select, Intro-Mitfahrt in 13.4x und 13.41,
kein KI-Fahrverhalten nach KI-Phasen, 1.51-Brücke ohne Absturz, Halt nach dem Ziel, Ghost ohne Blinken.
Noch nicht mit zwei echten PCs.

## Neu in 0.7.14
- **Nach dem Ziel anhalten (live bestätigt):** Wer zuerst durchs Ziel fährt, bremst und bleibt stehen, bis das Rennen
  endet. Bisher fuhr die KI mit Renntempo weiter bis ans Kartenende und konnte verunfallen. Gilt für Sprint-, Checkpoint-
  und Battle-Rennen im Koop; Solo bleibt unverändert.
- **Kollisionsschutz ohne Blinken, 7 s (live bestätigt):** Nach einem Straßen-Reset, Teleport oder der Intro-Mitfahrt
  fährst du 7 s lang durch den anderen Spieler hindurch, ohne den nervigen Flash-Effekt und ohne Gas-Drosselung
  (bisher 3 s mit Blinken).

## Aus 0.7.13
- **Gemeinsam weiter nach Renn-Intros (live bestätigt):** Wer im Intro stehen bleibt, statt mit dem Szenen-Auto
  mitzufahren, wird am Ende hinter das Szenen-Auto gesetzt, mit dessen Tempo und 7 s Kollisionsschutz. Das gilt
  nur, wenn er mindestens 60 m dahinter steht. Wer vorne liegt, wird nie versetzt. Springt der Teleport zurück,
  folgt genau ein zweiter Versuch.
- **13.41 Zug-Tunnel wieder fahrbar (live bestätigt):** Eine ältere Koop-Regel („Steuerung kurz weg → KI fährt“) hat im
  U-Bahn-Tunnel die Steuerung an die KI gegeben, die dann in den Zug fuhr. Diese Regel ist entfernt.
- **Pause-KI in 1.51 (Ursache live gefunden, Fix noch nicht live geprüft):** Die 1.51-Startkorrektur hat die KI aus dem Pausemenü nach jeder
  Zwischen-Cutscene sofort wieder abgeschaltet. Sie lässt die KI jetzt in Ruhe, solange Pausemenü oder Cutscene sie steuern.
- **1.51 kein versehentlicher Team-Neustart mehr (Code-Review, noch nicht live geprüft):** Ein automatischer Straßen-Reset, zum Beispiel nach
  dem Abkommen von der Strecke, hat das ganze Rennen für alle neu gestartet. Jetzt setzt er nur dich zurück auf die Straße.
  Select startet in 1.51 weiterhin den gemeinsamen Neustart.
- **13.41 ohne Rivalen-Leine (noch nicht live geprüft):** Im letzten Rennen kommen „Rival is getting away“ und das Aus wegen zu großem Abstand
  zum Rivalen nicht mehr. Alle anderen Rivalenrennen bleiben unverändert.
- **Auto zurückgeben nach Cutscenes:** Schaltet eine Szene die KI für alle Spieler ein, schaltet sie aber nur beim
  Story-Spieler wieder aus (z. B. 10.5), bekam der Gast bisher sein Auto nicht zurück. Er stand still oder fuhr
  selbst weiter, bis Pause/Select. Jetzt gibt das Spiel dem eigenen Auto die Steuerung 6 Sekunden nach dem Ende
  aller Szenen auf genau dem Weg zurück, den das Spiel selbst benutzt.
- **Festgehaltene Bremse gelöst:** Ein Szenen-Stopp („Bremse fest, kein Gas“), der nie aufgehoben wird, wird nach
  1,5 Sekunden ohne Szene, ohne KI und mit Steuerung freigegeben.
- **QTE-Übertragung (Codex):** zwei Fehler behoben (falscher Adressvergleich, gelöschte manuelle Mitspieler-IP).
- Start-Lobby, erwartete Spielerzahl, Versionsprüfung, Host-Name an Gäste, lustige KI-Namen als Host-Option (aus 0.7.12/MEME2).
- 1.2-Zugszene: zwei Host-Fortschrittspunkte (Codex).
- **Host im LAN/VPN suchen (noch nicht live geprüft):** Neuer Knopf „Host suchen“ neben der Host-IP. Er findet einen laufenden Host im selben
  Netz und trägt dessen Adresse ein, aber nur bei gleichem Modpaket. Die Versionsprüfung läuft wie bisher. Der Host
  braucht dafür UDP 25215, Enable-HostFirewall.ps1 legt die Regel an.
- **Taste „Zum Partner“ (F6, noch nicht live geprüft):** Setzt dich 12 m hinter deinen Mitspieler, mit dessen Tempo
  und 7 s Kollisionsschutz. Geht nur, wenn du Steuerung hast und kein Pausemenü offen ist, höchstens alle 3 s. Andere
  Taste: links im Launcher wählbar (F1–F12 oder Aus), gilt ab dem nächsten Spielstart.
- **Partner-Anzeige (noch nicht live geprüft):** Der Knopf „Partner-Anzeige“ im Launcher (oder Partner-Fenster.cmd) öffnet ein kleines Fenster, das immer oben bleibt
  und dem Spiel nie den Fokus nimmt. Es zeigt Abstand und Richtung zu jedem Mitspieler (Pfeil, z. B. „85 m · vorne rechts“).
  Es liest nur und ändert nichts am Spiel. Sichtbar nur im Fenster- oder Rahmenlos-Modus.
- **1.2 Zug: Weiter nach der Zugszene (noch nicht live geprüft):** Wer den Bahnübergang zuerst schafft, startet nach
  der Zugszene für alle die nächste Cutscene. Bisher wartete das Spiel auf jeden Spieler und blieb hängen.
- **1.51 Brücke: kein Absturz mehr an der Polizeisperre (live mit Testhelfer bestätigt, als Paket noch nicht):** Die vom Server
  geschickten Sperren-Objekte bekommen den Brückenabschnitt als Besitzer.
- **1.51: Rennende mit Sprung zur Nachbarbrücke (noch nicht live geprüft):** Der Server wartete mit dem Rennende, bis
  jeder Spieler im Ziel ist. Das Ziel löst aber nur einmal aus, der zweite Spieler kam nie an und alle hingen fest.
  Jetzt beendet in 1.51 der erste Spieler im Ziel das Rennen für alle, danach kommen Outro und Sprung.
- **1.51: Unfall startet neu wie überall (noch nicht live geprüft):** Wer in 1.51 verunfallt, startet das Rennen jetzt
  für alle neu, wie in den anderen Story-Rennen. Bisher blieb der Verunfallte mit schwarzem Bild stehen, bis alle verunfallt waren.
- **Vorbereitung für 3–4 Spieler (Code-Review):** KI-Gegner gibt es jetzt auch bei 3–4 Menschen im Story-Rennen. Der
  automatische Neustart, wenn in 1.51 alle Spieler ausgeschieden sind, gilt für 2–4 Spieler. Mit 3–4 PCs noch nicht getestet.
- **Kleinigkeiten (Code-Review):** Die QTE-Übertragung läuft nach einem Neustart des Hosts wieder an. Ein Gast mit
  dem Namen des Hosts bekommt jetzt die richtige Meldung „Name bereits belegt“.
- **Lustige KI-Namen:** neu sind Insolvenz-Audi-Ibo, Yeetus-SmellyFeetus-Yasin und Burgy-Bergen.

## Bekannt offen
- Jack fehlt am Steuer in Renn-Intros. Die Ursache ist eingegrenzt: Die Szene blendet den Fahrer eines nicht lokalen Spielers aus. Der Fix wird getestet.
- Im Intro zeigt die Kamera beim nicht beteiligten Spieler dessen eigenes Auto.
- Zug-QTE braucht beim ersten Versuch teils ein Retry (Kamera unter der Strecke).
- 13.41: Im Zug-Tunnel 30-fps-Begrenzung im Koop.
- 1.51: Ob der zweite Spieler nach dem Rennende als „nicht angekommen“ zählt, ist noch nicht geprüft.
- Nur mit 2 Spielern getestet. Alle Spieler brauchen dasselbe Paket. Spielstände vorher sichern, nie zurückspielen.
""",
 'en': """# Release candidate 0.7.14

Live-tested with two local clients (16–18 Nov): 10.4 QTE → 10.5 without Select, intro ride-along in 13.4x and 13.41,
no AI driving behaviour after AI phases, 1.51 bridge without crash, stop after the finish, ghost without blinking.
Not yet with two real PCs.

## New in 0.7.14
- **Stop after the finish (live-confirmed):** whoever crosses the finish first brakes and stays put until the race ends.
  Before, the AI kept racing to the end of the map and could crash. Applies to sprint, checkpoint and battle races in
  co-op; single player is unchanged.
- **Collision shield without blinking, 7 s (live-confirmed):** after a road reset, a teleport or the intro ride-along you
  drive through the other player for 7 s, without the annoying flash effect and without the throttle cut (was 3 s with
  blinking).

## From 0.7.13
- **Together after race intros (live-confirmed):** a player left standing during the intro instead of riding along with
  the scene car is placed behind the scene car at its end, with its speed and a 7 s collision shield. This only applies
  if the player is at least 60 m behind. A player ahead is never moved. If the teleport snaps back, exactly one second
  attempt follows.
- **13.41 subway tunnel drivable again (live-confirmed):** an older co-op rule ('control briefly lost → AI drives') handed
  the car to the AI in the subway tunnel, which then drove into the train. That rule is removed.
- **Pause-menu AI in 1.51 (cause found live, fix not yet live-tested):** the 1.51 start correction switched the pause-menu AI off again after every
  mid-race cutscene. It now leaves the AI alone while the pause menu or a cutscene is driving.
- **1.51 no more accidental team restart (code review, not yet live-tested):** an automatic road reset, e.g. after leaving the track,
  restarted the whole race for everyone. Now it only puts you back on the road. Select still starts the shared restart in 1.51.
- **13.41 without the rival leash (not yet live-tested):** in the final race 'Rival is getting away' and the fail for falling too far behind
  the rival no longer happen. All other rival races are unchanged.
- **Car handback after cutscenes:** when a scene switches AI on for every player but only switches it off for the story
  player (e.g. 10.5), the guest did not get the car back (stood still or drove on its own until Pause/Select). Now the
  local car gets control back 6 seconds after all scenes ended, through the game's own switch-off path.
- **Stuck brake released:** a scene stop ('brake on, no throttle') that is never lifted is released after 1.5 seconds
  without scene, without AI and with player control.
- **QTE transport (Codex):** two bugs fixed (wrong address comparison, manual peer IP discarded).
- Startup lobby, expected player count, version check, host name for guests, funny AI names as host option (from 0.7.12/MEME2).
- 1.2 train scene: two host progress milestones (Codex).
- **Find host on the LAN/VPN (not yet live-tested):** new 'Find host' button next to the host IP. It finds a running host on the same
  network and enters its address, only if the mod package matches. The version check runs as before. The host needs
  UDP 25215, Enable-HostFirewall.ps1 adds the rule.
- **'Zum Partner' key (F6, not yet live-tested):** puts you 12 m behind your teammate with their speed and a 7 s
  collision shield. Only with control and no pause menu, at most every 3 s. Other key: choose it on the left in the
  launcher (F1–F12 or Off), applies from the next game start.
- **Partner display (not yet live-tested):** the 'Partner display' button in the launcher (or Partner-Fenster.cmd) opens a small window that stays on top and never takes
  the focus from the game. It shows distance and direction to every teammate (arrow, e.g. '85 m · ahead right'). It only
  reads and changes nothing in the game. Visible only in windowed or borderless mode.
- **1.2 train: continue after the train scene (not yet live-tested):** whoever makes the crossing first now starts the
  next cutscene for everybody after the train scene. Before, the game waited for every player and got stuck.
- **1.51 bridge: no more crash at the police roadblock (confirmed live with a test helper, not yet as a package):** the roadblock
  objects sent by the server get the bridge section as owner.
- **1.51: race end with the jump to the next bridge (not yet live-tested):** the server only ended the race once every
  player had finished. The finish only triggers once, so the second player never arrived and everybody got stuck.
  Now in 1.51 the first player at the finish ends the race for everyone, then the outro and the jump follow.
- **1.51: a wreck restarts like everywhere else (not yet live-tested):** a wreck in 1.51 now restarts the race for
  everybody, as in the other story races. Before, the wrecked player stayed on a black screen until everybody had crashed.
- **Preparation for 3–4 players (code review):** AI opponents now also with 3–4 humans in story races. The automatic
  restart in 1.51 when all players are out works for 2–4 players. Not yet tested with 3–4 PCs.
- **Small fixes (code review):** the QTE transport works again after the host restarts. A guest using the host's name
  now gets the correct 'name already taken' message.
- **Funny AI names:** new are Insolvenz-Audi-Ibo, Yeetus-SmellyFeetus-Yasin and Burgy-Bergen.

## Known open
- Jack missing at the wheel in race intros. Cause narrowed down: the scene hides the driver of a non-local player. A fix is being tested.
- During an intro the camera of the player who is not in the scene shows their own car.
- Train QTE sometimes needs one Retry on the first attempt (camera below the track).
- 13.41: 30 fps cap in the subway tunnel in co-op.
- 1.51: not yet checked whether the second player counts as 'did not finish' after the race end.
- Only tested with 2 players. Everyone needs the same package. Back up saves first, never restore old saves.
"""}


SERVER_0713 = '75109eda4717f8654d887a850bc0554a1df69c1290be063c97109fa185305234'


def server_review_fixes(raw):
    """Review 17.11.: S1 (story AI gate/quota for 2..4 humans) and S3 (1.51 'all dead' auto retry for 2..4 humans).

    Each review patch_server() only accepts the exact 0.7.13 server 75109eda, so each is applied to that image alone and
    the changed bytes are merged; overlapping changes are refused. S4 (race start anchor epoch) is deliberately NOT
    taken: it changes the live-confirmed race start teleport for 2 players too and needs its own live test first.
    17.11. later: the 1.2 success EventSync (first-human authority) changes the appended .racemile code, so the input
    is no longer 75109eda. The fixes are computed against the rebuilt 75109eda base (shipped milestone table) and
    applied only where the new image still holds exactly the base bytes.
    """
    import story_ai_gate_n_fix as s1, manual_retry_server_n_fix as s3
    base = server_0713_base()
    if len(raw) < len(base): raise ValueError('server image shorter than the 0.7.13 base')
    out, owner = bytearray(raw), {}
    for name, fix in (('S1', s1.patch_server), ('S3', lambda b: s3.patch_server(b, wreck_retry=WRECK_RETRY_151))):
        new = fix(base)
        if len(new) != len(base): raise ValueError(name + ' changed the file size')
        for block in range(0, len(base), 4096):
            if base[block:block + 4096] == new[block:block + 4096]: continue
            for i in range(block, min(block + 4096, len(base))):
                if base[i] == new[i]: continue
                if raw[i] != base[i]: raise ValueError('%s: byte 0x%X differs from the 0.7.13 base' % (name, i))
                if i in owner: raise ValueError('%s and %s overlap at 0x%X' % (owner[i], name, i))
                owner[i] = name; out[i] = new[i]
    return bytes(out)


def server_before():
    """The MEME2 server b31d7b34 the source package was built from (always with the shipped name list)."""
    import build_cutscene_night_candidate as cand, build_meme2_package as meme2
    return meme2.build_server(cand.base('server'))[0]


def server_final(before):
    """before (MEME2) -> package server: selection chain, review fixes, then the current meme names.

    17.11. late (user wish): meme-names.json changed. The whole chain (MEME2 b31d7b34, 0.7.13 base 75109eda) keeps the
    shipped list; only the name pool is swapped at the very end (meme_env_adapter.replace_names)."""
    import meme_env_adapter as meme_env, meme_names_adapter as mna
    server, sr = sel.server_image(before)
    server = server_review_fixes(server)
    finish = None
    if RACE_FIRST_HUMAN_151: server, finish = racefin.patch_server(server, only_1_51=True)
    names = mna.load_names()
    server = meme_env.replace_names(server, names, mna.load_names(mna.SHIPPED_FILE))
    return server, dict(sr, review_fixes=['S1 ai gate 2..4 humans', 'S3 1.51 auto retry 2..4'], train_1_2_success_first_human=True,
                        meme_names=names, race_first_human_finish_151=finish)


def server_0713_base():
    """The exact shipped 0.7.13 server 75109eda: rebuilt with the milestone table as shipped (no ANY_HUMAN nodes)."""
    import qte_host_milestones_race as mile
    saved = mile.SYNC_GUIDS, getattr(mile, 'ANY_HUMAN', ())
    mile.SYNC_GUIDS = tuple(x for x in saved[0] if x[1] not in saved[1]); mile.ANY_HUMAN = ()
    try: base = sel.server_image(server_before())[0]
    finally: mile.SYNC_GUIDS, mile.ANY_HUMAN = saved
    if sha(base) != SERVER_0713: raise ValueError('rebuilt 0.7.13 base is not 75109eda')
    return base


def final_images(before_client, before_server):
    """Package client and server. Without SWITCHES exactly client_image/server_final (0.7.14: 56dfa7c9/d6c61db3).
    02.12.: 0.7.15-EXPERIMENT and the public 0.7.15-TEST get the same experiment_switches images (nothing depends on VERSION)."""
    client, cr = client_image(before_client); server, sr = server_final(before_server)
    if SWITCHES:
        import experiment_switches as x
        client, xc = x.client(client); server, xs = x.server(server)
        client, fc, server, fs = fixes_151_on_switch_images(client, server)
        cr, sr = dict(cr, experiment=xc, fixes_151=fc), dict(sr, experiment=xs, fixes_151=fs)
    if VERSION in ('0.7.24-TEST', '0.7.25-TEST', '0.7.26-TEST'):
        import public_0724_images
        return public_0724_images.final_images(client, cr, server, sr)
    if VERSION == '0.7.23-TEST':
        import public_0723_images
        return public_0723_images.final_images(client, cr, server, sr)
    if VERSION == '0.7.22-TEST':
        import public_0722_images
        return public_0722_images.final_images(client, cr, server, sr)
    return client, cr, server, sr


def fixes_151_on_switch_images(client, server):
    """06.12.2026 (live 14:36-15:03, SCHWARZBILD-151-2026-12-06.md): two 1.51 black-screen fixes rewritten in place on
    top of the switch images, because their blocks are part of the exact 0.7.14 layer (56dfa7c9/d6c61db3) that
    experiment_switches.client/server require byte for byte.
      client INTRO_SKIP_151: the intro_catchup code at .handbk+INTRO_OFFSET becomes make_code(..., skip_151=True)
             (old code byte-exact plus 0xCC padding up to the switch routine; the new code must fit in front of it, its
             new counter SKIP_151 must stay in front of ROADBLOCK_DATA).
      server REWIND_RETRY_151: the S3 code in .rstmode becomes server_code(..., wreck_retry, rewind_retry=True) (same
             length; old code byte-exact).
    Returns (client, client_info, server, server_info); writes nothing."""
    from pe_image_readonly import PE32
    import manual_retry_server_n_fix as s3, tunnel1341_catchup_adapter as t41
    fc, fs = {}, {}
    client = None if client is None else bytearray(client)          # None: leave that side out (tests)
    server = None if server is None else bytearray(server)
    if INTRO_SKIP_151 and client is not None:
        pe = PE32(bytes(client)); names = {s['name']: pe.base + s['rva'] for s in pe.sections}
        code, data = names['.handbk'], names['.handbkd']
        room = fix_switches.INIT_OFFSET - INTRO_OFFSET
        old = intro.make_code(code + INTRO_OFFSET, data + INTRO_DATA, code)
        new = intro.make_code(code + INTRO_OFFSET, data + INTRO_DATA, code, skip_151=True)
        if len(new) > room: raise ValueError('intro code with skip_151 overlaps the switch routine')
        if INTRO_DATA + intro.DATA_SIZE > ROADBLOCK_DATA: raise ValueError('intro data with skip_151 overlaps the roadblock data')
        off = pe.offset(code + INTRO_OFFSET, room)
        size = len(new)
        cur, old, new = bytes(client[off:off + room]), old + b'\xcc' * (room - len(old)), bytearray(new + b'\xcc' * (room - len(new)))
        # the switch layer's code 7 (tunnel1341_catchup_adapter) put 'call S2; nop' on three reads of this code: they
        # must sit at the same offsets in the new code (skip_151 is inserted behind them) and are carried over
        expect = bytearray(old)
        for site in t41.INTRO_SITES:
            at = site - code - INTRO_OFFSET
            if not 0 <= at <= room - 6 or new[at:at + 6] != old[at:at + 6]: raise ValueError('code 7 site %X moved' % site)
            if cur[at] != 0xE8 or cur[at + 5] != 0x90: raise ValueError('code 7 site %X is not call; nop' % site)
            expect[at:at + 6] = new[at:at + 6] = cur[at:at + 6]
        if cur != bytes(expect): raise ValueError('intro code is not the 0.7.14 block plus the three code 7 sites')
        client[off:off + room] = new
        fc['intro_skip_151'] = dict(code=hex(code + INTRO_OFFSET), size=hex(size), counter=hex(data + INTRO_DATA + intro.SKIP_151))
    if REWIND_RETRY_151 and server is not None:
        if not WRECK_RETRY_151: raise ValueError('REWIND_RETRY_151 builds on WRECK_RETRY_151')
        pe = PE32(bytes(server)); sec = {s['name']: s for s in pe.sections}
        code, data = pe.base + sec['.rstmode']['rva'], pe.base + sec['.rststat']['rva']
        old = s3.server_code(code, data, wreck_retry=True)
        new = s3.server_code(code, data, wreck_retry=True, rewind_retry=True)
        if len(new) != len(old) or sec['.rstmode']['virtual_size'] != len(old): raise ValueError('.rstmode length changed')
        off = pe.offset(code, len(old))
        if bytes(server[off:off + len(old)]) != old: raise ValueError('.rstmode is not the 0.7.14 S3 code')
        server[off:off + len(new)] = new
        diff = [hex(code + i) for i in range(len(old)) if old[i] != new[i]]
        fs['rewind_retry_151'] = dict(code=hex(code), changed=diff[0] + '..' + diff[-1])
    return (None if client is None else bytes(client)), fc, (None if server is None else bytes(server)), fs


EXPERIMENT_NOTES = {
 'de': """# Experiment 0.7.15 (privat, NICHT veröffentlichen)

Basis ist das unveränderte Paket 0.7.14 (Client 56dfa7c9, Server d6c61db3). Dazu kommen die Kandidaten aus der
Nacht vom 18.11. und vom 25.11. Jeder ist **experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=<Buchstabe>**.
Mehrere Buchstaben gehen zusammen, z. B. `THERUN_FIX_OFF=AJ`. Die alten Buchstaben P, R, S gelten weiter.
Die Variable vor dem Start des Launchers setzen (gleiche Konsole), Spiel und Server erben sie.
Seit 25.11. gibt es dafür auch den Launcher-Abschnitt „Experimentelle Fixes“ (Häkchen = an). Empfehlung für den
ersten Test: **H, Q, E, O, 6, 8, 0 und F aus** (`THERUN_FIX_OFF=HQEO680F`), das ist die Vorauswahl im Launcher.

## Client
- **A – F1 Startplatz-Alias (Hybrid):** Szenen-Links auf den Solo-Startplatz zeigen beim Host auf das eigene Auto,
  bei den anderen nur weit weg vom Start (1.51-Sprung-Wegpunkt). Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=A.
  Seit 05.12. gehört dazu der **1.51-Szenentausch**: In den 1.51-Szenen spielt auf jedem Bildschirm der Mensch auf #2
  (mit 5 an der Host) den Helden, der KI-Camaro auf #7 den geparkten Wagen. Zeile `scswap`. THERUN_FIX_OFF=A schaltet
  Alias und Tausch zusammen ab (dann ist wieder der Camaro der Held). Den End-Sprung deckt der Tausch noch nicht ab.
- **T – 1.51 Sprung-Spur:** Die Sprung-Animation bewegt das eigene Auto statt Startplatz #7.
  Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=T.
- **U – 1.51 Übernahme vor dem Sprung:** KI-Übernahme und Sprung-Kamera nur für den Spieler am Trigger.
  Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=U.
- **Q – .qtelbus in allen Modi:** Die Helden-Figur der Szene ist auf jedem Client die eigene, auch in Renn-Intros.
  Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=Q.
- **J – Jack im eigenen Auto (J2):** Jack wird an das Auto gehängt, das der Spieler der Figur fährt.
  Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=J.
- **K – Szenen-Kamera (K1):** Der Gast überspringt die drei 1.51-Innenraum-Einstellungen im Intro.
  Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=K.
- **E – Stage-Ende:** Am Ende einer Stage (z. B. 12.C Uris Garage) geht es im Koop direkt ins nächste Kapitel,
  ohne Umweg über Menü und Kartenansicht. Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=E.
- **G – 1.51-Rennstart wie im Solo:** An der Garagen-Ausfahrt kein zweiter, schiefer Teleport mehr, sondern die
  Solo-Fahrlinie mit Tempo. An der Bergkuppe fährt der Host die Startanimation des Helden, der Gast die seines
  Startplatzes. Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=G.
  Seit 05.12. (Nacht): Wer am Ende des Intros nicht an der Ausfahrt ist, wird auf seiner Spur in Fahrtrichtung der
  Straße eingesetzt und fährt mit 27 m/s in diese Richtung los. Vorher stand das Auto schräg und wurde stur nach
  Norden geschoben.
- **B – 1.51 Hügel-Tor (25.11.):** Die Bergkuppen-Szene (Zeitlupe, KI-Bremse, Kameras) bekommt nur, wer wirklich an
  der Kuppe ist. Wer weit dahinter fährt, behält die Steuerung. Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=B.
- **Z – Szenen-Lade-Halt (25.11.):** Eine Szene startet erst, wenn ihr Abschnitt bei dir geladen ist (1.1, 3.3, 10.6,
  13.41; 10.31 nur Zähler). Ersetzt den 10.6-Zug-Fix. Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=Z.
- **Y – 3.52 Jack-Figur (25.11.):** Hing Jack am Rastpunkt an der falschen Figur, wird er neu angezeigt, sobald deine
  eigene Figur da ist. Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=Y.
  Seit 05.12. bleibt Jack auch in Szenen sichtbar, die aus dem Auto starten (1.51- und 13.41-Intro, Schluss-Szene nach
  dem letzten Rennen), auf jedem Client, auch der Fahrer des Mitspielers. Im normalen Rennen bleiben die Fahrer
  unsichtbar wie bisher. Zeile `jkshow`; THERUN_FIX_OFF=Y schaltet das mit ab.
- **M – 13.41 Tunnel-Minikarte (25.11.):** Im U-Bahn-Tunnel bleibt die Minikarte unsichtbar, gilt aber nicht mehr als
  „keine Steuerung“ (kein 30-fps-Limit, keine KI). Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=M.
- **W – Übernahme-Tor als Tabelle (25.11.):** KI-Übernahme und Szene nur für den Spieler am Auslöser in 1.2, 2.5, 3.3,
  5.1, 10.5, 12.2 und 12.32 (1.51 bleibt U). Gehört zu I auf dem Server. Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=W.
- **X – Spur-Tabelle (25.11.):** Intro-Spuren in 2.5, 6.1 und 6.21 bewegen das Host-Auto statt des leeren Startplatzes.
  Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=X.
- **2 – Checkpoint-Timer (26.11.):** Der gemeinsame Timer zeigt deine eigene Zeit, nicht die von Spieler 0 (sonst
  springt oder steht er beim Spieler, der nicht ID 0 hat). Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=2.
- **3 – Eliminator nach Retry (26.11.):** Der neue Gegner nach einem Retry kommt an. Verworfen wird nur noch der
  doppelte START des Gegners, gegen den gerade läuft. Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=3.
- **7 – 13.41-Tunnel: Nachholen je Spieler (27.11.):** Wer bei der ersten Einfahrt in den U-Bahn-Tunnel mindestens 60 m
  hinter dem Führenden ist, wird nach 4,5 s 8 m hinter ihn gesetzt, mit seinem Tempo, auch mit M an. Wer schon drin
  ist, wird nie versetzt. Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=7 (dann wie bisher: mit M
  kein Nachholen). Vergleich: THERUN_FIX_OFF=9 lässt nur den echten Minikarten-Zustand an, nachgeholt wird dann wie
  ohne M erst bei der ersten Ausfahrt.
  Seit 27.11. abends (Nachbesserung): Führender ist, wer zuerst in den Tunnel einfährt (Abstand zur Einfahrt), nicht der
  Schnellste; ein frühes Wiedereinblenden der Minikarte beendet das Nachholen nicht mehr (höchstens 12 s).
  Seit 29.11.: Nach einem Retry oder Neustart in 13.41 (Unfall, Festnahme, Zurückspulen, Retry aus dem Pausemenü)
  wird das Nachholen neu vorbereitet. Ein Teleport mit der Einordnung vom Lauf davor kommt nicht mehr vor. Mit
  THERUN_FIX_OFF=9 läuft diese Prüfung nicht.
  Seit 05.12.: Am Ende der ersten Zug-Szene („One Last Shot“) wird niemand mehr nachgeholt (Zeile `7blk`).
- **6 – Garagenautos im Spiel freischalten (27.11. abends):** Das Spiel schaltet die Garagenautos selbst frei, mit denselben
  Werten wie bisher `Unlock-Coop-Garage.ps1`. Der Launcher startet dieses Hintergrund-Skript (PowerShell mit
  Speicherzugriff auf das Spiel) dann nicht mehr. Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=6
  (dann läuft das Skript wie bisher).
  Testfunktion, deshalb in der Vorauswahl **aus**; das Skript bleibt der Standard.
  Seit 27.11. spät mit **automatischem Rückfall:** Das Spiel meldet seinen Stand auf einer eigenen Speicherseite, der
  Launcher liest nur diese (kein Zugriff auf den Spielprozess). Meldet das Spiel einen Fehler im Autokatalog, oder ist
  120 s nach dem ersten Level nichts freigeschaltet, startet der Launcher `Unlock-Coop-Garage.ps1` wie bisher
  (`launcher.log`: `garage-unlock … mode=fallback`).
  Seit 29.11. schaltet 6 auch **im Menü vor der ersten Stage** frei (eine zweite Stelle im Spiel, die schon im Frontend
  läuft). Die Seite im Menü zählt für den Rückfall nicht mehr als Level: Die 120 s beginnen erst mit dem ersten Level
  (Arbeitsspeicher ab 600 MB) oder mit der ersten Prüfung nach der LAN-Verbindung.
  Zum Testen den Haken bei 6 setzen bzw. `THERUN_FIX_OFF=QEHO80F`.
- **8 – QTE-Spiegel über eine eigene Seite des Spiels (29.11.):** Das Spiel legt für die QTE-Daten eine eigene
  Speicherseite an. Der Launcher startet dann `qte_mirror_shm.ps1`, das nur diese Seite liest und schreibt, ohne Zugriff
  auf den Spielprozess. Kommt die Seite nicht (spätestens 120 s nach dem ersten Level), startet automatisch der bisherige
  Spiegel `qte_mirror_net.ps1` (`launcher.log`: `qte-mirror … mode=fallback`). Testfunktion, in der Vorauswahl **aus**
  (dann `qte_mirror_net.ps1` wie bisher). Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=8.
  Zum Testen den Haken bei 8 setzen bzw. `THERUN_FIX_OFF=QEHO60F`.

**Quit und Select (05.12., ohne Buchstabe):** „Quit to Menu“ im Pausemenü bringt im LAN alle ins Hauptmenü, statt im
Softlock zu hängen. Select setzt auch in 1.51 nur das eigene Auto auf die Straße, statt die Mission für alle neu zu
laden; die gemeinsame Rettung bleibt Pause → Retry. Alle Codes sind vergeben, darum gibt es keinen Haken. Zeile
`qsel`. Experimentell, nicht live geprüft; zurück nur mit dem vorigen Bau.

**Szenenkameras und Absturz-Schutz im 1.51-Intro (05.12. Nacht, ohne Buchstabe):** Seit Jack in den Szenen sichtbar
ist, liefen die Szenenkameras im LAN mit dem Helden-Auto mit. Beim Host flog die Kamera dabei weit weg (Dauer-LOADING
über der Bucht), beim Gast stürzte das Spiel am Ende des Intros ab. Seit 06.12. bleiben die Szenenkameras nur beim Host
fest in der Welt, wie in den Bauten vor dem 05.12. (sein eigenes Auto fährt den Heldenweg). Beim Gast folgen sie wie im
Original dem Host-Auto, damit er das Herausfahren sieht. Jack bleibt sichtbar, Einzelspieler unverändert. Eine schon
abgebaute Kamera wird übersprungen, statt abzustürzen; wo das Spiel nicht abstürzen würde, ändert sich nichts. Zeile
`pcguard` (`loops_skipped`: Bilder mit festen Kameras beim Host, `skipped`: abgefangene Fälle beim Gast, `role`).
Experimentell, nicht live geprüft; zurück nur mit dem vorigen Bau.

**Kein Schwarzbild mehr nach Crash oder Start in 1.51 (06.12., ohne Buchstabe):** In 1.51 setzt das Spiel ein
verunfalltes Auto selbst zum Checkpoint zurück (unbegrenzte Resets). Der Server ließ diese Rücksetzung bisher nicht zu,
der Betroffene blieb schwarz. Jetzt startet sie das Event für alle neu, wie ein Unfall in jedem anderen Rennen
(Server, live geprüft am 06.12.). Außerdem setzt der Intro-Aufholer in 1.51 kein Auto mehr nach dem Intro um, weil
der Rennstart dort die Plätze schon selbst setzt; der doppelte Teleport löste direkt nach dem Start dieselbe
Rücksetzung aus (Client, Zeile `intro` `skip_151`). Andere Rennen unverändert. Select setzt weiter nur das eigene Auto
zurück. Experimentell; zurück nur mit dem vorigen Bau.

**Checkpoint-Musik in Zeitrennen (06.12., ohne Buchstabe):** Bisher wechselte die Musik beim ersten Spieler am Checkpoint
in den nächsten Abschnitt, und jeder weitere Spieler am selben Checkpoint startete den Abschnitt bei allen von vorn. Jetzt
geht im verbundenen LAN-Client eine Stufe nur nach oben; Stufe 1 (Start, Neustart) und das Weiterspielen nach einem
Unfall gehen wie bisher durch. Am letzten Checkpoint fällt die doppelte Wiederholung aus dem Solo weg. Solo unverändert.
Zeile `cpmusic` (`dropped`: verworfene Wiederholungen, `stage`). Experimentell, nicht live geprüft; zurück nur mit dem
vorigen Bau.

## Server (nur der Host-Server zählt)
- **H – Renn-Outro ohne Gruppenversatz:** Niemand wird am Rennende hinter den Host teleportiert.
  Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=H.
- **V – 3.52 Festnahme einmal pro Lauf:** Die zweite Festnahme startet den Zaun nicht mehr für alle neu.
  Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=V.
- **I – Eingabesperre pro Spieler (25.11.):** Gas, Bremse und Lenkung sperrt eine Szene nur beim Spieler am Auslöser
  (2.5, 3.3, 12.2, 12.32). Gehört zu W, beide zusammen an oder aus. Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=I.
- **N – kein Abschnitts-Sprung nach Retry (25.11.):** In 11.4 und 13.4 starten nach einem Unfall alle gemeinsam am Start.
  Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=N.
- **O – Aussteigen für alle (25.11., nur Live-Test):** In 3.53, 10.5 und 10.6 steigen alle Menschen aus, nicht nur einer.
  Empfohlen aus. Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=O.
- **C – Autowahl wartet auf alle (26.11.):** In 1.3, 3.53, 11.C und 12.C geht die Autowahl erst weiter, wenn alle
  Menschen, die noch da sind, ihr Auto bestätigt haben; jeder fährt sein eigenes. Wer die Garage verlässt, blockiert
  nicht mehr: Freigabe bei der nächsten Bestätigung. Die Frist von 90 s ist der eigene Code 4. Hängt die Garage
  trotzdem (4 aus oder nach 90 s geht es nicht weiter), Sitzung beenden und den Server mit C aus neu starten.
  Seit 27.11. verschwinden die 5 Garagenautos erst, wenn alle bestätigt haben oder die Autowahl freigegeben wird
  (auch über die Frist 4); vorher räumte die erste Bestätigung sie für alle weg. Kein eigener Code, gehört zu C.
  Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=C.
- **L – Team-Ziel 1.2 und 11.4 (26.11.):** Der erste Mensch im Ziel beendet das Rennen für alle (wie 1.51).
  Seit 05.12. auch **13.41**: Kommt der erste Mensch vor dem Gegner an, gewinnen alle gemeinsam.
  Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=L (dann gilt das nur in 1.51, wie in 0.7.14).
- **1 – Team-Ziel in Checkpoint-Rennen (26.11.):** In 2.1, 2.3B, 4.1, 6.22, 9.22 und 12.32 beendet der erste Mensch im
  Ziel das Rennen für alle. Wer nur dank der Team-Zeit noch fährt, bekommt das Zeitkonto eines Mitspielers, der im
  Ziel oder mindestens so weit ist; ohne Zeit bei allen bleibt es Verlust.
  Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=1 (dann wartet das Rennen auf alle wie bisher).
- **4 – Frist für die Autowahl (26.11.):** Mit C an geht es spätestens 90 s nach der ersten Bestätigung weiter wie im
  Original. Wer dann noch wählt, behält sein altes Auto. Ohne C wirkungslos.
  Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=4 (dann wartet C ohne Frist).
- **5 – Startplätze für Spieler 3 und 4 (26.11.):** Spieler 3 und 4 starten in 33 von 39 Story-Rennen hinter dem Feld
  statt auf dem Platz einer KI oder des Rivalen. Spieler 1 und 2 stehen wie bisher.
  Seit 05.12. gehört auch **1.51** dazu (S1-neu): Der Host startet auf #2, der Gast auf #1, die KI behält den
  Helden-Platz #7. Der Host fährt damit normal (der alte S1 vom 02.12. setzte ihn auf #7 und gab ihm die geskriptete
  Solo-Fahrt). Zum Helden der Szenen macht ihn der Tausch unter A. Der Host wird über seinen Spitznamen erkannt; passt
  der nicht, nimmt der erste Mensch der Spielerliste #2. Gehört zu G und A.
  Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=5 (dann wie bisher, auch in 1.51).
- **0 – 3.52 Verkehrs-Ende wartet auf alle (29.11.):** In 3.52 (Vegas, zu Fuß durch den Verkehr) endet die Mission am
  Verkehrs-Ende erst, wenn alle Menschen dort angekommen sind; wer zuerst ankommt, wartet. Kommt jemand nicht an (z. B.
  nach einem Absturz), geht es nach höchstens 20 s weiter. Bisher beendete der Erste 3.52 für alle. Testfunktion, in der
  Vorauswahl **aus**. Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=0.
  Zum Testen den Haken bei 0 setzen bzw. `THERUN_FIX_OFF=QEHO68F`.
- **F – Garagenautos über eine Seite statt Prozesszugriff (29.11.):** Das Garage-Fenster des Hosts legt eine eigene
  Speicherseite an und schreibt die gewählten Autos dort hinein; der Server liest sie bei jedem Spawn selbst und hält sie
  auch nach Retry und Checkpoint. Das Fenster greift dann nicht mehr in den Server-Prozess. Öffnet der Server die Seite
  nicht (spätestens 20 s, nachdem du im Rennen bist), schreibt das Fenster automatisch wie bisher (`launcher.log`:
  `garage-server … mode=fallback`). Gäste wählen wie bisher über das Fenster des Hosts. Testfunktion, in der Vorauswahl
  **aus**. Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=F.
  Zum Testen den Haken bei F setzen bzw. `THERUN_FIX_OFF=QEHO680`.
- **D – Absturz-Schutz nach einem Level-Wechsel (02.12.):** Nach jedem Level-Wechsel (Rückkehr ins Menü, „Continue The
  Run“, Abspann) wartet der Server, bis jeder Mensch „bereit“ meldet. Kam das 60 s lang nicht, wollte er die Nachzügler
  über EA-Blaze entfernen und stürzte im LAN ab (zweimal am 02.12.). Mit D wartet er einfach weiter. In der Vorauswahl
  **an**. Experimentell, nicht live geprüft, abschaltbar mit THERUN_FIX_OFF=D (dann stürzt der Server wie bisher ab).

**Garage-Fenster (29.11.):** `Garage-Core.ps1` ist aufgeteilt. Das Schreiben in den Server steckt jetzt in
`Garage-ServerWrite.ps1` (lädt nur der Host), der Foto-Download in `Garage-PhotoDownload.ps1`. Ein ungenutzter alter
Pfad (ASI-Modul) ist entfernt. Der Host öffnet den Server einmal je Serverprozess statt jede Sekunde neu, und der
QTE-Spiegel des Hosts öffnet das Spiel nur noch zum Lesen. Bedienung und Funktion wie bisher.

**Starter ohne .vbs (26.11., weniger Fehlalarme im Virenschutz):** `Launch-Coop.cmd`, `Garage-Fenster.cmd`,
`Partner-Fenster.cmd` und `Install.cmd` öffnen dieselben Fenster wie bisher. Beim Start erscheint kurz ein
minimiertes Konsolenfenster in der Taskleiste, das sich wieder schließt; die vier `.vbs` gibt es nicht mehr.
Alte Verknüpfungen auf eine `.vbs` stellt der Installer auf den neuen Starter um. Setup.exe öffnet die Installation
über ein minimiertes Konsolenfenster statt verdeckt. Bericht: VIRENSCHUTZ-FEHLALARME-2026-11-26.md (Projekt).

Seit 26.11. darf THERUN_FIX_OFF auch Ziffern 0–9 enthalten; seit 29.11. sind alle zehn vergeben (Ziffern, keine
Zahlwörter wie „eins“). Seit 02.12. ist auch D vergeben (Absturz-Schutz, vorher reserviert), damit sind alle 33 Codes
im Launcher belegt; die Auswahl im Launcher darf bis zu 63 Zeichen haben, Spiel und Server bekommen je nur ihren Teil
(höchstens 31).

**Direktes Update (06.12.):** Das Paket aktualisiert auch das vorige Experiment (Client cf59dba1, Server 79b74f3e)
direkt. Der Installer sichert die ersetzten EXEs vorher; `Restore-Installation` geht dann auf genau diesen Stand zurück.

""",
 'en': """# Experiment 0.7.15 (private, do NOT publish)

Based on the unchanged 0.7.14 package (client 56dfa7c9, server d6c61db3) plus the candidates of 18 Nov and
25 Nov. Each is **experimental, not live-tested, can be switched off with THERUN_FIX_OFF=<letter>**. Several
letters work together, e.g. `THERUN_FIX_OFF=AJ`. The old letters P, R, S still apply. Set the variable before
starting the launcher (same console); game and server inherit it.
Since 25 Nov the launcher also has an 'Experimental fixes' section (ticked = on). Recommendation for the first
test: **H, Q, E, O, 6, 8, 0 and F off** (`THERUN_FIX_OFF=HQEO680F`), which is the launcher's preset.

## Client
- **A – F1 start-grid alias (hybrid):** scene links to the solo grid slot point to the own car on the host, on the
  others only far from the start (1.51 jump waypoint). Experimental, not live-tested, switch off with THERUN_FIX_OFF=A.
  Since 5 Dec it includes the **1.51 scene swap**: in the 1.51 scenes the human on #2 (the host with 5 on) plays the
  hero on every screen, the AI Camaro on #7 the parked car. Row `scswap`. THERUN_FIX_OFF=A switches alias and swap off
  together (then the Camaro is the hero again). The swap does not cover the final jump yet.
- **T – 1.51 jump track:** the jump animation moves the own car instead of grid slot #7.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=T.
- **U – 1.51 takeover before the jump:** AI takeover and jump camera only for the player at the trigger.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=U.
- **Q – .qtelbus in every mode:** the scene's hero figure is the local one on every client, also in race intros.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=Q.
- **J – Jack in his own car (J2):** Jack is parented to the car the figure's player drives.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=J.
- **K – scene camera (K1):** the guest skips the three 1.51 in-car shots of the intro.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=K.
- **E – stage end:** at the end of a stage (e.g. 12.C Uri's garage) co-op goes straight to the next chapter,
  without the trip through the menu and map view. Experimental, not live-tested, switch off with THERUN_FIX_OFF=E.
- **G – 1.51 race start like solo:** at the garage exit no second, crooked teleport any more, but the solo driving
  line with speed. At the hilltop the host drives the hero's start animation, the guest the one of his grid slot.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=G.
  Since 5 Dec (night): whoever is not at the garage exit when the intro ends is placed on their lane facing along the
  road and starts at 27 m/s in that direction. Before, the car stood at an angle and was pushed due north.
- **B – 1.51 hilltop gate (25 Nov):** the hilltop scene (slow motion, AI brake, cameras) only for the player who is
  really at the hilltop; whoever is far behind keeps control. Experimental, not live-tested, switch off with THERUN_FIX_OFF=B.
- **Z – scene-load hold (25 Nov):** a scene starts only once its section is loaded on your PC (1.1, 3.3, 10.6, 13.41;
  10.31 counters only). Replaces the 10.6 train fix. Experimental, not live-tested, switch off with THERUN_FIX_OFF=Z.
- **Y – 3.52 Jack figure (25 Nov):** if Jack was attached to the wrong figure at the rest point, he is shown again
  once your own figure exists. Experimental, not live-tested, switch off with THERUN_FIX_OFF=Y.
  Since 5 Dec Jack also stays visible in scenes that start from the car (1.51 and 13.41 intro, final scene after the
  last race), on every client, the teammate's driver too. In the normal race the drivers stay hidden as before. Row
  `jkshow`; THERUN_FIX_OFF=Y switches it off as well.
- **M – 13.41 tunnel minimap (25 Nov):** in the subway tunnel the minimap stays hidden but no longer counts as 'no
  control' (no 30 fps cap, no AI). Experimental, not live-tested, switch off with THERUN_FIX_OFF=M.
- **W – takeover gate table (25 Nov):** AI takeover and scene only for the player at the trigger in 1.2, 2.5, 3.3, 5.1,
  10.5, 12.2 and 12.32 (1.51 stays U). Belongs to I on the server. Experimental, not live-tested, switch off with THERUN_FIX_OFF=W.
- **X – track table (25 Nov):** intro tracks in 2.5, 6.1 and 6.21 move the host's car instead of the empty grid slot.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=X.
- **2 – checkpoint timer (26 Nov):** the shared timer shows your own time, not the one of player 0 (otherwise it jumps
  or stands still for the player who does not have ID 0). Experimental, not live-tested, switch off with THERUN_FIX_OFF=2.
- **3 – Eliminator after a retry (26 Nov):** the new rival after a retry gets through. Only a duplicate START of the
  rival who is running is dropped. Experimental, not live-tested, switch off with THERUN_FIX_OFF=3.
- **7 – 13.41 tunnel: catch-up per player (27 Nov):** whoever is at least 60 m behind the leader at the first entry into
  the subway tunnel is put 8 m behind him after 4.5 s, with his speed, also with M on. Whoever is already inside is
  never moved. Experimental, not live-tested, switch off with THERUN_FIX_OFF=7 (then as before: with M no catch-up).
  Comparison: THERUN_FIX_OFF=9 keeps only the real minimap state, the catch-up then happens at the first exit as
  without M.
  Since 27 Nov, evening (follow-up): the leader is whoever enters the tunnel first (distance to the entry), not the fastest;
  an early re-show of the minimap no longer ends the catch-up (at most 12 s).
  Since 29 Nov: after a retry or restart in 13.41 (crash, busted, rewind, retry from the pause menu) the catch-up is
  prepared afresh; a teleport with the placement of the run before no longer happens. With THERUN_FIX_OFF=9 this check
  does not run.
  Since 5 Dec nobody is caught up at the end of the first train scene ('One Last Shot') any more (row `7blk`).
- **6 – garage cars unlocked in the game (27 Nov, evening):** the game unlocks the garage cars itself, with the same values as
  `Unlock-Coop-Garage.ps1` so far. The launcher then no longer starts this background script (PowerShell with memory
  access to the game). Experimental, not live-tested, switch off with THERUN_FIX_OFF=6 (then the script runs as before).
  Test function, therefore **off** in the preset; the script stays the default.
  Since 27 Nov, late, with an **automatic fallback:** the game reports its state on a memory page of its own, the launcher
  only reads that page (no access to the game process). If the game reports a bad car catalog, or 120 s after the first
  level nothing is unlocked, the launcher starts `Unlock-Coop-Garage.ps1` as before (`launcher.log`:
  `garage-unlock … mode=fallback`).
  Since 29 Nov 6 also unlocks **in the menu before the first stage** (a second place in the game that already runs in
  the frontend). The page in the menu no longer counts as a level for the fallback: the 120 s start with the first
  level (working set from 600 MB) or with the first check after the LAN connection. To test it tick 6 or use
  `THERUN_FIX_OFF=QEHO80F`.
- **8 – QTE mirror over a page of the game's own (29 Nov):** the game creates a memory page of its own for the QTE data.
  The launcher then starts `qte_mirror_shm.ps1`, which only reads and writes that page, without access to the game
  process. If the page does not appear (at the latest 120 s after the first level), the previous mirror
  `qte_mirror_net.ps1` starts automatically (`launcher.log`: `qte-mirror … mode=fallback`). Test function, **off** in the
  preset (then `qte_mirror_net.ps1` as before). Experimental, not live-tested, switch off with THERUN_FIX_OFF=8.
  To test it tick 8 or use `THERUN_FIX_OFF=QEHO60F`.

**Quit and Select (5 Dec, no letter):** 'Quit to Menu' in the pause menu takes everybody in LAN to the main menu
instead of a softlock. Select resets only your own car to the road, in 1.51 too, instead of reloading the mission for
everybody; the shared rescue stays pause → Retry. All codes are taken, so there is no tick box. Row `qsel`.
Experimental, not live-tested; the way back is the previous build.

**Scene cameras and crash guard in the 1.51 intro (5 Dec night, no letter):** since Jack is visible in scenes, the
scene cameras in LAN moved along with the hero car. On the host the camera flew far away (endless LOADING over the
bay), on the guest the game crashed at the end of the intro. Since 6 Dec the scene cameras stay fixed in the world only
on the host, as in the builds before 5 Dec (its own car drives the hero path). On the guest they follow the host car as
in the original, so the guest sees it drive out. Jack stays visible, single player is unchanged. A camera that is
already torn down is skipped instead of crashing; where the game would not crash, nothing changes. Row `pcguard`
(`loops_skipped`: frames with fixed cameras on the host, `skipped`: caught cases on the guest, `role`). Experimental,
not live-tested; the way back is the previous build.

**No black screen after a crash or the start in 1.51 (6 Dec, no letter):** in 1.51 the game rewinds a crashed car to
the checkpoint by itself (unlimited resets). The server used to refuse that rewind and the player stayed black. Now it
restarts the event for everybody, like a crash in every other race (server, live-checked on 6 Dec). Also, the intro
catch-up no longer moves a car after the 1.51 intro, because the race start already places the cars there; the double
teleport triggered the same rewind right after the start (client, row `intro` `skip_151`). Other races are unchanged.
Select still resets only your own car. Experimental; the way back is the previous build.

**Timed-race checkpoint music (6 Dec, no letter):** the music used to move to the next section when the first player
passed a checkpoint, and every further player at the same checkpoint restarted the section for everybody. Now a stage
only moves up in a connected LAN client; stage 1 (start, restart) and resuming after a crash pass as before. The double
repeat at the last checkpoint from single player is left out. Single player is unchanged. Row `cpmusic` (`dropped`:
dropped repeats, `stage`). Experimental, not live-tested; the way back is the previous build.

## Server (only the host's server counts)
- **H – race outro without group offset:** nobody is teleported behind the host at the race end.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=H.
- **V – 3.52 custody once per run:** the second custody no longer restarts the fence for everybody.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=V.
- **I – input lock per player (25 Nov):** a scene locks throttle, brake and steering only for the player at the trigger
  (2.5, 3.3, 12.2, 12.32). Belongs to W, switch both together. Experimental, not live-tested, switch off with THERUN_FIX_OFF=I.
- **N – no section warp after a retry (25 Nov):** in 11.4 and 13.4 everybody restarts together at the start after a crash.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=N.
- **O – leave the car for everybody (25 Nov, live test only):** in 3.53, 10.5 and 10.6 every human leaves the car, not
  just one. Recommended off. Experimental, not live-tested, switch off with THERUN_FIX_OFF=O.
- **C – car select waits for everybody (26 Nov):** in 1.3, 3.53, 11.C and 12.C the car select goes on only after every
  human who is still there confirmed a car; everybody drives his own. Whoever leaves the garage no longer blocks: the
  next confirmation releases it. The 90 s deadline is the own code 4. If the garage still hangs (4 off, or nothing
  happens after 90 s), end the session and restart the server with C off.
  Since 27 Nov the 5 garage cars disappear only when everybody confirmed or the car select is released (also through
  the deadline 4); before, the first confirmation removed them for everybody. No own code, part of C.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=C.
- **L – team finish 1.2 and 11.4 (26 Nov):** the first human at the finish ends the race for everybody (like 1.51).
  Since 5 Dec also **13.41**: if the first human arrives ahead of the rival, everybody wins together.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=L (then only 1.51, as in 0.7.14).
- **1 – team finish in checkpoint races (26 Nov):** in 2.1, 2.3B, 4.1, 6.22, 9.22 and 12.32 the first human at the
  finish ends the race for everybody. Whoever only still drives thanks to the team time gets the time bank of a
  teammate who finished or got at least as far; if nobody has time left it stays a loss.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=1 (then the race waits for everybody as before).
- **4 – deadline for the car select (26 Nov):** with C on it goes on like the original at the latest 90 s after the
  first confirmation. Whoever still chooses keeps the old car. No effect without C.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=4 (then C waits without a deadline).
- **5 – start slots for players 3 and 4 (26 Nov):** players 3 and 4 start behind the field in 33 of 39 story races
  instead of on the slot of an AI car or the rival. Players 1 and 2 stand as before.
  Since 5 Dec it also covers **1.51** (S1-new): the host starts on #2, the guest on #1, the AI keeps the hero slot #7.
  So the host drives normally (the old S1 of 2 Dec put him on #7 and gave him the scripted solo drive). The swap under
  A makes him the hero of the scenes. The host is recognised by his nickname; if it does not match, the first human of
  the player list takes #2. Belongs to G and A.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=5 (then as before, in 1.51 too).
- **0 – 3.52 traffic end waits for everybody (29 Nov):** in 3.52 (Vegas, on foot through the traffic) the mission ends
  at the traffic end only when every human got there; whoever arrives first waits. If somebody does not arrive (e.g.
  after a crash), it goes on after at most 20 s. Before, the first one ended 3.52 for everybody. Test function, **off**
  in the preset. Experimental, not live-tested, switch off with THERUN_FIX_OFF=0.
  To test it tick 0 or use `THERUN_FIX_OFF=QEHO68F`.
- **F – garage cars over a page instead of process access (29 Nov):** the host's garage window creates a memory page of
  its own and writes the chosen cars there; the server reads them itself at every spawn and keeps them after retry and
  checkpoint. The window then no longer writes into the server process. If the server does not open the page (at the
  latest 20 s after you are in the race), the window writes as before automatically (`launcher.log`:
  `garage-server … mode=fallback`). Guests choose through the host's window as before. Test function, **off** in the
  preset. Experimental, not live-tested, switch off with THERUN_FIX_OFF=F.
  To test it tick F or use `THERUN_FIX_OFF=QEHO680`.
- **D – crash guard after a level change (2 Dec):** after every level change (back to the menu, 'Continue The Run',
  credits) the server waits until every human reports 'ready'. If that did not happen for 60 s, it tried to remove the
  stragglers through EA Blaze and crashed in LAN (twice on 2 Dec). With D it simply keeps waiting. **On** in the preset.
  Experimental, not live-tested, switch off with THERUN_FIX_OFF=D (then the server crashes as before).

**Garage window (29 Nov):** `Garage-Core.ps1` is split. Writing to the server is now in `Garage-ServerWrite.ps1`
(loaded by the host only), the photo download in `Garage-PhotoDownload.ps1`. An unused old path (ASI module) is gone.
The host opens the server once per server process instead of every second, and the host's QTE mirror opens the game
for reading only. Same use and function as before.

**Starters without .vbs (26 Nov, fewer virus-scanner false alarms):** `Launch-Coop.cmd`, `Garage-Fenster.cmd`,
`Partner-Fenster.cmd` and `Install.cmd` open the same windows as before. A minimized console window shows up in the
taskbar for a moment and closes again; the four `.vbs` files are gone. The installer points old shortcuts to a
`.vbs` at the new starter. Setup.exe opens the setup through a minimized console window instead of a hidden one.

Since 26 Nov THERUN_FIX_OFF may also contain the digits 0-9; since 29 Nov all ten are assigned (digits, not number
words like 'one'). Since 2 Dec D is assigned, too (crash guard, reserved before), so all 33 launcher codes are taken;
the launcher choice may have up to 63 characters, the game and the server each get only their part (at most 31).

**Direct update (6 Dec):** the package also updates the previous experiment (client cf59dba1, server 79b74f3e)
directly. The installer backs up the replaced EXEs first; `Restore-Installation` then returns to exactly that state.

"""}
# 02.12.2026 (public SWITCHES release): the release notes come from the project root (RELEASE-NOTES-<VERSION>-DE/EN.md) and
# are put in front of the 0.7.14 history (NOTES) in PATCH-NOTES-DE/EN.md, instead of the private EXPERIMENT_NOTES.
RELEASE_NOTES_PLACEHOLDER = {'de': '# v%s\n\nDie Release-Notizen fehlen noch (Platzhalter beim Bau).\n',
                             'en': '# v%s\n\nRelease notes are still missing (placeholder at build time).\n'}
# Inherited notes of earlier internal candidates (source package) that call themselves private / unpublished: a public
# release ships them with a history line on top (content unchanged).
PUBLIC_DOC_SUMMARY = {
    'de': ('# Neu in v{v}\n\n'
           'Story-Koop in 1.51 bis zum Ende (Brücke ohne Absturz), Team-Ziel in 1.2/11.4 und den Checkpoint-Rennen, Autowahl mit\n'
           'eigenem Auto für jeden, Nachholen im 13.41-Tunnel und einzeln abschaltbare Fixes im Launcher („Experimentelle Fixes …“).\n'
           'Alle Änderungen und die bekannten Probleme stehen in **PATCH-NOTES-DE.md** und in den Release-Notes auf GitHub.\n\n'),
    'en': ('# New in v{v}\n\n'
           'Story co-op in 1.51 to the end (bridge without crash), team finish in 1.2/11.4 and the checkpoint races, car select with\n'
           'your own car for everyone, catch-up in the 13.41 tunnel and fixes you can switch off one by one in the launcher\n'
           '("Experimental fixes …"). All changes and the known issues are in **PATCH-NOTES-EN.md** and in the release notes on GitHub.\n\n')}
PUBLIC_README_BLURB = ('> **v{v}.** Story co-op 1.51 to the end, team finish, car select with your own car, catch-up in the 13.41\n'
                       '> tunnel and fixes you can switch off one by one in the launcher. Tested with two local clients on one PC;\n'
                       '> see the release notes for the known issues.\n')
PUBLIC_README_DE = ('## Aktueller Stand auf Deutsch\n\n'
                    'Unser Projekt verbindet Koop-Rennfixes mit Launcher, Garage, Musik-Mix und optional reduziertem Tacho-Hintergrund.\n'
                    'Die veröffentlichten Downloads sind Testversionen. v{v} bringt 1.51 bis zum Ende (Brücke ohne Absturz), Team-Ziel,\n'
                    'Autowahl mit eigenem Auto, Nachholen im 13.41-Tunnel und einzeln abschaltbare Fixes. Offen sind unter anderem das\n'
                    'Helden-Auto in den 1.51-Zwischensequenzen und ein Server-Absturz, wenn nach einem Level-Wechsel 60 s lang nicht alle\n'
                    '„bereit“ melden. Details stehen in den Release-Notes.\n\n'
                    'Autosound-Fixes stammen aus der Definitive Edition.\n\n')
# 03.12.2026 (RELEASE-BAU-ALLGEMEIN-2026-12-03.md): the README/LIESMICH texts of every public switch release ({v} = its
# version). summary: README-DE/EN.md and LIESMICH.md instead of the inherited setup block; blurb: README.md (English, top);
# readme_de: README.md section 'Aktueller Stand auf Deutsch'. 0.7.15-TEST = the published texts above, unchanged.
PUBLIC_DOC_TEXTS = {
    '0.7.15-TEST': dict(summary=PUBLIC_DOC_SUMMARY, blurb=PUBLIC_README_BLURB, readme_de=PUBLIC_README_DE),
    '0.7.16-TEST': dict(   # draft 03.12., like RELEASE-NOTES-0.7.16-TEST-DE/EN.md: not live-tested yet
        summary={
            'de': ('# Neu in v{v}\n\n'
                   'Absturz-Schutz für den Server nach einem Level-Wechsel, in 1.51 ist das Host-Auto der Held der Zwischensequenzen,\n'
                   'und das Nachholen im 13.41-Tunnel ist genauer. Diese drei Fixes sind noch nicht live getestet und lassen sich im\n'
                   'Launcher einzeln abschalten („Experimentelle Fixes …“). Dazu alles aus v0.7.15-TEST (1.51 bis zum Ende, Team-Ziel,\n'
                   'Autowahl, Nachholen im 13.41-Tunnel). Neu aussehend: der Launcher mit Seitenleiste und die Garage mit Tier-Gruppen.\n'
                   'Alle Änderungen und die bekannten Probleme stehen in **PATCH-NOTES-DE.md** und in den Release-Notes auf GitHub.\n\n'),
            'en': ('# New in v{v}\n\n'
                   'A crash guard for the server after a level change, the host\'s car as the hero of the 1.51 cutscenes and a more exact\n'
                   'catch-up in the 13.41 tunnel. These three fixes are not live-tested yet and can be switched off one by one in the\n'
                   'launcher ("Experimental fixes …"). Plus everything from v0.7.15-TEST (1.51 to the end, team finish, car select,\n'
                   'catch-up in the 13.41 tunnel). New look: the launcher with a side bar and the garage with tier groups.\n'
                   'All changes and the known issues are in **PATCH-NOTES-EN.md** and in the release notes on GitHub.\n\n')},
        blurb=('> **v{v}.** Server crash guard after a level change, the host\'s car as the hero of the 1.51 cutscenes and a more\n'
               '> exact catch-up in the 13.41 tunnel, on top of v0.7.15-TEST. The three new fixes are not live-tested yet and can be\n'
               '> switched off in the launcher; see the release notes for the known issues.\n'),
        readme_de=('## Aktueller Stand auf Deutsch\n\n'
                   'Unser Projekt verbindet Koop-Rennfixes mit Launcher, Garage, Musik-Mix und optional reduziertem Tacho-Hintergrund.\n'
                   'Die veröffentlichten Downloads sind Testversionen. v{v} baut auf v0.7.15-TEST auf (1.51 bis zum Ende, Team-Ziel,\n'
                   'Autowahl, Nachholen im 13.41-Tunnel) und bringt einen Absturz-Schutz für den Server nach einem Level-Wechsel, das\n'
                   'Host-Auto als Held der 1.51-Zwischensequenzen und ein genaueres Nachholen im 13.41-Tunnel. Diese drei sind noch nicht\n'
                   'live getestet. Offen sind unter anderem Jack in der Szene nach dem letzten Rennen und das Pausenmenü im Koop. Details\n'
                   'stehen in den Release-Notes.\n\n'
                   'Autosound-Fixes stammen aus der Definitive Edition.\n\n')),
    '0.7.17-TEST': dict(   # 06.12., like RELEASE-NOTES-0.7.17-TEST-DE/EN.md
        summary={
            'de': ('# Neu in v{v}\n\n'
                   '1.51 ohne Schwarzbild nach einem Crash oder dem Rennstart, kein Absturz des Gastes am Ende des Intros, das Host-Auto\n'
                   'als steuerbarer Held, Jack sichtbar in den Zwischensequenzen, „Quit to Menu“ und Select im LAN, Checkpoint-Musik in\n'
                   'Zeitrennen ohne Rücksprung, gemeinsamer Sieg in 13.41. Das Setup bringt die LAN-Basis selbst mit. Die 1.51-Fixes\n'
                   'liefen live, der Rest ist offline geprüft. Alle Änderungen und die bekannten Probleme stehen in **PATCH-NOTES-DE.md**\n'
                   'und in den Release-Notes auf GitHub.\n\n'),
            'en': ('# New in v{v}\n\n'
                   '1.51 without a black screen after a crash or the race start, no guest crash at the end of the intro, the host\'s car as\n'
                   'a drivable hero, Jack visible in cutscenes, "Quit to Menu" and Select in LAN, timed-race checkpoint music without\n'
                   'restarts, a shared win in 13.41. The setup brings the LAN base itself. The 1.51 fixes ran live, the rest is checked\n'
                   'offline. All changes and the known issues are in **PATCH-NOTES-EN.md** and in the release notes on GitHub.\n\n')},
        blurb=('> **v{v}.** 1.51 without black screens or the guest crash, the host\'s car as a drivable hero, Jack visible in\n'
               '> cutscenes, Quit/Select in LAN, checkpoint music fix, shared win in 13.41 and a setup that brings the LAN base,\n'
               '> on top of v0.7.16-TEST. See the release notes for what ran live and for the known issues.\n'),
        readme_de=('## Aktueller Stand auf Deutsch\n\n'
                   'Unser Projekt verbindet Koop-Rennfixes mit Launcher, Garage, Musik-Mix und optional reduziertem Tacho-Hintergrund.\n'
                   'Die veröffentlichten Downloads sind Testversionen. v{v} baut auf v0.7.16-TEST auf und bringt 1.51 ohne Schwarzbild\n'
                   'und ohne Gast-Absturz, das Host-Auto als steuerbaren Helden, Jack sichtbar in den Zwischensequenzen, Quit/Select im\n'
                   'LAN, die Checkpoint-Musik ohne Rücksprung und den gemeinsamen Sieg in 13.41. Das Setup bringt die LAN-Basis selbst\n'
                   'mit. Offen sind unter anderem der Übergang des Gastes am Ende des 1.51-Intros, die Bergkuppen-Szene für beide und\n'
                   'das Pausenmenü im Koop. Details stehen in den Release-Notes.\n\n'
                   'Autosound-Fixes stammen aus der Definitive Edition.\n\n')),
    '0.7.18-TEST': dict(   # 08.12., like RELEASE-NOTES-0.7.18-TEST-DE/EN.md
        summary={
            'de': ('# Neu in v{v}\n\n'
                   'Szenen im Rennen wieder für alle mit KI-Fahrt (neue Vorauswahl, W und I aus), 2.5-Intro ohne Überschläge des\n'
                   'Host-Autos (X), TRY AGAIN in Checkpoint-Rennen nur noch bei echter Niederlage (2), KI für die anderen Autos in Szenen\n'
                   'mitten im Rennen (A), 13.41-Tunnel nach der Pause (7), 1.51-Schlusssprung mit dem eigenen Auto (T) und robustere\n'
                   'Hilfsprogramme. Diese Änderungen sind noch nicht live getestet. Alle Änderungen und die bekannten Probleme stehen in\n'
                   '**PATCH-NOTES-DE.md** und in den Release-Notes auf GitHub.\n\n'),
            'en': ('# New in v{v}\n\n'
                   'In-race scenes for everybody again with the AI driving (new preset, W and I off), the 2.5 intro without the host car\n'
                   'flipping (X), TRY AGAIN in checkpoint races only for a real loss (2), the AI drives the other cars in mid-race scenes\n'
                   '(A), the 13.41 tunnel after a pause (7), the 1.51 final jump in your own car (T) and sturdier helper programs. These\n'
                   'changes are not live-tested yet. All changes and the known issues are in **PATCH-NOTES-EN.md** and in the release\n'
                   'notes on GitHub.\n\n')},
        blurb=('> **v{v}.** In-race scenes for everybody again (new preset), 2.5 intro fix, TRY AGAIN fix for checkpoint races,\n'
               '> AI for the other cars in mid-race scenes, 13.41 tunnel and 1.51 final jump fixes, on top of v0.7.17-TEST.\n'
               '> Not live-tested yet; see the release notes for the known issues.\n'),
        readme_de=('## Aktueller Stand auf Deutsch\n\n'
                   'Unser Projekt verbindet Koop-Rennfixes mit Launcher, Garage, Musik-Mix und optional reduziertem Tacho-Hintergrund.\n'
                   'Die veröffentlichten Downloads sind Testversionen. v{v} baut auf v0.7.17-TEST auf: Szenen im Rennen laufen wieder für\n'
                   'alle mit KI-Fahrt, das 2.5-Intro ohne Überschläge, TRY AGAIN in Checkpoint-Rennen nur bei echter Niederlage, KI für\n'
                   'die anderen Autos in Szenen mitten im Rennen, der 13.41-Tunnel nach der Pause und der 1.51-Schlusssprung. Das ist noch\n'
                   'nicht live getestet. Offen sind unter anderem die Scheinwerfer des Hosts beim Gast, kurze Hänger im Vollbild und\n'
                   'das Intro von 1.51 beim Gast. Details stehen in den Release-Notes.\n\n'
                   'Autosound-Fixes stammen aus der Definitive Edition.\n\n')),
    '0.7.19-TEST': dict(   # 08.12., like RELEASE-NOTES-0.7.19-TEST-DE/EN.md
        summary={
            'de': ('# Neu in v{v}\n\n'
                   'Aufgeräumter Paketordner: Sichtbar bleiben nur „The Run Co-op“ und die zwei Anleitungen, alles andere ist\n'
                   'ausgeblendet. Der Launcher startet ohne Konsolenfenster und zeigt das Logo aus der eigenen Spielinstallation. Neu\n'
                   'auf der Hilfe-Seite: Firewall für Partner freigeben, Koop beenden und Mod entfernen. Am Spiel ändert sich nichts\n'
                   'gegenüber v0.7.18-TEST. Noch nicht live getestet. Alle Änderungen und die bekannten Probleme stehen in\n'
                   '**PATCH-NOTES-DE.md** und in den Release-Notes auf GitHub.\n\n'),
            'en': ('# New in v{v}\n\n'
                   'Tidy package folder: only “The Run Co-op” and the two guides stay visible, everything else is hidden. The launcher\n'
                   'starts without a console window and shows the logo from your own game installation. New on the Help page: allow\n'
                   'partner through firewall, stop co-op and remove mod. The game part is unchanged from v0.7.18-TEST. Not live-tested\n'
                   'yet. All changes and the known issues are in **PATCH-NOTES-EN.md** and in the release notes on GitHub.\n\n')},
        blurb=('> **v{v}.** Tidy package folder (only “The Run Co-op” and the guides stay visible), launcher without a console\n'
               '> window, game logo from your own installation, three new tools on the Help page. Game part unchanged from\n'
               '> v0.7.18-TEST. Not live-tested yet.\n'),
        readme_de=('## Aktueller Stand auf Deutsch\n\n'
                   'Unser Projekt verbindet Koop-Rennfixes mit Launcher, Garage, Musik-Mix und optional reduziertem Tacho-Hintergrund.\n'
                   'Die veröffentlichten Downloads sind Testversionen. v{v} baut auf v0.7.18-TEST auf und ändert nur Paket und\n'
                   'Launcher: Im Paketordner bleiben nur „The Run Co-op“ und die Anleitungen sichtbar, der Launcher startet ohne\n'
                   'Konsolenfenster, zeigt das Logo aus der eigenen Spielinstallation und hat drei neue Knöpfe auf der Hilfe-Seite. Am\n'
                   'Spiel gilt der Stand von v0.7.18-TEST. Offen sind unter anderem die Scheinwerfer des Hosts beim Gast, kurze Hänger\n'
                   'im Vollbild und das Intro von 1.51 beim Gast. Details stehen in den Release-Notes.\n\n'
                   'Autosound-Fixes stammen aus der Definitive Edition.\n\n')),
    '0.7.20-TEST': dict(   # 10.12., like RELEASE-NOTES-0.7.20-TEST-DE/EN.md
        summary={
            'de': ('# Neu in v{v}\n\n'
                   'Neue Einstellungen im Launcher: Fahrhilfen aus, Fotomodus immer, randloses Fenster, Host-Favoriten, Verbindung\n'
                   'prüfen und eine Sitzungsstatistik. Dazu alles aus der nicht einzeln erschienenen v0.7.19-TEST: aufgeräumter Paketordner,\n'
                   'Start ohne Konsolenfenster, Logo aus der eigenen Spielinstallation und Werkzeuge auf der Hilfe-Seite. Am Spiel\n'
                   'ändert sich nichts gegenüber v0.7.18-TEST. Noch nicht live getestet. Alle Änderungen und die bekannten Probleme\n'
                   'stehen in **PATCH-NOTES-DE.md** und in den Release-Notes auf GitHub.\n\n'),
            'en': ('# New in v{v}\n\n'
                   'New launcher settings: driving assists off, photo mode always, borderless window, host favorites, test connection\n'
                   'and session statistics. Plus everything planned for v0.7.19-TEST (not released on its own): tidy package folder, start without a\n'
                   'console window, logo from your own game installation and tools on the Help page. The game part is unchanged from\n'
                   'v0.7.18-TEST. Not live-tested yet. All changes and the known issues are in **PATCH-NOTES-EN.md** and in the release\n'
                   'notes on GitHub.\n\n')},
        blurb=('> **v{v}.** New launcher settings (assists off, photo mode, borderless window, host favorites, connection test,\n'
               '> statistics), tidy package folder, launcher without a console window, game logo from your own installation.\n'
               '> Game part unchanged from v0.7.18-TEST. Not live-tested yet.\n'),
        readme_de=('## Aktueller Stand auf Deutsch\n\n'
                   'Unser Projekt verbindet Koop-Rennfixes mit Launcher, Garage, Musik-Mix und optional reduziertem Tacho-Hintergrund.\n'
                   'Die veröffentlichten Downloads sind Testversionen. v{v} baut auf v0.7.18-TEST auf und ändert nur Paket und\n'
                   'Launcher: neue Einstellungen (Fahrhilfen aus, Fotomodus, randloses Fenster, Host-Favoriten, Verbindung prüfen,\n'
                   'Statistik), im Paketordner bleiben nur „The Run Co-op“ und die Anleitungen sichtbar, der Launcher startet ohne\n'
                   'Konsolenfenster und zeigt das Logo aus der eigenen Spielinstallation. Am Spiel gilt der Stand von v0.7.18-TEST.\n'
                   'Offen sind unter anderem die Scheinwerfer des Hosts beim Gast, kurze Hänger im Vollbild und das Intro von 1.51 beim\n'
                   'Gast. Details stehen in den Release-Notes.\n\n'
                   'Autosound-Fixes stammen aus der Definitive Edition.\n\n')),
    '0.7.21-TEST': dict(   # 12.12., like RELEASE-NOTES-0.7.21-TEST-DE/EN.md (14.12.: what was tested live)
        summary={
            'de': ('# Neu in v{v}\n\n'
                   'Aufgeräumtes Paket: Die Programmteile liegen jetzt in den Ordnern `app`, `docs`, `licenses` und `diagnostics`,\n'
                   'Bau- und Testdateien sind nicht mehr dabei, und es gibt keine .cmd-Dateien mehr. Die Diagnose startet über Knöpfe\n'
                   'im Launcher. Verknüpfungen für Launcher, Garage, Partner-Fenster und Autowahl stellt das Update auf den Starter\n'
                   'um. Alle Funktionen bleiben. Am Spiel ändert sich nichts gegenüber v0.7.18-TEST. Getestet am 14.12.2026 auf einem PC\n'
                   '(Update von v0.7.20-TEST, Start als Host), noch nicht mit zwei Spielern. Alle Änderungen und die bekannten\n'
                   'Probleme stehen in **PATCH-NOTES-DE.md** und in den Release-Notes auf GitHub.\n\n'),
            'en': ('# New in v{v}\n\n'
                   'Tidy package: the program parts now live in the folders `app`, `docs`, `licenses` and `diagnostics`, build and\n'
                   'test files are no longer included, and there are no more .cmd files. Diagnostics start from buttons in the\n'
                   'launcher. The update switches shortcuts for the launcher, garage, partner window and car choice over to the\n'
                   'starter. Every function stays. The game part is unchanged from v0.7.18-TEST. Tested on 2026-12-14 on one PC\n'
                   '(update from v0.7.20-TEST, start as host), not yet with two players. All changes and the known issues are in\n'
                   '**PATCH-NOTES-EN.md** and in the release notes on GitHub.\n\n')},
        blurb=('> **v{v}.** Tidy package (folders `app`, `docs`, `licenses`, `diagnostics`; no build or test files, no more\n'
               '> .cmd files), diagnostics as launcher buttons, launcher shortcuts switched over by the update. Game part\n'
               '> unchanged from v0.7.18-TEST. Tested on 2026-12-14 on one PC (update from v0.7.20-TEST, start as host), not\n'
               '> yet with two players.\n'),
        readme_de=('## Aktueller Stand auf Deutsch\n\n'
                   'Unser Projekt verbindet Koop-Rennfixes mit Launcher, Garage, Musik-Mix und optional reduziertem Tacho-Hintergrund.\n'
                   'Die veröffentlichten Downloads sind Testversionen. v{v} baut auf v0.7.20-TEST auf und räumt nur das Paket auf:\n'
                   'Die Programmteile liegen in den Ordnern `app`, `docs`, `licenses` und `diagnostics`, Bau- und Testdateien sind\n'
                   'nicht mehr dabei, es gibt keine .cmd-Dateien mehr, und die Diagnose startet über Knöpfe im Launcher. Alle\n'
                   'Funktionen bleiben. Am Spiel gilt der Stand von v0.7.18-TEST. Offen sind unter anderem die Scheinwerfer des Hosts\n'
                   'beim Gast, kurze Hänger im Vollbild und das Intro von 1.51 beim Gast. Details stehen in den Release-Notes.\n\n'
                   'Autosound-Fixes stammen aus der Definitive Edition.\n\n')),
    '0.7.22-TEST': dict(
        summary={
            'de': ('# Neu in v{v}\n\n'
                   'Wählt in jeder Garage ein Auto und bestätigt die Wahl vor dem Rennen. Lasst die Garagen offen. '
                   'Die Lobby wartet vor dem Start mindestens 12 Sekunden auf dieselbe Gruppe. '
                   'Der Host kann unter **Spielen** den Verkehr pro Sitzung einstellen. **Unver\u00e4ndert** beh\u00e4lt die '
                   'bisherigen Werte. Die Funktion ist bisher nur offline gepr\u00fcft. Siehe **PATCH-NOTES-DE.md**.\n\n'),
            'en': ('# New in v{v}\n\n'
                   'Choose and apply a car in each garage before the race. Keep the garages open. '
                   'The lobby waits for the same group for at least 12 seconds before enabling Start. '
                   'Hosts can set traffic for one session under **Play**. **Unchanged** keeps your existing settings. '
                   'Traffic has only been checked offline. See **PATCH-NOTES-EN.md**.\n\n')},
        blurb=('> **v{v}.** Car choices survive brief loading gaps. New cutscene safeguards, lobby countdown and optional host traffic. Multiplayer traffic sync still needs testing.\n'),
        readme_de=('## Aktueller Stand auf Deutsch\n\n'
                    'In v{v} hält die Garage die Auswahl über kurze Ladepausen hinweg. Hinzu kommen Schutz nach '
                   'Zwischensequenzen und ein Countdown in der Lobby. Der Host kann den Verkehr für eine Sitzung '
                   'einstellen. Die Synchronisierung des Verkehrs im Koop '
                   'ist noch offen. Autosound-Fixes stammen aus der Definitive Edition.\n\n')),
    '0.7.23-TEST': dict(
        summary={
            'de': ('# Neu in v{v}\n\n'
                   'Die Mod verbessert die Startaufstellung in Chicago und die Übergabe nach Zwischensequenzen. '
                   'Bei der Lawine in 6.3 bleibt die zusätzliche Fahr-KI aus. In 2.2 können die Spieler nach dem Intro '
                   'weit auseinander sein. Ein Neustart des Rennens hat im lokalen Test geholfen. '
                   'Lest **PATCH-NOTES-DE.md** und verwendet auf allen PCs dieselbe Version.\n\n'),
            'en': ('# New in v{v}\n\n'
                   'This update adjusts the Chicago starting grid and how drivers regain control after cutscenes. '
                   'Extra driving AI stays off for the 6.3 avalanche intro. In 2.2 players can still start far apart after '
                   'the cutscene. Retrying the event helped in a local test. '
                   'See **PATCH-NOTES-EN.md** and use the same release on every PC.\n\n')},
        blurb=('> **v{v}.** Updated Chicago starting positions, cutscene recovery, QTE input and launcher checks. '
               'Some scenes still have camera, driver visibility or spacing issues.\n'),
        readme_de=('## Aktueller Stand auf Deutsch\n\n'
                   'In v{v} wurden Startpositionen in Chicago, QTE-Eingaben und die Rückgabe der Steuerung überarbeitet. '
                   'Bei einigen Szenen bleiben Probleme mit Abstand, Kamera und Fahrermodell. '
                   'Autosound-Fixes stammen aus der Definitive Edition.\n\n')),
    '0.7.24-TEST': dict(
        summary={
            'de': ('# Neu in v{v}\n\n'
                   'Das optionale Italian Pack lässt sich über **Hilfe und Reparatur** aus einer eigenen ZIP oder einem '
                   'Ordner installieren. Alle Mitspieler brauchen denselben Stand. Die Garage zeigt sieben zusätzliche '
                   'Serienwagen. Die experimentellen Schalter findet ihr im Entwicklermodus. '
                   'Weitere Änderungen stehen in **PATCH-NOTES-DE.md**.\n\n'),
            'en': ('# New in v{v}\n\n'
                   'Open **Help and repair** to import the optional Italian Pack from your own ZIP or folder. '
                   'Everyone needs the same setup. The garage lists seven additional stock cars. '
                   'Developer mode keeps experimental switches separate. See **PATCH-NOTES-EN.md** for details.\n\n')},
        blurb=('> **v{v}.** Optional Italian Pack support, lobby checks, cutscene adjustments and police lights. '
               'Everyone needs the same version. Community Patch files are a separate download.\n'),
        readme_de=('## Aktueller Stand auf Deutsch\n\n'
                   'In v{v} könnt ihr den separat erhältlichen Community Patch 1.2.0 im Launcher installieren. '
                   'Die Lobby vergleicht den Stand aller Spieler. Neue Versuche betreffen Rennstarts, '
                   'Zwischensequenzen und das Polizeilicht. Autosound-Fixes stammen aus der Definitive Edition.\n\n')),
    '0.7.25-TEST': dict(
        summary={
            'de': ('# Neu in v{v}\n\n'
                   'Bei drei oder vier Spielern gibt der Launcher die Spielerzahl des Hosts an alle Spielclients '
                   'weiter. Aktualisiert die Mod auf jedem PC. Der Start allein und zu zweit bleibt unverändert. '
                   'Weitere Hinweise stehen in **PATCH-NOTES-DE.md**.\n\n'),
            'en': ('# New in v{v}\n\n'
                   'For three or four players the launcher passes the host’s player count to every game client. '
                   'Update every PC. Solo and two-player starts are unchanged. See **PATCH-NOTES-EN.md**.\n\n')},
        blurb=('> **v{v}.** Update all PCs. The host sets the total player count including themselves. '
               'Three local clients reached the menus. VPN and four players still need testing.\n'),
        readme_de=('## Aktueller Stand auf Deutsch\n\n'
                   'In v{v} gibt der Host die Gesamtzahl inklusive sich selbst an. Bitte alle PCs aktualisieren. '
                   'Drei lokale Spielclients kamen ins Menü. VPN und vier Spieler stehen noch aus. '
                   'Autosound-Fixes stammen aus der Definitive Edition.\n\n')),
    '0.7.26-TEST': dict(
        summary={
            'de': ('# Neu in v{v}\n\n'
                   'Der Launcher lässt beim Rennstart mit drei oder vier Spielern Platz für die übrigen Fahrzeuge. '
                   'Aktualisiert alle PCs und startet eine neue Sitzung. '
                   'Weitere Hinweise stehen in **PATCH-NOTES-DE.md**.\n\n'),
            'en': ('# New in v{v}\n\n'
                   'Three- and four-player starts now leave room for the rest of the field. '
                   'Update every PC and start a new session. See **PATCH-NOTES-EN.md**.\n\n')},
        blurb=('> **v{v}.** Update all PCs and start a new session. Count the host in the lobby total. '
               'Racing with three or four players still needs live testing.\n'),
        readme_de=('## Aktueller Stand auf Deutsch\n\n'
                   'Für v{v} alle PCs aktualisieren und eine neue Sitzung starten. Der Host zählt sich mit. '
                   'Der Fahrtest zu dritt und zu viert steht noch aus. '
                   'Autosound-Fixes stammen aus der Definitive Edition.\n\n')),
}


def package_folder_step(dest):
    """08.12. (v0.7.19, docs/superpowers/specs/2026-12-08-paketordner-launcher-design.md): starter payload, shortcuts,
    hidden package root and player texts (package_folder_edits) for every switch build after the releases published
    without them. Returns the manifest's 'generated' rows, or None."""
    import package_folder_edits
    if not (SWITCHES and package_folder_edits.applies(VERSION)): return None
    if not package_folder_edits.apply_dir(dest)['ok']: raise ValueError('package folder edits not applied to package')
    return package_folder_edits.generated(dest)


def launcher_extras_step(dest):
    """08.12. (v0.7.19, spec 7.4/7.6): game logo and the three launcher tools (launcher_extras_edits), same gate as
    package_folder_step. Runs after the other launcher edits (av_hardening also edits Connect-Coop.ps1). True = applied."""
    import launcher_extras_edits, package_folder_edits
    if not (SWITCHES and package_folder_edits.applies(VERSION)): return False
    if not launcher_extras_edits.apply_dir(dest)['ok']: raise ValueError('launcher extras not applied to package')
    return True


def launcher_settings_step(dest):
    """10.12. (v0.7.20, docs/superpowers/specs/2026-12-10-launcher-einstellungen-design.md): launcher settings
    (launcher_settings_edits; 0.7.20-TEST and later, older versions: skipped). Runs after launcher_extras_step.
    True = applied."""
    import launcher_settings_edits
    if not SWITCHES: return False
    result = launcher_settings_edits.apply_dir(dest)
    if not result['ok']: raise ValueError('launcher settings not applied to package')
    return not result.get('skipped', False)


def package_tidy_step(dest):
    """12.12. (v0.7.21, docs/superpowers/specs/2026-12-12-paket-aufraeumen-design.md): the tidy package layout
    (package_tidy_edits: folders app, docs, licenses, diagnostics, four forwarders in the package root, no .cmd, no build
    or test code; 0.7.21-TEST and later, older versions: skipped). The last edit step, after package_folder_step: the flat
    tree is copied to CLASSIC first (verify runs the check_dir of the older edit modules on it and derives the tidy
    package from it again). True = applied."""
    import package_tidy_edits
    if not (SWITCHES and package_tidy_edits.applies(VERSION)): return False
    result = package_tidy_edits.apply_dir(dest, classic=CLASSIC)
    if not result['ok']: raise ValueError('package tidy edits not applied to package')
    return not result.get('skipped', False)


def assert_free():
    """Never silently overwrite a candidate: DEST and, for a version with the tidy step, its check copy CLASSIC must be
    missing or empty. 26.11.: an EMPTY leftover folder (e.g. locked as a tool's working directory after moving its content
    to outputs/superseded) is reused; anything inside still aborts."""
    if DEST.exists() and (not DEST.is_dir() or any(DEST.iterdir())): raise ValueError('Never silently overwrite a candidate')
    if not SWITCHES: return
    import package_tidy_edits
    if package_tidy_edits.applies(VERSION) and CLASSIC.exists() and (not CLASSIC.is_dir() or any(CLASSIC.iterdir())):
        raise ValueError('Never silently overwrite a candidate: the classic check copy %s is not empty' % CLASSIC.name)


def updater_contract_step(dest, archive=None):
    """12.12. (v0.7.21, docs/superpowers/specs/2026-12-12-paket-aufraeumen-design.md 'Absicherung'): a public switch
    release that a published updater (0.7.15 to 0.7.20) would refuse is not built. Without `archive`: the finished package
    folder (entry files in the package root, no .exe/.dll/..., folder name; updater_contract.static_problems). With
    `archive`: the release zip (name, size, entries, root folder; updater_contract.zip_problems), a refused zip is deleted.
    Every other flavour: nothing. verify_handback_package.update_checks then asks the published updaters themselves."""
    if not (PUBLIC and SWITCHES): return
    import updater_contract
    if archive is None: problems = updater_contract.static_problems(dest, VERSION)
    else:
        problems = updater_contract.zip_problems(archive, VERSION)
        if problems and Path(archive).is_file(): Path(archive).unlink()
    if problems: raise ValueError('published updaters would refuse the package: ' + '; '.join(problems))


def public_docs():
    """02.12.2026 (REVIEW-RELEASE-0.7.15-TEST.md B2): the version rename put the v0.7.10 setup text under the new number in
    README-DE/EN.md and LIESMICH.md and kept the 0.7.8/0.7.10 blurb in README.md. Replace exactly those blocks.
    03.12.: with the texts of this VERSION (PUBLIC_DOC_TEXTS)."""
    texts = public_doc_texts()
    head = '# v%s — Guided setup / Geführte Installation\n' % VERSION
    for name, language in (('README-DE.md', 'de'), ('LIESMICH.md', 'de'), ('README-EN.md', 'en')):
        path = DEST / name
        text = path.read_text(encoding='utf-8-sig').replace('\r\n', '\n')
        start, end = text.find(head), text.find('# Installation — v%s\n' % VERSION)
        if text.count(head) != 1 or end <= start: raise ValueError(name + ': inherited setup block not found')
        path.write_text(text[:start] + texts['summary'][language].format(v=VERSION) + text[end:], encoding='utf-8')
    path = DEST / 'README.md'
    text = path.read_text(encoding='utf-8-sig').replace('\r\n', '\n')
    blurb = text.find('> **v%s.**' % VERSION); blurb_end = text.find('\n\n', blurb)
    section = text.find('## Aktueller Stand auf Deutsch\n'); credits = text.find('## Credits\n')
    if blurb < 0 or blurb_end < 0 or section < 0 or credits <= section: raise ValueError('README.md: blurb or German section not found')
    text = text[:blurb] + texts['blurb'].format(v=VERSION) + text[blurb_end + 1:]
    section = text.find('## Aktueller Stand auf Deutsch\n'); credits = text.find('## Credits\n')
    text = text[:section] + texts['readme_de'].format(v=VERSION) + text[credits:]
    path.write_text(text, encoding='utf-8')


public_docs_0715 = public_docs      # 02.12. name


def public_doc_texts():
    """03.12.: README/LIESMICH texts of this VERSION; a public switch release without its own texts does not build."""
    texts = PUBLIC_DOC_TEXTS.get(VERSION)
    if not texts or set(texts) != {'summary', 'blurb', 'readme_de'} or set(texts['summary']) != {'de', 'en'}:
        raise ValueError('PUBLIC_DOC_TEXTS has no complete README/LIESMICH texts for ' + VERSION)
    return texts


INTERNAL_NOTES = ('NIGHT-CANDIDATE.md', 'INTEGRATED-CANDIDATE.md', 'QTE-HOST-ACTOR-TEST.md')
HISTORY_LINE = ('> Historische Notiz zu einem früheren internen Testkandidaten, beschreibt nicht v%s. Aktuell: PATCH-NOTES-DE.md.\n'
                '> Historical note about an earlier internal test candidate, it does not describe v%s. Current: PATCH-NOTES-EN.md.\n\n')
# 03.12.: release notes that are still a draft say so in their first lines; a draft builds (probe build, OFFLINE-STATUS
# release_notes 'draft: …'), but never as the history of a later release
DRAFT_MARKERS = ('Entwurf, nicht veröffentlicht', 'Draft, not published')


def release_notes(language, version=None):
    """(text, placeholder) of RELEASE-NOTES-<version>-<DE|EN>.md (default: this VERSION), normalized to LF and ending in one
    blank line."""
    version = version or VERSION
    path = ROOT / ('RELEASE-NOTES-%s-%s.md' % (version, language.upper()))
    if path.is_file(): return path.read_bytes().decode('utf-8-sig').replace('\r\n', '\n').rstrip('\n') + '\n\n', False
    return RELEASE_NOTES_PLACEHOLDER[language] % version + '\n', True


def is_draft(text):
    """03.12.: True if release notes carry a draft marker (DRAFT_MARKERS) in their first three lines."""
    head = '\n'.join(text.split('\n')[:3])
    return any(marker in head for marker in DRAFT_MARKERS)


def release_history():
    """03.12.: the public switch releases whose notes a package of this VERSION carries, newest first: VERSION itself,
    then every OLDER published one (a draft that was never published stays out). [] for every other flavour."""
    if RELEASE is None: return []
    names = list(PUBLIC_SWITCH_RELEASES)
    return [VERSION] + [v for v in names[:names.index(VERSION)] if PUBLIC_SWITCH_RELEASES[v]['published']][::-1]


def history_notes(language):
    """03.12.: the notes of the older published switch releases (newest first), each final (no placeholder, no draft)."""
    out = ''
    for version in release_history()[1:]:
        text, placeholder = release_notes(language, version)
        if placeholder or is_draft(text):
            raise ValueError('RELEASE-NOTES-%s-%s.md (published release) missing or still a draft' % (version, language.upper()))
        out += text
    return out


def changelog(log):
    """CHANGELOG.md of a public switch release (02.12., generalized 03.12.). `log` is the inherited file after the version
    rename: its top entry is the published v0.7.10-TEST text that the rename (and once before, the source R2-MEME2) relabelled
    to this VERSION. Its own number goes back, every rename rest in the old entries too; on top one entry (DE + EN notes)
    per release of release_history(), newest first, each followed by '---'."""
    inherited = '# v%s — ' % VERSION
    if not log.startswith(inherited): raise ValueError('CHANGELOG.md does not start with the relabelled inherited entry')
    # the inherited top entry is the published v0.7.10-TEST text (its source R2-MEME2 had relabelled it once already)
    if 'DE: OneDrive-Sicherung korrigiert' not in log[:600]: raise ValueError('inherited CHANGELOG entry is not the v0.7.10-TEST text')
    log = ('# v0.7.10-TEST — ' + log[len(inherited):]).replace(VERSION, '0.7.10-TEST')   # every rename rest in the old entries
    entries = ''
    for i, version in enumerate(release_history()):
        de, en = release_notes('de', version)[0], release_notes('en', version)[0]
        if i and (is_draft(de) or is_draft(en)): raise ValueError('CHANGELOG: notes of the published %s are a draft' % version)
        entries += de + '\n' + en + '---\n\n'
    return entries + log


HANDBACK_SOURCES = ('scene_ai_orphan_release_adapter.py', 'orphan_stop_release_adapter.py', 'lanes_151_adapter.py',
                    'intro_catchup_adapter.py', 'jack_show_retry_adapter.py', 'coop_handback_live.py', 'control_stuck_snapshot.py',
                    'teleport_snapback_probe.py', 'qte_host_milestones_race.py', 'build_handback_package.py', 'verify_handback_package.py',
                    'scan_ai_setter_wiring.py', 'test_scene_ai_orphan_release_adapter.py', 'test_orphan_stop_release_adapter.py',
                    'test_lanes_151_adapter.py', 'test_intro_catchup_adapter.py', 'test_jack_show_retry_adapter.py',
                    'test_handback_chain_with_night.py', 'test_handback_package.py', 'test_coop_handback_live.py',
                    'meme-names.json', 'meme-names-0713-base.json', 'meme_names_adapter.py', 'meme_env_adapter.py',
                    'test_meme_env_adapter.py', 'race_first_human_finish.py', 'test_race_first_human_finish.py',
                    'post_finish_stop_adapter.py', 'test_post_finish_stop_adapter.py', 'ghost_noblink_adapter.py', 'test_ghost_noblink_adapter.py',
                    # 26.11.: the build lock itself (imported by build/verify above) and its test
                    'package_privacy.py', 'test_package_privacy.py')
EXPERIMENT_SOURCES = ('checkpoint_music_stage_adapter.py',   # 06.12.: imported by client_pair_0512 (checkpoint music)
                      'experiment_switches.py', 'test_experiment_switches.py', 'experiment_live_stats.py', 'fix_switches.py','start_grid_alias_adapter.py',
                      'start_grid_slots.py', 'start_grid_track_adapter.py', 'takeover_151_gate_adapter.py',
                      'qtelbus_any_mode_switch.py', 'jack_parent_vehicle_adapter.py', 'scene_camera_gate_adapter.py',
                      'heli_outro_gather.py', 'vegas_qte_milestones.py', 'stage_end_lan_continue.py', 'racestart151_adapter.py',
                      # 25.11. rebuild (letters B Z Y M W X, server I N O) and the launcher switches
                      'hill151_gate_adapter.py', 'scene_load_hold_adapter.py', 'scene_load_hold_table.py',
                      'train106_sync_hold_adapter.py', 'vegas352_rest_mesh_adapter.py', 'tunnel1341_minimap_proxy_adapter.py',
                      'takeover_gate_table.py', 'takeover_gate_table_adapter.py', 'track_slots_adapter.py',
                      'track_slots_release_adapter.py', 'test_track_slots_release_adapter.py',   # 08.12.: X release follow
                      'checkpoint_tryagain_fix.py', 'test_checkpoint_tryagain_fix.py',   # 08.12. night: 2 try-again getter
                      'atlas_tp_inputlock_adapter.py', 'atlas_tp_warp_adapter.py', 'exit_all_table_adapter.py',
                      'vegas_qte_exit_all_adapter.py', 'fix_switch_launcher_edits.py', 'test_fix_switch_launcher_edits.py',
                      # 26.11.: server letters C and L; 26.11. early: code 1
                      'carselect_all_humans_gate.py', 'race_team_finish_scope.py', 'checkpoint_coop_finish.py',
                      # 26.11. day: codes 2 3 4 5 (and the shipped S2 generator the code-5 check reproduces)
                      'altcode26_cooptmr_own_record.py', 'altcode26b_battle_rival_guard.py', 'carselect_deadline_adapter.py',
                      'convoy_spawn_adapter.py', 'story_start_spawn_adapter.py',
                      # 27.11. (PAKET-EXPERIMENT-2026-11-18.md section 15): garage cars hold (follows C), code 7/9
                      'carselect_garage_cars_hold.py', 'tunnel1341_catchup_adapter.py', 'pause1341_guard_adapter.py', 'test_pause1341_guard_adapter.py',
                      # 27.11. abends (section 16): code 6, garage unlock inside the client
                      'garage_unlock_native_adapter.py',
                      # 29.11. (QTE-SHM-VERDRAHTUNG-2026-11-29.md): code 8, QTE mirror over the game's page (qte_mirror_shm.ps1
                      # itself is a package file of fix_switch_launcher_edits.FILES)
                      'qte_shm_adapter.py',
                      # 29.11. (VERDRAHTUNG-2026-11-29.md): menu link of code 6 and server code 0 (3.52 traffic hold);
                      # experiment_live_stats imports both as soon as the EXE has .gunlkm / .v352td
                      'garage_unlock_menu_adapter.py', 'vegas352_traffic_hold_adapter.py',
                      # 29.11. late (GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md): server code F; experiment_live_stats imports it
                      # as soon as the EXE has .garsrvd
                      'garage_server_shm_adapter.py',
                      # 29.11. late (PE-KOPF-PLATZ-2026-11-29.md, review H2): client header room, imported by experiment_switches.client
                      'pe_header_room.py', 'test_pe_header_room.py',
                      # 02.12. late (VERDRAHTUNG-2026-12-02.md): S1 (1.51 host on #7, follows 5) and server code D (crash
                      # guard); experiment_switches.server and experiment_live_stats import both
                      'story_grid_151_hero_adapter.py', 'gamemode_lan_kick_guard_adapter.py',
                      # 03.12. (JACK-REBIND-VERDRAHTUNG-2026-12-03.md): Jack mesh rebind under Y (mode 0, count only);
                      # experiment_switches.client and experiment_live_stats import it
                      'jack_mesh_rebind_adapter.py',
                      # 05.12. (JACK-SICHTBAR / QUIT-SELECT / S1-NEU-2026-12-05.md): the shared client pair of the three 05.12.
                      # client fixes and its modules (scene_hero_car_151_candidate: anchors of the swap); experiment_switches.client
                      # and experiment_live_stats import them
                      'client_pair_0512.py', 'test_client_pair_0512.py', 'jack_scene_show_adapter.py', 'quit_select_lan_adapter.py',
                      'scene_swap_151_candidate.py', 'scene_hero_car_151_candidate.py',
                      # 05.12. night (ABSTURZ-GAST-151-2026-12-05.md): the parenting child guard, part of the same pair
                      'parenting_child_guard.py',
                      # 08.12. (SZENEN-KI-FUER-ALLE-2026-12-08.md): the scene AI relay under A, part of the same pair
                      'scene_ai_relay_adapter.py', 'test_scene_ai_relay_adapter.py',
                      # 08.12. night: the orphan release guard (relay owner), part of the same pair
                      'orphan_relay_guard_adapter.py', 'test_orphan_relay_guard_adapter.py',
                      't_hero_151_candidate.py', 'test_t_hero_151_candidate.py')   # 08.12. night: T drop-in (1.51 end scene)
# 27.11.: the superseded experiment gets a direct upgrade delta patches/<side>-exp0715-upgrade.json (exact images from
# frozen_builds, full SHA-256 checked); Install-Coop.ps1 accepts the suffix after '-handback-upgrade'.
# 27.11. abends: the previous experiment is the one installed 27.11. 02:27 (client 8e4fd973, server e3e77294; before: 41745363 /
# 7ff97db8). The server is unchanged in this build, so its delta is the identity (no change runs, installer keeps it).
# 27.11. spaet (PAKET-EXPERIMENT-2026-11-18.md section 17): previous = the one installed 27.11. abends (client 597e14f8, server e3e77294).
# 29.11. (section 18): previous = the one installed 27.11. spaet (client f9c78023, server e3e77294); both sides change now.
# 29.11. late (section 19): previous = the one installed 29.11. 18:39 (client 4330d7c0, server 458ebe3c); both sides change.
# 05.12. (Jack sichtbar, Quit/Select, S1-neu): previous = 5ae8b683/09817675, the experiment of 03.12. night = the public
# 0.7.16-TEST (installed 03.12., frozen_builds: outputs/release-0.7.16); 0.7.16-TEST pins its own source in PUBLIC_SWITCH_RELEASES.
# 05.12. night (CUTSCENE-SPAWN-151-NACHT-2026-12-05.md): previous = a813952c/79b74f3e, installed 05.12. 21:13 (weg-a); its
# package moves to outputs/superseded/ before the build (frozen_builds finds the delta there).
# 06.12. (live test cf59dba1, camera loop only on the host): previous = cf59dba1/79b74f3e, installed 06.12. 00:13 and
# live-tested 06.12. 14:20; its package is in outputs/superseded/experiment-0.7.15-cf59dba1-livetested-20261206/.
PREVIOUS_EXPERIMENT = {'client': 'cf59dba189e5320a85984cb9954d89dfb2718b5fbd0775340623a3fb724b981a',
                       'server': '79b74f3e70d45751a23273738348fcf9d3b92feb1560b1405b42bb05ff52bf9e'}
# 02.12. late: previous = 498961ae/0c394aa6, installed as 0.7.15-TEST (same EXEs as the live-tested experiment); the public
# 0.7.15-TEST build itself keeps its own direct-update source via git (ceab33d..64583a8 used 4330d7c0/458ebe3c)
# 03.12.: ... and now in PUBLIC_SWITCH_RELEASES['0.7.15-TEST']['experiment'] (direct_update_sources)
PREVIOUS_EXPERIMENT_SUFFIX = '-exp0715-upgrade'


def direct_update_sources():
    """03.12. (RELEASE-BAU-ALLGEMEIN-2026-12-03.md): [(suffix, {'client': sha256, 'server': sha256})], the extra upgrade
    deltas patches/<side><suffix>.json of this flavour, in the order Install-Coop.ps1 tries them.
    EXPERIMENT: the previous experiment (PREVIOUS_EXPERIMENT, '-exp0715-upgrade'), as since 27.11.
    Public switch release: every older PUBLISHED switch release, newest first ('-v0_7_15-upgrade' from the published
    0.7.15-TEST images), then the experiment the release pins ('experiment', or PREVIOUS_EXPERIMENT while that is None).
    A source with the same images as an earlier one is left out (the same delta twice). [] without SWITCHES."""
    if not SWITCHES: return []
    plan = []
    if RELEASE is not None:
        for version in release_history()[1:]:
            images = PUBLIC_SWITCH_RELEASES[version]['images']
            if not images: raise ValueError('published switch release %s without its images' % version)
            plan.append(('-v%s-upgrade' % version.split('-')[0].replace('.', '_'), images))
        plan.append((PREVIOUS_EXPERIMENT_SUFFIX, RELEASE['experiment'] or PREVIOUS_EXPERIMENT))
    else:
        plan.append((PREVIOUS_EXPERIMENT_SUFFIX, PREVIOUS_EXPERIMENT))
    sources = []
    for suffix, images in plan:
        images = {kind: images[kind] for kind in ('client', 'server')}
        if any(images == seen for _, seen in sources): continue
        sources.append((suffix, images))
    if VERSION in ('0.7.24-TEST', '0.7.25-TEST', '0.7.26-TEST'):
        import public_0724_images
        if VERSION in ('0.7.25-TEST', '0.7.26-TEST'):
            # Consecutive launcher-only releases share their images. Never ship identity patches.
            same = RELEASE['same_images_as']
            suffix = '-v%s-upgrade' % same.split('-')[0].replace('.', '_')
            if release_history()[1] != same or sources[:1] != [(suffix, RELEASE['images'])]:
                raise ValueError('Expected the unchanged image pair from ' + same)
            sources = sources[1:]
        return public_0724_images.verify_sources(sources)
    if VERSION == '0.7.23-TEST':
        import public_0723_images
        return public_0723_images.verify_sources(sources)
    if VERSION == '0.7.22-TEST':
        import public_0722_images
        return public_0722_images.verify_sources(sources)
    return sources


def previous_image(kind, digest):
    """Exact bytes of an earlier client/server `digest` (frozen_builds: backup base + package or superseded delta)."""
    import frozen_builds
    if VERSION in ('0.7.23-TEST', '0.7.24-TEST', '0.7.25-TEST', '0.7.26-TEST') and kind == 'client' and digest.startswith('cbefaf37'):
        import public_0723_images
        raw = public_0723_images.upgrade_client()
    else:
        raw = frozen_builds.image(digest[:8])
    if sha(raw) != digest: raise ValueError('direct-update source %s is not %s' % (kind, digest[:8]))
    return raw


def previous_experiment(kind):
    """Exact bytes of the superseded experiment client/server (frozen_builds: backup base + superseded delta)."""
    return previous_image(kind, PREVIOUS_EXPERIMENT[kind])


def main(*, private_combined=False, private_recovery=False):
    if private_combined and private_recovery:
        raise ValueError('Choose exactly one private experiment')
    if (private_combined or private_recovery) and (PUBLIC or not EXPERIMENT or VERSION != '0.7.22-EXPERIMENT'):
        raise ValueError('Combined replay is restricted to the private experiment')
    manifest = load(SOURCE / 'package-manifest.json'); verify_manifest(SOURCE, manifest)
    assert_free()                                # DEST and (v0.7.21) the classic check copy: missing or empty
    if RELEASE is not None:                      # 03.12.: docs of a public switch release complete before the long image build
        public_doc_texts(); [history_notes(language) for language in NOTES]
    import build_cutscene_night_candidate as cand
    before_client = cand.build_client(cand.base('client'))[0]; before_server = server_before()
    client, cr, server, sr = final_images(before_client, before_server)
    # 27.11.: direct upgrade from the previous experiment (02.12.: also 0.7.15-TEST; 03.12.: + older published switch releases)
    sources = direct_update_sources()
    prev_images = {suffix: {k: previous_image(k, images[k]) for k in images} for suffix, images in sources}
    DEST.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SOURCE, DEST, dirs_exist_ok=True)
    for kind, before, after in (('client', before_client, client), ('server', before_server, server)):
        for path in (DEST / 'patches').glob(kind + '*.json'):
            previous = load(path); origin = reverse_apply(before, previous); change = delta(previous['FileName'], origin, after)
            if apply(origin, change) != after: raise ValueError('Delta mismatch')
            write(path, change)
        write(DEST / 'patches' / (kind + '-handback-upgrade.json'),
              delta('Need For Speed The Run.exe' if kind == 'client' else 'NFSTR_Server.exe', before, after))
        for suffix, images in prev_images.items():   # 27.11.: superseded experiment -> this build, checked both ways
            if kind not in images: continue   # client-only updates for an unchanged server
            change = delta('Need For Speed The Run.exe' if kind == 'client' else 'NFSTR_Server.exe', images[kind], after)
            if apply(images[kind], change) != after or reverse_apply(after, change) != images[kind]: raise ValueError('Delta mismatch')
            write(DEST / 'patches' / (kind + suffix + '.json'), change)
    for path in DEST.rglob('*'):
        if path.is_file() and path.suffix.lower() in ('.ps1', '.md', '.json', '.cmd', '.vbs') and not path.is_relative_to(DEST / 'patches') and not path.is_relative_to(DEST / 'addons'):
            s = path.read_text(encoding='utf-8-sig')
            for old, new in ((manifest['version'], VERSION), (sha(before_client), sha(client)), (sha(before_server), sha(server))):
                s = s.replace(old, new).replace(old.upper(), new.upper())
            if path.name == 'Install-Coop.ps1':
                s = sel.replace_once(s, "'-night-upgrade','-meme-upgrade'))", "'-night-upgrade','-meme-upgrade','-handback-upgrade'%s))"
                                     % ''.join(",'%s'" % suffix for suffix, _ in sources))
            path.write_text(s, encoding='utf-8-sig' if path.suffix.lower() == '.ps1' else 'utf-8')
    if SWITCHES:                                 # 02.12.: package feature for the edit modules below (final manifest: further down)
        staged = load(DEST / 'package-manifest.json')
        if staged.get('version') != VERSION: raise ValueError('staged package-manifest.json without the package version')
        if private_recovery:
            staged['race_recovery'] = manifest['race_recovery'] = True
            staged['setup_preflight'] = manifest['setup_preflight'] = True
            staged['private_start_guards'] = manifest['private_start_guards'] = True
            staged['private_revision'] = manifest['private_revision'] = 'R11a'
            staged['standalone_setup_guides'] = manifest['standalone_setup_guides'] = True
        staged['fix_switches'] = True; write(DEST / 'package-manifest.json', staged)
        if PUBLIC:                               # 02.12.: inherited internal notes get a history line (public release only)
            for name in INTERNAL_NOTES:
                path = DEST / name
                if not path.is_file(): continue
                data = path.read_bytes(); nl = b'\r\n' if b'\r\n' in data else b'\n'
                path.write_bytes((HISTORY_LINE % (VERSION, VERSION)).encode('utf-8').replace(b'\n', nl) + data)
    old_dest = sel.DEST; sel.DEST = DEST
    try:
        sel.scripts()
        if not PUBLIC: sel.private_documentation()
    finally: sel.DEST = old_dest
    import lan_search_edits                      # 17.11.: LAN/VPN host search in the packaged launcher
    if not all(lan_search_edits.apply_dir(DEST).values()): raise ValueError('LAN search edits not applied to package')
    import launcher_ini_recovery_edits           # 17.11.: Review L3, INI restore after a hard-killed launcher
    if not launcher_ini_recovery_edits.apply(DEST / 'Start-Coop.ps1'): raise ValueError('L3 edits not applied to package')
    for name in PARTNER_WINDOW_FILES:            # 17.11.: B2 read-only partner display (Partner-Fenster.cmd)
        if (DEST / name).exists(): raise ValueError(name + ' already in the source package')
        shutil.copy2(ROOT / 'package_tools' / name, DEST / name)
    import partner_key_launcher_edits            # 17.11.: B1 key choice + partner display button in the launcher
    if not all(partner_key_launcher_edits.apply_dir(DEST).values()): raise ValueError('partner key launcher edits not applied to package')
    if SWITCHES:                                 # 25.11.: launcher switches for THERUN_FIX_OFF + diagnostic test bundle (LAUNCHER-SCHALTER-2026-11-25.md)
        import fix_switch_launcher_edits         # after the partner key, LAN and L3 edits (shared ValidateForm anchor line)
        if not all(fix_switch_launcher_edits.apply_dir(DEST).values()): raise ValueError('fix switch launcher edits not applied to package')
    import launcher_theme_edits                  # 03.12.: L1 look + Coop-UiTheme.ps1 (ROADMAP-LAUNCHER-GARAGE-2026-12-03.md), after
    if not all(launcher_theme_edits.apply_dir(DEST).values()): raise ValueError('launcher theme edits not applied to package')   # all launcher edits
    # 26.11. (Review Befund 1): build lock, a source with home path / account / machine name / e-mail aborts the copy
    for name in HANDBACK_SOURCES + (EXPERIMENT_SOURCES if SWITCHES else ()):
        privacy.copy_source_checked(ROOT / name, DEST / 'src' / name)
    placeholders, drafts = [], []
    for language, text in NOTES.items():
        if EXPERIMENT: text = EXPERIMENT_NOTES[language] + text
        elif SWITCHES:                           # 02.12.: public release notes on top of the 0.7.14 history
            # 03.12.: between them the notes of the older published switch releases (0.7.16-TEST: those of 0.7.15-TEST)
            notes, placeholder = release_notes(language); text = notes + history_notes(language) + text
            if placeholder: placeholders.append(language); print('WARNING: RELEASE-NOTES-%s-%s.md missing, placeholder used' % (VERSION, language.upper()))
            elif is_draft(notes): drafts.append(language); print('WARNING: RELEASE-NOTES-%s-%s.md is still a draft' % (VERSION, language.upper()))
        (DEST / ('PATCH-NOTES-' + language.upper() + '.md')).write_text(text, encoding='utf-8')
    if PUBLIC and SWITCHES and not placeholders:  # 02.12.: own CHANGELOG entry; the version rename above had relabelled
        path = DEST / 'CHANGELOG.md'              # the inherited top entry (v<source> -> v<this>), put its own number back
        path.write_text(changelog(path.read_text(encoding='utf-8-sig')), encoding='utf-8')   # 03.12.: + older releases' entries
        public_docs()                             # 02.12. (review B2): README/LIESMICH blocks of v0.7.10 under the new number
    report = dict(version=VERSION, client_sha256=sha(client), server_sha256=sha(server), client=cr, server=sr,
                  installed=False, published=False, gameplay_verified=False)
    if EXPERIMENT: report.update(experiment=True, private=True, never_publish=True, live_tested=False)
    elif SWITCHES:                               # 02.12.: same images as the experiment, public flags (03.12.: per release)
        report.update(experiment=False, fix_switches=True, private=False, never_publish=False,
                      same_images_as=RELEASE['same_images_as'], live_tested_as=RELEASE['live_tested_as'],
                      release_notes='placeholder: ' + ','.join(placeholders) if placeholders else
                                    ('draft: ' if drafts else '') + 'RELEASE-NOTES-%s-DE/EN.md' % VERSION)
    if private_recovery:
        report['private_revision'] = manifest['private_revision']
    write(DEST / 'OFFLINE-STATUS.json', report)
    write(DEST / 'GAMEPLAY-STATUS.json', dict(version=VERSION, gameplay_verified=False, installed=False, published=False,
          open=['live test of car handback (10.5)', 'guest teleport reception', 'camera/Jack', 'real 3-4PC session']))
    if SWITCHES:                                 # 26.11.: fewer virus-scanner false alarms (VIRENSCHUTZ-FEHLALARME-2026-11-26.md)
        import av_hardening_edits                # after every other edit: .cmd instead of .vbs, central Bypass, -File, audio plan, src
        if not av_hardening_edits.apply_dir(DEST)['ok']: raise ValueError('virus-scanner hardening not applied to package')
        # 26.11. late: Setup.exe / Install.cmd accept *-EXPERIMENT (Coop-UpdateStage.ps1), docs without a GitHub download
        # (02.12.: the public 0.7.15-TEST gets the same stage, but keeps every GitHub link; experiment_setup_edits.private)
        import experiment_setup_edits            # after av_hardening_edits (keeps its LIESMICH marker 'ZIP: **Install.cmd**')
        if not experiment_setup_edits.apply_dir(DEST)['ok']: raise ValueError('experiment setup edits not applied to package')
    if VERSION not in PUBLISHED_WITHOUT_LAN_BASE:      # 05.12.: the setup brings the LAN base (MIT parts, server from the client,
        import lan_base_bundle                         # client from an existing installation; SETUP-LAN-MOD-INTEGRIERT-2026-12-05.md).
        if not lan_base_bundle.apply_dir(DEST)['ok']:  # Releases published before it stay rebuildable as published.
            raise ValueError('LAN base bundle not applied to package')
    launcher_extras_step(DEST)                         # 08.12. (v0.7.19): logo + launcher tools, after the other launcher edits
    launcher_settings_step(DEST)                       # 10.12. (v0.7.20): launcher settings, after the launcher extras
    generated = package_folder_step(DEST)              # 08.12. (v0.7.19): after every other edit module
    package_tidy_step(DEST)                            # 12.12. (v0.7.21): tidy layout, the flat tree stays in CLASSIC for verify
    privacy.assert_tree_clean(DEST, 'package ' + VERSION)   # 26.11.: inherited src, docs, scripts too; addons/ is third-party
    files = []
    for path in sorted(DEST.rglob('*')):
        if path.is_file() and path.name != 'package-manifest.json':
            files.append(dict(path=path.relative_to(DEST).as_posix(), bytes=path.stat().st_size, sha256=sha(path.read_bytes())))
    manifest.update(version=VERSION, client_sha256=sha(client), server_sha256=sha(server), files=files,
                    private_offline_candidate=not PUBLIC, gameplay_verified=False)
    if SWITCHES:                                 # 02.12.: Coop-FixSwitch.ps1 Test-CoopFixSwitchPackage (launcher switches, not the name)
        manifest.update(fix_switches=True)
    if SWITCHES:                                 # 27.11. abends (code 6): Start-Coop.ps1 starts Unlock-Coop-Garage.ps1 only with 6 off
        import garage_unlock_native_adapter as gu
        if gu.check(client) != 'patched': raise ValueError('experiment client without the in-game garage unlock (code 6)')
        manifest.update(garage_unlock_native=True)
        # 29.11. late (code F): Start-Coop.ps1 gives the host's server and garage window the page name only with this flag
        import garage_server_shm_adapter as gs
        if gs.check(server) != 'patched': raise ValueError('experiment server without the garage page (code F)')
        manifest.update(garage_server_shm=True)
        # 02.12. late (VERDRAHTUNG-2026-12-02.md): S1 and the crash guard D are server-only; no launcher flag needed
        import story_grid_151_hero_adapter as s1, gamemode_lan_kick_guard_adapter as lk
        if s1.check(server) != 'patched' or lk.check(server) != 'patched':
            raise ValueError('experiment server without S1 (13D6446) or the crash guard D (14043AE/13F2305)')
        # 05.12.: S1-neu (host on #2) in the experiment, the shared client pair of the three 05.12. client fixes
        if EXPERIMENT:
            import client_pair_0512 as p5, experiment_switches as xsw
            check_wiring = p5.check
            if private_combined:
                from build_spacing_experiment import verify_combined
                check_wiring = verify_combined
            if private_recovery:
                from recovery_eleven_a import verify_recovery
                check_wiring = lambda image: verify_recovery(image, server)
            if s1.built_target_slot(server) != xsw.S1_TARGET_SLOT or check_wiring(client) != 'wired':
                raise ValueError('experiment without S1-neu (13D6446) or the 05.12. client pair (.p0512c)')
    if generated is not None:                    # 08.12. (v0.7.19): what Install-Coop.ps1 creates in the package folder
        manifest.update(generated=generated)     # (cleanup of old versions and the updater's package check accept it)
    write(DEST / 'package-manifest.json', manifest); verify_manifest(DEST, manifest)
    updater_contract_step(DEST)                  # 12.12. (v0.7.21): no zip of a package that a published updater refuses
    archive = Path(str(DEST) + '.zip')
    with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED) as z:
        for path in sorted(DEST.rglob('*')):
            if path.is_file(): z.write(path, DEST.name + '/' + path.relative_to(DEST).as_posix())
    updater_contract_step(DEST, archive)         # 12.12. (v0.7.21): name, size, entries, root folder; a refused zip is deleted
    # 26.11. early (Review 26.11. Befund 1, item 4): the receipt next to the zip names the zip relative to the project
    # (no account path); any other string with the home path is written as %USERPROFILE%
    # 03.12.: a probe build in THERUN_PKG_OUTDIR outside the project names the full path (mask_home hides the account)
    zip_name = archive.relative_to(ROOT).as_posix() if archive.is_relative_to(ROOT) else str(archive)
    report.update(zip=zip_name, zip_sha256=sha(archive.read_bytes()))
    report = privacy.mask_home(report)
    write(DEST.parent / 'handback-receipt.json', report)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
