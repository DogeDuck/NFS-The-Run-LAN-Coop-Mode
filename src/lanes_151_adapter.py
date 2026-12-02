"""1.51 orphan-spawn recovery: 4 lanes instead of 2 (Claude 16.11.2026 review of Codex' orphan_spawn_release_adapter).

Shipped since 0.7.x (.spnfix/.spnstat in every client incl. installed R2-MEME dbf5aa0b): after the orphan actor
release each client teleports ITS OWN car once via F1A850 to lane = playerId & 1, i.e. stats+0x100 / +0x180
(reference matrix -/+ 2.5 m along the right axis). With 3-4 players, ids 0/2 and 1/3 get the SAME matrix:
two cars teleported into each other (nobody noticed with 2 players).
Patch (11 bytes at 2B8026C, right before 'push eax; mov ecx,edi; call F1A850'):
  and eax,1; shl eax,7; add eax,2B81100   ->   and eax,3; mov eax,[eax*4+TABLE]; nop
TABLE = 4 lane pointers: the two native lanes unchanged + two new lanes 8 m behind them (minus forward axis).
Players 0 and 1 get byte-identical behaviour to before.
"""
import struct

SITE = 0x2B8026C
STATS = 0x2B81000
ORIGINAL = bytes.fromhex('83e001c1e007') + b'\x05' + struct.pack('<I', STATS + 0x100)
LANES = (STATS + 0x100, STATS + 0x180)
BACK_M = 8.0
TABLE_OFFSET, NEW_LANE_OFFSET = 0x80, 0x100       # inside the handback data section
DATA_END = NEW_LANE_OFFSET + 0x80


def site_bytes(table):
    return bytes.fromhex('83e003') + bytes.fromhex('8b0485') + struct.pack('<I', table) + b'\x90'


def new_lane(matrix, back=BACK_M):
    m = list(matrix)
    for axis in range(3): m[12 + axis] -= m[8 + axis] * back     # row 2 = forward
    return m


def data_bytes(pe, data_va):
    """Returns (offset, bytes) pairs to place into the data section at data_va."""
    native = [struct.unpack('<16f', pe.read(x, 64)) for x in LANES]
    lanes = [data_va + NEW_LANE_OFFSET, data_va + NEW_LANE_OFFSET + 0x40]
    table = struct.pack('<4I', LANES[0], LANES[1], lanes[0], lanes[1])
    return [(TABLE_OFFSET, table), (NEW_LANE_OFFSET, struct.pack('<16f', *new_lane(native[0]))),
            (NEW_LANE_OFFSET + 0x40, struct.pack('<16f', *new_lane(native[1])))]
