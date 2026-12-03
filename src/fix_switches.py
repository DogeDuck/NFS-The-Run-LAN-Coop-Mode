"""B4 (Claude 17.11.2026): switch single 0.7.13 client fixes off without a new EXE.

Environment variable THERUN_FIX_OFF of the game process (inherited from the launcher / start script), read ONCE through
kernel32!GetEnvironmentVariableA (IAT 2A8B850) by a shared routine; every letter switches one fix off:
  P  1.51 pause AI respected (pause_respect_151_adapter)  -> Codex' original release again
  R  13.41 rival leash off (rival_leash_1341_adapter)      -> native CompareFloat
  S  1.51 retry only on Select (manual_retry_arg_fix)      -> Codex' shipped behaviour (every reset retries)
Unknown letters are ignored; no variable = everything on. Live-confirmed parts (intro ride-along, scene AI handback,
stop brake, night config) are not switchable. Data in .handbkd: FLAGS +1C0, READY +1C4, buffer +1D0, name +1F0.
The routine keeps every register and EFLAGS; FXSAVE around the API call.

18.11.2026 night (topic H, 0.7.15-EXPERIMENT only): more letters for tonight's candidates. They are read by SEPARATE
copies of this routine in the experiment sections (experiment_switches.py, own flags word), so the 0.7.14 routine
above and its bytes (P/R/S, bits 1/2/4) stay exactly as shipped. Client letters A T U J Q K, server letters H V.
Every letter is unique over client and server (one variable THERUN_FIX_OFF, inherited by game and server).
Task I (same night): client letters E (stage end, bit 40) and G (1.51 race start, bit 80). Bit 80 does not fit the
sign-extended 'or edx,imm8' (it would set bits 7..31), so a bit >= 80 is emitted as 'or edx,imm32'; every bit stays
in the low byte, because the wrappers test it with 'test byte [flags],bit'. Bits < 80 keep the imm8 bytes.
25.11.2026 (0.7.15-EXPERIMENT rebuild): client letters B Z Y M W X (bits 100..2000) and server letters I N O (bits
4/8/10). The routine already emits 'or edx,imm32' for every bit >= 80 and stores the whole dword; a wrapper of a bit
above the low byte tests the byte that holds it ('test byte [flags+1],bit>>8', same length, experiment_switches).
The shipped P/R/S letters stay in the low byte of their own flags word (emit_check, 0.7.14 bytes unchanged).
26.11.2026 (0.7.15-EXPERIMENT, letters C and L): server letters C (car select waits for every human, bit 20) and L
(team finish 1.2/11.4 before .racefin, bit 40). D stays reserved for the client checkpoint getter (.teamcp, not wired).
Codes may now also be the digits 0..9 (schema extension, only F was left). The routine uppercases with 'and al,0DF',
which would turn '0'..'9' (30..39) into 10..19; so a routine that knows digit codes compares them on the RAW byte
first ('mov al,[esi]', digit compares, then 'and al,0DF', letter compares). A routine without digit codes keeps
exactly the old bytes ('mov al,[esi]; and al,0DF' and the letter compares), so P/R/S and every built image without
digit codes are byte-identical. Unknown characters are ignored here as before; the launcher reads strictly.
26.11.2026 early (CHECKPOINT-KOOP-2026-11-26.md section 4): server code '1' (bit 80, the first digit code) switches
checkpoint_coop_finish (checkpoint team finish 2.1/2.3B/4.1/6.22/9.22/12.32: trigger + time bank) off. Only the
SERVER routine knows a digit code, so the client routine keeps its bytes. D stays reserved (client .teamcp v2).
26.11. day (PAKET-EXPERIMENT-2026-11-18.md section 13, every finished candidate into the package): client codes '2'
(altcode26_cooptmr_own_record, .cooptmr shows the own checkpoint record, bit 8000; 4000 stays free for D) and '3'
(altcode26b_battle_rival_guard, Eliminator START after a retry, bit 10000), server codes '4' (carselect_deadline_adapter,
90 s deadline for the gate C, bit 100) and '5' (convoy_spawn_adapter, start slots for humans 3/4, bit 200). The CLIENT
routine now knows digit codes too (same raw-byte compare as the server, so its bytes change). Client bit 10000 is the
first one above the low word: the routine stores the whole dword ('or edx,imm32') and the wrapper tests the byte that
holds the bit ('test byte [flags+2],1'), so experiment bits may now use the low 24 bits (one test byte each).
27.11. (PAKET-EXPERIMENT-2026-11-18.md section 15): client codes '7' (tunnel1341_catchup_adapter off: 13.41 catch-up per
player, intro_catchup reads the real minimap state next to M) and '9' (comparison code: part 1 only, catch-up at the
first exit as before). Both are read by the candidate's OWN copy of init_code (own flags word in .t41cud, 7 = bit 1,
9 = bit 2), not by the .expswd routine: EXPERIMENT_CLIENT_OWN_BITS. The garage-cars hold (carselect_garage_cars_hold)
has no code of its own, it follows C.
27.11. abends (PAKET-EXPERIMENT-2026-11-18.md section 16): client code '6' (garage_unlock_native_adapter off: the garage unlock
of Unlock-Coop-Garage.ps1 inside the client at the frame CALL E60AF7; with 6 off the launcher starts the script as
before). Read by the adapter's OWN copy of init_code (flags word in .gunlkd, 6 = bit 1): EXPERIMENT_CLIENT_GARAGE_BITS.
Deliberately NOT in EXPERIMENT_CLIENT_OWN_BITS: those are the bits of the .t41cud word (experiment_switches compares
them with tunnel1341_catchup_adapter.BITS, experiment_live_stats decodes .t41cud with them), 6 would read as 7 there.
02.12.2026 (VERDRAHTUNG-2026-12-02.md): D is no longer reserved. The client checkpoint getter .teamcp v2 is not needed as
long as server code 1 holds (CHECKPOINT-SERVER-2026-11-29.md, live 02.12.), so D is the server crash guard
gamemode_lan_kick_guard_adapter (own routine copy, bits in experiment_switches.LAN_KICK_BITS like 0/F). RESERVED stays as
an (empty) dict: a code reserved again later is still kept out of every *_BITS dict by the checks below.
"""
import struct
from checkpoint_humans_adapter import Code

GETENV_IAT = 0x2A8B850
FLAGS, READY, BUF, NAME = 0x1C0, 0x1C4, 0x1D0, 0x1F0
ENV_NAME = b'THERUN_FIX_OFF\0'
BITS = {'P': 1, 'R': 2, 'S': 4}
# 0.7.15-EXPERIMENT (experiment_switches): own flags word per routine, one bit of the LOW byte per letter
EXPERIMENT_CLIENT_BITS = {'A': 1, 'T': 2, 'U': 4, 'J': 8, 'Q': 0x10, 'K': 0x20, 'E': 0x40, 'G': 0x80,
                          # 25.11. rebuild (LAUF-2026-11-25-STAND.md, binding letter plan)
                          'B': 0x100, 'Z': 0x200, 'Y': 0x400, 'M': 0x800, 'W': 0x1000, 'X': 0x2000,
                          # 26.11. day: '2' .cooptmr own record, '3' Eliminator START after a retry (first bit above
                          # the low word; 0x4000 stays free for the reserved D)
                          '2': 0x8000, '3': 0x10000}
EXPERIMENT_SERVER_BITS = {'H': 1, 'V': 2, 'I': 4, 'N': 8, 'O': 0x10,
                          # 26.11.: car select gate (carselect_all_humans_gate), team finish 1.2/11.4 (race_team_finish_scope)
                          'C': 0x20, 'L': 0x40,
                          # 26.11. early: checkpoint team finish (checkpoint_coop_finish, trigger + time bank), first digit code
                          '1': 0x80,
                          # 26.11. day: '4' deadline 90 s for the gate C, '5' start slots for humans 3/4 (convoy)
                          '4': 0x100, '5': 0x200}
# 27.11.: codes read by a candidate's own routine copy (own flags word, NOT the .expswd word): tunnel1341_catchup_adapter
EXPERIMENT_CLIENT_OWN_BITS = {'7': 1, '9': 2}
# 27.11. abends: code 6 of garage_unlock_native_adapter (own routine copy, own flags word in .gunlkd; not the .t41cud word)
EXPERIMENT_CLIENT_GARAGE_BITS = {'6': 1}
CODES = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'   # 26.11.: allowed THERUN_FIX_OFF codes (letters and digits)
# 02.12.: D freed for the server crash guard (code D, experiment_switches.LAN_KICK_BITS); formerly
# {'D': 'client checkpoint team getter .teamcp v2 (checkpoint_coop_finish, only if needed, not wired)'}
RESERVED = {}
_letters = [*BITS, *EXPERIMENT_CLIENT_BITS, *EXPERIMENT_SERVER_BITS, *EXPERIMENT_CLIENT_OWN_BITS, *EXPERIMENT_CLIENT_GARAGE_BITS]
if len(set(_letters)) != len(_letters) or any(not b or b & (b - 1) for d in (BITS, EXPERIMENT_CLIENT_BITS, EXPERIMENT_SERVER_BITS, EXPERIMENT_CLIENT_OWN_BITS, EXPERIMENT_CLIENT_GARAGE_BITS) for b in d.values()):
    raise ValueError('THERUN_FIX_OFF letters must be unique, one bit each')
if any(len(k) != 1 or k not in CODES for k in _letters) or set(RESERVED) & set(_letters):
    raise ValueError('THERUN_FIX_OFF codes are single letters A-Z or digits 0-9, reserved codes stay unused')
if any(b >= 0x100 for b in BITS.values()) or any(b >= 1 << 24 for d in (EXPERIMENT_CLIENT_BITS, EXPERIMENT_SERVER_BITS, EXPERIMENT_CLIENT_OWN_BITS, EXPERIMENT_CLIENT_GARAGE_BITS) for b in d.values()):
    raise ValueError('P/R/S in the low byte, experiment codes in the low 24 bits')   # 26.11. day: was the low word
INIT_OFFSET = 0x1300                    # in .handbk, after the intro code


def data_patch():
    """(offset, bytes) to place into the .handbkd initial data."""
    return NAME, ENV_NAME


def init_code(base, data, getenv_iat=GETENV_IAT, bits=None, ready_last=False):
    """bits=None: the shipped P/R/S routine (bytes unchanged). ready_last (experiment copies only): READY is set after
    FLAGS, so a second thread never sees READY with the flags not yet stored (it reads the variable once more)."""
    bits = BITS if bits is None else bits
    c = Code(base)
    a = lambda op, v: (c.emit(op), c.data.extend(struct.pack('<I', v)))
    c.emit('9c')                                                # pushfd
    a('833d', data + READY); c.emit('00'); c.branch('0f85', 'done')
    c.emit('60')                                                # pushad
    if not ready_last: a('c705', data + READY); c.data += struct.pack('<I', 1)
    c.emit('89e581ec1002000083e4f00fae0424')                    # ebp = esp; aligned fxsave
    c.emit('6a20'); a('68', data + BUF); a('68', data + NAME)
    a('ff15', getenv_iat)                                       # eax = length (stdcall)
    c.emit('83f820'); c.branch('0f83', 'env_done')              # absent (0) handled by the loop, too long -> ignore
    a('be', data + BUF); c.emit('89c1'); c.emit('31d2')          # esi = buf; ecx = len; edx = 0
    c.label('loop'); c.emit('85c9'); c.branch('0f84', 'store')
    if any(len(k) != 1 or k not in CODES for k in bits): raise ValueError('THERUN_FIX_OFF codes are A-Z and 0-9')
    order = [k for k in bits if k.isdigit()] + [k for k in bits if not k.isdigit()]   # no digit: the old order
    c.emit('8a06')                                              # al = [esi]
    if not order[0].isdigit(): c.emit('24df')                   # uppercase (shipped bytes: '8a06 24df')
    for i, letter in enumerate(order):
        bit = bits[letter]
        if i and letter.isalpha() and order[i - 1].isdigit(): c.emit('24df')   # 26.11.: digits compared on the raw byte
        c.emit('3c' + bytes([ord(letter)]).hex()); c.branch('0f85', 'not_' + letter)
        if bit < 0x80: c.emit('83ca' + bytes([bit]).hex())          # or edx,imm8 (shipped bytes)
        else: c.emit('81ca'); c.data += struct.pack('<I', bit)      # or edx,imm32 (imm8 would sign-extend)
        c.label('not_' + letter)
    c.emit('4649'); c.branch('e9', 'loop')                      # inc esi; dec ecx
    c.label('store'); a('8915', data + FLAGS)
    c.label('env_done')
    if ready_last: a('c705', data + READY); c.data += struct.pack('<I', 1)
    c.emit('0fae0c2489ec61')                                    # fxrstor; esp = ebp; popad
    c.label('done'); c.emit('9dc3')                             # popfd; ret
    return c.finish()


def switch(init, data, letter, bits=None):
    """Argument for the adapters: (init routine, flags address, bit)."""
    return (init, data + FLAGS, (BITS if bits is None else bits)[letter])


def emit_check(c, sw, off_label):
    """call init; test byte [flags], bit; jne off_label   (flags of the caller are clobbered by the test)."""
    init, flags, bit = sw
    c.branch('e8', init)
    c.emit('f605'); c.data += struct.pack('<I', flags); c.emit(bytes([bit]).hex())
    c.branch('0f85', off_label)
