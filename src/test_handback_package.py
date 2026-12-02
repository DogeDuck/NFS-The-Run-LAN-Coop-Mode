"""Offline: the BUILT 0.7.13 client bytes (not regenerated code) behave like the adapter tests.

Maps the packaged .handbk section and runs it in Unicorn against the real AIControlSetter/stop-reader code.
"""
import struct, unittest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
import build_cutscene_night_candidate as cand
import build_handback_package as pkg
from pe_image_readonly import PE32
from offline_test_images import image
import cutscene_ai_adapter as ai
import orphan_stop_release_adapter as stop
import scene_ai_orphan_release_adapter as orphan
import lanes_151_adapter as lanes
import manual_retry_arg_fix as retryfix
RETRY_CODE, RETRY_DATA = 0x2B80400, 0x2B81040
from build_test_package import sha

H, STACK, RET, TICKFN = 0x32000000, 0x33000000, 0x34000000, 0x35000000
PLAYER, E, V, AIHOLD, AIP, CTRL, ONLINE_OBJ, SETTER, EVENT, INPUT = (H + x for x in (0x1000, 0x2000, 0x4000, 0x8000, 0x9000, 0xA000, 0xB000, 0xC000, 0xD000, 0xE000))
STUBS = {0x1187FF0: 4, 0xF26530: 0, 0xF2E090: 0, 0xF11920: 0, 0xF29820: 12, 0x863270: 0}


class HandbackPackage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = cand.build_client(cand.base('client'))[0]
        cls.raw, cls.rep = pkg.client_image(cls.before)
        cls.pe, cls.native = PE32(cls.raw), PE32(image('client', 'integrated'))
        cls.code, cls.data = int(cls.rep['code'], 16), int(cls.rep['data'], 16)

    def test_only_three_sites_and_new_sections_changed(self):
        old = PE32(self.before)
        self.assertEqual(self.pe.read(orphan.SITE, 5), orphan.call_patch(self.code + pkg.PARTNER_OFFSET))   # B1 partner key is the chain head
        self.assertEqual(self.pe.read(stop.SITE, 7), stop.site_patch(self.code + pkg.STOP_OFFSET))
        names = [s['name'] for s in self.pe.sections]
        self.assertEqual(names[-6:], list(__import__('patch_manifest').CLIENT_NEW_SECTIONS))   # 0.7.14: + finish stop, ghost
        for s in old.sections:                       # every old section identical except the two sites
            va = old.base + s['rva']; a, b = bytearray(old.read(va, s['size'])), bytearray(self.pe.read(va, s['size']))
            for site, n in __import__('patch_manifest').client_sites():          # C2: central list
                if va <= site < va + s['size']: a[site - va:site - va + n] = b[site - va:site - va + n]
            self.assertEqual(a, b, s['name'])
        block = pkg.handback_block(self.code, self.data)
        self.assertEqual(self.pe.read(self.code, len(block)), block)

    def test_retry_151_select_only(self):
        import fix_switches
        code = retryfix.client_code(RETRY_CODE, RETRY_DATA, fix_switches.switch(self.code + fix_switches.INIT_OFFSET, self.data, 'S'))
        self.assertEqual(self.pe.read(RETRY_CODE, len(code)), code)
        self.assertNotEqual(PE32(self.before).read(RETRY_CODE, len(code)), code)

    def test_server_review_fixes_merged(self):
        import build_meme2_package as meme2, build_offline_selection_package as sel
        import story_ai_gate_n_fix as s1, manual_retry_server_n_fix as s3
        image = sel.server_image(meme2.build_server(cand.base('server'))[0])[0]      # with the 1.2 success node
        base = pkg.server_0713_base()                                                # exact 75109eda
        merged = pkg.server_review_fixes(image)
        self.assertIn(__import__('uuid').UUID('8d64aa04-29e4-493a-b5b5-dfa7b9649b5a').bytes_le[:4], merged)
        for fix in (s1.patch_server, lambda raw: s3.patch_server(raw, wreck_retry=pkg.WRECK_RETRY_151)):   # 17.11.: 1.51 wreck -> retry
            new = fix(base)
            for block in range(0, len(base), 4096):
                if new[block:block + 4096] != base[block:block + 4096]:
                    for i in range(block, min(block + 4096, len(base))):
                        if new[i] != base[i]: self.assertEqual(merged[i], new[i])
        import meme_env_adapter as meme_env, meme_names_adapter as mna      # 17.11. late: user meme names, pool only
        import race_first_human_finish as racefin                             # 17.11. late: 1.51 race end
        finished = racefin.patch_server(merged, only_1_51=True)[0] if pkg.RACE_FIRST_HUMAN_151 else merged
        final = meme_env.replace_names(finished, mna.load_names(), mna.load_names(mna.SHIPPED_FILE))
        self.assertEqual(pkg.server_final(pkg.server_before())[0], final)
        r = __import__('json').loads((pkg.DEST.parent / 'handback-receipt.json').read_text(encoding='utf-8-sig'))
        self.assertEqual(r['server_sha256'], sha(final))

    def test_lan_search_in_package(self):
        import lan_search_edits
        for name, marker in lan_search_edits.MARKER.items():
            self.assertIn(marker, (pkg.DEST / name).read_bytes(), name)
        self.assertIn(b'function Find-CoopHosts', (pkg.DEST / 'Coop-SessionTools.ps1').read_bytes())

    def test_night_control_rule_off(self):
        import cutscene_ai_adapter as ai
        self.assertEqual(struct.unpack('<I', PE32(self.before).read(pkg.NIGHT_DATA + ai.CONFIG, 4))[0], 15)
        self.assertEqual(struct.unpack('<I', self.pe.read(pkg.NIGHT_DATA + ai.CONFIG, 4))[0], 15 & ~ai.CFG_CONTROL)

    def test_receipt_hash(self):
        import json
        r = json.loads((pkg.DEST.parent / 'handback-receipt.json').read_text(encoding='utf-8-sig'))
        self.assertEqual(r['client_sha256'], sha(self.raw))

    def machine(self):
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        pages = {0x692000, 0x69E000, 0x990000, 0x1187000, 0x1188000, 0xF26000, 0xF2E000, 0xF11000, 0xF29000, 0x863000,
                 0x98C000, 0x2400000, 0x23DE000, 0x2880000, 0x2882000, 0x2888000, 0x2A8B000, 0x2B85000, 0x2B9D000, 0x2B9F000,
                 0x2BA0000, self.code, self.code + 0x1000, self.data}
        for p in sorted(pages): u.mem_map(p, 0x1000)
        for base, size in ((H, 0x20000), (STACK, 0x10000), (RET, 0x1000), (TICKFN, 0x1000)): u.mem_map(base, size)
        for p in (0x692000, 0x69E000, 0x990000, 0x98C000, 0x2400000, 0x23DE000): u.mem_write(p, self.pe.read(p, 0x1000))
        sec = [x for x in self.pe.sections if x['name'] == '.handbk'][0]
        u.mem_write(self.code, self.pe.read(self.code, sec['size']))
        for name in ('.finstop', '.finstst'):                      # 0.7.14: 990573 now jumps into the post-finish stub
            s = [x for x in self.pe.sections if x['name'] == name][0]; va = self.pe.base + s['rva']
            u.mem_map(va, 0x1000); u.mem_write(va, self.pe.read(va, s['size']))
        put = lambda at, *v: u.mem_write(at, struct.pack('<%dI' % len(v), *v))
        self.u, self.put, self.calls, self.tick = u, put, [], 5000
        put(ai.ONLINE, ONLINE_OBJ); u.mem_write(ONLINE_OBJ + 8, b'\0'); put(ONLINE_OBJ + 0xA4, 3)
        put(ai.PLAYERS, H + 0x500); put(H + 0x5BC, PLAYER); put(PLAYER + 0x318, E); put(PLAYER + 0x320, 1)
        put(E, ai.ENTITY_VT); put(E + 0xE4, V); put(E + 0x7C, AIHOLD); put(AIHOLD + 8, AIP); put(AIP, ai.AIPLAYER_VT)
        put(V, ai.VEHICLE_VT); put(V + 0x134, INPUT)
        put(ai.CONTROL_OBJ, CTRL); u.mem_write(CTRL + 4, b'\1')
        put(orphan.NIGHT_DATA + ai.QUIET, 30); put(orphan.NIGHT_DATA + ai.QUIET_LIMIT, 15)
        put(SETTER + 8, 1 << 15)
        put(ai.CTL_GETTICK_IAT, TICKFN); u.mem_write(TICKFN, b'\xa1' + struct.pack('<I', TICKFN + 0x100) + b'\xc3')
        u.mem_write(orphan.NIGHT_FRAME, b'\xc3')                    # installed night frame replaced by ret here
        def hook(emu, pc, size, d):
            if pc in STUBS:
                sp = emu.reg_read(UC_X86_REG_ESP); back = struct.unpack('<I', emu.mem_read(sp, 4))[0]
                if pc == 0xF29820:
                    self.calls.append(struct.unpack('<3I', emu.mem_read(sp + 4, 12)))
                    emu.mem_write(AIP + 0x20, bytes([self.calls[-1][0] & 1]))
                emu.reg_write(UC_X86_REG_EAX, {0xF26530: PLAYER, 0xF2E090: E, 0xF11920: V}.get(pc, 0))
                emu.reg_write(UC_X86_REG_ESP, sp + 4 + STUBS[pc]); emu.reg_write(UC_X86_REG_EIP, back)
        u.hook_add(UC_HOOK_CODE, hook)

    def event(self, eid):
        esp = STACK + 0x8000; self.put(EVENT + 4, eid); self.put(esp, RET, EVENT)
        self.u.reg_write(UC_X86_REG_ESP, esp); self.u.reg_write(UC_X86_REG_ECX, SETTER)
        self.u.emu_start(0x990540, RET, count=5000)

    def frame(self):
        """Packaged E6072E: CALL .handbk orphan stub, which tail-jumps to the night frame (ret here)."""
        self.tick += 16; self.put(TICKFN + 0x100, self.tick)
        esp = STACK + 0x8000; self.put(esp, RET); self.u.reg_write(UC_X86_REG_ESP, esp)
        target = self.code + pkg.INTRO_OFFSET          # chain after the partner-key head (tested in test_partner_key_adapter)
        self.u.emu_start(target, RET, count=5000)

    def vehicle_update(self):
        self.tick += 16; self.put(TICKFN + 0x100, self.tick)
        esp = STACK + 0x8000; self.put(esp, RET, 0); self.u.reg_write(UC_X86_REG_ESP, esp); self.u.reg_write(UC_X86_REG_ECX, V)
        def end(emu, pc, s, d):
            if pc == 0x6924DB: emu.emu_stop()
        h = self.u.hook_add(UC_HOOK_CODE, end); self.u.emu_start(0x6924A0, RET, count=3000); self.u.hook_del(h)
        return self.u.reg_read(UC_X86_REG_EIP) == RET

    def test_packaged_orphan_ai_release(self):
        self.machine(); self.event(0xF5CD8ECB)
        for _ in range(360): self.frame()
        self.assertEqual(self.calls[-1][0], 1)
        for _ in range(40): self.frame()
        self.assertEqual(self.calls[-1], (0, 0, 0)); self.assertEqual(self.u.mem_read(AIP + 0x20, 1)[0], 0)
        self.assertEqual(orphan.decode(self.u.mem_read(self.data, 32))['released'], 1)

    def test_packaged_stop_release(self):
        self.machine(); self.event(0x2C667533); self.u.mem_write(AIP + 0x20, b'\0')
        held = [self.vehicle_update() for _ in range(110)]
        self.assertTrue(all(held[:90])); self.assertFalse(held[-1])
        self.assertEqual(stop.decode(self.u.mem_read(self.data + pkg.STOP_DATA, 20))['released'], 1)


if __name__ == '__main__':
    unittest.main()
