"""0.7.13-HANDBACK: native deltas, PowerShell parser, check-only installer, setup build + extract (copy of Codex verify_offline_selection_package)."""
import json,subprocess,tempfile,hashlib,zipfile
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
 # 12.12. (v0.7.21, package_tidy_edits): the flat tree right before the tidy step (b.CLASSIC) is what the texts and edit
 # modules below know; the tidy package b.DEST is derived from it again (tidy_check). Older versions: b.DEST itself.
 checked=checked_tree(b)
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
 install=(checked/'Install-Coop.ps1').read_text(encoding='utf-8-sig')
 if b.SWITCHES and ((m.get('fix_switches') is not True and not b.EXPERIMENT) or not sources
                    or any(not (b.DEST/'patches'/(kind+suffix+'.json')).is_file() for suffix, images in sources.items() for kind in images)
                    or "'-handback-upgrade'"+''.join(",'%s'"%suffix for suffix in sources)+'))' not in install):
  raise SystemExit('fix_switches flag or direct-update delta missing')
 if b.PUBLIC and b.SWITCHES:   # 02.12.: public flags in the report, no private banner (experiment_setup_edits.check_dir: links + texts)
  st=load(checked/'OFFLINE-STATUS.json')
  if st.get('private') is not False or st.get('never_publish') is not False or st.get('experiment') is not False or m.get('private_offline_candidate') is not False:raise SystemExit('public release with private flags')
 if b.SWITCHES:   # 27.11. abends (code 6): the flag that lets Start-Coop.ps1 skip Unlock-Coop-Garage.ps1 must match the client
  import garage_unlock_native_adapter as gu
  if m.get('garage_unlock_native') is not True or gu.check(c)!='patched':raise SystemExit('garage_unlock_native flag and client differ')
 module_checks(checked,m,b);tidy_check(b)   # 12.12. (v0.7.21): edit modules on the flat tree, then the tidy package against it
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
 archive=Path(str(b.DEST)+'.zip');exe=build_setup(b,archive)
 with tempfile.TemporaryDirectory(prefix='therun-setup-extract-') as tmp:
  p=subprocess.run([str(exe),'--extract-only',tmp],capture_output=True,text=True,timeout=60,check=True)
  verify_manifest(Path(tmp)/b.DEST.name,m)
 # 26.11. step 'privacy' (Review Befund 1): no home path/account/machine name/temp path/e-mail in zip or setup zip;
 # only third-party binaries under addons/ are exempt (toolchain strings). Aborts with file and kind, never the value.
 privacy.assert_zip_clean(archive);privacy.assert_setup_clean(exe)
 # 12.12. (v0.7.21): the download for nfsmods/Nexus (Setup.exe + guides); the update zip above stays without an EXE
 download=download_zip(b,exe)
 if download is not None:privacy.assert_zip_clean(download)
 result=dict(status='verified',version=b.VERSION,fix_switches=m.get('fix_switches') is True,deltas=count,manifest_files=len(m['files']),powershell=parsed,installer_checkonly=True,update_package_accepted_by=updaters,protected_files_unchanged=True,setup=str(exe),setup_sha256=sha(exe.read_bytes()),setup_extract_only=True,privacy='clean',installed=False,published=False,game_launched=False)
 if download is not None:result.update(download_zip=str(download),download_zip_sha256=sha(download.read_bytes()))
 if b.PUBLIC and b.SWITCHES:result.update(release_notes=load(checked/'OFFLINE-STATUS.json').get('release_notes'))   # 03.12.: 'draft: …' / 'placeholder: …' visible
 write(b.DEST.parent/'verification.json',privacy.mask_home(result));print(json.dumps(result,indent=2))

def _tidy(version):
 """True from the tidy package layout on (package_tidy_edits: 0.7.21-TEST and later)."""
 import package_tidy_edits
 return bool(package_tidy_edits.applies(version))

def checked_tree(b):
 """12.12. (v0.7.21): the tree the texts and the older edit modules are checked on: the flat check copy b.CLASSIC that
 build_handback_package.package_tidy_step kept, or the package itself for every version before the tidy layout."""
 return b.CLASSIC if _tidy(b.VERSION) else b.DEST

def module_checks(checked,m,b):
 """The checks of the older edit modules on the flat tree `checked` (checked_tree: the classic copy from 0.7.21-TEST on,
 the package itself before). They know the flat layout only; the tidy package is compared by tidy_check."""
 if b.SWITCHES:   # 27.11. abends: no experiment source may fall out as a 'live tool' (av_hardening_edits drops src/ modules with process API words)
  missing=[n for n in b.EXPERIMENT_SOURCES if not (checked/'src'/n).is_file()]
  if missing:raise SystemExit('experiment sources missing in src/: '+', '.join(missing))
 if b.SWITCHES:   # 25.11.: launcher switches must be in the experiment package (LAUNCHER-SCHALTER-2026-11-25.md)
  import fix_switch_launcher_edits
  if not fix_switch_launcher_edits.check_dir(checked)['ok']:raise SystemExit('fix switch launcher edits missing')
 if b.SWITCHES:   # 26.11.: virus-scanner hardening (VIRENSCHUTZ-FEHLALARME-2026-11-26.md)
  import av_hardening_edits
  if not av_hardening_edits.check_dir(checked)['ok']:raise SystemExit('virus-scanner hardening missing')
  import experiment_setup_edits   # 26.11. late: Setup.exe accepts *-EXPERIMENT, no GitHub download link in the docs
  if not experiment_setup_edits.check_dir(checked)['ok']:raise SystemExit('experiment setup edits missing')
 package_folder_checks(checked,m,b.VERSION,b.SWITCHES)   # 08.12. (v0.7.19): starter, hidden package root, 'generated' rows
 if b.SWITCHES:   # 08.12. (v0.7.19): game logo and launcher tools (launcher_extras_edits; older versions: skipped)
  import launcher_extras_edits
  if not launcher_extras_edits.check_dir(checked)['ok']:raise SystemExit('launcher extras missing')
  import launcher_settings_edits   # 10.12. (v0.7.20): launcher settings (older versions: skipped)
  if not launcher_settings_edits.check_dir(checked)['ok']:raise SystemExit('launcher settings missing')

def tidy_check(b):
 """12.12. (v0.7.21): the tidy package b.DEST is exactly what package_tidy_edits makes of the flat check copy b.CLASSIC
 (derived again in a temp folder, every file compared by SHA-256). Older versions: nothing."""
 if not _tidy(b.VERSION):return
 import package_tidy_edits
 r=package_tidy_edits.check_dir(b.DEST,b.CLASSIC)
 if not r['ok']:raise SystemExit('tidy package differs from its checked classic tree: '+json.dumps({k:r[k] for k in ('error','missing','extra','different') if r.get(k)})[:800])

# 12.12. (v0.7.21): where the Setup.exe looks for the setup scripts of a tidy package (app\ instead of the package root).
# installer/SetupBootstrapVisible.cs itself stays byte for byte as it is: every switch release up to 0.7.20 ships it as
# installer/SetupBootstrap.cs (av_hardening_edits.FILES, compared by its check_dir), so a placeholder in the file would
# change those packages. The two places are switched in the text that is compiled, each exactly once.
APP_FOLDER_SITES=(('string window=Path.Combine(folder,"Start-SetupWindow.ps1");','string window=Path.Combine(folder,"app","Start-SetupWindow.ps1");'),
                  ('File.Exists(Path.Combine(folder,"Setup-Coop.ps1"))','File.Exists(Path.Combine(folder,"app","Setup-Coop.ps1"))'))

def bootstrap_source(b,payload):
 """The C# source of the Setup.exe with the payload hash, the package version and the file version filled in; from the
 tidy package on (12.12., v0.7.21) the setup scripts are looked for in app/ (APP_FOLDER_SITES; ValueError when a place
 is not there exactly once). Older versions: the text as before.
 26.11.: the experiment Setup.exe comes from SetupBootstrapVisible.cs (minimized visible console, RemoteSigned, version
 info, embedded manifest); 0.7.14 keeps SetupBootstrap.cs unchanged."""
 bootstrap=b.ROOT/('installer/SetupBootstrapVisible.cs' if b.SWITCHES else 'installer/SetupBootstrap.cs')
 text=bootstrap.read_text().replace('PAYLOAD_SHA256',payload).replace('0.7.9-TEST',b.VERSION).replace('0.7.9.0',b.NUMBER+'.0')
 if _tidy(b.VERSION):
  for old,new in APP_FOLDER_SITES:
   if text.count(old)!=1:raise ValueError('%s: %r occurs %d times, expected exactly once'%(bootstrap.name,old,text.count(old)))
   text=text.replace(old,new)
 return text

def build_setup(b,archive):
 """Compiles <package>-Setup.exe next to the package with the release zip `archive` as its payload; returns its path."""
 builddir=b.DEST.parent/'setup-build';builddir.mkdir(exist_ok=True)
 source=builddir/'SetupBootstrap.cs';source.write_text(bootstrap_source(b,sha(Path(archive).read_bytes())))
 exe=Path(str(b.DEST)+'-Setup.exe');compiler=Path(r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe')
 extra=['/win32manifest:'+str(b.ROOT/'installer/Setup.manifest')] if b.SWITCHES else []
 run=subprocess.run([str(compiler),'/nologo','/target:winexe','/platform:x64','/optimize+','/r:System.Windows.Forms.dll','/r:System.Drawing.dll','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll']+extra+['/resource:'+str(archive)+',TheRunPayload.zip','/out:'+str(exe),str(source)],capture_output=True,text=True)
 if run.returncode:raise ValueError(run.stdout+run.stderr)
 return exe

def download_zip(b,exe):
 """12.12. (v0.7.21, design item 5): <package>-Setup.zip next to the package, the download for nfsmods/Nexus: the
 Setup.exe and the two guides of the package root, nothing else. The update zip must stay without an EXE (every
 published updater refuses .exe), so the Setup.exe travels in its own zip. Written anew on every run; None for
 versions before the tidy layout."""
 if not _tidy(b.VERSION):return None
 archive=Path(str(b.DEST)+'-Setup.zip')
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
  z.write(exe,Path(exe).name)
  for name in ('README-DE.md','README-EN.md'):z.write(b.DEST/name,name)
 return archive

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
 work. 12.12. (v0.7.21, updater_contract.py): the package and its zip keep the contract with the published updaters
 (static_problems, zip_problems; only -TEST versions), then EVERY published Update-Coop.ps1 (0.7.15 to 0.7.20, the pinned
 files under outputs/release-*; a missing one is an error, never skipped) and this package's own updater judge the
 package: Assert-UpdatePackage, and the package root's Coop-LanDownload.ps1 defines what the updater calls. The own
 updater lives in app/ from the tidy layout on (0.7.21), before that in the package root; a package without it is an
 error. Returns {published version: updater hash (first 8 hex digits), ..., 'own (<version>)': hash}."""
 import updater_contract as contract
 problems=contract.static_problems(b.DEST,b.VERSION)+contract.zip_problems(Path(str(b.DEST)+'.zip'),b.VERSION)
 if problems:raise SystemExit('published updaters would refuse the package: '+'; '.join(problems))
 accepted=contract.run_updaters(PWSH,b.ROOT,b.DEST,b.VERSION,b.DEST.parent)
 own=contract.package_updater(b.DEST,b.VERSION)
 if own is None:raise SystemExit('the package has no Update-Coop.ps1 of its own')
 refusal=contract.probe(PWSH,own,b.DEST,b.VERSION,b.DEST.parent)
 if refusal is not None:raise SystemExit('the package\'s own launcher update refuses the package: '+refusal)
 accepted['own (%s)'%b.VERSION]=sha(own.read_bytes())[:8]
 # 12.12. (plan Task 9): an updater never sees the package folder, it downloads and unpacks the release zip. The unpacked
 # zip must be the package folder byte for byte and pass the same judges (entry files, refused extensions, every updater).
 with tempfile.TemporaryDirectory(prefix='therun-update-zip-') as tmp:
  unpacked=contract.unpack(Path(str(b.DEST)+'.zip'),Path(tmp)/'zip',b.VERSION)
  problems=contract.static_problems(unpacked,b.VERSION) if unpacked.is_dir() else []
  different=contract.tree_differences(b.DEST,unpacked)
  if different:problems.append('%d file(s) differ from the package folder (first: %s)'%(len(different),', '.join(different[:5])))
  if problems:raise SystemExit('published updaters would refuse the release zip: '+'; '.join(problems))
  try:
   contract.run_updaters(PWSH,b.ROOT,unpacked,b.VERSION,tmp)
   refusal=contract.probe(PWSH,contract.package_updater(unpacked,b.VERSION),unpacked,b.VERSION,tmp)
   if refusal is not None:raise SystemExit('the package\'s own launcher update refuses it: '+refusal)
  except SystemExit as error:raise SystemExit('unpacked release zip: '+str(error))
 return accepted

if __name__=='__main__':main()
