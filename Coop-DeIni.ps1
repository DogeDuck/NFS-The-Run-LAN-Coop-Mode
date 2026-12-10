#requires -Version 7.0
# 10.12.2026 (v0.7.20 Stufe A, docs/superpowers/specs/2026-12-10-launcher-einstellungen-design.md 6.1):
# Toleranter Schreiber fuer die persoenliche Definitive-Edition-INI <Spiel>\Scripts\NFSTR_DefinitiveEdition.ini.
# Ein Schluessel, der genau einmal vorkommt, wird ersetzt; ein fehlender wird in seiner Sektion ergaenzt (fehlende Sektion:
# am Ende angelegt); ein doppelter bleibt unberuehrt und wird gemeldet. BOM und Zeilenenden bleiben. Wirft nie.
# Die hash-gepinnte Paketkopie addons\NFSTR_DefinitiveEdition.ini wird hier nie angefasst.

$script:CoopDeIniSections = [ordered]@{
    EnableFramerateUnlocker = 'GRAPHICS_FPS'; FPSLimit = 'GRAPHICS_FPS'
    EnableRenderTweaks = 'RENDER'; ForceFov = 'RENDER'
    ShadowmapResolution = 'WORLDRENDER'; ShadowmapViewDistance = 'WORLDRENDER'
    AnisotropicFiltering = 'TEXTURE'
    GameMode = 'GAMEPLAY'; RandomizeTimeOfDay = 'GAMEPLAY'; RunForYourLife = 'GAMEPLAY'
    DisableCheckpointTimer = 'TRACK_RULES'; DisableResetOOB = 'TRACK_RULES'; DisableWrongWayRespawn = 'TRACK_RULES'
    EnableTrafficControls = 'TRAFFIC'; TrafficDensityScale = 'TRAFFIC'; TrafficMaxDensity = 'TRAFFIC'
    DisablePlayerAssists = 'VEHICLE'; VehicleHealth = 'VEHICLE'; AiGlueScale = 'VEHICLE'
    PlayerNosRechargeScale = 'VEHICLE'; PlayerNosStrengthScale = 'VEHICLE'; PlayerDraftRateScale = 'VEHICLE'
    AlwaysShowPhotoMode = 'UI_DEBUG'
}

function Get-CoopDeIniPath([string]$GameDirectory) {
    return Join-Path (([string]$GameDirectory).Trim().Trim('"')) 'Scripts\NFSTR_DefinitiveEdition.ini'
}

function ConvertTo-CoopDeIniText($Value) {
    $invariant = [Globalization.CultureInfo]::InvariantCulture
    if ($Value -is [bool]) { return $(if ($Value) { '1' } else { '0' }) }
    if ($Value -is [double] -or $Value -is [single] -or $Value -is [decimal]) {
        $d = [double]$Value
        if ($d -eq [math]::Floor($d)) { return $d.ToString('0.0', $invariant) }
        return $d.ToString('R', $invariant)
    }
    if ($Value -is [int] -or $Value -is [long] -or $Value -is [int16] -or $Value -is [byte]) { return ([long]$Value).ToString($invariant) }
    return ([string]$Value).Trim()
}

function Read-CoopDeIniText([string]$Path) {
    $bytes = [IO.File]::ReadAllBytes($Path)
    $bom = $bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF
    $text = [Text.UTF8Encoding]::new($false).GetString($bytes, $(if ($bom) { 3 } else { 0 }), $bytes.Length - $(if ($bom) { 3 } else { 0 }))
    return [ordered]@{ Text = $text; Bom = $bom; NewLine = $(if ($text.Contains("`r`n")) { "`r`n" } else { "`n" }) }
}

function Get-CoopDeIniValues([string]$GameDirectory, [string[]]$Keys) {
    $result = [ordered]@{}
    try {
        $ini = Read-CoopDeIniText (Get-CoopDeIniPath $GameDirectory)
        foreach ($key in $Keys) {
            $found = [regex]::Matches($ini.Text, '(?m)^' + [regex]::Escape($key) + '[ \t]*=[ \t]*([^\r\n;]*)')
            if ($found.Count -eq 1) { $result[$key] = $found[0].Groups[1].Value.Trim() }
        }
    } catch {}
    return $result
}

function Set-CoopDeIniValues([string]$GameDirectory, [Collections.IDictionary]$Values) {
    $written = [Collections.Generic.List[string]]::new()
    $added = [Collections.Generic.List[string]]::new()
    $skipped = [Collections.Generic.List[string]]::new()
    $result = { param($ok, $err, $changed) [ordered]@{ Ok = [bool]$ok; Changed = [bool]$changed; Written = $written.ToArray(); Added = $added.ToArray(); Skipped = $skipped.ToArray(); Error = [string]$err } }
    $tmp = $null
    try {
        $path = Get-CoopDeIniPath $GameDirectory
        if (!(Test-Path -LiteralPath $path -PathType Leaf)) { return & $result $false ('DE INI missing / DE-INI fehlt: ' + $path) }
        $ini = Read-CoopDeIniText $path
        $text = $ini.Text; $nl = $ini.NewLine
        foreach ($key in @($Values.Keys)) {
            $name = [string]$key
            $value = ConvertTo-CoopDeIniText $Values[$key]
            $escaped = [regex]::Escape($name)
            $count = [regex]::Matches($text, '(?m)^' + $escaped + '[ \t]*=').Count
            if ($count -eq 1) {
                $text = [regex]::Replace($text, '(?m)^(' + $escaped + '[ \t]*=[ \t]*)[^\r\n;]*', { param($m) $m.Groups[1].Value + $value })
                $written.Add($name)
            } elseif ($count -gt 1) {
                $skipped.Add($name)
            } else {
                $section = $script:CoopDeIniSections[$name]
                if (!$section) { $skipped.Add($name); continue }
                $header = [regex]::Match($text, '(?m)^\[' + [regex]::Escape($section) + '\][ \t]*\r?$')   # CRLF: $ stops before \n only
                $line = $name + ' = ' + $value
                if ($header.Success) {
                    $next = [regex]::Match($text.Substring($header.Index + $header.Length), '(?m)^\[')
                    $end = if ($next.Success) { $header.Index + $header.Length + $next.Index } else { $text.Length }
                    $cut = $text.Substring(0, $end).TrimEnd().Length
                    $text = $text.Substring(0, $cut) + $nl + $line + $text.Substring($cut)
                    if ($cut -eq $text.Length - ($nl + $line).Length) { $text += $nl }
                } else {
                    if ($text.Length -and !$text.EndsWith("`n")) { $text += $nl }
                    $text += $nl + '[' + $section + ']' + $nl + $line + $nl
                }
                $added.Add($name)
            }
        }
        if ($text -ceq $ini.Text) { return & $result $true '' }
        $encoding = [Text.UTF8Encoding]::new($false)
        $body = $encoding.GetBytes($text)
        $bytes = if ($ini.Bom) { [byte[]](0xEF, 0xBB, 0xBF) + $body } else { $body }
        $tmp = $path + '.coop-tmp'
        [IO.File]::WriteAllBytes($tmp, [byte[]]$bytes)
        [IO.File]::Replace($tmp, $path, [NullString]::Value)   # $null would arrive as '' ("The path is empty")
        $tmp = $null
        if ((Read-CoopDeIniText $path).Text -cne $text) { return & $result $false ('DE INI not verified / DE-INI nicht bestaetigt: ' + $path) }
        return & $result $true '' $true
    } catch {
        return & $result $false $_.Exception.Message
    } finally {
        if ($tmp -and (Test-Path -LiteralPath $tmp)) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
    }
}
