"""CLIENT candidate (Claude 18.11.2026 night, wave 4): 13.41 subway tunnel without the 30 fps clamp.

Cause (static, client R2 dbf5aa0b and 0.7.14 56dfa7c9, level data sm_13_41):
  * DE (NFSTR_DefinitiveEdition.asi, ClampSimRateWhenNoControl=1) hooks 7F6C73 'cmp byte [esi+4],0' and treats the
    byte as "PlayerHasVehicleControl". While it is 0, DE writes GameTimeSettings.MaxVariableFps = 30.
  * ESI there is the singleton [2880A0C]. It is the MINIMAP manager (vtable 246F0FC, strings MinimapBorderSegment ...),
    [obj+4] is "minimap active". It is set only by 7E5DC0(bool).
  * The HUD widget setter 9015E0(index, visible) keeps per widget {+0 forced_hidden, +1 requested_visible} at
    [hud+70] + index*18h. For index 10 (HUDWidgetType_MiniMap) it calls 7E5DC0(visible && !forced_hidden).
  * forced_hidden is written only by the level-script entity UIHUDVisibility (handler 80E970):
    HideWidget = 9016A0 (forced_hidden = 1), UnhideAll = 9016C0 (all forced_hidden = 0).
  * 13.41: SimpleAreaTrigger b94ee9d7 (2269, 40, 662) OnEnter -> UIHUDVisibility 6f0646d6 with 6 hide events, among
    them 0xD8BB4207 = HideWidget(10) MiniMap. Trigger 5d484946 (2526, 74, 303) OnEnter -> 0x4109ABDE = UnhideAll.
    Both triggers sit on the server and send NetworkedClient, i.e. to every client. In between lies the subway.
  => In the subway the minimap is forced hidden, DE reads "no control" and clamps to 30 fps although the player
     drives. The same byte made the old Nachtblock rule CFG_CONTROL switch the AI on there (17.11. live).
  Only 3 assets use HideWidget(MiniMap): sm_13_41, TutorialTip_Treatment_SHORT, OnlinePostRaceHidePartialHUD.

Fix: in 9015E0 the minimap manager follows only requested_visible. The flash widget itself still uses
(requested && !forced) at 90165D, so the minimap stays invisible in the subway exactly as authored. Cutscenes,
pause and QTEs are untouched: they switch the manager directly (7E5DC0 from 900EFD, 900F4B, 901854, 914384,
9157E2, 8FC324) or via requested_visible, never via forced_hidden.

Patch: 901608 'cmp byte ptr [esi],0' (80 3E 00) -> 'cmp al,al; nop' (38 C0 90). ZF is always 1 there, so the
following 'je 901617' keeps the 1 written at 90160B. AL is 0x0A (index) on this path, no other flag consumer.

Scope (review 25.11. finding 11 'M acts outside 13.41'), decision: stays GLOBAL, deliberately.
  * Behaviour changes only where forced_hidden(MiniMap) is set, i.e. only after HideWidget(10). That is written by
    exactly three assets: sm_13_41, TutorialTip_Treatment_SHORT, OnlinePostRaceHidePartialHUD. Everywhere else the
    block computes the same value as native (forced_hidden == 0).
  * In those three the visible HUD is unchanged (the flash widget keeps requested && !forced at 90165D); only the
    manager byte [[2880A0C]+4] follows requested_visible. Its readers: the manager's own update, DE's
    ClampSimRateWhenNoControl (reads it as 'player has control') and the old night-block CFG_CONTROL rule. In the
    tutorial tip (a tip while driving) 'control' is the truth; after an online race the end-of-race / cutscene
    paths switch the manager directly via 7E5DC0 (900EFD, 900F4B, 901854, 914384, 9157E2, 8FC324), not via
    forced_hidden. So outside 13.41 the effect is 'no 30 fps clamp while the minimap is script-hidden', which is
    the intended semantics of the byte, never a visible change.
  * A challenge gate ([[28824E8]+10] GUID == 13.41) needs ~60 bytes: it cannot live in the 19-byte block, and the
    experiment builder relocates the block as a fixed copy (experiment_switches.minimap_copies:
    BLOCK_BYTES.replace(ORIGINAL, PATCH) at +0x1040, max 0x20 bytes). Gating would need a new stub section and a
    builder layout change for no functional gain; the letter M (THERUN_FIX_OFF) already switches it off globally.
"""
import struct

SITE = 0x901608
ORIGINAL = bytes.fromhex('803e00')
PATCH = bytes.fromhex('38c090')
# Native decision block 901604..901617 (19 bytes) for a switchable wrapper in a shared builder.
BLOCK, BLOCK_END = 0x901604, 0x901617
BLOCK_BYTES = bytes.fromhex('84c9740a803e00c644240c017405c644240c00')
# Anchors checked on every image (all native in R2 and 0.7.14).
ANCHORS = (
    (0x9015FF, bytes.fromhex('83f80a7523')),                    # cmp eax,0A; jne 901627 (only the minimap widget)
    (0x901617, bytes.fromhex('8b54240c8b0d0c0a880252e89947eeff')),  # mov edx,[esp+C]; mov ecx,[2880A0C]; push; call 7E5DC0
    (0x7E5DC0, bytes.fromhex('8a442404884104')),                # 7E5DC0: mov al,[esp+4]; mov [ecx+4],al
    (0x9016AE, bytes.fromhex('c60201')),                        # HideWidget: forced_hidden = 1
    (0x7F6C73, bytes.fromhex('807e040057')),                    # DE control-check hook site (original, DE hooks at run time)
    (0x80EA86, bytes.fromhex('81fa0742bbd8')),                  # UIHUDVisibility: cmp edx,D8BB4207 ...
    (0x80EAC2, bytes.fromhex('c74424040a000000e9d12b0f00')),    # ... -> HideWidget(10)
)
MINIMAP, MINIMAP_ACTIVE, MINIMAP_WIDGET = 0x2880A0C, 4, 10
HIDE_MINIMAP_EVENT, UNHIDE_ALL_EVENT = 0xD8BB4207, 0x4109ABDE


def check(read):
    """read(address, size) -> bytes. Raises if an anchor or the site is not as expected. Returns 'native'/'patched'."""
    for address, expected in ANCHORS:
        if read(address, len(expected)) != expected: raise ValueError('anchor %08X changed' % address)
    block = read(BLOCK, len(BLOCK_BYTES))
    if block == BLOCK_BYTES: return 'native'
    if block == BLOCK_BYTES.replace(ORIGINAL, PATCH): return 'patched'
    raise ValueError('901604 block changed')


def patch_client(raw):
    """Return a patched copy of a client image (bytes/bytearray). Idempotent check, no sections added."""
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    state = check(pe.read)
    out = bytearray(raw)
    if state == 'native':
        off = pe.offset(SITE, 3)
        out[off:off + 3] = PATCH
    return out
