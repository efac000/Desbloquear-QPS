# Exercise the real resolver in isolation with a synthetic registry and two libraries.
$ErrorActionPreference='Stop'
$src=Get-Content -Raw -LiteralPath "$PSScriptRoot\..\instalar_workshop.ps1"
$functions=$src.Substring($src.IndexOf('function IsDST'),$src.IndexOf('function CanWrite')-$src.IndexOf('function IsDST'))
$root=Join-Path ([IO.Path]::GetTempPath()) ('qps-library-'+[guid]::NewGuid().ToString('N'))
$standard=Join-Path $root 'Steam'
$other=Join-Path $root 'Steam Library'
$game="steamapps\common\Don't Starve Together"
function Add-TestClient($base){
    $p=Join-Path $base $game
    $null=New-Item -ItemType Directory "$p\mods","$p\bin64" -Force
    [IO.File]::WriteAllText("$p\bin64\dontstarve_steam_x64.exe",'fake')
    return $p
}
try{
    # No real registry or drives. Constrain Test-Path to this newly created tree.
    function Get-ItemProperty { [pscustomobject]@{SteamPath=$standard;InstallPath=$standard} }
    function Get-PSDrive { return @() }
    function Test-Path($LiteralPath,$PathType){
        if(!$LiteralPath.StartsWith($root,[StringComparison]::OrdinalIgnoreCase)){return $false}
        Microsoft.PowerShell.Management\Test-Path -LiteralPath $LiteralPath -PathType $PathType
    }
    function Read-Host { throw 'unexpected prompt' }
    . ([scriptblock]::Create($functions))
    $first=Add-TestClient $standard
    if((FindDST) -ne $first){throw 'standard'}
    [IO.File]::Delete("$first\bin64\dontstarve_steam_x64.exe")
    if(IsDST $first){throw 'dedicated accepted'}
    $second=Add-TestClient $other
    [IO.File]::WriteAllText("$standard\steamapps\libraryfolders.vdf",('"path" "'+$other.Replace('\','\\')+'"'))
    if((FindDST) -ne $second){throw 'alternate'}
    Write-Output 'PASS standard, alternate VDF, missing client'
}finally{
    if([IO.Directory]::Exists($root) -and (Split-Path $root -Parent) -eq ([IO.Path]::GetTempPath()).TrimEnd('\') -and (Split-Path $root -Leaf) -match '^qps-library-[a-f0-9]{32}$'){
        Remove-Item -LiteralPath $root -Recurse -Force
    }
}
