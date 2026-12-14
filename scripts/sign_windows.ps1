#Requires -Version 5.1
<#
.SYNOPSIS
    Signs upterm.exe and upkit_native.dll with Authenticode SHA-256 + RFC 3161 timestamping.
.DESCRIPTION
    Supports three signing modes for Windows SmartScreen compliance:
      1. Windows Certificate Store thumbprint (-Thumbprint, ideal for EV USB tokens / HSM)
      2. PFX file (-PfxPath and -PfxPassword, for OV/EV code-signing certificates)
      3. Microsoft Trusted Signing (-TrustedSigningMetadata metadata.json)
.EXAMPLE
    .\scripts\sign_windows.ps1 -DistDir .\dist\windows-x64 -Thumbprint "0123456789ABCDEF..."
.EXAMPLE
    .\scripts\sign_windows.ps1 -DistDir .\dist\windows-x64 -PfxPath .\codesign.pfx -PfxPassword $env:PFX_PASS
#>
param(
    [string]$DistDir = ".\dist\windows-x64",
    [string]$Thumbprint = "",
    [string]$PfxPath = "",
    [string]$PfxPassword = "",
    [string]$TrustedSigningMetadata = "",
    [string]$TimestampUrl = "http://timestamp.digicert.com"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Targets = @(
    (Join-Path $DistDir "upterm.exe"),
    (Join-Path $DistDir "upkit_native.dll")
)

foreach ($t in $Targets) {
    if (-not (Test-Path $t)) {
        throw "Target binary not found: $t"
    }
}

$SignTool = Get-Command signtool.exe -ErrorAction SilentlyContinue
if (-not $SignTool) {
    $KitsRoot = "${env:ProgramFiles(x86)}\Windows Kits\10\bin"
    if (Test-Path $KitsRoot) {
        $Found = Get-ChildItem -Path $KitsRoot -Recurse -Filter signtool.exe -ErrorAction SilentlyContinue |
            Where-Object { $_.FullName -match "\\x64\\" } |
            Sort-Object FullName -Descending |
            Select-Object -First 1
        if ($Found) { $SignTool = $Found }
    }
}
if (-not $SignTool) {
    throw "signtool.exe not found. Install the Windows 10/11 SDK Signing Tools."
}
$SignToolPath = if ($SignTool.Source) { $SignTool.Source } else { $SignTool.FullName }

foreach ($t in $Targets) {
    Write-Host "Signing $t ..."
    if ($TrustedSigningMetadata -ne "") {
        $Dlib = Get-ChildItem -Path "$env:USERPROFILE\.nuget\packages\microsoft.trusted.signing.client" -Recurse -Filter "Azure.CodeSigning.Dlib.dll" -ErrorAction SilentlyContinue |
            Where-Object { $_.FullName -match "x64" } | Select-Object -First 1
        if (-not $Dlib) {
            throw "Azure.CodeSigning.Dlib.dll not found. Install Microsoft.Trusted.Signing.Client NuGet package."
        }
        & $SignToolPath sign /v /fd SHA256 /tr "http://timestamp.acs.microsoft.com" /td SHA256 /dlib $Dlib.FullName /dmdf $TrustedSigningMetadata $t
    } elseif ($Thumbprint -ne "") {
        & $SignToolPath sign /v /sha1 $Thumbprint /fd SHA256 /tr $TimestampUrl /td SHA256 /d "upterm" $t
    } elseif ($PfxPath -ne "") {
        & $SignToolPath sign /v /f $PfxPath /p $PfxPassword /fd SHA256 /tr $TimestampUrl /td SHA256 /d "upterm" $t
    } else {
        throw "Specify -Thumbprint, -PfxPath, or -TrustedSigningMetadata."
    }
    if ($LASTEXITCODE -ne 0) {
        throw "signtool failed for $t (exit $LASTEXITCODE)"
    }

    $sig = Get-AuthenticodeSignature -FilePath $t
    Write-Host ("  Status: {0} | Signer: {1} | Timestamp: {2}" -f $sig.Status, $sig.SignerCertificate.Subject, $sig.TimeStamperCertificate.Subject)
    if ($sig.Status -ne "Valid") {
        throw "Signature verification failed for $t ($($sig.Status))"
    }
}

Write-Host "All Windows binaries signed and verified."
