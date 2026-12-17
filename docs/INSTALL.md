# Installing and Verifying upterm on macOS, Windows, and Linux

This guide covers native `.dmg`, `.msi`, and `.deb` installation, SHA-256 integrity verification, operating system security prompts (Gatekeeper and SmartScreen), and code signing for both end users and release maintainers across macOS, Windows, and Linux.

---

## 1. macOS Installation (`.dmg` Step-by-Step)

`upterm` ships as a native Mach-O single-binary macOS application bundle (`upterm.app`) built with Cocoa + CoreText Retina rendering, zero third-party `.dylib` dependencies, and bundled `themes/` and `extensions/` inside `upterm.app/Contents/Resources`. Separate `.dmg` disk images are provided for Apple Silicon (`arm64`) and Intel (`x86_64`).

### 1.1 Download and Verify the `.dmg` Checksum

Download `upterm-v0.1.0-darwin-arm64.dmg` (Apple Silicon) or `upterm-v0.1.0-darwin-x86_64.dmg` (Intel) from [upterm.uplang.dev/downloads](https://upterm.uplang.dev/downloads) or [GitHub Releases](https://github.com/KennethanCeyer/upterm/releases), then verify its SHA-256 checksum against `SHA256SUMS.txt`:

```bash
shasum -a 256 upterm-v0.1.0-darwin-arm64.dmg
grep darwin-arm64.dmg SHA256SUMS.txt
```

### 1.2 Step 1 — Mount the `.dmg` Disk Image in Finder

Double-click the downloaded `.dmg` file to mount the `upterm` volume in Finder. The disk image contains `upterm.app`, an `Applications` folder shortcut, `Install upterm CLI.command`, and `README.txt`.

![Step 1: Mounted upterm .dmg volume in macOS Finder](./assets/install/macos_dmg_step1_mount.webp)

### 1.3 Step 2 — Drag `upterm.app` into `/Applications`

Drag `upterm.app` onto the `Applications` shortcut inside the mounted `.dmg` window to install `/Applications/upterm.app`. You can also copy it from the command line when automating workstation provisioning:

```bash
cp -R "/Volumes/upterm v0.1.0/upterm.app" /Applications/upterm.app
```

![Step 2: upterm.app installed in /Applications](./assets/install/macos_dmg_step2_applications.webp)

### 1.4 Step 3 — Optional CLI Install, Signature Check, and Gatekeeper

To also run `upterm` from any shell (`zsh`, `bash`, `fish`), double-click `Install upterm CLI.command` inside the `.dmg` volume. It installs the binary to `~/.local/bin/upterm`, copies themes and extensions to `~/.local/share/upterm`, and appends `~/.local/bin` to `~/.zshrc` if needed.

Verify the installed bundle signature and CLI output:

```bash
codesign --verify --deep --strict /Applications/upterm.app
which upterm && upterm --version
upterm --profiles
```

If macOS Gatekeeper warns on first launch for an ad-hoc signed pre-release build after you have verified the SHA-256 checksum, either right-click `/Applications/upterm.app` and select **Open**, or clear the quarantine extended attribute only on the verified bundle:

```bash
xattr -dr com.apple.quarantine /Applications/upterm.app
```

![Step 3: Verifying DMG checksum, code signature, and CLI install on macOS](./assets/install/macos_dmg_step3_cli_verify.webp)

### 1.5 Step 4 — Eject `.dmg` and Launch `upterm`

Eject the mounted `upterm` volume in Finder (or run `hdiutil detach "/Volumes/upterm v0.1.0"`), then launch `upterm` from Spotlight, Launchpad, or `/Applications/upterm.app`.

![Step 4: Native /Applications/upterm.app running on macOS Apple Silicon](./assets/install/macos_dmg_step4_launch.webp)

### 1.6 Uninstall on macOS

Remove the application bundle and optional CLI/data directories:

```bash
rm -rf /Applications/upterm.app ~/.local/bin/upterm ~/.local/share/upterm
# Optional: remove saved settings
rm -rf "$HOME/Library/Application Support/upterm"
```

---

## 2. Windows Installation and Security

Windows applies several security checks to downloaded native executables: Mark of the Web (`Zone.Identifier`), Defender SmartScreen reputation checks, Authenticode signature validation, User Account Control heuristics, and PowerShell script execution policies. `upterm` ships with an embedded `asInvoker` application manifest and multi-resolution PE icon so installation never requires Administrator privileges.

### 2.1 Verify Checksums Before Running

`upterm` ships as a single self-contained pure-`up` executable (`upterm.exe`) with no external DLL sidecars. Before running or unblocking a downloaded release archive, verify `upterm.exe` against `SHA256SUMS.txt` from the release page:

```powershell
Get-FileHash .\dist\windows-x64\upterm.exe -Algorithm SHA256
Get-Content .\dist\SHA256SUMS.txt
```

Confirm that the hash matches `SHA256SUMS.txt` exactly before continuing.

### 2.2 Check Authenticode Signature Status

To inspect the Authenticode signature on any binary:

```powershell
Get-AuthenticodeSignature .\dist\windows-x64\upterm.exe | Format-List Status, SignerCertificate, TimeStamperCertificate
```

- If `Status` is `Valid`, Windows recognizes the publisher certificate and timestamp.
- For locally built or pre-release unsigned binaries, `Status` is `NotSigned`. Windows Defender SmartScreen may display a prompt on first launch because files downloaded from a browser carry the `Zone.Identifier` alternate data stream (Mark of the Web).

### 2.3 Handling SmartScreen and Mark of the Web Safely

Do not disable Windows Defender globally. Once you have verified the SHA-256 hashes above, remove the download zone flag only on the verified `upterm` files:

```powershell
Unblock-File -Path .\dist\windows-x64\upterm.exe
```

If SmartScreen still prompts on an unsigned local build, select **More info** and then **Run anyway** only after matching the SHA-256 checksum.

### 2.4 User-Scoped Installation (No Administrator Required)

Run the bundled installer script to verify checksums, clear Mark of the Web on verified binaries, copy files to `%LOCALAPPDATA%\upterm`, add the directory to your user `PATH`, and create a Start Menu shortcut using the embedded icon:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install_windows.ps1
```

Using `-ExecutionPolicy Bypass` for this single command avoids changing your machine-wide PowerShell policy. To uninstall cleanly later:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install_windows.ps1 -Uninstall
```

### 2.5 Release Maintainer Code Signing (Authenticode + RFC 3161)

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

## 3. Linux Installation and Security

Linux does not use Windows Authenticode, so supply-chain trust relies on SHA-256 checksums, detached cryptographic signatures (GPG or Sigstore Cosign), strict file permissions, and user-scoped XDG installation paths that never require `sudo`.

### 3.1 Verify Checksums and Signatures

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

### 3.2 Runtime Dependencies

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

### 3.3 User-Scoped Installation (Zero Root Required)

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

### 3.4 Linux Security and Sandbox Notes

- **Executable permissions and `noexec` mounts**: Ensure `~/.local/bin` is not mounted with `noexec`. If your home directory is mounted `noexec`, pass a custom executable prefix such as `UPTERM_PREFIX=/opt/upterm ./scripts/install_linux.sh`.
- **SELinux (Fedora / RHEL / Rocky)**: `install_linux.sh` automatically runs `restorecon -RF` on the installed binary, shared library, and `.desktop` file so unconfined user transitions and icon loading work under enforcing mode.
- **Wayland and X11**: `upterm` uses native GTK3 CSD windows on both Wayland and X11. If an older compositor clips CSD shadows or drag handles, launch with `GDK_BACKEND=x11 upterm`.
- **Local LLM Agent Isolation**: When `@agent` is enabled, session memory stays strictly in volatile RAM for the lifetime of the terminal session and is cleared on pane close. Guardrail rules in `@agent config` block destructive commands (`rm -rf`, `DROP TABLE`, force flags) and optionally block outbound network tools (`curl`, `wget`).

---

## 4. Building from Source (Standalone `up v0.3.0`)

`upterm` pins `[toolchain] up = "0.3.0"` in [`upkg.toml`](../upkg.toml). Because standalone `up v0.3.0` embeds in-process LLVM 18 and LLD 18, building native `-O3` binaries on Linux, macOS, and Windows requires no external Zig or C compiler:

```bash
# 1. Install standalone up v0.3.0 (macOS / Linux)
curl -fsSL https://raw.githubusercontent.com/KennethanCeyer/up/v0.3.0/install.sh | UP_VERSION=v0.3.0 sh
up version --verbose

# 2. Clone upkit + upterm side by side and build native -O3 binary
git clone https://github.com/KennethanCeyer/upkit.git
git clone https://github.com/KennethanCeyer/upterm.git
cd upterm
up build -O3 --no-cache -o upterm src/main.up

# 3. Verify lint, >=95% test coverage, and 0-byte memory leaks (Linux)
up lint src/ tests/
up test --coverage --min-coverage 95 --no-cache tests/
UP_LEAK_STRICT=1 bash scripts/check_leaks.sh src/main.up tests/*_test.up
```

On Windows PowerShell:

```powershell
$env:UP_VERSION = "v0.3.0"
irm https://raw.githubusercontent.com/KennethanCeyer/up/v0.3.0/install.ps1 | iex
up version --verbose
up build -O3 --no-cache -o upterm.exe src/main.up
```
