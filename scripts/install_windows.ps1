#Requires -Version 5.1
<#
.SYNOPSIS
    User-scoped installer for upterm on Windows (no Administrator privileges required).
.DESCRIPTION
    Verifies SHA-256 checksums when SHA256SUMS.txt is present, reports Authenticode signature status,
    clears Mark-of-the-Web (Zone.Identifier) after verification, installs to %LOCALAPPDATA%\upterm,
    updates the user PATH, and registers a Start Menu shortcut with the embedded icon.
#>
param(
    [string]$SourceDir = ".\dist\windows-x64",
    [string]$InstallDir = "$env:LOCALAPPDATA\upterm",
    [string]$ChecksumsFile = ".\dist\SHA256SUMS.txt",
    [switch]$Uninstall
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ShortcutPath = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\upterm.lnk"

if ($Uninstall) {
    if (Test-Path $ShortcutPath) { Remove-Item -Force $ShortcutPath }
    if (Test-Path $InstallDir) { Remove-Item -Recurse -Force $InstallDir }
    $UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if ($UserPath) {
        $Cleaned = ($UserPath.Split(';') | Where-Object { $_ -and $_ -ne $InstallDir }) -join ';'
        [Environment]::SetEnvironmentVariable("Path", $Cleaned, "User")
    }
    Write-Host "Uninstalled upterm from $InstallDir"
    exit 0
}

$ExeSrc = Join-Path $SourceDir "upterm.exe"
$DllSrc = Join-Path $SourceDir "upkit_native.dll"
if (-not (Test-Path $ExeSrc) -or -not (Test-Path $DllSrc)) {
    throw "Required files not found in $SourceDir (expected upterm.exe and upkit_native.dll)."
}

# 1. Verify SHA-256 checksums when SHA256SUMS.txt is available
if (Test-Path $ChecksumsFile) {
    Write-Host "Verifying SHA-256 checksums against $ChecksumsFile ..."
    $Lines = Get-Content $ChecksumsFile
    foreach ($Pair in @(@("windows-x64/upterm.exe", $ExeSrc), @("windows-x64/upkit_native.dll", $DllSrc))) {
        $Rel = $Pair[0]
        $Full = $Pair[1]
        $Match = $Lines | Where-Object { $_ -match ([regex]::Escape($Rel) + "$") } | Select-Object -First 1
        if ($Match) {
            $Expected = ($Match -split '\s+')[0].ToLowerInvariant()
            $Actual = (Get-FileHash -Path $Full -Algorithm SHA256).Hash.ToLowerInvariant()
            if ($Actual -ne $Expected) {
                throw "SHA-256 mismatch for $Rel! Expected $Expected, got $Actual."
            }
            Write-Host "  OK  $Rel ($Actual)"
        }
    }
}

# 2. Check Authenticode signature status
$Sig = Get-AuthenticodeSignature -FilePath $ExeSrc
Write-Host ("Authenticode status: {0}" -f $Sig.Status)
if ($Sig.Status -ne "Valid") {
    Write-Warning "Binary is not signed with a trusted Authenticode certificate (SmartScreen may prompt on first run)."
}

# 3. Copy into user-local directory and unblock verified files (Mark of the Web)
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
Copy-Item -Force $ExeSrc (Join-Path $InstallDir "upterm.exe")
Copy-Item -Force $DllSrc (Join-Path $InstallDir "upkit_native.dll")
foreach ($Extra in @("upterm.ico", "themes", "extensions")) {
    $SrcExtra = Join-Path $SourceDir $Extra
    if (Test-Path $SrcExtra) {
        Copy-Item -Recurse -Force $SrcExtra (Join-Path $InstallDir $Extra)
    }
}
Get-ChildItem -Path $InstallDir -File | ForEach-Object {
    Unblock-File -Path $_.FullName -ErrorAction SilentlyContinue
}

# 4. Add to User PATH (idempotent, no admin required)
$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
if (-not $UserPath) { $UserPath = "" }
$Parts = $UserPath.Split(';') | Where-Object { $_ -ne "" }
if ($Parts -notcontains $InstallDir) {
    $NewPath = ($Parts + $InstallDir) -join ';'
    [Environment]::SetEnvironmentVariable("Path", $NewPath, "User")
    Write-Host "Added $InstallDir to User PATH (open a new shell to pick it up)."
}

# 5. Create Start Menu shortcut with embedded app icon
$Wsh = New-Object -ComObject WScript.Shell
$Sc = $Wsh.CreateShortcut($ShortcutPath)
$Sc.TargetPath = Join-Path $InstallDir "upterm.exe"
$Sc.WorkingDirectory = $env:USERPROFILE
$Sc.IconLocation = (Join-Path $InstallDir "upterm.exe") + ",0"
$Sc.Description = "upterm - Universal Platform Terminal"
$Sc.Save()

Write-Host "Installed upterm cleanly to $InstallDir"
