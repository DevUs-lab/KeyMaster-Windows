# KeyMaster 1.0.0

**Master Your Keyboard. One Key at a Time.**

The first public release of KeyMaster, a free and open-source touch-typing
tutor for Windows 10 and 11.

## Highlights

- 46 bundled courses with more than 1,200 lessons and 48 keyboard layouts,
  compatible with the KTouch XML formats.
- Guided training sheet with a blinking caret, automatic line wrapping,
  corrections with Backspace, and live elapsed-time, CPM and accuracy cards.
- Adaptive on-screen keyboard with finger colours, next-key highlighting,
  modifier hints and home-key markers.
- Beginner and advanced profiles, lesson unlocking, result charts and full
  session history.
- Custom lessons, a course editor and a keyboard-layout editor with XML
  import/export.
- Per-user installer under `%LOCALAPPDATA%\Programs\KeyMaster`; no administrator
  rights and no UAC prompt.
- Complete corresponding source code included in the installer and published
  with the release.

## Installation

1. Download `KeyMaster-1.0.0-Setup.exe`.
2. Run the installer and follow the wizard.
3. Launch **KeyMaster** from the Start Menu.

Windows may show a SmartScreen “Unknown publisher” warning because this build
is not code-signed. Only run the installer if it came from this repository's
official Releases page.

Your data is stored in `%APPDATA%\KeyMaster`. Existing KTouch Replica profiles
are copied automatically on first launch and the old folder is left untouched.

## Source code and licence

- Source: <https://github.com/DevUs-lab/KeyMaster-Windows>
- Licence: GPL-2.0-or-later
- Installed source archive: `source\KeyMaster-1.0.0-source.zip`
- Third-party notices: `docs\THIRD-PARTY-NOTICES.md`

KeyMaster is based on the KTouch learning experience and the KTouch 25.12.0
course, layout and sound data. KTouch was originally developed by Sebastian
Gottfried and KDE contributors. KeyMaster is an independent project and is not
affiliated with or endorsed by KDE.

## Known limitations

- The installer is unsigned, so SmartScreen may warn.
- There is no automatic updater.
- The application targets 64-bit Windows 10 and 11 only.
- Some bundled courses are marked “auto-generated” in their original KTouch
  data; their titles and notices are preserved.

## Checksums

SHA-256 checksums are published with the release assets. Verify them before
installing:

```powershell
Get-FileHash .\KeyMaster-1.0.0-Setup.exe -Algorithm SHA256
Get-FileHash .\KeyMaster-1.0.0-source.zip -Algorithm SHA256
```
