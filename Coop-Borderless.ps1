#requires -Version 7.0
# 10.12.2026 (v0.7.20 Stufe A, docs/superpowers/specs/2026-12-10-launcher-einstellungen-design.md 6.3): randloses Fenster.
# Aendert nur die Fensterstile des eigenen Spielfensters (gefunden ueber die Prozess-ID) und setzt es auf die Monitorgroesse.
# Kein Speicherzugriff auf fremde Prozesse. Im exklusiven Vollbild (kein Rahmen, deckt den Monitor) passiert nichts.

$script:CoopBorderlessModule = $PSCommandPath
if (-not ('CoopUi.Borderless' -as [type])) {
    Add-Type -Namespace CoopUi -Name Borderless -UsingNamespace System.Text, System.Collections.Generic -MemberDefinition @'
[DllImport("user32.dll")] static extern bool EnumWindows(EnumProc cb, IntPtr lp);
delegate bool EnumProc(IntPtr h, IntPtr lp);
[DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
[DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
[DllImport("user32.dll")] static extern IntPtr GetWindow(IntPtr h, uint cmd);
[DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr h, StringBuilder s, int n);
[DllImport("user32.dll", EntryPoint = "GetWindowLongPtrW")] static extern IntPtr GetWindowLongPtr(IntPtr h, int i);
[DllImport("user32.dll", EntryPoint = "SetWindowLongPtrW")] static extern IntPtr SetWindowLongPtr(IntPtr h, int i, IntPtr v);
[DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint f);
[DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out RECT r);
[DllImport("user32.dll")] static extern IntPtr MonitorFromWindow(IntPtr h, uint f);
[DllImport("user32.dll")] static extern bool GetMonitorInfo(IntPtr m, ref MONITORINFO i);
[StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
[StructLayout(LayoutKind.Sequential)] public struct MONITORINFO { public int Size; public RECT Monitor; public RECT Work; public uint Flags; }
const int GWL_STYLE = -16;
const long WS_CAPTION = 0x00C00000, FRAME = 0x00C00000 | 0x00040000 | 0x00080000 | 0x00020000 | 0x00010000;
static readonly HashSet<long> applied = new HashSet<long>();

public static IntPtr Find(int pid, string className) {
    IntPtr found = IntPtr.Zero;
    EnumWindows((h, lp) => {
        uint owner; GetWindowThreadProcessId(h, out owner);
        if (owner != (uint)pid || !IsWindowVisible(h) || GetWindow(h, 4) != IntPtr.Zero) return true;   // 4 = GW_OWNER
        if (!string.IsNullOrEmpty(className)) {
            var sb = new StringBuilder(256); GetClassName(h, sb, sb.Capacity);
            if (sb.ToString() != className) return true;
        }
        found = h; return false;
    }, IntPtr.Zero);
    return found;
}
public static RECT Bounds(IntPtr h) { RECT r; GetWindowRect(h, out r); return r; }
public static RECT MonitorOf(IntPtr h) {
    var mi = new MONITORINFO(); mi.Size = Marshal.SizeOf(typeof(MONITORINFO));
    GetMonitorInfo(MonitorFromWindow(h, 2), ref mi); return mi.Monitor;   // 2 = MONITOR_DEFAULTTONEAREST
}
public static bool HasCaption(IntPtr h) { return (GetWindowLongPtr(h, GWL_STYLE).ToInt64() & WS_CAPTION) == WS_CAPTION; }
public static string Apply(IntPtr h) {
    if (h == IntPtr.Zero) return "missing";
    long style = GetWindowLongPtr(h, GWL_STYLE).ToInt64();
    if ((style & WS_CAPTION) != WS_CAPTION) return applied.Contains(h.ToInt64()) ? "already" : "fullscreen";
    RECT m = MonitorOf(h);
    SetWindowLongPtr(h, GWL_STYLE, new IntPtr(style & ~FRAME));
    SetWindowPos(h, IntPtr.Zero, m.Left, m.Top, m.Right - m.Left, m.Bottom - m.Top, 0x0020 | 0x0004 | 0x0200);   // FRAMECHANGED|NOZORDER|NOOWNERZORDER
    applied.Add(h.ToInt64());
    return "applied";
}
'@
}

function Find-CoopGameWindow([int]$ProcessId, [string]$ClassName = 'Need for Speed(TM) The Run') {
    # Sichtbares Hauptfenster genau dieser Prozess-ID (mit dieser Fensterklasse), sonst [IntPtr]::Zero.
    try { return [CoopUi.Borderless]::Find($ProcessId, $ClassName) } catch { return [IntPtr]::Zero }
}

function Set-CoopBorderlessWindow([IntPtr]$Window) {
    # applied | already | fullscreen | missing
    try { return [CoopUi.Borderless]::Apply($Window) } catch { return 'missing' }
}

function Get-CoopWindowInfo([IntPtr]$Window) {
    $b = [CoopUi.Borderless]::Bounds($Window); $m = [CoopUi.Borderless]::MonitorOf($Window)
    return [ordered]@{ Caption = [CoopUi.Borderless]::HasCaption($Window); Bounds = @($b.Left, $b.Top, $b.Right, $b.Bottom); Monitor = @($m.Left, $m.Top, $m.Right, $m.Bottom) }
}

function Start-CoopBorderlessWatch([int]$ProcessId, [int]$Seconds = 60, [string]$ClassName = 'Need for Speed(TM) The Run') {
    # Thread-Job: alle 2 s das Fenster der eigenen Spiel-PID randlos machen, bis Seconds vorbei sind oder der Prozess endet.
    # Setzt das Spiel den Rahmen zurueck (z. B. nach dem Laden), wird er erneut entfernt. Gibt die Ergebnisse aus.
    return Start-ThreadJob -ArgumentList $script:CoopBorderlessModule, $ProcessId, $Seconds, $ClassName -ScriptBlock {
        param($module, $processId, $seconds, $className)
        . $module
        $end = [datetime]::UtcNow.AddSeconds($seconds)
        while ([datetime]::UtcNow -lt $end) {
            if (-not (Get-Process -Id $processId -ErrorAction SilentlyContinue)) { break }
            $result = Set-CoopBorderlessWindow (Find-CoopGameWindow $processId $className)
            if ($result -eq 'applied') { $result }
            Start-Sleep -Seconds 2
        }
    }
}
