"""0.7.13-HANDBACK: native deltas, PowerShell parser, check-only installer, setup build + extract (copy of Codex verify_offline_selection_package)."""
import json,subprocess,tempfile,hashlib
from pathlib import Path
import build_handback_package as b
import build_offline_selection_package as sel
import build_cutscene_night_candidate as cand
import build_meme2_package as meme
from build_release_077_candidate import load,write,verify_manifest
from build_test_package import apply,reverse_apply,sha
import os,shutil
import package_privacy as privacy   # 26.11.: build lock, step 'privacy' on the finished zip and setup (Review Befund 1)
# 26.11. (Review Befund 1): no absolute account path; THERUN_PWSH > bundled Codex runtime below the home folder > PATH
_BUNDLED_PWSH=Path.home()/'.cache'/'codex-runtimes'/'codex-primary-runtime'/'dependencies'/'native'/'powershell'/'pwsh.exe'
PWSH=Path(os.environ.get('THERUN_PWSH') or (_BUNDLED_PWSH if _BUNDLED_PWSH.is_file() else shutil.which('pwsh') or _BUNDLED_PWSH))

def main():
 m=load(b.DEST/'package-manifest.json');verify_manifest(b.DEST,m)
 before={'client':cand.build_client(cand.base('client'))[0],'server':b.server_before()}
 c,_,s,_=b.final_images(before['client'],before['server'])   # 18.11.: -EXPERIMENT adds experiment_switches
 final={'client':c,'server':s}
 if sha(c)!=m['client_sha256'] or sha(s)!=m['server_sha256']:raise ValueError('manifest hashes differ from the rebuilt images')
 count=0
 sources=dict(b.direct_update_sources())   # 03.12.: suffix -> images (previous experiment, older published switch releases)
 for kind in ('client','server'):
  for path in (b.DEST/'patches').glob(kind+'*.json'):
   d=load(path);oldpath=b.SOURCE/'patches'/path.name
   origin=reverse_apply(before[kind],load(oldpath)) if oldpath.exists() else before[kind]
   for suffix,images in sources.items():   # 27.11.: direct upgrade (02.12.: also 0.7.15-TEST; 03.12.: every source of the flavour)
    if path.name==kind+suffix+'.json':origin=b.previous_image(kind,images[kind])
   if apply(origin,d)!=final[kind] or reverse_apply(final[kind],d)!=origin:raise ValueError('Delta differs: '+path.name)
   count+=1
 # 02.12. (RELEASE-0.7.15-TEST-BAU.md): b.SWITCHES = 0.7.15-EXPERIMENT and the public 0.7.15-TEST (same content, own docs)
 #        experiment packages built before 02.12. carry no flag (their launcher goes by the name), a public one must have it
 # 03.12.: every direct-update delta of the flavour (b.direct_update_sources) must be there, and Install-Coop.ps1 must try it
 install=(b.DEST/'Install-Coop.ps1').read_text(encoding='utf-8-sig')
 if b.SWITCHES and ((m.get('fix_switches') is not True and not b.EXPERIMENT) or not sources
                    or any(not (b.DEST/'patches'/(kind+suffix+'.json')).is_file() for suffix in sources for kind in ('client','server'))
                    or "'-handback-upgrade'"+''.join(",'%s'"%suffix for suffix in sources)+'))' not in install):
  raise SystemExit('fix_switches flag or direct-update delta missing')
 if b.PUBLIC and b.SWITCHES:   # 02.12.: public flags in the report, no private banner (experiment_setup_edits.check_dir: links + texts)
  st=load(b.DEST/'OFFLINE-STATUS.json')
  if st.get('private') is not False or st.get('never_publish') is not False or st.get('experiment') is not False or m.get('private_offline_candidate') is not False:raise SystemExit('public release with private flags')
 if b.SWITCHES:   # 27.11. abends (code 6): the flag that lets Start-Coop.ps1 skip Unlock-Coop-Garage.ps1 must match the client
  import garage_unlock_native_adapter as gu
  if m.get('garage_unlock_native') is not True or gu.check(c)!='patched':raise SystemExit('garage_unlock_native flag and client differ')
  # 27.11. abends: no experiment source may fall out as a 'live tool' (av_hardening_edits drops src/ modules with process API words)
  missing=[n for n in b.EXPERIMENT_SOURCES if not (b.DEST/'src'/n).is_file()]
  if missing:raise SystemExit('experiment sources missing in src/: '+', '.join(missing))
 if b.SWITCHES:   # 25.11.: launcher switches must be in the experiment package (LAUNCHER-SCHALTER-2026-11-25.md)
  import fix_switch_launcher_edits
  if not fix_switch_launcher_edits.check_dir(b.DEST)['ok']:raise SystemExit('fix switch launcher edits missing')
 if b.SWITCHES:   # 26.11.: virus-scanner hardening (VIRENSCHUTZ-FEHLALARME-2026-11-26.md)
  import av_hardening_edits
  if not av_hardening_edits.check_dir(b.DEST)['ok']:raise SystemExit('virus-scanner hardening missing')
  import experiment_setup_edits   # 26.11. late: Setup.exe accepts *-EXPERIMENT, no GitHub download link in the docs
  if not experiment_setup_edits.check_dir(b.DEST)['ok']:raise SystemExit('experiment setup edits missing')
 package_folder_checks(b.DEST,m,b.VERSION,b.SWITCHES)   # 08.12. (v0.7.19): starter, hidden package root, 'generated' rows
 if b.SWITCHES:   # 08.12. (v0.7.19): game logo and launcher tools (launcher_extras_edits; older versions: skipped)
  import launcher_extras_edits
  if not launcher_extras_edits.check_dir(b.DEST)['ok']:raise SystemExit('launcher extras missing')
  import launcher_settings_edits   # 10.12. (v0.7.20): launcher settings (older versions: skipped)
  if not launcher_settings_edits.check_dir(b.DEST)['ok']:raise SystemExit('launcher settings missing')
 parser=b.DEST.parent/'parse-handback.ps1'
 parser.write_text("param($root)\n$errorsFound=@();$count=0;Get-ChildItem -LiteralPath $root -Recurse -File -Filter '*.ps1'|ForEach-Object {$tokens=$null;$errors=$null;[void][Management.Automation.Language.Parser]::ParseFile($_.FullName,[ref]$tokens,[ref]$errors);$count++;foreach($e in $errors){$errorsFound+=($_.FullName+': '+$e.Message)}};@{Files=$count;Errors=$errorsFound}|ConvertTo-Json -Depth 4;if($errorsFound.Count){exit 1}",encoding='utf-8-sig')
 p=subprocess.run([str(PWSH),'-NoProfile','-File',str(parser),str(b.DEST)],capture_output=True,text=True,check=True)
 parsed=json.loads(p.stdout)
 game=Path(r'X:\EA Games\Need for Speed The Run\Need for Speed The Run')
 files=[game/name for name in ('Need For Speed The Run.exe','NFSTR_Server.exe','Scripts/NFSTR_LANOnlineHelper.ini','Scripts/NFSTR_DefinitiveEdition.ini')]
 # 26.11.: every usual documents location (plain and synced, en/de) instead of one machine's layout; more files protected
 for docs in ('Documents','Dokumente','OneDrive/Documents','OneDrive/Dokumente'):
  profile=Path.home()/docs/'NFSTR/settings'
  files += [profile/n for n in ('PROF_SAVE_body','PROF_SAVE_header','OLD/PROF_SAVE_body','OLD/PROF_SAVE_header')]
 files += [Path.home()/'AppData/Local/TheRunStoryCoop'/n for n in ('settings.json','launcher.json')]
 def snapshot():return {str(path):sha(path.read_bytes()) for path in files if path.is_file()}
 first=snapshot()
 p=subprocess.run([str(PWSH),'-NoProfile','-File',str(b.DEST/'Install-Coop.ps1'),'-GameDirectory',str(game),'-CheckOnly','-NonInteractive'],capture_output=True,text=True,check=True)
 if snapshot()!=first:raise ValueError('Protected file changed')
 write(b.DEST.parent/'checkonly-handback.json',privacy.mask_home(dict(stdout=p.stdout,stderr=p.stderr,protected_hashes=first,unchanged=True,installed=False)))
 updaters=update_checks(b)
 archive=Path(str(b.DEST)+'.zip');builddir=b.DEST.parent/'setup-build';builddir.mkdir(exist_ok=True)
 # 26.11.: the experiment Setup.exe comes from SetupBootstrapVisible.cs (minimized visible console, RemoteSigned, version
 # info, embedded manifest); 0.7.14 keeps SetupBootstrap.cs unchanged
 bootstrap=b.ROOT/('installer/SetupBootstrapVisible.cs' if b.SWITCHES else 'installer/SetupBootstrap.cs')
 source=builddir/'SetupBootstrap.cs';source.write_text(bootstrap.read_text().replace('PAYLOAD_SHA256',sha(archive.read_bytes())).replace('0.7.9-TEST',b.VERSION).replace('0.7.9.0',b.NUMBER+'.0'))
 exe=Path(str(b.DEST)+'-Setup.exe');compiler=Path(r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe')
 extra=['/win32manifest:'+str(b.ROOT/'installer/Setup.manifest')] if b.SWITCHES else []
 run=subprocess.run([str(compiler),'/nologo','/target:winexe','/platform:x64','/optimize+','/r:System.Windows.Forms.dll','/r:System.Drawing.dll','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll']+extra+['/resource:'+str(archive)+',TheRunPayload.zip','/out:'+str(exe),str(source)],capture_output=True,text=True)
 if run.returncode:raise ValueError(run.stdout+run.stderr)
 with tempfile.TemporaryDirectory(prefix='therun-setup-extract-') as tmp:
  p=subprocess.run([str(exe),'--extract-only',tmp],capture_output=True,text=True,timeout=60,check=True)
  verify_manifest(Path(tmp)/b.DEST.name,m)
 # 26.11. step 'privacy' (Review Befund 1): no home path/account/machine name/temp path/e-mail in zip or setup zip;
 # only third-party binaries under addons/ are exempt (toolchain strings). Aborts with file and kind, never the value.
 privacy.assert_zip_clean(archive);privacy.assert_setup_clean(exe)
 result=dict(status='verified',version=b.VERSION,fix_switches=m.get('fix_switches') is True,deltas=count,manifest_files=len(m['files']),powershell=parsed,installer_checkonly=True,update_package_accepted_by=updaters,protected_files_unchanged=True,setup=str(exe),setup_sha256=sha(exe.read_bytes()),setup_extract_only=True,privacy='clean',installed=False,published=False,game_launched=False)
 if b.PUBLIC and b.SWITCHES:result.update(release_notes=load(b.DEST/'OFFLINE-STATUS.json').get('release_notes'))   # 03.12.: 'draft: …' / 'placeholder: …' visible
 write(b.DEST.parent/'verification.json',privacy.mask_home(result));print(json.dumps(result,indent=2))

def package_folder_checks(dest,manifest,version,switches):
 """08.12. (v0.7.19, docs/superpowers/specs/2026-12-08-paketordner-launcher-design.md): every switch build after the
 releases published without the starter carries package_folder_edits, and its manifest lists exactly what Install-Coop.ps1
 creates in the package folder (starter EXE with the payload's hash, the package shortcut). Older versions: nothing."""
 import package_folder_edits
 if not (switches and package_folder_edits.applies(version)):return
 if not package_folder_edits.check_dir(dest)['ok']:raise SystemExit('package folder edits missing')
 if manifest.get('generated')!=package_folder_edits.generated(dest):raise SystemExit("manifest 'generated' rows missing or wrong")

def update_checks(b):
 """06.12. (v0.7.17-TEST: the bundled dinput8.dll made every launcher update fail): the launcher update must always
 work. Runs Assert-UpdatePackage of every Update-Coop.ps1 at hand (this package's and each older package under outputs/,
 one per distinct file) against the package. Returns the accepted updater hashes (first 8 hex digits)."""
 script=b.DEST.parent/'assert-update-package.ps1'
 script.write_text("param($updater,$package,$version)\n$ErrorActionPreference='Stop'\n. $updater\nAssert-UpdatePackage $package $version\n'accepted'",encoding='utf-8-sig')
 candidates=[b.DEST/'Update-Coop.ps1']+sorted((b.ROOT/'outputs').glob('*/TheRun-Coop-v*/Update-Coop.ps1'))+sorted((b.ROOT/'outputs'/'superseded').glob('*/TheRun-Coop-v*/Update-Coop.ps1'))
 accepted={}
 for updater in candidates:
  if not updater.is_file():continue
  digest=sha(updater.read_bytes())[:8]
  if digest in accepted:continue
  p=subprocess.run([str(PWSH),'-NoProfile','-File',str(script),str(updater),str(b.DEST),b.VERSION],capture_output=True,text=True)
  if p.returncode or 'accepted' not in p.stdout:raise SystemExit('launcher update refuses the package (%s): %s'%(updater.parent.name,(p.stderr or p.stdout).strip()[-300:]))
  accepted[digest]=updater.parent.name
 if not accepted:raise SystemExit('no Update-Coop.ps1 to check the package with')
 return accepted

if __name__=='__main__':main()
