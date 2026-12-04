# Windows installation

## Supported systems

- Windows 10 (64-bit)
- Windows 11 (64-bit)

KeyMaster installs for the current Windows account. Administrator rights are
not required.

## Install

1. Download `KeyMaster-<version>-Setup.exe` from the official Releases page:
   <https://github.com/DevUs-lab/KeyMaster-Windows/releases>
2. Run the downloaded installer.
3. Follow the wizard. A desktop shortcut is optional; a Start Menu shortcut is
   always created.
4. Launch **KeyMaster** from the Start Menu.

The default installation directory is:

```text
%LOCALAPPDATA%\Programs\KeyMaster
```

No files are written to `Program Files` and no machine-wide settings are
changed.

## SmartScreen and code signing

The installer is not currently Authenticode-signed, so Windows SmartScreen may
display an “Unknown publisher” warning. Verify that the file came from the
official Releases page, then choose **More info → Run anyway**.

A future release may be code-signed; the SmartScreen reputation warning should
disappear once a trusted certificate is used and the download builds
reputation.

## Installed files

The application folder contains:

```text
KeyMaster.exe
_internal\              Qt and Python runtime files
docs\                   README, notices, changelog and documentation
licenses\               Full third-party licence texts
source\                 Complete corresponding source archive
unins000.exe            Uninstaller
```

The source archive is also published as a separate release asset so it can be
inspected before installing.

## Your data

Profiles, custom lessons, custom layouts, settings and history are stored in:

```text
%APPDATA%\KeyMaster
```

Crash details are appended to:

```text
%APPDATA%\KeyMaster\keymaster-crash.log
```

If an older KTouch Replica data directory exists at
`%APPDATA%\KTouchReplica`, KeyMaster copies it to the new location on first
launch. The old directory is left untouched. Uninstalling KeyMaster does not
remove either data directory, so your profiles are preserved.

## Uninstall

Use either method:

- **Settings → Apps → Installed apps → KeyMaster → Uninstall**
- Run `unins000.exe` from `%LOCALAPPDATA%\Programs\KeyMaster`

The uninstaller removes the application files, Start Menu shortcut and optional
desktop shortcut. It does not remove your profiles or custom lessons.

## Silent installation (advanced)

The installer is a standard Inno Setup package. For unattended deployment on
a test machine:

```powershell
$setup = "KeyMaster-1.0.0-Setup.exe"
Start-Process $setup -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART" -Wait
```

To omit the optional desktop shortcut:

```powershell
Start-Process $setup -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/MERGETASKS=!desktopicon" -Wait
```

Silent uninstall:

```powershell
& "$env:LOCALAPPDATA\Programs\KeyMaster\unins000.exe" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART
```

## Troubleshooting

- **The app does not start:** check `%APPDATA%\KeyMaster\keymaster-crash.log`
  and make sure the complete application folder was copied, not just the EXE.
- **Missing courses or layouts:** reinstall KeyMaster; the bundled data lives
  in `_internal\keymaster\assets`.
- **SmartScreen blocks the installer:** confirm the download source and use
  **More info → Run anyway**.
- **Antivirus warns about PyInstaller applications:** KeyMaster is built with
  PyInstaller, which some heuristic scanners flag. The full source and build
  scripts are included so the binary can be reproduced locally.
