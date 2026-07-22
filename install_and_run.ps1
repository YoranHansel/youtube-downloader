$ErrorActionPreference = 'Stop'

$repo = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $repo

function Get-PythonExecutable {
    $searchRoots = @(
        "$env:LOCALAPPDATA\Programs\Python",
        "$env:ProgramFiles\Python",
        "$env:ProgramFiles(x86)\Python"
    )

    foreach ($root in $searchRoots | Where-Object { $_ -and (Test-Path $_) }) {
        $matches = Get-ChildItem -Path $root -Filter python.exe -Recurse -ErrorAction SilentlyContinue |
            Where-Object { $_.FullName -notmatch 'WindowsApps' } |
            Sort-Object FullName -Descending

        if ($matches) {
            return $matches[0].FullName
        }
    }

    foreach ($root in $searchRoots | Where-Object { $_ -and (Test-Path $_) }) {
        $matches = Get-ChildItem -Path $root -Filter py.exe -Recurse -ErrorAction SilentlyContinue |
            Where-Object { $_.FullName -notmatch 'WindowsApps' } |
            Sort-Object FullName -Descending

        if ($matches) {
            return $matches[0].FullName
        }
    }

    if (Test-Path "$env:windir\py.exe") {
        return "$env:windir\py.exe"
    }

    return $null
}

function Get-FfmpegExecutable {
    $candidates = @(
        'ffmpeg',
        'C:\Program Files\ffmpeg\bin\ffmpeg.exe',
        'C:\Program Files\Git\usr\bin\ffmpeg.exe'
    )

    foreach ($candidate in $candidates) {
        if ($candidate -eq 'ffmpeg') {
            $resolved = Get-Command ffmpeg -ErrorAction SilentlyContinue
            if ($resolved) {
                return $resolved.Source
            }
        }
        elseif (Test-Path $candidate) {
            return $candidate
        }
    }

    $wingetInstallRoot = "$env:LOCALAPPDATA\Microsoft\WinGet\Packages"
    if (Test-Path $wingetInstallRoot) {
        $matches = Get-ChildItem -Path $wingetInstallRoot -Filter ffmpeg.exe -Recurse -ErrorAction SilentlyContinue |
            Where-Object { $_.FullName -notmatch 'WindowsApps' } |
            Sort-Object FullName -Descending

        if ($matches) {
            return $matches[0].FullName
        }
    }

    return $null
}

$pythonExe = Get-PythonExecutable

if (-not $pythonExe) {
    Write-Host 'Python não foi encontrado. Tentando instalar via winget...'
    winget install --id Python.Python.3.12 -e --source winget
    $pythonExe = Get-PythonExecutable
}

if (-not $pythonExe) {
    Write-Host 'Não foi possível localizar o Python automaticamente.'
    Write-Host 'Instale o Python 3.12 manualmente em https://www.python.org/downloads/windows/'
    Write-Host 'Marque a opção Add Python to PATH durante a instalação.'
    exit 1
}

$ffmpegExe = Get-FfmpegExecutable
if (-not $ffmpegExe) {
    Write-Host 'ffmpeg não foi encontrado. Tentando instalar via winget...'
    winget install --id Gyan.FFmpeg --source winget --accept-source-agreements --accept-package-agreements
    $ffmpegExe = Get-FfmpegExecutable
}

if ($ffmpegExe) {
    $ffmpegDir = Split-Path -Parent $ffmpegExe
    if (-not ($env:Path -split ';' | Where-Object { $_ -eq $ffmpegDir })) {
        $env:Path = "$env:Path;$ffmpegDir"
    }

    Write-Host "ffmpeg encontrado: $ffmpegExe"
}
else {
    Write-Host 'ffmpeg não foi encontrado após a tentativa de instalação. O download pode funcionar sem ele, mas a mistura de vídeo e áudio pode ficar limitada.'
}

Write-Host "Usando Python: $pythonExe"

if ((Split-Path $pythonExe -Leaf) -eq 'py.exe') {
    & $pythonExe -3 -m pip install -r requirements.txt
    & $pythonExe -3 app.py
}
else {
    & $pythonExe -m pip install -r requirements.txt
    & $pythonExe app.py
}
