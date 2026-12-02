"""Room for more section headers in a PE32 image (Claude 29.11.2026, review H2, PE-KOPF-PLATZ-2026-11-29.md).

The 0.7.15 client 4330d7c0 has 88 sections. Its table runs from 0x218 to 0xFD8, SizeOfHeaders and the first raw data
are at 0x1000, so only 0x28 bytes are free and pe_adapter.append_adapter (80 bytes) refuses the next pair. Growing
SizeOfHeaders would move every raw pointer, and the delta would then carry nearly the whole game EXE.

make_header_room() instead moves PE signature, file header, optional header and section table from e_lfanew 0x120
down to 0x80, right behind the standard 64-byte DOS stub at 0x40..0x80, which stays. The MSVC Rich header (0x80..0x110)
is dropped (MinGW images have none either) and the freed tail is zeroed. Gain: old e_lfanew - 0x80 = 0xA0 bytes = 4
section headers, so the client gets 0x28 + 0xA0 = 0xC8 = 5 free slots (two more append_adapter pairs plus one single
section). new_lfanew=0x40 also drops the DOS stub: 0x108 bytes = 6 slots (three pairs).

Unchanged: every byte from the first raw data on (all section bytes), every VA, raw pointer, SizeOfImage,
SizeOfHeaders, the DOS header except e_lfanew. Changed: e_lfanew (0x3C), the moved block, the zeroed rest and the
optional header CheckSum (set to 0 like append_adapter; it is 0 in every image of this project).

Refused (ValueError) before anything is moved: no PE32/x86 image, a data directory that points into the headers
(bound import, ...), a debug entry or COFF symbol table with raw data in the headers, anything but zeros behind the
section table, anything but the standard stub / a Rich header / zeros between 0x40 and the old e_lfanew.
Idempotent: an image whose e_lfanew is already at or below the target is returned unchanged (moved=False).
Pure function on bytes: no file, process or game access.
"""
import struct

STUB = bytes.fromhex('0e1fba0e00b409cd21b8014ccd21') + b'This program cannot be run in DOS mode.\r\r\n$' + b'\0' * 7
TARGETS = (0x80, 0x40)                     # 0x80 keeps the DOS stub (default), 0x40 drops it too
DANS, SECURITY, DEBUG = 0x536E6144, 4, 6   # 'DanS' (Rich start, XOR key), directory indices
SLOT = 40                                  # one IMAGE_SECTION_HEADER


def layout(data):
    """Header layout of a PE32 (x86) image; ValueError for anything else."""
    if len(data) < 0x40 or data[:2] != b'MZ': raise ValueError('Expected MZ image')
    pe = struct.unpack_from('<I', data, 0x3C)[0]
    if not 0x40 <= pe <= 0x1000 - 24 or pe % 4 or data[pe:pe + 4] != b'PE\0\0': raise ValueError('Expected PE signature')
    machine, count = struct.unpack_from('<HH', data, pe + 4)
    symbols, opt_size = struct.unpack_from('<I', data, pe + 12)[0], struct.unpack_from('<H', data, pe + 20)[0]
    opt = pe + 24
    if machine != 0x14C or not count or struct.unpack_from('<H', data, opt)[0] != 0x10B: raise ValueError('Expected PE32 x86 image')
    soh = struct.unpack_from('<I', data, opt + 60)[0]
    n_dirs = struct.unpack_from('<I', data, opt + 92)[0]
    if opt_size < 96 + 8 * min(n_dirs, 16): raise ValueError('Optional header too small for its data directories')
    table = opt + opt_size; end = table + SLOT * count
    if end > len(data): raise ValueError('Truncated section table')
    sections = []
    for i in range(count):
        name = bytes(data[table + SLOT * i:table + SLOT * i + 8]).rstrip(b'\0')
        vs, rva, size, raw = struct.unpack_from('<4I', data, table + SLOT * i + 8)
        sections.append(dict(name=name, virtual_size=vs, rva=rva, size=size, raw=raw))
    first_raw = min((s['raw'] for s in sections if s['size']), default=len(data))
    limit = min(soh, first_raw)            # the loader maps SizeOfHeaders; append_adapter writes below first_raw
    if end > limit: raise ValueError('Section table overlaps section data')
    dirs = [struct.unpack_from('<II', data, opt + 96 + 8 * i) for i in range(min(n_dirs, 16))]
    return dict(lfanew=pe, opt=opt, opt_size=opt_size, count=count, table=table, end=end, size_of_headers=soh,
                first_raw=first_raw, limit=limit, symbols=symbols, dirs=dirs, sections=sections,
                checksum=struct.unpack_from('<I', data, opt + 64)[0])


def room(data):
    """Free zero bytes behind the section table and the number of 40-byte section headers that fit there."""
    lay = layout(data); tail = bytes(data[lay['end']:lay['limit']])
    free = len(tail) - len(tail.lstrip(b'\0')) if tail.strip(b'\0') else len(tail)
    return dict(free=free, slots=free // SLOT, table_end=lay['end'], limit=lay['limit'], lfanew=lay['lfanew'])


def state(data):
    """'moved' once e_lfanew sits at a target (0x80/0x40), else 'native'."""
    return 'moved' if layout(data)['lfanew'] in TARGETS else 'native'


def _rich_or_zero(data, start, stop):
    """True if data[start:stop] is a Rich header ('DanS'^key at start .. 'Rich' key) followed by zeros, False if all
    zero; ValueError for anything else (an unknown stub or overlay must never be dropped silently)."""
    block = bytes(data[start:stop])
    if not block.strip(b'\0'): return False
    rich = next((r for r in range(start + 16, stop - 7, 4) if data[r:r + 4] == b'Rich'), None)
    if rich is None: raise ValueError('Unknown data between DOS stub and PE header')
    key = struct.unpack_from('<I', data, rich + 4)[0]
    head = struct.unpack_from('<4I', data, start)
    if (head[0] ^ key, head[1] ^ key, head[2] ^ key, head[3] ^ key) != (DANS, 0, 0, 0) or (rich - start) % 8:
        raise ValueError('Damaged Rich header between DOS stub and PE header')
    if any(data[rich + 8:stop]): raise ValueError('Unknown data behind the Rich header')
    return True


def _section_offset(lay, rva, size):
    for s in lay['sections']:
        if s['size'] and s['rva'] <= rva and rva + size <= s['rva'] + s['size']: return s['raw'] + rva - s['rva']
    return None


def _refuse_header_references(data, lay):
    soh = lay['size_of_headers']
    for i, (rva, size) in enumerate(lay['dirs']):
        if not (rva or size): continue
        if i == SECURITY:                  # certificate table: a FILE offset, not an RVA
            if rva < lay['first_raw']: raise ValueError('Certificate table lies in the headers')
        elif rva < soh: raise ValueError('Data directory %d points into the headers (0x%X)' % (i, rva))
    if lay['symbols'] and lay['symbols'] < lay['first_raw']: raise ValueError('COFF symbol table lies in the headers')
    if len(lay['dirs']) > DEBUG and lay['dirs'][DEBUG][1]:
        rva, size = lay['dirs'][DEBUG]; off = _section_offset(lay, rva, size)
        if off is None or size % 28: raise ValueError('Debug directory outside the section data')
        for k in range(size // 28):
            raw_size, address, pointer = struct.unpack_from('<III', data, off + 28 * k + 16)
            if raw_size and (0 < pointer < lay['first_raw'] or 0 < address < soh):
                raise ValueError('Debug entry %d has its data in the headers' % k)


def make_header_room(image, new_lfanew=0x80):
    """Return (bytes, info): the image with its NT headers and section table moved down to new_lfanew."""
    if new_lfanew not in TARGETS: raise ValueError('new_lfanew must be 0x80 (keep DOS stub) or 0x40')
    data = bytes(image); lay = layout(data); old = lay['lfanew']
    if any(data[lay['end']:lay['limit']]): raise ValueError('Data behind the section table')
    before = room(data)
    info = dict(old_lfanew=hex(old), free_before=before['free'], slots_before=before['slots'])
    if old <= new_lfanew:                  # already moved (or never had a stub/Rich gap): nothing to gain
        return data, dict(info, moved=False, new_lfanew=hex(old), rich_removed=False, free_after=before['free'],
                          slots_after=before['slots'], table=hex(lay['table']), table_end=hex(lay['end']))
    if data[0x40:0x80] != STUB and (new_lfanew == 0x80 or any(data[0x40:0x80])):
        raise ValueError('No standard DOS stub at 0x40..0x80')
    if old < 0x80: raise ValueError('Unexpected e_lfanew 0x%X below 0x80' % old)
    rich = _rich_or_zero(data, 0x80, old)
    _refuse_header_references(data, lay)
    out = bytearray(data); block = data[old:lay['end']]
    out[new_lfanew:new_lfanew + len(block)] = block
    out[new_lfanew + len(block):lay['end']] = bytes(lay['end'] - new_lfanew - len(block))
    struct.pack_into('<I', out, 0x3C, new_lfanew)
    struct.pack_into('<I', out, new_lfanew + 24 + 64, 0)          # CheckSum, as append_adapter does
    out = bytes(out); new = layout(out); after = room(out)
    shift = old - new_lfanew
    checks = (out[:0x3C] == data[:0x3C], out[0x40:0x80] == (STUB if new_lfanew == 0x80 else data[old:old + 0x40]),
              out[lay['limit']:] == data[lay['limit']:], new['end'] == lay['end'] - shift,
              out[new['lfanew']:new['opt'] + 64] == data[old:lay['opt'] + 64],
              out[new['opt'] + 68:new['end']] == data[lay['opt'] + 68:lay['end']],
              new['sections'] == lay['sections'], new['dirs'] == lay['dirs'],
              (new['size_of_headers'], new['first_raw'], new['count']) == (lay['size_of_headers'], lay['first_raw'], lay['count']),
              after['free'] == before['free'] + shift)
    if not all(checks): raise ValueError('Header move verification failed: %r' % (checks,))
    return out, dict(info, moved=True, new_lfanew=hex(new_lfanew), rich_removed=rich, checksum_before=hex(lay['checksum']), table=hex(new['table']),
                     table_end=hex(new['end']), free_after=after['free'], slots_after=after['slots'])
