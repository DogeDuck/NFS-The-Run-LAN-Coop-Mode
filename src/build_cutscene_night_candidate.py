"""Private offline0.7.10 candidates: asynchronous AI ownership and Story teleports.

Builds from backups+frozen release deltas only. No installation, launch, native
process access or network publishing. No gameplay success inferred from a hash.
"""
import hashlib,json,struct
from pathlib import Path
import cutscene_ai_adapter as ai
import ant_scene_scope as ant
import pause_ai_adapter as pause
import scene_team_teleport_adapter as teleport
import host_scene_fixup_adapter as fixup
from pe_image_readonly import PE32
from patch_cutscene_ai import append_sections,CAMERA_SLOT
from probe_lifecycle import call_bytes
from offline_test_images import image
from build_test_package import apply,delta,reverse_apply

ROOT=Path(__file__).resolve().parent
RELEASE=ROOT/'release/TheRun-Coop-v0.7.10-TEST'
CLIENT='17afc86593828f27e54d00d50df59f82d42f381111186963f3956f2146c8c83f'
SERVER='6826b87b7b337896c7bf7125475339a458480dbc8699b12850baab9259217bb6'
PAUSE_CODE,PAUSE_DATA=0x2B84000,0x2B85000

def sha(raw):return hashlib.sha256(raw).hexdigest()

def base(stem):
    return apply(image(stem,'lan'),json.loads((RELEASE/('patches/'+stem+'.json')).read_text(encoding='utf-8-sig')))

def pin(pe,at,expected):
    if pe.read(at,len(expected))!=expected:raise ValueError('Unexpected hook/code at '+hex(at))

def build_client(raw,human_mode=True):
    if sha(raw)!=CLIENT:raise ValueError('Exact frozen0.7.10 client required')
    pe=PE32(raw)
    old_code,old_entries,_=ant.make_combined(0x2B98000,0x2B99000,ghost=True,control=True)
    pin(pe,0x2B98000,old_code)
    pin(pe,PAUSE_CODE,pause.make_code(PAUSE_CODE,PAUSE_DATA,False,True))
    pin(pe,fixup.SITE,fixup.ORIGINAL)
    for at,expected in ((ai.FRAME_SITE,call_bytes(ai.FRAME_SITE,old_entries['frame'])),
        (ai.STOP_SLOT,struct.pack('<I',old_entries['stop'])),
        (CAMERA_SLOT,struct.pack('<I',old_entries['camera'])),
        (pause.HUD_SITE,call_bytes(pause.HUD_SITE,PAUSE_CODE))):pin(pe,at,expected)
    entries={}
    def factory(code,data):
        data=data or code+0x10000
        block,current,initial=ant.make_combined(code,data,ghost=True,control=True,
            control_lease_ms=30000,async_ai=True,pause_owner=PAUSE_DATA,human_mode=human_mode)
        entries.update(current);entries['pause']=code+len(block)
        block+=pause.make_code(entries['pause'],PAUSE_DATA,False,True,data+ai.ENGAGED)
        entries['fixup']=code+len(block)
        fixup_data=data+ai.DATA_SIZE+ant.SIZE+20+(12 if human_mode else 0)
        return block+fixup.make_code(entries['fixup'],fixup_data)
    data=ai.data_init(15,15)+ant.initial()+bytes(20)+(struct.pack('<3I',1,0,0) if human_mode else b'')+fixup.data_init()
    out,code,data_addr=append_sections(raw,factory,data,b'.csnight',b'.csnstat')
    for at,value in ((ai.FRAME_SITE,call_bytes(ai.FRAME_SITE,entries['frame'])),
        (ai.STOP_SLOT,struct.pack('<I',entries['stop'])),
        (CAMERA_SLOT,struct.pack('<I',entries['camera'])),
        (pause.HUD_SITE,call_bytes(pause.HUD_SITE,entries['pause'])),
        (fixup.SITE,fixup.site_patch(entries['fixup']))):
        off=PE32(out).offset(at,len(value));out[off:off+len(value)]=value
    return bytes(out),dict(sha256=sha(out),base_sha256=CLIENT,code=hex(code),data=hex(data_addr),
        entries={k:hex(v) for k,v in entries.items()},asynchronous_ai_acknowledgement=True,
        pause_scene_ownership_coordinated=True,interleaved_pause_acknowledgements=True,control_only_lease_ms=30000,
        normal_human_input_mode_restoration=human_mode,
        human_mode_data=hex(data_addr+ai.DATA_SIZE+ant.SIZE+20) if human_mode else None,
        rubberband_root_cause_fixed=False,
        host_only_outro_fixup_sender=True,
        fixup_message='ClientRaceDoOutroFixupMessage D5D77F88',
        gameplay_verified=False,installed=False,pause_menu_access_fixed=False,
        camera_or_qte_binding_fixed=False)

def build_server(raw):
    if sha(raw)!=SERVER:raise ValueError('Exact frozen0.7.10 server required')
    pe=PE32(raw);pin(pe,teleport.SITE,teleport.ORIGINAL)
    # Verify the real script-specific call contract, not a generic Havok setter.
    pin(pe,0x13CE069,bytes.fromhex('6a006a016a00'))
    pin(pe,0x13CE0F1,bytes.fromhex('c20400'))
    pin(pe,0x12E9C2E,bytes.fromhex('8b168b45148b92e8000000508bceffd2'))
    out,code,data=append_sections(raw,lambda c,d:teleport.make_code(c,d or c+0x10000),
        teleport.data_init(),b'.sctele',b'.sctstat')
    off=PE32(out).offset(teleport.SITE,5);out[off:off+5]=call_bytes(teleport.SITE,code)
    return bytes(out),dict(sha256=sha(out),base_sha256=SERVER,code=hex(code),data=hex(data),
        hook=hex(teleport.SITE),human_count=[2,3,4],spacing_metres=8,timed_ghost=True,
        original_global_event_count_unchanged=True,gameplay_verified=False,installed=False,
        requires_client_host_only_fixup_gate=True,
        limitations='Only actual ClientRaceDoOutroFixupMessage/Story13CE030 calls; use paired client gate. Animation-only scene exits, delayed scene sync, UI pause and missing Jack are not fixed.')

def main():
    out=ROOT/'outputs/offline-night-20261115/candidate';out.mkdir(exist_ok=True)
    report={}
    for stem,fn,file in (('client',build_client,'Need For Speed The Run.exe'),('server',build_server,'NFSTR_Server.exe')):
        original=base(stem);patched,result=fn(original);d=delta(file,original,patched)
        assert apply(original,d)==patched and reverse_apply(patched,d)==original
        (out/file).write_bytes(patched);(out/(stem+'-night-upgrade.json')).write_text(json.dumps(d),encoding='utf-8')
        report[stem]=result
    report.update(installed=False,published=False,live_tested=False)
    # Independent comparison variant; use only one client image per test.
    comparison,comparison_report=build_client(base('client'),human_mode=False)
    (out/'client-reference-no-input-mode.exe').write_bytes(comparison)
    report['client_without_input_mode']=comparison_report
    (out/'receipt.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
