"""Unicorn: the real orphan release stub (scene_ai_orphan_release_adapter) with the relay guard patched in.

Reuses the machine of test_scene_ai_orphan_release_adapter (real 990540 AIControlSetter, recording F29820).
Proves: relay owner set -> no release, counted; no owner -> release after 6 s as before; owner cleared -> a full new
6-s window; the pause guard still blocks (not counted as relay); the site is found once in the real .handbk block.
"""
import struct
import unittest

from offline_test_images import image
from pe_image_readonly import PE32
import build_handback_package as hb
import pause_ai_adapter as pause
import scene_ai_orphan_release_adapter as orphan
import orphan_relay_guard_adapter as g
import test_scene_ai_orphan_release_adapter as base

CODE, DATA, PAUSE = base.CODE, base.DATA, base.PAUSE
GUARD, OWNER, COUNTER = CODE + 0x800, DATA + 0x100, DATA + 0x104


class RelayGuard(unittest.TestCase):
    machine_base = base.OrphanSceneAI.machine
    event, frame, ai_on, stats, night_frames = (base.OrphanSceneAI.event, base.OrphanSceneAI.frame, base.OrphanSceneAI.ai_on,
                                                base.OrphanSceneAI.stats, base.OrphanSceneAI.night_frames)

    @classmethod
    def setUpClass(cls):
        cls.pe = PE32(image('client', 'integrated'))

    def machine(self):
        u = self.machine_base()
        code = bytes(u.mem_read(CODE, 0x400))
        site, block = g.find_site(code, CODE, pause_data=PAUSE)
        u.mem_write(GUARD, g.make_code(GUARD, site, block, OWNER, COUNTER, pause_data=PAUSE))
        u.mem_write(site, g.site_patch(site, GUARD))
        self.site = site
        return u

    def counter(self): return struct.unpack('<I', self.u.mem_read(COUNTER, 4))[0]

    def test_no_owner_releases_after_6s_as_before(self):
        self.machine(); self.event(base.ENABLE)
        for _ in range(370): self.frame()
        self.assertEqual(self.stats()['released'], 0)
        for _ in range(20): self.frame()
        self.assertEqual((self.ai_on(), self.stats()['released'], self.counter()), (0, 1, 0))
        self.assertEqual(self.calls[-1], (0, 0, 0)); self.assertEqual(self.night_frames(), 390)

    def test_relay_owner_blocks_and_counts(self):
        self.machine(); self.event(base.ENABLE); self.put(OWNER, base.E)
        for _ in range(800): self.frame()
        self.assertEqual((self.ai_on(), self.stats()['released'], len(self.calls)), (1, 0, 1))
        self.assertEqual(self.counter(), 800); self.assertEqual(self.stats()['blocked'], 800)
        self.assertEqual(self.night_frames(), 800)

    def test_owner_cleared_needs_a_full_new_window(self):
        self.machine(); self.event(base.ENABLE); self.put(OWNER, base.E)
        for _ in range(300): self.frame()
        self.put(OWNER, 0)
        for _ in range(370): self.frame()
        self.assertEqual(self.stats()['released'], 0)
        for _ in range(20): self.frame()
        self.assertEqual(self.stats()['released'], 1)

    def test_pause_guard_still_blocks_not_counted(self):
        self.machine(); self.event(base.ENABLE); self.put(PAUSE + pause.ACTIVE, 1)
        for _ in range(800): self.frame()
        self.assertEqual((self.stats()['released'], self.counter()), (0, 0))

    def test_site_patch_shape(self):
        self.machine()
        self.assertEqual(self.u.mem_read(self.site + 5, 8), b'\x90' * 8)
        self.assertEqual(len(g.site_patch(self.site, GUARD)), g.PATCH_LEN)

    def test_real_handback_block_has_one_site_jumping_to_block(self):
        code, data = 0x2BA1000, 0x2BB1000
        block_bytes = hb.handback_block(code, data)
        site, block = g.find_site(block_bytes[:hb.STOP_OFFSET], code)
        self.assertLess(site - code, hb.STOP_OFFSET)
        # the ENGAGED check right before it (cmp dword [night+ENGAGED],0 ; jnz) targets the same 'block' label
        i = site - code - 13
        self.assertEqual(block_bytes[i:i + 2], b'\x83\x3d')
        self.assertEqual(block_bytes[i + 7:i + 9], b'\x0f\x85')
        self.assertEqual(site + struct.unpack_from('<i', block_bytes, i + 9)[0], block)
        self.assertEqual(g.STOP_OFFSET, hb.STOP_OFFSET)

    def test_built_experiment_client_carries_the_guard(self):
        """08.12. night: wired in client_pair_0512 - site jump, guard bytes, owner = relay OWNER_E, counter zero."""
        import test_client_pair_0512 as tp, client_pair_0512 as p5, scene_ai_relay_adapter as sr
        raw, rep = tp.built()
        pe = PE32(raw)
        code = g.handbk_code(pe)
        stub = [s for s in pe.sections if s['name'] == '.p0512c'][0]; stub = pe.base + stub['rva'] + p5.ORPHAN_CODE
        data = [s for s in pe.sections if s['name'] == '.p0512d'][0]; data = pe.base + data['rva']
        orig = hb.handback_block(code, code + 0x10000)[:hb.STOP_OFFSET]   # data address does not change the pause check
        site, block = g.find_site(orig, code)
        self.assertEqual(pe.read(site, g.PATCH_LEN), g.site_patch(site, stub))
        want = g.make_code(stub, site, block, data + p5.RELAY_DATA + sr.OWNER_E, data + p5.ORPHAN_DATA)
        self.assertEqual(pe.read(stub, len(want)), want)
        self.assertEqual(pe.read(data + p5.ORPHAN_DATA, 4), bytes(4))
        self.assertIn('OG', rep['modes'])

    def test_not_found_twice_raises(self):
        pat = g.pause_check() + b'\0\0\0\0'
        with self.assertRaises(ValueError): g.find_site(pat + pat, 0x1000)
        with self.assertRaises(ValueError): g.find_site(b'\x90' * 32, 0x1000)


if __name__ == '__main__':
    unittest.main()
