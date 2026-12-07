<#
Desbloquear QPS — instalador local seguro (Windows 64 bits).
Por padrão, apenas simula a operação. Use -Aplicar para gravar.
-SomenteDLL: ideal para quem já assinou o mod pela Steam Workshop.
-Nunca desativa outros mods nem altera as configurações pessoais.
#>
param(
    [switch]$Aplicar,
    [switch]$SomenteDLL,
    [switch]$PermitirOutraDLL,
    [string]$PastaJogo = "C:\Program Files (x86)\Steam\steamapps\common\Don't Starve Together"
)

$ErrorActionPreference = "Stop"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$pastaMods = Join-Path $PastaJogo "mods"
$pastaBin = Join-Path $PastaJogo "bin64"
$modDestino = Join-Path $pastaMods "desbloquear-qps"
$dllOrigem = Join-Path $raiz "bin64\dinput8.dll"
$iniOrigem = Join-Path $raiz "bin64\dst_fps.ini"
$dllDestino = Join-Path $pastaBin "dinput8.dll"
$iniDestino = Join-Path $pastaBin "dst_fps.ini"
$arquivosMod = @("modinfo.lua", "modmain.lua", "keybind.lua", "modicon.tex", "modicon.xml")
$pastasMod = @("shaders")

if (!(Test-Path -LiteralPath $pastaMods -PathType Container) -or
    !(Test-Path -LiteralPath $pastaBin -PathType Container)) {
    throw "Não encontrei as pastas mods e bin64. Confira -PastaJogo."
}
if (!(Test-Path -LiteralPath $dllOrigem -PathType Leaf) -or
    !(Test-Path -LiteralPath $iniOrigem -PathType Leaf)) {
    throw "Pacote incompleto: bin64/dinput8.dll ou bin64/dst_fps.ini ausente."
}
if (!$SomenteDLL) {
    foreach ($nome in $arquivosMod) {
        if (!(Test-Path -LiteralPath (Join-Path $raiz $nome) -PathType Leaf)) {
            throw "Arquivo do mod ausente: $nome"
        }
    }
    foreach ($nome in $pastasMod) {
        if (!(Test-Path -LiteralPath (Join-Path $raiz $nome) -PathType Container)) {
            throw "Pasta do mod ausente: $nome"
        }
    }
}
if (Get-Process -Name "dontstarve*" -ErrorAction SilentlyContinue) {
    throw "Feche o Don't Starve Together antes de executar o instalador."
}

$hashPacote = (Get-FileHash -LiteralPath $dllOrigem -Algorithm SHA256).Hash
  if ($hashPacote -ne "1f80416e7e624dec0d5054b2f94f8dc16ba906a01a3f0703791ce1439cc668c2") { throw "DLL do pacote invalida. Baixe novamente o ZIP oficial; nenhum arquivo foi alterado." }
$dllExistia = Test-Path -LiteralPath $dllDestino -PathType Leaf
$iniExistia = Test-Path -LiteralPath $iniDestino -PathType Leaf
$modExistia = Test-Path -LiteralPath $modDestino -PathType Container
$hashAnterior = if ($dllExistia) {
    (Get-FileHash -LiteralPath $dllDestino -Algorithm SHA256).Hash
} else { "" }
$mesmaDLL = $dllExistia -and ($hashAnterior -eq $hashPacote)

Write-Host "Desbloquear QPS — instalação Windows 64 bits"
Write-Host ("Modo: " + $(if ($SomenteDLL) { "somente complemento DLL (Workshop)" } else { "mod local e complemento DLL" }))
Write-Host "Destino do jogo: $PastaJogo"
Write-Host "DLL: $dllDestino"
Write-Host ("DLL existente coincide com a do pacote: " + $mesmaDLL)
Write-Host ("Configuração nativa existente será preservada: " + $iniExistia)
if ($SomenteDLL) {
    Write-Host "Nao duplica o mod. Pode corrigir o cache obsoleto apenas do proprio QPS na Workshop, com backup."
} else {
    Write-Host "Mod local: $modDestino"
    Write-Host "Desative variantes antigas do HyperSmooth/Café Smooth pelo menu do DST."
}
if ($dllExistia -and !$mesmaDLL -and $hashAnterior -ne "2fb50ae2a8a16bf96b238b09de02b209cc113aef2760dfb383643950e642765e" -and $hashAnterior -ne "080AD8F4AA5A25A2DF8EDE6B4E9AF1B20CCFCDC1033B6AC4E10BA13F5A8D50B4" -and $hashAnterior -ne "9062d7198d3791958c74ae96a9bfdf4e80e1df82e40d7973cacd10308d0863dd" -and $hashAnterior -ne "64d47e0188734069535b9d0b4de70099ac7caf377ba78b8e3c58d2d3884eb5c8" -and $hashAnterior -ne "c822dfabfac32ce98076a62e532963ca15b8d1e2144033c06330aacd2fac9292" -and $hashAnterior -ne "419808f60a1054676a183da0a097a1f3f91a75481df5b3a6dd692379bbed97c3" -and $hashAnterior -ne "ac60fd192f0fc8632b9c06c1ff7d8bf1afadf00151695ce0920ee77a99f949d5" -and $hashAnterior -ne "2a8182e848a06ad4a42e474a0b10e181a94243b7cf1c5675db454547b9e0b788" -and !$PermitirOutraDLL) {
    Write-Host "Já existe uma DLL diferente no jogo: $hashAnterior" -ForegroundColor Yellow
    Write-Host "Nova DLL: $hashPacote" -ForegroundColor Yellow
    throw "Conflito de DLL. Verifique o arquivo e, somente se autorizado, use -PermitirOutraDLL."
}
if (!$Aplicar) {
    Write-Host "SIMULAÇÃO aprovada: nenhum arquivo alterado. Acrescente -Aplicar para instalar." -ForegroundColor Cyan
    exit 0
}

$backupRoot = Join-Path ([Environment]::GetFolderPath("Desktop")) (
    "Desbloquear-QPS-backup-" + (Get-Date -Format "yyyyMMdd-HHmmss-fff") + "-" +
    ([guid]::NewGuid().ToString("N").Substring(0,8))
)
New-Item -ItemType Directory -Path $backupRoot -ErrorAction Stop | Out-Null
$backupDLL = Join-Path $backupRoot "dinput8-original.dll"
$backupINI = Join-Path $backupRoot "dst_fps-original.ini"
$backupMod = Join-Path $backupRoot "mod-original"
Write-Host "Backup desta instalação: $backupRoot"

# Captura o estado anterior antes de qualquer gravação.
if ($dllExistia) { Copy-Item -LiteralPath $dllDestino -Destination $backupDLL -ErrorAction Stop }
if ($iniExistia) { Copy-Item -LiteralPath $iniDestino -Destination $backupINI -ErrorAction Stop }
if (!$SomenteDLL -and $modExistia) {
    Copy-Item -LiteralPath $modDestino -Destination $backupMod -Recurse -Force -ErrorAction Stop
}
$modAlterado = $false
$dllAlterada = $false
$iniAlterado = $false

# Repair only the known cache hook of our own Workshop item.
$wsBase = Join-Path (Split-Path (Split-Path $PastaJogo -Parent) -Parent) "workshop\content\322330\3844329122"
$wsScript = Join-Path $wsBase "modmain.lua"
$wsBackup = Join-Path $backupRoot "workshop-qps-modmain-original.lua"
$wsAlterado = $false
function Repair-QpsWorkshopCache {
    if (!(Test-Path -LiteralPath $wsScript -PathType Leaf)) { return }
    $utf8 = New-Object System.Text.UTF8Encoding($false, $true)
    $original = [IO.File]::ReadAllText($wsScript,$utf8)
    $pattern = '(?ms)^if FAST_MOD_SCAN and KnownModIndex and KnownModIndex\.LoadModInfo then\r?\n.*?^end\r?\n'
    $matches = [regex]::Matches($original,$pattern)
    if ($matches.Count -eq 0) { return }
    if ($matches.Count -ne 1) { throw "QPS Workshop: unexpected cache hook; update via Steam." }
    $m = $matches[0]
    $normalized = $m.Value.Replace([string][char]13,"")
    $hasher = [Security.Cryptography.SHA256]::Create()
    try { $hash = [BitConverter]::ToString($hasher.ComputeHash($utf8.GetBytes($normalized))).Replace("-","").ToLowerInvariant() }
    finally { $hasher.Dispose() }
    if ($hash -notin @("520d49cd2f7d212f5b9a8d03cbf66dc33ca098bfc48fd216aa4ebd0d845c73c6","520d49cd2f7d212f5b9a8d03cbf66dc33ca098bfc48fd216aa4ebd0d845c73c6")) { throw "QPS Workshop: unknown cache hook; update via Steam." }
    Copy-Item -LiteralPath $wsScript -Destination $wsBackup -ErrorAction Stop
    $script:wsAlterado = $true
    $updated = $original.Substring(0,$m.Index) + "-- QPS Workshop compatibility: use the original ModIndex.LoadModInfo." + [char]10 + $original.Substring($m.Index+$m.Length)
    [IO.File]::WriteAllText($wsScript,$updated,$utf8)
    Write-Host "QPS Workshop: obsolete metadata cache disabled; backup saved."
}

try {
    if (!$SomenteDLL) {
        $modAlterado = $true
        if (Test-Path -LiteralPath $modDestino) {
            Remove-Item -LiteralPath $modDestino -Recurse -Force -ErrorAction Stop
        }
        New-Item -ItemType Directory -Path $modDestino -ErrorAction Stop | Out-Null
        foreach ($nome in $arquivosMod) {
            Copy-Item -LiteralPath (Join-Path $raiz $nome) -Destination (Join-Path $modDestino $nome) -ErrorAction Stop
        }
        foreach ($nome in $pastasMod) {
            Copy-Item -LiteralPath (Join-Path $raiz $nome) -Destination (Join-Path $modDestino $nome) -Recurse -ErrorAction Stop
        }
    }
    if ($SomenteDLL) { Repair-QpsWorkshopCache }
    if (!$mesmaDLL) {
        $dllAlterada = $true
        Copy-Item -LiteralPath $dllOrigem -Destination $dllDestino -Force -ErrorAction Stop
    }
    if (!$iniExistia) {
        $iniAlterado = $true
        Copy-Item -LiteralPath $iniOrigem -Destination $iniDestino -ErrorAction Stop
    }

    if ((Get-FileHash -LiteralPath $dllDestino -Algorithm SHA256).Hash -ne $hashPacote) {
        throw "A DLL copiada não passou na verificação SHA-256."
    }
    if (!$SomenteDLL) {
        foreach ($nome in $arquivosMod) {
            $h1 = (Get-FileHash -LiteralPath (Join-Path $raiz $nome) -Algorithm SHA256).Hash
            $h2 = (Get-FileHash -LiteralPath (Join-Path $modDestino $nome) -Algorithm SHA256).Hash
            if ($h1 -ne $h2) { throw "Falha de integridade no arquivo $nome" }
        }
        foreach ($nome in $pastasMod) {
            $fonteDir = Join-Path $raiz $nome
            foreach ($arquivo in (Get-ChildItem -LiteralPath $fonteDir -Recurse -File)) {
                $rel = $arquivo.FullName.Substring($raiz.Length + 1)
                $alvo = Join-Path $modDestino $rel
                if (!(Test-Path -LiteralPath $alvo -PathType Leaf)) { throw "Shader ausente: $rel" }
                $ha = (Get-FileHash -LiteralPath $arquivo.FullName -Algorithm SHA256).Hash
                $hb = (Get-FileHash -LiteralPath $alvo -Algorithm SHA256).Hash
                if ($ha -ne $hb) { throw "Falha de integridade do shader: $rel" }
            }
        }
    }
    Write-Host "Instalação concluída; integridade verificada." -ForegroundColor Green
    Write-Host "Backups preservados: $backupRoot"
    if ($SomenteDLL) {
        Write-Host "Abra o jogo e ative a edição da Steam Workshop."
    } else {
        Write-Host "Abra o jogo e ative Desbloquear QPS em Mods de Cliente."
    }
}
catch {
    $falha = $_
    Write-Warning ("Instalação interrompida: " + $falha.Exception.Message)
    Write-Warning "Tentando restaurar o estado anterior..."
    if ($wsAlterado) { Copy-Item -LiteralPath $wsBackup -Destination $wsScript -Force -ErrorAction Stop }
    if ($modAlterado) {
        if (Test-Path -LiteralPath $modDestino) { Remove-Item -LiteralPath $modDestino -Recurse -Force -ErrorAction SilentlyContinue }
        if ($modExistia -and (Test-Path -LiteralPath $backupMod)) {
            Copy-Item -LiteralPath $backupMod -Destination $modDestino -Recurse -Force -ErrorAction Stop
        }
    }
    if ($dllAlterada) {
        if ($dllExistia -and (Test-Path -LiteralPath $backupDLL)) {
            Copy-Item -LiteralPath $backupDLL -Destination $dllDestino -Force -ErrorAction Stop
        } elseif (Test-Path -LiteralPath $dllDestino) {
            Remove-Item -LiteralPath $dllDestino -Force -ErrorAction Stop
        }
    }
    if ($iniAlterado -and !$iniExistia -and (Test-Path -LiteralPath $iniDestino)) {
        Remove-Item -LiteralPath $iniDestino -Force -ErrorAction Stop
    }
    throw ("Instalação cancelada; backups em: " + $backupRoot + ". Erro: " + $falha.Exception.Message)
}
