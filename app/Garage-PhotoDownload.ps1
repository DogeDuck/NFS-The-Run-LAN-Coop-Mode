#requires -Version 7.0
# Koop-Garage: automatische Fotos (Wikipedia / Wikimedia Commons, freie Lizenzen), asynchron heruntergeladen.
# Seit 29.11.2026 eigene Datei, getrennt von den Speicherzugriffen in Garage-Core.ps1
# (SPEICHERZUGRIFFE-SCHRITT1-PS-2026-11-29.md). Braucht Get-GarageDataDirectory aus Garage-Core.ps1.
# Laedt nur Adressen aus Garage-Photos.json, die mit https://upload.wikimedia.org/ beginnen.

$script:GaragePhotos=$null
function Get-GaragePhotoInfo($Car){
    if($script:GaragePhotos -eq $null){
        $p=Join-Path $PSScriptRoot 'Garage-Photos.json'
        $script:GaragePhotos=if(Test-Path -LiteralPath $p){(Get-Content -LiteralPath $p -Raw -Encoding utf8|ConvertFrom-Json).Photos}else{[pscustomobject]@{}}
    }
    $i=$script:GaragePhotos.($Car.Id)
    if($i -and $i.Url -match '^https://upload\.wikimedia\.org/'){return $i}
    return $null
}

function Start-GaragePhotoDownload($Car,[scriptblock]$Done){
    # Asynchron (Fenster friert nicht ein). Speichert <CarId>.jpg + Credit-Datei.
    $info=Get-GaragePhotoInfo $Car; if(!$info){return $false}
    $dir=Join-Path (Get-GarageDataDirectory) 'previews'
    if(!(Test-Path -LiteralPath $dir)){[void](New-Item -ItemType Directory -Path $dir)}
    $target=Join-Path $dir ($Car.Id+'.jpg');$tmp=$target+'.part'
    $wc=New-Object Net.WebClient
    $wc.Headers.Add('User-Agent','TheRunCoopGarage/1.0 (private mod tool)')
    $credit='Foto: '+$info.Artist+' · '+$info.License+' · Wikimedia Commons ('+$info.Article+')'
    $wc.add_DownloadFileCompleted({param($s,$e)
        try{
            if(!$e.Error -and (Get-Item -LiteralPath $tmp).Length -gt 1000){
                Move-Item -LiteralPath $tmp -Destination $target -Force
                [IO.File]::WriteAllText((Join-Path $dir ($Car.Id+'.credit.txt')),$credit,[Text.UTF8Encoding]::new($false))
            }else{Remove-Item -LiteralPath $tmp -ErrorAction SilentlyContinue}
        }catch{}
        $s.Dispose();& $Done
    }.GetNewClosure())
    $wc.DownloadFileAsync([Uri]$info.Url,$tmp)
    return $true
}
