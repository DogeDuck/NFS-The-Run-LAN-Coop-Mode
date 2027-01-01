#requires -Version 7.0
. (Join-Path $PSScriptRoot 'Coop-UserData.ps1')
function Get-CoopGarageProfilesPath {
 param([string]$StateDirectory=(Join-Path $env:LOCALAPPDATA 'TheRunStoryCoop'))
 return Join-Path $StateDirectory 'garage-profiles.json'
}
function Read-CoopGarageProfiles {
 param([string]$Path=(Get-CoopGarageProfilesPath))
 $data=Read-CoopJsonObject $Path 131072
 if(!$data.psbase.Count){$data=[ordered]@{Schema=1;Favorites=@();Presets=[ordered]@{}}}
 if($data.Schema -ne 1 -or $data.Presets -isnot [System.Collections.IDictionary] -or @($data.Favorites).Count -gt 512 -or $data.Presets.psbase.Count -gt 32){throw 'Die Garagenprofile sind ungültig. Die Datei bleibt erhalten.'}
 foreach($id in @($data.Favorites)){if($id -isnot [string] -or $id -notmatch '^[A-Za-z0-9_-]{1,96}$'){throw 'Ein Favorit ist ungültig.'}}
 return $data
}
function Resolve-CoopGarageSelection {
 param([Parameter(Mandatory)]$Catalog,[Parameter(Mandatory)]$Selection)
 $id=[string]$Selection.CarId;$pack=[string]$Selection.Pack;$n=0
 if(![int]::TryParse([string]$Selection.N,[ref]$n)){throw 'Das Auto ist im Katalog nicht verfügbar.'}
 $cars=@($Catalog.Cars|Where-Object Id -CEQ $id)
 if($cars.Count -ne 1){throw 'Das Auto ist im Katalog nicht verfügbar.'}
 if($cars[0].ItalianLocked){throw 'Italian Pack 1.2.0 bei allen Spielern erforderlich.'}
 $packs=@($cars[0].Packs|Where-Object Pack -CEQ $pack)
 if($packs.Count -ne 1){throw 'Dieses Paket ist nicht verfügbar.'}
 $variants=@($packs[0].Variants|Where-Object N -EQ $n)
 if($variants.Count -ne 1){throw 'Diese Lackvariante ist nicht verfügbar.'}
 return [pscustomobject]@{Car=$cars[0];Pack=$packs[0];Variant=$variants[0]}
}
function Set-CoopGarageFavorite {
 param([Parameter(Mandatory)][string]$CarId,[bool]$Enabled,[string]$Path=(Get-CoopGarageProfilesPath))
 if($CarId -notmatch '^[A-Za-z0-9_-]{1,96}$'){throw 'Die Fahrzeugkennung ist ungültig.'}
 $data=Read-CoopGarageProfiles $Path
 $ids=@($data.Favorites|Where-Object {$_ -cne $CarId})
 if($Enabled){$ids+= $CarId}
 if($ids.Count -gt 512){throw 'Zu viele Favoriten.'}
 $data.Favorites=$ids;Write-CoopJsonObjectAtomic $Path $data
}

function Find-CoopGaragePreset {
    param([Parameter(Mandatory)]$Profiles,[AllowEmptyString()][string]$Name)
    $clean=$Name.Trim().Normalize()
    if(!$clean -or $clean.Length -gt 48 -or $Name -match '[\x00-\x1F\x7F]'){
        throw 'Gib einen Namen mit 1 bis 48 Zeichen ein.'
    }
    # ConvertFrom-Json -AsHashtable keeps case distinctions. Use the actual
    # stored spelling, including for keys such as "Keys" or "Count".
    $matchesByName=@(foreach($key in $Profiles.Presets.psbase.Keys){
        if([string]::Equals($key.Trim().Normalize(),$clean,[StringComparison]::OrdinalIgnoreCase)){$key}
    })
    if(!$matchesByName.Count){
        return [pscustomobject]@{Name=$clean;Exists=$false;Value=$null}
    }
    if($matchesByName.Count -eq 1){$stored=$matchesByName[0]}
    else{
        # Keep older, case-only duplicates accessible by their exact names.
        $stored=@($matchesByName|Where-Object{[string]::Equals($_,$Name,[StringComparison]::Ordinal)})[0]
        if(!$stored){throw 'Mehrere Sets passen. Wähle den genauen Namen aus der Liste.'}
    }
    return [pscustomobject]@{Name=$stored;Exists=$true;Value=$Profiles.Presets[$stored]}
}

function Assert-CoopGaragePresetUnchanged($Entry,$Expected){
    if($null -eq $Expected -or $Entry.Exists -ne $Expected.Exists -or
       ![string]::Equals($Entry.Name,$Expected.Name,[StringComparison]::Ordinal) -or
       ($Entry.Exists -and ((ConvertTo-Json -InputObject $Entry.Value -Depth 24 -Compress) -cne
                           (ConvertTo-Json -InputObject $Expected.Value -Depth 24 -Compress)))){
        throw 'Das Set wurde inzwischen geändert. Prüfe die Auswahl erneut.'
    }
}

function Save-CoopGaragePreset {
    param([AllowEmptyString()][string]$Name,[Parameter(Mandatory)]$Selection,
          [Parameter(Mandatory)]$Catalog,[string]$Path=(Get-CoopGarageProfilesPath),$Expected)
    [void](Resolve-CoopGarageSelection $Catalog $Selection)
    $data=Read-CoopGarageProfiles $Path
    $entry=Find-CoopGaragePreset $data $Name
    if($entry.Exists -or $PSBoundParameters.ContainsKey('Expected')){
        Assert-CoopGaragePresetUnchanged $entry $Expected
    }
    if(!$entry.Exists -and $data.Presets.psbase.Count -ge 32){
        throw 'Du kannst bis zu 32 Sets speichern.'
    }
    $record=if($entry.Value -is [Collections.IDictionary]){$entry.Value}else{[ordered]@{}}
    $record['CarId']=[string]$Selection.CarId
    $record['Pack']=[string]$Selection.Pack
    $record['N']=[int]$Selection.N
    $data.Presets[$entry.Name]=$record
    Write-CoopJsonObjectAtomic $Path $data
}

function Remove-CoopGaragePreset {
    param([AllowEmptyString()][string]$Name,[string]$Path=(Get-CoopGarageProfilesPath),$Expected)
    $data=Read-CoopGarageProfiles $Path
    $entry=Find-CoopGaragePreset $data $Name
    if(!$entry.Exists){throw 'Fahrzeugset nicht gefunden.'}
    if($PSBoundParameters.ContainsKey('Expected')){Assert-CoopGaragePresetUnchanged $entry $Expected}
    [void]$data.Presets.Remove($entry.Name)
    Write-CoopJsonObjectAtomic $Path $data
}

function ConvertTo-CoopGarageSearch([string]$Text){
    $plain=$Text.Normalize([Text.NormalizationForm]::FormD).ToLowerInvariant().Replace('ß','ss')
    return [regex]::Replace($plain,'\p{Mn}','')
}
function Get-CoopGarageSearchWords([string]$Query){
    (ConvertTo-CoopGarageSearch $Query.Trim()) -split '\s+'|Where-Object{$_}
}
function Test-CoopGarageSearch($Car,[string[]]$Words){
    if(!$Words.Count){return $true}
    $name=ConvertTo-CoopGarageSearch $Car.Name
    foreach($word in $Words){
        # Literal words, no wildcard or regular-expression interpretation.
        if($name.Contains($word)){continue}
        $compact=$word.Replace('-','')
        if(!$compact -or !$name.Replace('-','').Contains($compact)){return $false}
    }
    return $true
}
