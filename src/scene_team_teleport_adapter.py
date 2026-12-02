"""Private server candidate: mirror an actual Story teleport to2–4 humans.

Wrap only CALL12E9BF0 at13CE090, not the entire13CE030 routine. Global race/
reset messages outside this call still run once. No frame hook, timer-based
teleport or host-position copying. The authored native transform is reused.
"""
import struct
from cutscene_ai_adapter import Asm,EAX,ECX,EDX,EBX,ESP,EBP,ESI,EDI

SITE,NATIVE=0x13CE090,0x12E9BF0
ORIGINAL=b'\xe8'+struct.pack('<i',NATIVE-SITE-5)
PLAYERS,WORLD,STORY=0x28A3220,0x28A3228,0x28E5C80
STORY_VT,ENTITY_VT,PHYSICS_VT=0x25B6D50,0x25983C8,0x2400150
GET_ENTITY=0x12C1410
CALLS,GROUPS,APPLIED,FALLBACK,REENTRANT,BUSY,ABORTED=0,4,8,12,16,20,24
OFFSETS,DATA_SIZE=0x20,0x60
# Stack is16-byte aligned; first512bytes contain FXSAVE state.
MATRIX,ENTITIES,N,PRIMARY_INDEX,BEGIN,END,MGR,PRIMARY=0x200,0x240,0x250,0x254,0x258,0x25C,0x260,0x264
TEMP_PLAYER,TEMP_ID,CHALLENGE,CONTEXT,PLAYER_PTRS,PLAYER_IDS=0x268,0x26C,0x270,0x274,0x280,0x290


def data_init():
    raw=bytearray(DATA_SIZE)
    for i in range(4):struct.pack_into('<4f',raw,OFFSETS+16*i,8*i,8*i,8*i,0)
    return bytes(raw)


def make_code(base,data):
    c=Asm(base,data)
    c.emit('9c60');c.inc(CALLS)
    c.cmpi(BUSY,0);c.branch('0f85','reentrant')
    # Preserve all native caller state and align a private transform/roster.
    c.mov(EBP,ESP);c.emit('81eca002000083e4f00fae0424')
    c.ld(EAX,EBP,0x18);c.st(ESP,PRIMARY,EAX)
    c.ldg(EAX,STORY);c.test(EAX);c.branch('0f84','fallback')
    c.cmpm(EAX,0,STORY_VT);c.branch('0f85','fallback')
    c.st(ESP,CONTEXT,EAX);c.ld(EDX,EAX,0x10);c.test(EDX);c.branch('0f84','fallback')
    c.st(ESP,CHALLENGE,EDX)
    c.ldg(EAX,WORLD);c.test(EAX);c.branch('0f84','fallback')
    c.cmpb(EAX,0x1A03,0);c.branch('0f85','fallback')
    c.ldg(EAX,PLAYERS);c.test(EAX);c.branch('0f84','fallback')
    c.st(ESP,MGR,EAX);c.ld(ESI,EAX,0x78);c.ld(EDI,EAX,0x7C)
    c.test(ESI);c.branch('0f84','fallback')
    c.mov(EAX,EDI);c.emit('29f0');c.branch('0f82','fallback')
    c.emit('a903000000');c.branch('0f85','fallback')
    c.emit('3d00010000');c.branch('0f87','fallback')
    c.st(ESP,BEGIN,ESI);c.st(ESP,END,EDI)
    c.xor(EBX);c.movi(EAX,0xFFFFFFFF);c.st(ESP,PRIMARY_INDEX,EAX)
    c.label('collect')
    c.cmpr(ESI,EDI);c.branch('0f83','collected')
    c.ld(ECX,ESI,0);c.emit('83c604');c.test(ECX);c.branch('0f84','collect')
    c.cmpb(ECX,0x260,0);c.branch('0f85','collect')
    c.emit('83fb04');c.branch('0f83','fallback') # fifth human: no partial writes
    c.st(ESP,TEMP_PLAYER,ECX);c.ld(EDX,ECX,0x2E4)
    c.emit('83fa40');c.branch('0f83','fallback');c.st(ESP,TEMP_ID,EDX)
    c.ld(EAX,ESP,MGR);c.ld(EAX,EAX,0xA4);c.test(EAX);c.branch('0f84','fallback')
    c.emit('3b0c90');c.branch('0f85','fallback') # ID table confirms the registered pointer
    c.branch('e8',GET_ENTITY);c.test(EAX);c.branch('0f84','fallback')
    c.cmpm(EAX,0,ENTITY_VT);c.branch('0f85','fallback')
    # Native12DEE70 layout, validated before calling the native teleport.
    c.ld(EDX,EAX,0x200);c.test(EDX);c.branch('0f85','have_component')
    c.ld(EDX,EAX,0x204);c.test(EDX);c.branch('0f84','fallback')
    c.label('have_component');c.ld(EDX,EDX,0x94);c.test(EDX);c.branch('0f84','fallback')
    c.cmpm(EDX,0,PHYSICS_VT);c.branch('0f85','fallback')
    c.xor(ECX)
    c.label('unique')
    c.cmpr(ECX,EBX);c.branch('0f83','unique_done')
    c.emit('3b848c');c.imm(ENTITIES);c.branch('0f84','fallback')
    c.emit('41');c.branch('e9','unique')
    c.label('unique_done')
    c.emit('89849c');c.imm(ENTITIES)
    c.ld(ECX,ESP,TEMP_PLAYER);c.emit('898c9c');c.imm(PLAYER_PTRS)
    c.ld(ECX,ESP,TEMP_ID);c.emit('898c9c');c.imm(PLAYER_IDS)
    c.ld(EDX,ESP,PRIMARY);c.cmpr(EAX,EDX);c.branch('0f85','not_primary')
    c.st(ESP,PRIMARY_INDEX,EBX)
    c.label('not_primary');c.emit('43');c.branch('e9','collect')
    c.label('collected')
    c.emit('83fb02');c.branch('0f82','fallback')
    c.st(ESP,N,EBX)
    c.ld(EAX,ESP,PRIMARY_INDEX);c.emit('83f8ff');c.branch('0f84','fallback')
    for field in (ENTITIES,PLAYER_PTRS,PLAYER_IDS):
        c.ld(ECX,ESP,field);c.emit('8b9484');c.imm(field)
        c.st(ESP,field,EDX);c.emit('898c84');c.imm(field) # primary at ordinal0
    # The copied transform must be finite, with a normalizable authored forward.
    c.ld(ESI,EBP,0x28);c.test(ESI);c.branch('0f84','fallback')
    c.xor(ECX)
    c.label('finite')
    c.emit('8b048e25ffffff7f3d0000807f');c.branch('0f83','fallback')
    c.emit('4183f910');c.branch('0f82','finite')
    # Squared xyz length of forward: allow small numerical error around1.
    c.emit('f30f104620f30f594620f30f104e24f30f594e24f30f58c1')
    c.emit('f30f104e28f30f594e28f30f58c1')
    c.movi(EAX,0x3F000000);c.emit('660f6ec8');c.emit('0f2fc1');c.branch('0f82','fallback')
    c.movi(EAX,0x40000000);c.emit('660f6ec8');c.emit('0f2fc1');c.branch('0f87','fallback')
    # Bound snapshots must still describe the same roster before any teleport.
    c.ld(EAX,ESP,MGR);c.ld(ECX,EAX,0x78);c.ld(EDX,ESP,BEGIN);c.cmpr(ECX,EDX);c.branch('0f85','fallback')
    c.ld(ECX,EAX,0x7C);c.ld(EDX,ESP,END);c.cmpr(ECX,EDX);c.branch('0f85','fallback')
    c.seti(BUSY,1);c.inc(GROUPS);c.xor(EBX)
    c.emit('8dbc24');c.imm(MATRIX)
    c.label('apply')
    # A native callback can replace a pawn, unload a level, or disconnect a
    # peer. Re-resolve through the live ID table before touching the next car.
    c.ldg(EAX,STORY);c.ld(EDX,ESP,CONTEXT);c.cmpr(EAX,EDX);c.branch('0f85','abort')
    c.ld(EDX,EAX,0x10);c.ld(ECX,ESP,CHALLENGE);c.cmpr(EDX,ECX);c.branch('0f85','abort')
    c.ldg(EAX,PLAYERS);c.ld(EDX,ESP,MGR);c.cmpr(EAX,EDX);c.branch('0f85','abort')
    c.ld(EAX,EAX,0xA4);c.test(EAX);c.branch('0f84','abort')
    c.emit('8b949c');c.imm(PLAYER_IDS);c.emit('8b0c90')
    c.emit('3b8c9c');c.imm(PLAYER_PTRS);c.branch('0f85','abort')
    c.test(ECX);c.branch('0f84','abort')
    c.cmpb(ECX,0x260,0);c.branch('0f85','abort')
    c.branch('e8',GET_ENTITY)
    c.emit('3b849c');c.imm(ENTITIES);c.branch('0f85','abort')
    c.test(EAX);c.branch('0f84','abort')
    c.cmpm(EAX,0,ENTITY_VT);c.branch('0f85','abort')
    c.ld(EDX,EAX,0x200);c.test(EDX);c.branch('0f85','apply_component')
    c.ld(EDX,EAX,0x204);c.test(EDX);c.branch('0f84','abort')
    c.label('apply_component');c.ld(EDX,EDX,0x94);c.test(EDX);c.branch('0f84','abort')
    c.cmpm(EDX,0,PHYSICS_VT);c.branch('0f85','abort')
    # All targets receive the same original scripted matrix, not a previous
    # target's offset. Primary receives an exact bitwise copy.
    for off in range(0,64,16):
        c.emit('0f1086');c.imm(off);c.emit('0f1187');c.imm(off)
    c.test(EBX);c.branch('0f84','matrix_ready')
    c.emit('0f10472089d8c1e0040f5980');c.imm(data+OFFSETS)
    c.emit('0f104f300f5cc80f114f30')
    c.label('matrix_ready')
    c.emit('8b8c9c');c.imm(ENTITIES)
    # Original6 arguments; only timed-ghost flag becomes true for these humans.
    c.emit('ff753cff75386a01ff7530ff752c57')
    c.branch('e8',NATIVE);c.inc(APPLIED)
    c.emit('43');c.ld(EAX,ESP,N);c.cmpr(EBX,EAX);c.branch('0f82','apply')
    c.branch('e9','finish')
    c.label('abort');c.inc(ABORTED)
    c.label('finish')
    c.seti(BUSY,0)
    c.emit('0fae0c2489ec619dc21800')
    c.label('fallback');c.inc(FALLBACK)
    c.emit('0fae0c2489ec619d');c.branch('e9',NATIVE)
    c.label('reentrant');c.inc(REENTRANT);c.emit('619d');c.branch('e9',NATIVE)
    return c.finish()
