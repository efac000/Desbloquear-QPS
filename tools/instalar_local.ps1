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
    [string]$PastaBackup = "",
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

if (![IO.File]::Exists((Join-Path $pastaBin 'dontstarve_steam_x64.exe'))) {throw 'Cliente DST x64 ausente. Nao use o dedicado.'}
foreach ($path in @($PastaJogo,$pastaMods,$pastaBin,$modDestino,$dllDestino,$iniDestino)) {
    if ((Test-Path -LiteralPath $path) -and ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {throw "Destino redirecionado: $path"}
}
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

$iniEsperado = "4aafd57d7bf4eb8262b4ea00484b1c91454fb1f2294059db21b5c416e18e34bc"
if ((Get-FileHash -LiteralPath $iniOrigem -Algorithm SHA256).Hash -ne $iniEsperado) {throw "INI do pacote invalido."}
$hashPacote = (Get-FileHash -LiteralPath $dllOrigem -Algorithm SHA256).Hash
  if ($hashPacote -ne "66b39fb51d8e530a7aeadb104ae34dcafc9b54e29a2ca2a495da05e394a6677a") { throw "DLL do pacote invalida. Baixe novamente o ZIP oficial; nenhum arquivo foi alterado." }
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
    Write-Host "Nao duplica o mod nem altera arquivos gerenciados pela Steam Workshop."
} else {
    Write-Host "Mod local: $modDestino"
    Write-Host "Desative variantes antigas do HyperSmooth/Café Smooth pelo menu do DST."
}
if ($dllExistia -and !$mesmaDLL -and $hashAnterior -ne "2fb50ae2a8a16bf96b238b09de02b209cc113aef2760dfb383643950e642765e" -and $hashAnterior -ne "080AD8F4AA5A25A2DF8EDE6B4E9AF1B20CCFCDC1033B6AC4E10BA13F5A8D50B4" -and $hashAnterior -ne "9062d7198d3791958c74ae96a9bfdf4e80e1df82e40d7973cacd10308d0863dd" -and $hashAnterior -ne "64d47e0188734069535b9d0b4de70099ac7caf377ba78b8e3c58d2d3884eb5c8" -and $hashAnterior -ne "c822dfabfac32ce98076a62e532963ca15b8d1e2144033c06330aacd2fac9292" -and $hashAnterior -ne "419808f60a1054676a183da0a097a1f3f91a75481df5b3a6dd692379bbed97c3" -and $hashAnterior -ne "ac60fd192f0fc8632b9c06c1ff7d8bf1afadf00151695ce0920ee77a99f949d5" -and $hashAnterior -ne "2a8182e848a06ad4a42e474a0b10e181a94243b7cf1c5675db454547b9e0b788" -and $hashAnterior -ne "1f80416e7e624dec0d5054b2f94f8dc16ba906a01a3f0703791ce1439cc668c2" -and $hashAnterior -ne "3debcd030045fd8620788691e20a4a6f9d0fd78e7e6e4e04f6fe26404e5d8e3a" -and $hashAnterior -ne "c78d645d1a0925fb82d73dab09e9129370f0f06dc28875ea284a3c6fea587a02" -and $hashAnterior -ne "c3861a7b6e85d255655fe8f80054575f5b0e149b3452ad1342650061b68e6bc3" -and $hashAnterior -ne "bbf1fbee1ee981cb7013f35c80fd2c25b098772d239e280431d7569b93204188" -and !$PermitirOutraDLL) {
    Write-Host "Já existe uma DLL diferente no jogo: $hashAnterior" -ForegroundColor Yellow
    Write-Host "Nova DLL: $hashPacote" -ForegroundColor Yellow
    throw "Conflito de DLL. Verifique o arquivo e, somente se autorizado, use -PermitirOutraDLL."
}
if (!$Aplicar) {
    Write-Host "SIMULAÇÃO aprovada: nenhum arquivo alterado. Acrescente -Aplicar para instalar." -ForegroundColor Cyan
    exit 0
}

if ($SomenteDLL -and $mesmaDLL -and $iniExistia) {
    Write-Host "DLL verificada. INI existente preservado."
    exit 0
}
if (!$SomenteDLL -and $modExistia -and (Get-ChildItem -LiteralPath $modDestino -Recurse -Force -Attributes ReparsePoint)) {throw 'Mod com links. Revise a pasta antes de instalar.'}
$backupBase = if ([string]::IsNullOrWhiteSpace($PastaBackup)) { [Environment]::GetFolderPath("Desktop") } else { (Resolve-Path -LiteralPath $PastaBackup).Path }
$backupRoot = Join-Path $backupBase (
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

# Workshop files are Steam-managed: detect legacy script but never rewrite it.
function Warn-LegacyQpsWorkshop {
    $wsBase = Join-Path (Split-Path (Split-Path $PastaJogo -Parent) -Parent) "workshop\content\322330\3844329122"
    $wsScript = Join-Path $wsBase "modmain.lua"
    if (!(Test-Path -LiteralPath $wsScript -PathType Leaf)) { return }
    try {
        $text = [IO.File]::ReadAllText($wsScript)
        if ($text -match 'if FAST_MOD_SCAN and KnownModIndex and KnownModIndex\.LoadModInfo then') {
            Write-Warning "Mod QPS antigo detectado. Atualize o item pela Steam Workshop. O instalador nao altera o cache."
        }
    } catch {
        Write-Warning "Nao foi possivel conferir o mod da Workshop. Nenhum arquivo da Workshop foi alterado."
    }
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
    if ($SomenteDLL) { Warn-LegacyQpsWorkshop }
    if (!$mesmaDLL) {
        $stage = Join-Path $pastaBin (".qps-" + [guid]::NewGuid().ToString("N") + ".tmp")
        try {
            [IO.File]::Copy($dllOrigem,$stage,$false)
            if ((Get-FileHash -LiteralPath $stage -Algorithm SHA256).Hash -ne $hashPacote) {throw "Falha no estagio da DLL."}
            if ($dllExistia) {
                if ((Get-FileHash -LiteralPath $backupDLL -Algorithm SHA256).Hash -ne $hashAnterior -or
                    (Get-FileHash -LiteralPath $dllDestino -Algorithm SHA256).Hash -ne $hashAnterior) {throw "DLL mudou durante o backup."}
                [IO.File]::Replace($stage,$dllDestino,($stage+".old"))
            } else { [IO.File]::Move($stage,$dllDestino) }
            $dllAlterada = $true
            if ($dllExistia) { [IO.File]::Delete($stage+".old") }
        } finally { if ([IO.File]::Exists($stage)) { [IO.File]::Delete($stage) } }
    }
    if (!$iniExistia) {
        $stage = Join-Path $pastaBin (".qps-" + [guid]::NewGuid().ToString("N") + ".tmp")
        try {
            [IO.File]::Copy($iniOrigem,$stage,$false)
            if ((Get-FileHash -LiteralPath $stage -Algorithm SHA256).Hash -ne $iniEsperado) {throw "Falha no estagio do INI."}
            [IO.File]::Move($stage,$iniDestino)
            $iniAlterado = $true
        } finally { if ([IO.File]::Exists($stage)) { [IO.File]::Delete($stage) } }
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
