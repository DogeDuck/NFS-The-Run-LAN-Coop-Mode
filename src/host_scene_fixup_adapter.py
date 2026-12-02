"""Only the HOST submits ClientRaceDoOutroFixupMessage in LAN Story.

Native84A710 builds D5D77F88 from this client's own pawn/AI pose and queues it.
Server13CE030 applies it to the selected Story player, not the sender. A guest's
different scene pose can therefore move the host. Role comes from the existing
launcher env THERUN_COOP_ROLE, not player IDs or who loads first.
"""
import struct
from checkpoint_humans_adapter import Code
import coop_hud_adapter as hud
from qte_guest_fail_guard_adapter import GETENV_IAT,ENV_NAME,stats_init

SITE,RESUME=0x84A710,0x84A716
ORIGINAL=bytes.fromhex('558bec83e4f0')
CALLS,MUTED,ROLE,RESOLVES,NAME=0,4,8,12,0x20
DATA_SIZE=0x40

def make_code(base,data,getenv_iat=GETENV_IAT):
    c=Code(base)
    def absolute(op,at):c.emit(op);c.data+=struct.pack('<I',at)
    c.emit('9c60bb');c.data+=struct.pack('<I',data);c.emit('ff03')
    c.emit('837b0800');c.branch('0f85','role_known')
    c.emit('81ec300200008d6c241f83e5f00fae45008d04246a10508d432050')
    absolute('ff15',getenv_iat)
    c.emit('ff430cc7430801000000')
    c.emit('83f805');c.branch('0f85','role_done')
    c.emit('8b042425dfdfdfdf3d47554553');c.branch('0f85','role_done')
    c.emit('8a44240424df3c54');c.branch('0f85','role_done')
    c.emit('c7430802000000')
    c.label('role_done');c.emit('0fae4d0081c430020000')
    c.label('role_known');c.emit('837b0802');c.branch('0f85','native')
    hud.guard(c)
    c.emit('ff4304619dc3') # exact guest: suppress this send-only routine
    c.label('native');c.emit('619d');c.data+=ORIGINAL;c.branch('e9',RESUME)
    return c.finish()

def site_patch(target):return b'\xe9'+struct.pack('<i',target-SITE-5)+b'\x90'

def data_init():return stats_init()
