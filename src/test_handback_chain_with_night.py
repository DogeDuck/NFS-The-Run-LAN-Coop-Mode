"""Unicorn integration: intro -> jack -> orphan scene AI frame stubs chained IN FRONT OF the real night block code.

Uses Codex' Emu harness (test_cutscene_ai_adapter), whose frame() asserts that every register, ECX (level), the stack,
and EFLAGS reach the native frame target unchanged. Checks that the chain never disturbs the night block's own
scene/AI decisions and that the orphan release only acts on native AI that nobody owns.
"""
import unittest
import cutscene_ai_adapter as a
import test_cutscene_ai_adapter as t
import scene_ai_orphan_release_adapter as orphan
import jack_show_retry_adapter as jack
import intro_catchup_adapter as intro

CHAIN = t.CODE + 0x9000
O_DATA, J_DATA, I_DATA, P_DATA = t.DATA + 0x1200, t.DATA + 0x1300, t.DATA + 0x1400, t.DATA + 0x1E00


class ChainEmu(t.Emu):
    def __init__(self, chained=True, **kw):
        super().__init__(**kw)
        self.night = self.entry['frame']
        if chained:
            o = orphan.make_code(CHAIN, O_DATA, night_frame=self.night, night=t.DATA, pause_data=P_DATA)
            j = jack.make_code(CHAIN + 0x400, J_DATA, CHAIN)
            i = intro.make_code(CHAIN + 0x1000, I_DATA, CHAIN + 0x400 + jack.FRAME_OFFSET, night=t.DATA, pause_data=P_DATA)
            for at, code in ((CHAIN, o), (CHAIN + 0x400, j), (CHAIN + 0x1000, i)): self.u.mem_write(at, code)
            self.u.mem_write(I_DATA, intro.data_init())
            self.entry = dict(self.entry, frame=CHAIN + 0x1000)

    def orphan_stats(self): return orphan.decode(bytes(self.u.mem_read(O_DATA, 32)))


KW = dict(config=15, quiet=15, ghost=True, control=True, control_lease_ms=30000, async_ai=False)


class ChainWithNight(unittest.TestCase):
    def scenario(self, chained):
        e = ChainEmu(chained=chained, **KW)
        e.frame(5)
        e.set_running([t.SEQ]); e.frame(40)          # scene: night switches AI on for the non-actor local car
        e.set_running([]); e.frame(60)               # scene over: night releases its own AI
        return e

    def test_night_decisions_identical_with_chain(self):
        plain, chained = self.scenario(False), self.scenario(True)
        self.assertEqual(chained.ai_calls, plain.ai_calls)
        self.assertEqual(chained.types(), plain.types())
        self.assertEqual(chained.counters(), plain.counters())
        self.assertEqual(chained.orphan_stats()['released'], 0)       # night owned the AI, orphan stayed out

    def test_native_scene_ai_without_disable_is_released_after_6s(self):
        e = ChainEmu(**KW)
        e.w(a.CONTROL_OBJ, '<I', t.HEAP + 0x1F000); e.u.mem_write(t.HEAP + 0x1F004, b'\1')   # player has control
        e.frame(20)
        e.u.mem_write(t.AIP + 0x20, b'\1')                             # native AIControlSetter turned AI on, no scene
        for _ in range(300): e.tick += 16; e.frame()                  # 4.8 s
        self.assertEqual(e.orphan_stats()['released'], 0)
        for _ in range(100): e.tick += 16; e.frame()
        self.assertEqual(e.orphan_stats()['released'], 1)
        self.assertEqual(e.ai_calls[-1][1], (0, 0, 0)); self.assertEqual(e.u.mem_read(t.AIP + 0x20, 1)[0], 0)

    def test_registers_preserved_through_whole_chain_during_scene(self):
        e = ChainEmu(**KW); e.set_running([t.SEQ])
        for _ in range(50): e.tick += 16; e.frame()                   # frame() asserts the full register contract


if __name__ == '__main__':
    unittest.main()
