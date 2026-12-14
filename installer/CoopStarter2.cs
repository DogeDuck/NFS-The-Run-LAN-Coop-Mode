// TheRunCoop-Starter.exe of the NFS The Run LAN co-op community mod, v0.7.21 and later ("Starter 2", Claude 12.12.2026).
// docs/superpowers/specs/2026-12-12-paket-aufraeumen-design.md: the package scripts lie in app\ next to this file and
// the package has no .cmd any more. This starter takes over the jobs of the old .cmd ramps as modes:
//   (no argument)  app\Connect-Coop.ps1                  the launcher        (was Launch-Coop.cmd / Koop-Starten.cmd)
//   --garage       app\Start-GarageWindow.ps1            the garage window   (was Garage-Fenster.cmd)
//   --partner      app\Start-PartnerWindow.ps1           the partner display (was Partner-Fenster.cmd)
//   --car-choice   app\Connect-Coop.ps1 -CarChoiceOnly   the car choice      (was Auto-Auswaehlen.cmd)
// Anything else is refused with a message. CoopStarter.cs (v0.7.19/v0.7.20) stays unchanged next to this file, so that
// the published releases can be rebuilt byte for byte; this file is an intended full copy with the changes above.
// - No hidden-PowerShell command line: the console is suppressed by CREATE_NO_WINDOW, the command line carries neither
//   -WindowStyle Hidden nor -ExecutionPolicy Bypass nor an encoded command (VIRENSCHUTZ-FEHLALARME-2026-11-26.md).
// - RemoteSigned like Setup.exe: the installed package files carry no download mark.
// - PowerShell 7 from %ProgramFiles%, PATH, the Microsoft Store alias or the mod's private runtime (same checks as
//   Resolve-CoopPowerShell7).
// - None found (was PowerShell7.cmd, which needed -ExecutionPolicy Bypass): Windows PowerShell 5.1 runs
//   app\Bootstrap-PowerShell7.ps1 with RemoteSigned in a minimized console (ProcessStartInfo.WindowStyle, nothing in
//   the command line); the bootstrap sets PowerShell 7 up and starts the window starter (Start-CoopWindow.ps1,
//   Start-GarageWindow.ps1, Start-PartnerWindow.ps1), which opens the window in its own process, so the console
//   closes again. For these the bootstrap shows a message box when it fails. --car-choice has no window starter:
//   this starter waits for it and reports a failure itself.
// - Environment variables instead of SpecialFolder, so tests can hide the installed PowerShell.
// Built once by build_coop_starter.py --variant 2 and shipped as TheRunCoop-Starter.exe.payload; Install-Coop.ps1
// writes the EXE.
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Web.Script.Serialization;
using System.Windows.Forms;
[assembly: AssemblyTitle("The Run Co-op")]
[assembly: AssemblyDescription("Starts the launcher, garage window, partner display and car choice of the NFS The Run LAN co-op community mod without a console window")]
[assembly: AssemblyCompany("NFS The Run LAN Co-op community mod")]
[assembly: AssemblyProduct("NFS The Run LAN Co-op")]
[assembly: AssemblyCopyright("Copyright (c) 2026 NFS The Run LAN Co-op community mod. Not affiliated with Electronic Arts.")]
[assembly: AssemblyVersion("2.0.0.0")]
[assembly: AssemblyFileVersion("2.0.0.0")]
[assembly: AssemblyInformationalVersion("2.0.0.0")]
internal static class CoopStarter {
 const string Title="The Run Co-op";
 const string Missing="{0} fehlt. Bitte \u00fcber das Setup neu installieren.\n\n{0} is missing. Please reinstall with the setup.";
 const string NoPowerShell="PowerShell 7 fehlt. Bitte PowerShell 7 installieren und erneut starten.\n\nPowerShell 7 is missing. Please install PowerShell 7 and start again.";
 const string Unknown="Unbekanntes Argument: {0}\nErlaubt: --garage, --partner, --car-choice oder kein Argument.\n\nUnknown argument: {0}\nAllowed: --garage, --partner, --car-choice or no argument.";
 const string CarChoiceFailed="Die Autoauswahl konnte nicht ge\u00f6ffnet werden (Code {0}). PowerShell 7 lie\u00df sich nicht einrichten oder der Launcher hat einen Fehler gemeldet.\n\nThe car choice could not be opened (code {0}). PowerShell 7 could not be set up or the launcher reported an error.";

 [STAThread] static int Main(string[] args) {
  try {
   string package=AppDomain.CurrentDomain.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar);
   string app=Path.Combine(package,"app");
   // script: started directly by PowerShell 7. window: what the Windows PowerShell bootstrap starts instead.
   string script,window,extra="";
   if(args.Length==0){script="Connect-Coop.ps1";window="Start-CoopWindow.ps1";}
   else if(args.Length==1&&args[0]=="--garage"){script=window="Start-GarageWindow.ps1";}
   else if(args.Length==1&&args[0]=="--partner"){script=window="Start-PartnerWindow.ps1";}
   else if(args.Length==1&&args[0]=="--car-choice"){script=window="Connect-Coop.ps1";extra=" -CarChoiceOnly";}
   else{Show(string.Format(Unknown,string.Join(" ",args)));return 1;}
   string target=Path.Combine(app,script);
   if(!File.Exists(target)){Show(string.Format(Missing,script));return 1;}
   foreach(string pwsh in Candidates()){
    if(!IsPowerShell7(pwsh))continue;
    ProcessStartInfo info=new ProcessStartInfo(pwsh,"-NoProfile -STA -ExecutionPolicy RemoteSigned -File \""+target+"\""+extra);
    info.UseShellExecute=false;info.CreateNoWindow=true;info.WorkingDirectory=app;
    try{Process.Start(info);return 0;}catch(Win32Exception){}   // e.g. a stale store alias: try the next one
   }
   // No PowerShell 7: Windows PowerShell 5.1 sets it up (Bootstrap-PowerShell7.ps1) and starts the window starter.
   string windows=Environment.GetEnvironmentVariable("SystemRoot");
   string old=string.IsNullOrEmpty(windows)?null:Path.Combine(windows,"System32","WindowsPowerShell","v1.0","powershell.exe");
   if(old==null||!File.Exists(old)){Show(NoPowerShell);return 1;}
   string bootstrap=Path.Combine(app,"Bootstrap-PowerShell7.ps1"),start=Path.Combine(app,window);
   if(!File.Exists(bootstrap)){Show(string.Format(Missing,"Bootstrap-PowerShell7.ps1"));return 1;}
   if(!File.Exists(start)){Show(string.Format(Missing,window));return 1;}
   ProcessStartInfo setup=new ProcessStartInfo(old,"-NoProfile -ExecutionPolicy RemoteSigned -File \""+bootstrap+"\" -STA -NoProfile -File \""+start+"\""+extra);
   setup.UseShellExecute=true;setup.WindowStyle=ProcessWindowStyle.Minimized;setup.WorkingDirectory=app;
   using(Process running=Process.Start(setup)){
    // The bootstrap shows its own message only for the window starters; the car choice runs in this console.
    if(extra.Length>0&&running!=null){
     running.WaitForExit();
     if(running.ExitCode!=0){Show(string.Format(CarChoiceFailed,running.ExitCode));return 1;}
    }
   }
   return 0;
  }catch(Exception error){Show(error.Message);return 1;}
 }

 static void Show(string text){MessageBox.Show(text,Title,MessageBoxButtons.OK,MessageBoxIcon.Error);}

 static IEnumerable<string> Candidates(){
  string programFiles=Environment.GetEnvironmentVariable("ProgramFiles");
  if(!string.IsNullOrEmpty(programFiles))yield return Path.Combine(programFiles,"PowerShell","7","pwsh.exe");
  foreach(string entry in (Environment.GetEnvironmentVariable("PATH")??"").Split(';')){
   string folder=entry.Trim().Trim('"');string candidate=null;
   if(folder.Length==0)continue;
   try{candidate=Path.Combine(folder,"pwsh.exe");}catch(ArgumentException){}
   if(candidate!=null)yield return candidate;
  }
  string local=Environment.GetEnvironmentVariable("LOCALAPPDATA");
  if(string.IsNullOrEmpty(local))yield break;
  yield return Path.Combine(local,"Microsoft","WindowsApps","pwsh.exe");
  string runtime=PrivateRuntime(local);
  if(runtime!=null)yield return runtime;
 }

 static bool IsPowerShell7(string path){
  try{
   FileInfo file=new FileInfo(path);
   if(!file.Exists)return false;
   if(IsStoreAlias(file))return true;
   return FileVersionInfo.GetVersionInfo(file.FullName).FileMajorPart==7;
  }catch(Exception){return false;}
 }

 // The Microsoft Store PowerShell starts through an app execution alias: a 0-byte reparse point without version
 // information in %LOCALAPPDATA%\Microsoft\WindowsApps (found 08.12. on the main test PC).
 static bool IsStoreAlias(FileInfo file){
  string local=Environment.GetEnvironmentVariable("LOCALAPPDATA");
  if(string.IsNullOrEmpty(local))return false;
  string apps=Path.GetFullPath(Path.Combine(local,"Microsoft","WindowsApps")).TrimEnd(Path.DirectorySeparatorChar);
  return (file.Attributes&FileAttributes.ReparsePoint)!=0 && file.Length==0
   && string.Equals(file.Name,"pwsh.exe",StringComparison.OrdinalIgnoreCase)
   && string.Equals(file.DirectoryName.TrimEnd(Path.DirectorySeparatorChar),apps,StringComparison.OrdinalIgnoreCase);
 }

 // %LOCALAPPDATA%\TheRunStoryCoop\Runtime\powershell-runtime.json of Coop-PowerShellRuntime.ps1: the path must lie
 // below the runtime folder and the file must still have the recorded SHA-256.
 static string PrivateRuntime(string local){
  try{
   string root=Path.GetFullPath(Path.Combine(local,"TheRunStoryCoop","Runtime")).TrimEnd(Path.DirectorySeparatorChar);
   string pointer=Path.Combine(root,"powershell-runtime.json");
   if(!File.Exists(pointer))return null;
   Dictionary<string,object> saved=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(pointer));
   object path,hash;
   if(saved==null||!saved.TryGetValue("Path",out path)||!saved.TryGetValue("Sha256",out hash))return null;
   string candidate=Path.GetFullPath(Convert.ToString(path));
   if(!candidate.StartsWith(root+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)||!File.Exists(candidate))return null;
   string actual;
   using(SHA256 sha=SHA256.Create())using(FileStream stream=File.OpenRead(candidate)){actual=BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","");}
   return string.Equals(actual,Convert.ToString(hash),StringComparison.OrdinalIgnoreCase)?candidate:null;
  }catch(Exception){return null;}
 }
}
