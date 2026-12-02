"""SERVER: funny AI names as a HOST launcher option (Claude 15.11.2026). Replaces the static patch_meme_names.

The generic AI name generator (server 1277E3F..) loads the first name at 1277E69 (mov eax,[esi*4+272D108], 7 bytes)
and pushes the format at 1277E76 (push 259157C '%s %c', 5 bytes). Both sites jump to stubs. Once, the stub reads
env THERUN_MEME_NAMES of the server process (GetEnvironmentVariableA IAT 2A8B850, FXSAVE around the call, pattern
of host_difficulty_adapter). Exactly '1' -> meme table + format '%s'; anything else -> native table and format.
The launcher sets the variable only for the HOST's server start, so guests cannot change it and every client sees
the server's names. Story rivals: this generator is generic; see NAMENSSCHILDER notes (13.41 Marcus uses it too).
Native .data/.rdata are NOT modified anymore; strings + stats live in new sections.
"""
import struct
from checkpoint_humans_adapter import Code
import meme_names_adapter as names

GETENV_IAT = 0x2A8B850
LOAD_SITE, LOAD_RESUME, LOAD_ORIGINAL = 0x1277E69, 0x1277E70, b'\x8b\x04\xb5' + struct.pack('<I', names.TABLE)
PUSH_SITE, PUSH_RESUME, PUSH_ORIGINAL = 0x1277E76, 0x1277E7B, b'\x68' + struct.pack('<I', names.FORMAT)
CALLS, MEME, STATE, ENVNAME, ENVBUF = 0, 4, 8, 0x20, 0x40
ENV = b'THERUN_MEME_NAMES\0'
STATS_SIZE = 0x60
UNRESOLVED, NATIVE, FORCE = 0, 1, 2
STRINGS_OFFSET = 0x200


def stats_init():
    return b'\0' * ENVNAME + ENV + b'\0' * (STATS_SIZE - ENVNAME - len(ENV))


def make_code(base, stats, name_list=None):
    """Code + string pool in one block. Returns (bytes, {'load': entry, 'push': entry})."""
    name_list = name_list or names.load_names(); names.check(name_list)
    pool = base + STRINGS_OFFSET
    fmt_addr = pool
    blob, addrs = names.string_blob(name_list, pool + 4)
    table_addr = pool + 4 + len(blob); table_addr += (-table_addr) % 4
    c = Code(base)
    a = lambda op, v: (c.emit(op), c.data.extend(struct.pack('<I', v)))
    c.label('load')
    c.branch('e8', 'resolve'); a('ff05', stats + CALLS)
    a('833d', stats + STATE); c.emit('02'); c.branch('0f85', 'load_native')
    c.emit('8b04b5'); c.data += struct.pack('<I', table_addr); a('ff05', stats + MEME); c.branch('e9', LOAD_RESUME)
    c.label('load_native'); c.data += LOAD_ORIGINAL; c.branch('e9', LOAD_RESUME)
    c.label('push')
    c.branch('e8', 'resolve')
    a('833d', stats + STATE); c.emit('02'); c.branch('0f85', 'push_native')
    a('68', fmt_addr); c.branch('e9', PUSH_RESUME)
    c.label('push_native'); c.data += PUSH_ORIGINAL; c.branch('e9', PUSH_RESUME)
    c.label('resolve')                                           # preserves all registers (flags only)
    a('833d', stats + STATE); c.emit('00'); c.branch('0f85', 'resolved')
    c.emit('60'); c.emit('89e581ec1002000083e4f00fae0424')
    c.emit('6a10'); a('68', stats + ENVBUF); a('68', stats + ENVNAME); a('ff15', GETENV_IAT)
    a('c705', stats + STATE); c.data += struct.pack('<I', NATIVE)
    c.emit('83f801'); c.branch('0f85', 'env_done')
    a('803d', stats + ENVBUF); c.emit('31'); c.branch('0f85', 'env_done')   # exactly "1"
    a('c705', stats + STATE); c.data += struct.pack('<I', FORCE)
    c.label('env_done'); c.emit('0fae0c2489ec61')
    c.label('resolved'); c.emit('c3')
    code = c.finish()
    if len(code) > STRINGS_OFFSET: raise ValueError('code overlaps string pool')
    out = bytearray(code + b'\xcc' * (STRINGS_OFFSET - len(code)))
    out += b'%s\0\0'; out += blob; out += b'\0' * (table_addr - (pool + 4 + len(blob)))
    out += names.pointer_table(addrs)
    return bytes(out), {'load': c.labels['load'], 'push': c.labels['push']}


def jmp_patch(site, length, target):
    return b'\xe9' + struct.pack('<i', target - site - 5) + b'\x90' * (length - 5)


def build(raw, name_list=None):
    """Server image (R2 server) -> env-gated meme names in new sections .memenv/.memenvd."""
    from pe_image_readonly import PE32
    from patch_cutscene_ai import append_sections
    pe = PE32(bytes(raw))
    if pe.read(LOAD_SITE, 7) != LOAD_ORIGINAL or pe.read(PUSH_SITE, 5) != PUSH_ORIGINAL: raise ValueError('generator sites changed')
    if pe.read(names.FORMAT, 6) != names.FORMAT_BYTES: raise ValueError('native format changed (static meme patch present?)')
    entries = {}
    def factory(code_va, data_va):
        code, e = make_code(code_va, data_va or code_va + 0x10000, name_list); entries.update(e); return code
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(), b'.memenv', b'.memenvd')
    p2 = PE32(bytes(out))
    for site, length, entry in ((LOAD_SITE, 7, entries['load']), (PUSH_SITE, 5, entries['push'])):
        off = p2.offset(site, length); out[off:off + length] = jmp_patch(site, length, entry)
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), env='THERUN_MEME_NAMES=1', default='native names')


def replace_names(raw, name_list, old_names):
    """17.11. late (user wish): swap only the name pool of an existing .memenv block, nothing else moves.

    The section must hold exactly make_code(..., old_names) plus 0xCC padding; the new block (same code, new table
    address, new strings) must fit into the section's raw size. VirtualSize is set to the new length."""
    names.check(name_list); names.check(old_names)
    out = bytearray(raw)
    pe_off = struct.unpack_from('<I', out, 0x3C)[0]; opt = pe_off + 24
    count = struct.unpack_from('<H', out, pe_off + 6)[0]; opt_size = struct.unpack_from('<H', out, pe_off + 20)[0]
    image_base = struct.unpack_from('<I', out, opt + 28)[0]
    heads = [(opt + opt_size + 40 * i, bytes(out[opt + opt_size + 40 * i:opt + opt_size + 40 * i + 8]).rstrip(b'\0')) for i in range(count)]
    def section(name):
        hits = [h for h, n in heads if n == name]
        if len(hits) != 1: raise ValueError('expected one %s section' % name.decode())
        vs, rva, size, ptr = struct.unpack_from('<4I', out, hits[0] + 8)
        return hits[0], vs, rva, size, ptr
    head, vs, rva, size, ptr = section(b'.memenv')
    data_va = image_base + section(b'.memenvd')[2]
    old, old_entries = make_code(image_base + rva, data_va, list(old_names))
    if vs != len(old) or bytes(out[ptr:ptr + size]) != old + b'\xcc' * (size - len(old)):
        raise ValueError('.memenv does not hold the expected meme block')
    new, entries = make_code(image_base + rva, data_va, list(name_list))
    if entries != old_entries: raise ValueError('meme entry points moved')
    if len(new) > size: raise ValueError('new names need %d bytes, the section has %d' % (len(new), size))
    out[ptr:ptr + size] = new + b'\xcc' * (size - len(new))
    struct.pack_into('<I', out, head + 8, len(new))
    return bytes(out)
