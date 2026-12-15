# Installing and Verifying upterm on Windows and Linux

This guide covers safe user-scoped installation, integrity verification, operating system security prompts, and code signing for both end users and release maintainers on Windows and Linux.

---

## 1. Windows Installation and Security

Windows applies several security checks to downloaded native executables: Mark of the Web (`Zone.Identifier`), Defender SmartScreen reputation checks, Authenticode signature validation, User Account Control heuristics, and PowerShell script execution policies. `upterm` ships with an embedded `asInvoker` application manifest and multi-resolution PE icon so installation never requires Administrator privileges.

### 1.1 Verify Checksums Before Running

`upterm` ships as a single self-contained pure-`up` executable (`upterm.exe`) with no external DLL sidecars. Before running or unblocking a downloaded release archive, verify `upterm.exe` against `SHA256SUMS.txt` from the release page:

```powershell
Get-FileHash .\dist\windows-x64\upterm.exe -Algorithm SHA256
Get-Content .\dist\SHA256SUMS.txt
```

Confirm that the hash matches `SHA256SUMS.txt` exactly before continuing.

### 1.2 Check Authenticode Signature Status

To inspect the Authenticode signature on any binary:

```powershell
Get-AuthenticodeSignature .\dist\windows-x64\upterm.exe | Format-List Status, SignerCertificate, TimeStamperCertificate
```

- If `Status` is `Valid`, Windows recognizes the publisher certificate and timestamp.
- For locally built or pre-release unsigned binaries, `Status` is `NotSigned`. Windows Defender SmartScreen may display a prompt on first launch because files downloaded from a browser carry the `Zone.Identifier` alternate data stream (Mark of the Web).

### 1.3 Handling SmartScreen and Mark of the Web Safely

Do not disable Windows Defender globally. Once you have verified the SHA-256 hashes above, remove the download zone flag only on the verified `upterm` files:

```powershell
Unblock-File -Path .\dist\windows-x64\upterm.exe
```

If SmartScreen still prompts on an unsigned local build, select **More info** and then **Run anyway** only after matching the SHA-256 checksum.

### 1.4 User-Scoped Installation (No Administrator Required)

Run the bundled installer script to verify checksums, clear Mark of the Web on verified binaries, copy files to `%LOCALAPPDATA%\upterm`, add the directory to your user `PATH`, and create a Start Menu shortcut using the embedded icon:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install_windows.ps1
```

Using `-ExecutionPolicy Bypass` for this single command avoids changing your machine-wide PowerShell policy. To uninstall cleanly later:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install_windows.ps1 -Uninstall
```

### 1.5 Release Maintainer Code Signing (Authenticode + RFC 3161)

Release builds should sign `upterm.exe` with SHA-256 and an RFC 3161 timestamp so signatures remain valid after certificate expiration. Use [`scripts/sign_windows.ps1`](../scripts/sign_windows.ps1) with one of three supported credential modes:

1. **Microsoft Trusted Signing (Recommended for cloud CI and immediate SmartScreen trust)**:

   ```powershell
   .\scripts\sign_windows.ps1 -DistDir .\dist\windows-x64 -TrustedSigningMetadata .\metadata.json
   ```

2. **Hardware Token / EV Certificate in Windows Certificate Store**:

   ```powershell
   .\scripts\sign_windows.ps1 -DistDir .\dist\windows-x64 -Thumbprint "<CERT_SHA1_THUMBPRINT>"
   ```

3. **PFX Certificate File**:

   ```powershell
   .\scripts\sign_windows.ps1 -DistDir .\dist\windows-x64 -PfxPath .\codesign.pfx -PfxPassword $env:PFX_PASS
   ```

The Windows build pipeline automatically embeds [`scripts/upterm.manifest`](../scripts/upterm.manifest) (`requestedExecutionLevel level="asInvoker"`, Per-Monitor-V2 DPI awareness, Windows 10/11 compatibility) and [`docs/assets/upterm.ico`](../docs/assets/upterm.ico) into `upterm.exe` before signing. Always sign **after** embedding icons and manifests, because modifying PE resources invalidates an existing Authenticode signature.

---

## 2. Linux Installation and Security

Linux does not use Windows Authenticode, so supply-chain trust relies on SHA-256 checksums, detached cryptographic signatures (GPG or Sigstore Cosign), strict file permissions, and user-scoped XDG installation paths that never require `sudo`.

### 2.1 Verify Checksums and Signatures

Verify the downloaded binaries against `SHA256SUMS.txt`:

```bash
cd dist
sha256sum --ignore-missing -c SHA256SUMS.txt
```

When a release includes detached GPG or Sigstore Cosign signatures, verify `SHA256SUMS.txt` before checking the binaries:

```bash
# GPG verification
gpg --verify SHA256SUMS.txt.asc SHA256SUMS.txt

# Sigstore Cosign keyless verification
cosign verify-blob \
  --certificate SHA256SUMS.txt.pem \
  --signature SHA256SUMS.txt.sig \
  --certificate-identity-regexp "https://github.com/KennethanCeyer/upterm/.*" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com" \
  SHA256SUMS.txt
```

### 2.2 Runtime Dependencies

`upterm` loads GTK3, Cairo, Pango, GdkPixbuf (for local image inline previews and lightbox), and JavaScriptCore dynamically at runtime with zero compile-time header coupling. Install the standard desktop libraries if they are not already present:

- **Debian / Ubuntu**:
  ```bash
  sudo apt-get update && sudo apt-get install -y libgtk-3-0 libcairo2 libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf-2.0-0 libjavascriptcoregtk-4.1-0
  ```
- **Fedora / RHEL**:
  ```bash
  sudo dnf install -y gtk3 cairo pango gdk-pixbuf2 webkit2gtk4.1
  ```
- **Arch Linux**:
  ```bash
  sudo pacman -S --needed gtk3 cairo pango gdk-pixbuf2 webkit2gtk-4.1
  ```

### 2.3 User-Scoped Installation (Zero Root Required)

Run [`scripts/install_linux.sh`](../scripts/install_linux.sh) to verify SHA-256 checksums and install into `~/.local`:

```bash
chmod +x ./scripts/install_linux.sh
./scripts/install_linux.sh
```

Installed layout:

- Binary: `~/.local/bin/upterm` (`0755`, self-contained single executable with zero native `.so` sidecar)
- Themes and extensions: `~/.local/share/upterm/{themes,extensions}`
- Application icon: `~/.local/share/icons/hicolor/256x256/apps/upterm.png` (`0644`)
- Desktop launcher: `~/.local/share/applications/upterm.desktop` (`0644`)

Because `upterm` calls GTK3, Cairo, Pango, GdkPixbuf, and JavaScriptCore directly through `up`'s `import c` ABI layer, no custom `libupkit_native.so` or `LD_LIBRARY_PATH` configuration is needed.

To uninstall cleanly:

```bash
./scripts/install_linux.sh --uninstall
```

### 2.4 Linux Security and Sandbox Notes

- **Executable permissions and `noexec` mounts**: Ensure `~/.local/bin` is not mounted with `noexec`. If your home directory is mounted `noexec`, pass a custom executable prefix such as `UPTERM_PREFIX=/opt/upterm ./scripts/install_linux.sh`.
- **SELinux (Fedora / RHEL / Rocky)**: `install_linux.sh` automatically runs `restorecon -RF` on the installed binary, shared library, and `.desktop` file so unconfined user transitions and icon loading work under enforcing mode.
- **Wayland and X11**: `upterm` uses native GTK3 CSD windows on both Wayland and X11. If an older compositor clips CSD shadows or drag handles, launch with `GDK_BACKEND=x11 upterm`.
- **Local LLM Agent Isolation**: When `@agent` is enabled, session memory stays strictly in volatile RAM for the lifetime of the terminal session and is cleared on pane close. Guardrail rules in `@agent config` block destructive commands (`rm -rf`, `DROP TABLE`, force flags) and optionally block outbound network tools (`curl`, `wget`).

---

## 3. Code signing policy

Free code signing provided by [SignPath.io](https://signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

- **Committers and reviewers**: [@KennethanCeyer](https://github.com/KennethanCeyer)
- **Approvers**: [@KennethanCeyer](https://github.com/KennethanCeyer)
- **Privacy policy**: This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it.
