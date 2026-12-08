"""CLIENT candidate (Claude 08.12.2026 night, offline, NOT live-tested): the 6-s orphan AI release respects the scene
AI relay (letter A).

Gap 1 in KI-RUECKGABE-W-AUS-2026-12-08.md: scene_ai_orphan_release_adapter (.handbk+0, frame chain E6072E) gives the
local car back after 6 s of 'no scene, control, native AI on'. It knows the night block (ENGAGED) and the pause helper
(ACTIVE), but not the relay owner of scene_ai_relay_adapter. In mid-race scenes with free control (11.4 postheli,
13.41 onelastshot) it would switch the relay's AI off after 6 s, and the relay never switches it on again.

Patch (experiment image only, the 0.7.14 .handbk bytes stay the base): the orphan stub's pause check
  cmp dword [PAUSE_DATA+ACTIVE],0 ; jnz block              (7 + 6 = 13 bytes, found once in .handbk[0:STOP_OFFSET])
becomes 'jmp guard' + 8 NOPs. The guard repeats the pause check, then
  cmp dword [relay OWNER_E],0 ; je back                      (no relay owner: continue exactly as before)
  inc dword [counter] ; jmp block                             (relay owns a car: the orphan release blocks)
back = the instruction after the 13 bytes. Registers are untouched; the orphan code after the site does not read flags.
With letter A off the relay never sets OWNER_E, so the guard changes nothing.
08.12. night wired in client_pair_0512 (guard .p0512c+1C00, counter .p0512d behind the relay data, no letter).
"""
import struct

import pause_ai_adapter as pause
import scene_ai_orphan_release_adapter as orphan

PATCH_LEN = 13
CODE_SIZE = 0x30
HANDBK = b'.handbk'
STOP_OFFSET = 0x400            # build_handback_package.STOP_OFFSET: the orphan stub ends before it


def pause_check(pause_data=orphan.PAUSE_DATA):
    return b'\x83\x3d' + struct.pack('<I', pause_data + pause.ACTIVE) + b'\x00\x0f\x85'


def find_site(code_bytes, code_base, pause_data=orphan.PAUSE_DATA):
    """(site, block): the 13-byte pause check in the orphan stub and its jnz target (the stub's 'block' label)."""
    pat = pause_check(pause_data)
    i = code_bytes.find(pat)
    if i < 0 or code_bytes.find(pat, i + 1) >= 0: raise ValueError('orphan pause check not found exactly once')
    site = code_base + i
    block = site + PATCH_LEN + struct.unpack_from('<i', code_bytes, i + 9)[0]
    return site, block


def make_code(base, site, block, owner, counter, pause_data=orphan.PAUSE_DATA):
    out = bytearray()

    def rel32(op, target):
        out.extend(op); out.extend(struct.pack('<i', target - (base + len(out) + 4)))

    out += pause_check(pause_data)[:7]; rel32(b'\x0f\x85', block)          # pause helper owns the AI -> block
    out += b'\x83\x3d' + struct.pack('<I', owner) + b'\x00'; rel32(b'\x0f\x84', site + PATCH_LEN)
    out += b'\xff\x05' + struct.pack('<I', counter); rel32(b'\xe9', block)
    if len(out) > CODE_SIZE: raise ValueError('guard too long')
    return bytes(out)


def site_patch(site, base):
    return b'\xe9' + struct.pack('<i', base - site - 5) + b'\x90' * (PATCH_LEN - 5)


def handbk_code(pe):
    """Start address of .handbk in a PE32 (pe_image_readonly / patch_manifest style object with .sections/.base)."""
    for s in pe.sections:
        name = s['name'] if isinstance(s['name'], bytes) else s['name'].encode()
        if name.rstrip(b'\0') == HANDBK: return pe.base + s['rva']
    raise ValueError('.handbk missing')


def locate(raw):
    """(site, block) in the .handbk orphan stub of a client image (bytes)."""
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    code = handbk_code(pe)
    return find_site(pe.read(code, STOP_OFFSET), code)


def plan(pe, base, owner, counter):
    """[(address, bytes)] for the guard at base and the site patch in the installed orphan stub."""
    code = handbk_code(pe)
    site, block = find_site(pe.read(code, STOP_OFFSET), code)
    return [(base, make_code(base, site, block, owner, counter)), (site, site_patch(site, base))]
