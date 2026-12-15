# Install a prebuilt upterm release binary, themes, extensions, and Start Menu shortcut on Windows.
$ErrorActionPreference = "Stop"

$Repo = if ($env:UPTERM_REPO) { $env:UPTERM_REPO } else { "KennethanCeyer/upterm" }
$InstallRoot = if ($env:UPTERM_INSTALL_DIR) { $env:UPTERM_INSTALL_DIR } else { Join-Path $env:LOCALAPPDATA "upterm" }
$BinDir = Join-Path $InstallRoot "bin"
$Version = if ($env:UPTERM_VERSION) { $env:UPTERM_VERSION } else { "latest" }

function Resolve-LatestTag {
    param([string]$RepoName)
    $release = Invoke-RestMethod -Uri "https://api.github.com/repos/$RepoName/releases/latest" -Headers @{ "User-Agent" = "upterm-installer" }
    return $release.tag_name
}

if ($Version -eq "latest") {
    $Tag = Resolve-LatestTag -RepoName $Repo
    if (-not $Tag) {
        throw "Could not resolve latest release tag for $Repo"
    }
} else {
    $Tag = if ($Version.StartsWith("v")) { $Version } else { "v$Version" }
}

$Archive = "upterm-$Tag-windows-x86_64.zip"
$BaseUrl = "https://github.com/$Repo/releases/download/$Tag"
$TmpDir = Join-Path ([System.IO.Path]::GetTempPath()) ("upterm-install-" + [System.Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $TmpDir -Force | Out-Null

try {
    $ZipPath = Join-Path $TmpDir $Archive
    $SumsPath = Join-Path $TmpDir "SHA256SUMS.txt"

    Write-Host "Downloading $Archive..." -ForegroundColor Cyan
    Invoke-WebRequest -Uri "$BaseUrl/$Archive" -OutFile $ZipPath -UseBasicParsing

    try {
        Invoke-WebRequest -Uri "$BaseUrl/SHA256SUMS.txt" -OutFile $SumsPath -UseBasicParsing
        $ExpectedLine = Get-Content $SumsPath | Where-Object { $_ -match ("\s+\*?" + [regex]::Escape($Archive) + "$") } | Select-Object -First 1
        if ($ExpectedLine) {
            $Expected = ($ExpectedLine -split "\s+")[0].ToLowerInvariant()
            $Actual = (Get-FileHash -Path $ZipPath -Algorithm SHA256).Hash.ToLowerInvariant()
            if ($Actual -ne $Expected) {
                throw "SHA-256 mismatch for $Archive (expected $Expected, got $Actual)"
            }
        }
    } catch {
        if ($_.Exception.Message -like "SHA-256 mismatch*") { throw }
    }

    $ExtractDir = Join-Path $TmpDir "extract"
    Expand-Archive -Path $ZipPath -DestinationPath $ExtractDir -Force

    $SrcBin = Join-Path $ExtractDir "bin\upterm.exe"
    if (-not (Test-Path $SrcBin)) {
        $SrcBin = Join-Path $ExtractDir "upterm.exe"
    }
    if (-not (Test-Path $SrcBin)) {
        throw "Unexpected archive layout in $Archive"
    }

    New-Item -ItemType Directory -Path $BinDir -Force | Out-Null
    $DstBin = Join-Path $BinDir "upterm.exe"
    Copy-Item -Path $SrcBin -Destination $DstBin -Force
    Unblock-File -Path $DstBin -ErrorAction SilentlyContinue

    foreach ($Extra in @("themes", "extensions", "upterm.ico")) {
        $SrcExtra = Join-Path $ExtractDir $Extra
        $DstExtra = Join-Path $InstallRoot $Extra
        if (Test-Path $SrcExtra) {
            if (Test-Path $DstExtra) {
                Remove-Item -Path $DstExtra -Recurse -Force
            }
            Copy-Item -Path $SrcExtra -Destination $DstExtra -Recurse -Force
        }
    }

    $UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if (-not $UserPath) { $UserPath = "" }
    $PathParts = $UserPath -split ";" | Where-Object { $_ -ne "" }
    if ($PathParts -notcontains $BinDir) {
        $NewPath = if ($UserPath) { "$UserPath;$BinDir" } else { $BinDir }
        [Environment]::SetEnvironmentVariable("Path", $NewPath, "User")
        $env:Path = "$env:Path;$BinDir"
        Write-Host "info added $BinDir to User PATH" -ForegroundColor Yellow
    }

    try {
        $ShortcutPath = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\upterm.lnk"
        $Wsh = New-Object -ComObject WScript.Shell
        $Sc = $Wsh.CreateShortcut($ShortcutPath)
        $Sc.TargetPath = $DstBin
        $Sc.WorkingDirectory = $env:USERPROFILE
        $Sc.IconLocation = "$DstBin,0"
        $Sc.Description = "upterm - Universal Platform Terminal"
        $Sc.Save()
    } catch {
        # Start Menu shortcut creation is best-effort in headless environments
    }

    Write-Host "ok   installed upterm $Tag -> $DstBin" -ForegroundColor Green
    Write-Host "info open a new terminal and run: upterm --version"
} finally {
    if (Test-Path $TmpDir) {
        Remove-Item -Path $TmpDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
