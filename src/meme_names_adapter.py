"""Funny AI opponent names (Claude 15.11.2026, user wish "lustige Namen").

Native (client DF9F7069, unchanged in R2/R3): generic AI racer names are built at 1277E3F..1277E80:
  i = random(0, 0x1A); j = random(0, len(alphabet)-1)
  sprintf(buf, "%s %c", FIRST_NAMES[i], alphabet[j])
FIRST_NAMES = 27 pointers in .data at 0x272D108 (Darren, Jenny, ... Steve), alphabet pointer at 0x272D174,
format "%s %c" in .rdata at 0x259157C. "Mob %d" / "Cop %d" and story rivals are untouched.
This adapter only swaps the 27 pointers to new ASCII strings and (optionally) ends the format after "%s",
so names appear without the random initial. Purely cosmetic.
The generator runs in SERVER code (127D520 -> 1277DA0 -> ServerPlayerManager [28A3220] creates the bot player with
that name), so patching the dedicated server (same addresses in NFSTR_Server BCDAFBF8/F2E5A72C) gives all players
identical names via native replication. Client-side patching only affects a client's own integrated server.
"""
import json
import struct
from pathlib import Path

TABLE, COUNT = 0x272D108, 27
FORMAT, FORMAT_BYTES = 0x259157C, b'%s %c\0'
ORIGINAL_FIRST = ('Darren', 'Jenny', 'Mark', 'Todd', 'David', 'Jon', 'Brad', 'Scott', 'Rosh', 'Tobin', 'Dalton',
                  'Adam', 'Greg', 'Alex', 'Arthur', 'Kendal', 'Ace', 'Andy', 'Chris', 'Justin', 'Arnel', 'Mike',
                  'Hicham', 'Jimmy', 'Kirk', 'Truong', 'Steve')
MAX_LEN = 25                      # 17.11.: raised for user names (format target is a dynamic string, not a fixed buffer; longer than 17 not live-tested)
NAMES_FILE = Path(__file__).resolve().parent / 'meme-names.json'
# 17.11. late: the list the MEME2 server b31d7b34 (0.7.12) and the 0.7.13 base 75109eda were built with. Historical builds
# use it so they stay byte-identical; newer packages swap in NAMES_FILE at the end (meme_env_adapter.replace_names).
SHIPPED_FILE = Path(__file__).resolve().parent / 'meme-names-0713-base.json'


def load_names(path=NAMES_FILE):
    names = json.loads(Path(path).read_text(encoding='utf-8'))['names']
    check(names)
    return names


def check(names):
    if len(names) != COUNT: raise ValueError('Exactly %d names required, got %d' % (COUNT, len(names)))
    for n in names:
        if not (1 <= len(n) <= MAX_LEN) or not all(0x20 <= ord(ch) < 0x7F for ch in n) or '%' in n:
            raise ValueError('Name must be 1..%d printable ASCII chars without %%: %r' % (MAX_LEN, n))


def string_blob(names, base):
    """Returns (bytes, [address per name]) with NUL-terminated strings packed from base."""
    blob, addrs = bytearray(), []
    for n in names:
        addrs.append(base + len(blob)); blob += n.encode('ascii') + b'\0'
    return bytes(blob), addrs


def pointer_table(addrs):
    return struct.pack('<%dI' % COUNT, *addrs)


def format_patch(drop_initial=True):
    return b'%s\0%c\0' if drop_initial else FORMAT_BYTES
