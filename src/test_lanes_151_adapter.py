"""Unicorn: the packaged 1.51 lane selection (real .spnfix bytes) gives 4 distinct lanes; ids 0/1 unchanged."""
import math, struct, unittest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import *
import build_cutscene_night_candidate as cand
import build_handback_package as pkg
import lanes_151_adapter as lanes
from pe_image_readonly import PE32

START, CALL_SITE = 0x2B8025B, 0x2B8027A        # mov eax,[2888F78] ... call F1A850
H, STACK = 0x32000000, 0x33000000


class Lanes151(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = PE32(cand.build_client(cand.base('client'))[0])
        raw, cls.rep = pkg.client_image(cand.build_client(cand.base('client'))[0])
        cls.pe = PE32(raw); cls.data = int(cls.rep['data'], 16)

    def lane_for(self, pe, player_id):
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        for p in (0x2B80000, 0x2B81000, 0x2888000, self.data): u.mem_map(p, 0x1000)
        u.mem_map(H, 0x10000); u.mem_map(STACK, 0x10000)
        u.mem_write(0x2B80000, pe.read(0x2B80000, 0x600)); u.mem_write(0x2B81000, pe.read(0x2B81000, 0x200))
        if pe is self.pe: u.mem_write(self.data, pe.read(self.data, 0x200))
        u.mem_write(0x2888F78, struct.pack('<I', H)); u.mem_write(H + 0xBC, struct.pack('<I', H + 0x1000))
        u.mem_write(H + 0x1000 + 0x334, struct.pack('<I', player_id))
        u.reg_write(UC_X86_REG_ESP, STACK + 0x8000); u.emu_start(START, CALL_SITE, count=50)
        ptr = struct.unpack('<I', u.mem_read(u.reg_read(UC_X86_REG_ESP), 4))[0]
        return ptr, struct.unpack('<16f', u.mem_read(ptr, 64))

    def test_site_original_in_installed(self):
        self.assertEqual(self.before.read(lanes.SITE, 11), lanes.ORIGINAL)
        self.assertEqual(self.pe.read(lanes.SITE, 11), lanes.site_bytes(self.data + lanes.TABLE_OFFSET))

    def test_ids_0_1_identical_to_native(self):
        for pid in (0, 1):
            self.assertEqual(self.lane_for(self.pe, pid), self.lane_for(self.before, pid))

    def test_native_bug_ids_collide(self):
        self.assertEqual(self.lane_for(self.before, 0), self.lane_for(self.before, 2))
        self.assertEqual(self.lane_for(self.before, 1), self.lane_for(self.before, 3))

    def test_four_distinct_lanes_behind_with_same_rotation(self):
        got = [self.lane_for(self.pe, pid)[1] for pid in range(4)]
        pos = [m[12:15] for m in got]
        for i in range(4):
            for j in range(i + 1, 4): self.assertGreater(math.dist(pos[i], pos[j]), 4.9, (i, j))
        for k in (0, 1):
            self.assertEqual(got[k + 2][:12], got[k][:12])                       # same rotation
            self.assertAlmostEqual(math.dist(pos[k + 2], pos[k]), lanes.BACK_M, places=3)
            fwd = got[k][8:11]
            back = [pos[k + 2][a] - pos[k][a] for a in range(3)]
            self.assertLess(sum(f * b for f, b in zip(fwd, back)), 0)           # behind, not ahead


if __name__ == '__main__':
    unittest.main()
