#requires -Version 7.0
# Community Patch 1.2.0. No automatic download, extraction, writes or profile probes.
# 'base' means no characteristic markers. 'it120' requires the full known file set.
function Get-CoopItalianStatus([string]$GameDirectory,[switch]$DuringImport) {
    $ErrorActionPreference='Stop'
    # Visit each component from the root, never walking through a directory link.
    # A missing leaf (or a missing parent) is different from an inaccessible one.
    function Get-ItalianFileLength([string]$FullPath) {
        $root=[IO.Path]::GetPathRoot($FullPath)
        $current=$root
        $parts=$FullPath.Substring($root.Length).Split([IO.Path]::DirectorySeparatorChar)
        try {
            for($i=0;$i -lt $parts.Length;$i++) {
                $current=[IO.Path]::Combine($current,$parts[$i])
                $attrs=[IO.File]::GetAttributes($current)
                if($attrs -band [IO.FileAttributes]::ReparsePoint){throw 'Unsupported link'}
                if([bool]($attrs -band [IO.FileAttributes]::Directory) -ne ($i -lt $parts.Length-1)){
                    throw 'Unexpected path type'
                }
            }
            return [IO.FileInfo]::new($current).Length
        } catch [IO.DirectoryNotFoundException],[IO.FileNotFoundException] {
            return -1
        }
    }

    try {
        if(!$GameDirectory -or ![IO.Path]::IsPathFullyQualified($GameDirectory) -or
           $GameDirectory -match '(^[\\/]{2}|(?:^|[\\/])\.\.(?:$|[\\/]))' -or
           ($IsWindows -and $GameDirectory -notmatch '^[A-Za-z]:[\\/][^:]*$')){return 'incomplete'}
        $root=[IO.Path]::GetFullPath($GameDirectory)
        # A previous interrupted write may have copied none of the five markers yet.
        if(!$DuringImport -and (Get-ItalianFileLength ([IO.Path]::Combine($root,'.Italian-import.lock'))) -ge 0){
            return 'incomplete'
        }
        $prefix='Update/Patch/Data/Win32/'
        $probeNames=@('ShippingVehicles.toc','Loc/en.sb','ShippingVehicles.sb',
                      '_c4/GameConfigurations/NFSGame.sb','_c4/Blueprint/Metadata/AllVehicles_BlueprintMDB.sb')
        $sizes=@{}
        foreach($name in $probeNames) {
            $relative=$prefix+$name
            $path=[IO.Path]::GetFullPath($relative,$root)
            $length=Get-ItalianFileLength $path
            if($length -ge 0){$sizes[$relative]=$length}
        }
        if(!$sizes.Count){return 'base'}

        # Pin the canonical metadata, not the JSON formatting or list order.
        $file=[IO.Path]::Combine($PSScriptRoot,'Italian-Files.json')
        $length=Get-ItalianFileLength $file
        if($length -le 0 -or $length -gt 65536){return 'incomplete'}
        $rows=ConvertFrom-Json -InputObject ([IO.File]::ReadAllText($file)) -AsHashtable -Depth 4 -NoEnumerate
        if($rows -isnot [array] -or $rows.Count -ne 126){return 'incomplete'}
        $lines=[string[]]::new($rows.Count)
        $entries=@{}
        $i=0
        foreach($row in $rows) {
            if($row -isnot [Collections.IDictionary] -or $row.Count -ne 3 -or
               $row.path -isnot [string] -or
               $row.path -cnotmatch '\A(?:Update/Patch/|Data/Win32/Loc/)(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)?\z' -or
               $entries.ContainsKey($row.path) -or
               ($row.size -isnot [int] -and $row.size -isnot [long]) -or
               ($row.crc32 -isnot [int] -and $row.crc32 -isnot [long]) -or
               $row.size -le 0 -or $row.size -gt 128MB -or $row.crc32 -lt 0 -or $row.crc32 -gt [uint32]::MaxValue){
                return 'incomplete'
            }
            $entries[$row.path]=$row
            $lines[$i++]="$($row.path)|$($row.size)|$($row.crc32)"
        }
        [Array]::Sort($lines,[StringComparer]::Ordinal)
        $sha=[Security.Cryptography.SHA256]::Create()
        try {
            $bytes=[Text.Encoding]::UTF8.GetBytes([string]::Join([char]10,$lines))
            $digest=[BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-','')
        } finally { $sha.Dispose() }
        if($digest -cne '7DB8FE0D57339F5A685C27558775757E74944D66CCE5616FF37B2FC8445539D8'){return 'incomplete'}

        $hits=0
        foreach($name in $sizes.Keys){if($sizes[$name] -eq $entries[$name].size){$hits++}}
        if(!$hits){return 'base'}
        if($hits -ne $probeNames.Count){return 'incomplete'}

        # Defer both compilation and content reads until all lengths agree.
        foreach($row in $rows) {
            $path=[IO.Path]::GetFullPath($row.path,$root)
            if((Get-ItalianFileLength $path) -ne $row.size){return 'incomplete'}
        }
        if(!('Coop.Italian120' -as [type])){
            Add-Type -CompilerOptions '/optimize+' -TypeDefinition @'
using System;
using System.IO;
namespace Coop {
    public static class Italian120 {
        static readonly uint[] Table = Build();
        static uint[] Build() {
            var t = new uint[8 * 256];
            for (int i = 0; i < 256; i++) {
                uint c = (uint)i;
                for (int b = 0; b < 8; b++)
                    c = (c >> 1) ^ ((c & 1) == 0 ? 0u : 0xedb88320u);
                t[i] = c;
            }
            for (int i = 256; i < t.Length; i++) {
                uint c = t[i-256];
                t[i] = (c >> 8) ^ t[(byte)c];
            }
            return t;
        }

        public static bool Verify(string path, long length, uint expected, byte[] buffer) {
            uint crc = ~0u;
            using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read,
                                             FileShare.Read, 4096, FileOptions.SequentialScan)) {
                if (stream.Length != length) return false;
                int n;
                while ((n = stream.Read(buffer, 0, buffer.Length)) > 0) {
                    int i = 0;
                    if (BitConverter.IsLittleEndian) {
                        for (; i <= n-8; i += 8) {
                            uint a = crc ^ BitConverter.ToUInt32(buffer, i);
                            uint b = BitConverter.ToUInt32(buffer, i+4);
                            crc = Table[1792+(byte)a] ^ Table[1536+(byte)(a >> 8)]
                                ^ Table[1280+(byte)(a >> 16)] ^ Table[1024+(byte)(a >> 24)]
                                ^ Table[768+(byte)b] ^ Table[512+(byte)(b >> 8)]
                                ^ Table[256+(byte)(b >> 16)] ^ Table[(byte)(b >> 24)];
                        }
                    }
                    for (; i < n; i++)
                        crc = Table[(byte)(crc ^ buffer[i])] ^ (crc >> 8);
                }
                return stream.Position == length && ~crc == expected;
            }
        }
    }
}
'@
        }
        $buffer=[byte[]]::new(262144)
        foreach($row in ($rows | Sort-Object -Property size)){
            $path=[IO.Path]::GetFullPath($row.path,$root)
            if((Get-ItalianFileLength $path) -ne $row.size -or
               ![Coop.Italian120]::Verify($path,$row.size,$row.crc32,$buffer)){return 'incomplete'}
        }
        return 'it120'
    } catch { return 'incomplete' }
}
