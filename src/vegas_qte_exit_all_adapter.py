"""SERVER candidate (Claude 18.11.2026, offline): the OOC 'leave the car' at challenge start applies to every human.

Authored [D]: sm_3_52_vegasooc interface Start (from Challenge OnStart, Server) -> [Server] VehicleInteractionEntity
4ad237b3 event 0x50666858. Same event in sm_3_53 and Chicago storymode (10.6). It is a plain event, no player event.
Native [C] ServerVehicleInteractionEntity::onEvent 13E2A70, branch 0x50666858 (13E2B70): for a non-player event the
player is 132AC60 = ONE story human (with the installed host_first_human: the HOST); if player->vt+0C() then
12DA0A0(player, 1, 1) = leave the controlled entry ([player+31C] vehicle, entry [player+318]). Every other human stays
in his car. Hypothesis [S] for the 3.52 GUEST black/missing world: the guest never leaves the car, so his on-foot pawn
never becomes his controlled/local pawn (camera TakeControl 0x2B7CE0D8 only on an owner change to the local player,
008CAFC0; .qtelbus finds no local pawn). Needs the live check in VEGAS-QTE-3-52-2026-11-18.md before any package use.

Patch: CALL 132AC60 at 13E2BAE (only reached in the 0x50666858 branch with a non-player event) -> stub:
  native 132AC60 -> story player P (returned unchanged, the native code then ejects P as before);
  only in the server story context [28E5C80] VT 25B6D50, challenge GameplayType 3 (OOC) and with 2..64 humans
  in ServerPlayerManager[28A3220]+78..7C (+260 == 0): every other human H with H->vt+0C() true gets the same native
  12DA0A0(H, 1, 1) first. Bots, the story player and humans without a vehicle entry are untouched.
No player list/flag writes, no new events, no network messages. Registers/flags preserved except EAX (= P).
"""
import struct
from checkpoint_humans_adapter import Code, story_guard
from pause_ai_adapter import absolute

SITE, SELECTOR, EXIT = 0x13E2BAE, 0x132AC60, 0x12DA0A0
HANDLER = 0x13E2A70
ORIGINAL = b'\xe8' + struct.pack('<i', SELECTOR - SITE - 5)
PLAYERS = 0x28A3220
CALLS, ARMED, EJECTED, NO_VEHICLE = 0, 4, 8, 12
DATA_SIZE = 0x20


def call_patch(stub):
    return b'\xe8' + struct.pack('<i', stub - SITE - 5)


def make_code(base, data):
    c = Code(base)
    c.branch('e8', SELECTOR)                        # native story player, ECX = player manager as at the site
    c.emit('9c60')                                  # EAX (P) is restored by POPAD
    absolute(c, 'ff05', data + CALLS)
    c.emit('85c0'); c.branch('0f84', 'done')
    c.emit('89c5')                                  # ebp = P
    story_guard(c, 'done')                          # eax = ServerStoryModeContext
    c.emit('8b401085c0'); c.branch('0f84', 'done')  # challenge
    c.emit('83782803'); c.branch('0f85', 'done')    # GameplayType OOC only
    absolute(c, '8b35', PLAYERS); c.emit('85f6'); c.branch('0f84', 'done')
    c.emit('8b5e788b7e7c85db'); c.branch('0f84', 'done')
    c.emit('89fa29da'); c.branch('0f82', 'done')
    c.emit('81fa00010000'); c.branch('0f87', 'done')
    c.emit('f6c203'); c.branch('0f85', 'done')
    c.emit('31c989de')                              # count humans: ecx = 0, esi = begin
    c.label('count'); c.emit('39fe'); c.branch('0f84', 'counted')
    c.emit('8b0683c60485c0'); c.branch('0f84', 'count')
    c.emit('80b86002000000'); c.branch('0f85', 'count')
    c.emit('41'); c.branch('e9', 'count')
    c.label('counted'); c.emit('83f902'); c.branch('0f82', 'done')
    absolute(c, 'ff05', data + ARMED)
    c.emit('89de')                                  # esi = begin
    c.label('next'); c.emit('39fe'); c.branch('0f84', 'done')
    c.emit('8b0683c60485c0'); c.branch('0f84', 'next')
    c.emit('80b86002000000'); c.branch('0f85', 'next')
    c.emit('39e8'); c.branch('0f84', 'next')        # story player: native path below the site
    c.emit('89c18b11ff520c84c0'); c.branch('0f84', 'no_vehicle')   # H->vt+0C()
    c.emit('8b4efc6a016a01'); c.branch('e8', EXIT)  # 12DA0A0(H, 1, 1), thiscall RET 8
    absolute(c, 'ff05', data + EJECTED); c.branch('e9', 'next')
    c.label('no_vehicle'); absolute(c, 'ff05', data + NO_VEHICLE); c.branch('e9', 'next')
    c.label('done'); c.emit('619dc3')
    return c.finish()


def patch_server(raw):
    """Offline image: append .vqexit/.vqexitd and redirect the CALL at 13E2BAE. Returns (bytes, report)."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(raw)
    if pe.read(SITE, 5) != ORIGINAL: raise ValueError('13E2BAE is not CALL 132AC60')
    if pe.read(SITE - 6, 6) != bytes.fromhex('8b0d') + struct.pack('<I', PLAYERS): raise ValueError('player manager load changed')
    if pe.read(SITE + 5, 12) != bytes.fromhex('8bf08b168b420c8bceffd084'): raise ValueError('native exit path changed')
    out, code, data = append_sections(raw, lambda c, d: make_code(c, d or c + 0x10000), bytes(DATA_SIZE), b'.vqexit', b'.vqexitd')
    out = bytearray(out)
    off = PE32(bytes(out)).offset(SITE, 5); out[off:off + 5] = call_patch(code)
    return bytes(out), dict(site=hex(SITE), code=hex(code), data=hex(data), scope='story OOC, 2..64 humans',
                            installed=False, gameplay_verified=False)
