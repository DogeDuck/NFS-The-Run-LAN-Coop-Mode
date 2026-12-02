"""Unicorn: real server generator 1277E3F..1277E85 with the env-gated meme stubs, built on the R2 server image."""
import struct, unittest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
import build_cutscene_night_candidate as cand
import meme_env_adapter as a
import meme_names_adapter as names
from pe_image_readonly import PE32

GETENV = 0x5500000


class MemeEnv(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r2, _ = cand.build_server(cand.base('server'))
        cls.out, cls.report = a.build(r2)
        cls.pe = PE32(cls.out); cls.r2 = PE32(r2)
        sec = {s['name']: s for s in cls.pe.sections}
        cls.code_va = cls.pe.base + sec['.memenv']['rva']; cls.data_va = cls.pe.base + sec['.memenvd']['rva']
        cls.code = cls.pe.read(cls.code_va, sec['.memenv']['virtual_size'])
        cls.data = cls.pe.read(cls.data_va, sec['.memenvd']['virtual_size'])

    def generate(self, env, index=13, image=None):
        pe = PE32(image) if image else self.pe
        sec = {x['name']: x for x in pe.sections}
        code_img = pe.read(self.code_va, sec['.memenv']['virtual_size'])
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        for base, size in ((0x400000, 0x200000), (0x1200000, 0x100000), (0x2500000, 0x300000), (0x2800000, 0x300000),
                           (self.code_va, 0x2000), (0x5200000, 0x10000), (0x5300000, 0x10000), (GETENV, 0x1000)):
            u.mem_map(base, size)
        code = pe.read(0x1277E3F, 0x46); u.mem_write(0x1277E3F, code)
        u.mem_write(0x2591570, pe.read(0x2591570, 0x110)); u.mem_write(names.TABLE, pe.read(names.TABLE, 0x70))
        u.mem_write(self.code_va, code_img); u.mem_write(self.data_va, self.data)
        u.mem_write(0x28A2D90, struct.pack('<I', 26)); u.mem_write(a.GETENV_IAT, struct.pack('<I', GETENV))
        calls = [i for i in range(len(code) - 4) if code[i] == 0xE8]
        targets = sorted({0x1277E3F + i + 5 + struct.unpack('<i', code[i + 1:i + 5])[0] for i in calls})
        picks = iter((index, 4)); seen = []
        def hook(emu, pc, size, d):
            sp = emu.reg_read(UC_X86_REG_ESP)
            if pc == GETENV:
                ret, name, buf, n = struct.unpack('<4I', emu.mem_read(sp, 16))
                if env is None: emu.reg_write(UC_X86_REG_EAX, 0)
                else: emu.mem_write(buf, env.encode() + b'\0'); emu.reg_write(UC_X86_REG_EAX, len(env))
                emu.reg_write(UC_X86_REG_ESP, sp + 16); emu.reg_write(UC_X86_REG_EIP, ret)
            elif pc in targets:
                ret = struct.unpack('<I', emu.mem_read(sp, 4))[0]
                seen.append(struct.unpack('<4I', emu.mem_read(sp + 4, 16)))
                emu.reg_write(UC_X86_REG_EAX, next(picks, 0)); emu.reg_write(UC_X86_REG_ESP, sp + 4); emu.reg_write(UC_X86_REG_EIP, ret)
        u.hook_add(UC_HOOK_CODE, hook)
        u.reg_write(UC_X86_REG_ESP, 0x5308000); u.reg_write(UC_X86_REG_EBX, 0); u.reg_write(UC_X86_REG_ESI, 0)
        u.emu_start(0x1277E3F, 0x1277E85, count=600)
        fmt_call = [s for s in seen if s[2] and s[1] != 0 and s[0] != 0][-1]
        _, fmt, name_ptr, _ = fmt_call
        return bytes(u.mem_read(fmt, 6)).split(b'\0')[0], bytes(u.mem_read(name_ptr, 32)).split(b'\0')[0].decode()

    def test_native_data_untouched(self):
        self.assertEqual(self.pe.read(names.TABLE, 4 * names.COUNT), self.r2.read(names.TABLE, 4 * names.COUNT))
        self.assertEqual(self.pe.read(names.FORMAT, 6), names.FORMAT_BYTES)

    def test_option_on(self):
        self.assertEqual(self.generate('1'), (b'%s', names.load_names()[13]))

    def test_option_off_or_missing_is_native(self):
        for env in (None, '0', '', '11', 'yes'):
            self.assertEqual(self.generate(env), (b'%s %c', names.ORIGINAL_FIRST[13]), env)


    def test_replace_names_roundtrip(self):
        # 17.11. late: user names; the 0.7.13 base server keeps the frozen list, the package swaps only the pool
        frozen = names.load_names(names.SHIPPED_FILE); current = names.load_names()
        old = a.replace_names(self.out, frozen, current)
        self.assertEqual(len(old), len(self.out))
        self.assertEqual(a.replace_names(old, current, frozen), self.out)
        self.assertEqual(self.generate('1', 21, old), (b'%s', frozen[21]))
        for i in (1, 17, 21):                      # Burgy-Bergen, Insolvenz-Audi-Ibo, Yeetus-SmellyFeetus-Yasin (25)
            self.assertEqual(self.generate('1', i), (b'%s', current[i]), i)
        self.assertEqual(self.generate(None, 21, old), (b'%s %c', names.ORIGINAL_FIRST[21]))
        changed = [i for i in range(len(old)) if old[i] != self.out[i]]
        sec = {x['name']: x for x in self.pe.sections}['.memenv']
        pe_off = struct.unpack_from('<I', self.out, 0x3C)[0]; opt_size = struct.unpack_from('<H', self.out, pe_off + 20)[0]
        index = [x['name'] for x in self.pe.sections].index('.memenv')
        vsize = pe_off + 24 + opt_size + 40 * index + 8                                                # .memenv VirtualSize
        self.assertTrue(all(sec['raw'] <= i < sec['raw'] + sec['size'] or vsize <= i < vsize + 4 for i in changed))

    def test_replace_names_refuses_wrong_base_or_overflow(self):
        current = names.load_names()
        with self.assertRaises(ValueError): a.replace_names(self.out, current, list(reversed(current)))
        long = ['X' * 25] * names.COUNT
        with self.assertRaises(ValueError): a.replace_names(self.out, long, current)


if __name__ == '__main__':
    unittest.main()
