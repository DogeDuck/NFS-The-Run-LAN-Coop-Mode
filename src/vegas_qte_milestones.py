"""3.52 Vegas footchase: the custody-complete EventSync fires only ONCE per run (Claude 18.11.2026, offline).

Authored chain (XML dumps, sm_3_52_custody / sm_3_52_vegasooc / sm_3_52_fence):
  custody success (ae_custody_herothrowsdowncop / _headbuttelbowcop OnFinished, Client realm)
  -> EventSync 1d4d224c-f0a4-4359-8b09-151bc83c5a5f (Client -> Server)
  -> Out [NetworkedClientAndServer] -> custody interface 0xc478aaef on the server AND on every client
  -> every client: FENCE SubWorldReference 0x1a8be1ad, Delay 5 s -> StreamOut CUSTODY, Delay 8 s -> StreamIn TRAFFIC.
Native server 12A3AC0 fires Out for EVERY EventSyncReachedClientMessage (no per-player wait, no dedupe).
Native client E115E0: 0x1a8be1ad on an already loaded sub world fires OnLoaded 0xC8DFC762 again, every time
(no repeat guard) -> FENCE input 0xa2b3b34e -> ae_fence_alleyrunintro Start + checkpoint SelectEvent.
So the SECOND human who finishes custody (within the 5 s before StreamOut) restarts the fence for everybody,
including the human who is already running the fence.

Fix: the shipped .racemil gate (qte_host_milestones_race, Codex' class table) gets one more class for this GUID:
ANY_HUMAN (the first verified human report fires the native Out, later reports of the same run are skipped)
and OOC_ONLY (only while the challenge GameplayType is 3). Retry/LoadChallenge and a new challenge context rearm
it exactly like the 1.2 node 8d64aa04. All other EventSyncs stay native. Code is rebuilt at the same section
address with the same entry offsets (gate +0, reset +0x800, subworld +0xA00, trampoline +0xC00), so the three
installed hooks (12A3AC0, 13D0050, vtable 259335C) stay byte-identical.

Offline only. Not in a package, not installed, not live-tested.
"""
import hashlib
import struct
from contextlib import contextmanager

import qte_host_milestones_race as mile
from pe_image_readonly import PE32

CUSTODY_SYNC = '1d4d224c-f0a4-4359-8b09-151bc83c5a5f'
CLASS = 6
PACKAGE_SERVER_0714 = 'd6c61db3'          # sha256 prefix of the 0.7.14 package server (build_handback_package)
SECTION, STAT_SECTION = '.racemil', '.racesta'   # PE names are 8 bytes: .racemile/.racestat


@contextmanager
def extended_table():
    """Temporarily extend the shipped class table (module globals read by mile.gate at call time)."""
    saved = mile.SYNC_GUIDS, mile.OOC_ONLY, mile.ANY_HUMAN
    if any(g == CUSTODY_SYNC for g, _ in saved[0]): raise ValueError('3.52 custody node already in the table')
    if any(c == CLASS for _, c in saved[0]): raise ValueError('class %d already used' % CLASS)
    mile.SYNC_GUIDS = saved[0] + ((CUSTODY_SYNC, CLASS),)
    mile.OOC_ONLY = saved[1] + (CLASS,)
    mile.ANY_HUMAN = saved[2] + (CLASS,)
    try:
        yield mile
    finally:
        mile.SYNC_GUIDS, mile.OOC_ONLY, mile.ANY_HUMAN = saved


def make_code(base, stats):
    with extended_table():
        code = mile.make_code(base, stats)
        gate_len = len(mile.gate(base, stats))
    if gate_len > mile.RESET_OFFSET: raise ValueError('gate overlaps the reset entry')
    return code


def sections(pe):
    found = {s['name']: s for s in pe.sections}
    if SECTION not in found or STAT_SECTION not in found: raise ValueError('no .racemile/.racestat section')
    return found[SECTION], found[STAT_SECTION]


def patch_server(raw, require_hash=True):
    """In-place rebuild of .racemile for the 0.7.14 server (d6c61db3). Returns (bytes, report)."""
    raw = bytes(raw)
    if require_hash and not hashlib.sha256(raw).hexdigest().startswith(PACKAGE_SERVER_0714):
        raise ValueError('exact 0.7.14 package server required')
    pe = PE32(raw)
    code_sec, stat_sec = sections(pe)
    code = pe.base + code_sec['rva']; stats = pe.base + stat_sec['rva']
    shipped = mile.make_code(code, stats)
    if pe.read(code, len(shipped)) != shipped: raise ValueError('shipped .racemile differs from the generator')
    if stats != code + 0x1000: raise ValueError('unexpected .racestat position')
    # the three hooks must point into this section at the fixed entry offsets
    if pe.read(mile.HANDLER, 5) != b'\xe9' + struct.pack('<i', code - mile.HANDLER - 5): raise ValueError('handler hook moved')
    if pe.read(mile.RESET, 5) != b'\xe9' + struct.pack('<i', code + mile.RESET_OFFSET - mile.RESET - 5): raise ValueError('reset hook moved')
    if pe.read(mile.SUB_SLOT, 4) != struct.pack('<I', code + mile.SUB_OFFSET): raise ValueError('subworld slot moved')
    new = make_code(code, stats)
    limit = min(code_sec['size'], code_sec['virtual_size'] or code_sec['size'])
    if len(new) > limit: raise ValueError('new code does not fit the section')
    out = bytearray(raw)
    off = pe.offset(code, len(new))
    out[off:off + len(new)] = new
    tail = max(0, len(shipped) - len(new))
    if tail: out[off + len(new):off + len(new) + tail] = b'\xcc' * tail
    return bytes(out), dict(code=hex(code), stats=hex(stats), gate_bytes=len(new), shipped_bytes=len(shipped),
                            node=CUSTODY_SYNC, cls=CLASS, rule='first verified human, OOC only, rearm on retry',
                            sha256=hashlib.sha256(bytes(out)).hexdigest(), installed=False, gameplay_verified=False)


if __name__ == '__main__':
    import sys, json
    data = open(sys.argv[1], 'rb').read()
    print(json.dumps(patch_server(data)[1], indent=1))
