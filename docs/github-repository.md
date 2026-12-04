# GitHub repository and release setup

This document records the recommended GitHub metadata and the release steps
for the official repository. It is preparation material only: renaming the
repository, pushing commits and publishing a release are manual actions.

## Repository

- **Name:** `KeyMaster-Windows`
- **URL:** <https://github.com/DevUs-lab/KeyMaster-Windows>
- **Visibility:** public
- **Default branch:** `main`

The existing repository may still have the old name and remote
(`replica-of-KTOUCH`). Rename it in **Settings → General → Repository name**
before publishing a release, then update the local remote:

```powershell
git remote set-url origin https://github.com/DevUs-lab/KeyMaster-Windows.git
git remote -v
```

Do not run the push command until the repository has been renamed and the
release build has been verified.

## About section

**Description (short):**

> KeyMaster – Touch Typing Tutor: a free, open-source Windows typing tutor with 46 KTouch-compatible courses, 48 layouts, an adaptive keyboard, progress tracking, and a no-admin installer. Python + PySide6, GPL-2.0-or-later.

**Website:** the Releases page or the repository README:

```text
https://github.com/DevUs-lab/KeyMaster-Windows/releases
```

**Topics:**

```text
touch-typing
typing-tutor
typing-practice
learn-to-type
typing
keyboard
keyboard-layout
ktouch
python
pyside6
qt6
desktop-application
windows
windows-10
windows-11
education
gpl-2-0
open-source
```

GitHub accepts up to 20 topics; the list above is complete and within the
limit.

## Release checklist

1. Confirm the working tree is clean and the version is correct in
   `keymaster/__init__.py`, `installer/version_info.txt`, `installer/KeyMaster.iss`
   and `CHANGELOG.md`.
2. Run `python tests\test_functional.py`.
3. Run `powershell -ExecutionPolicy Bypass -File build_windows.ps1`.
4. Run `powershell -ExecutionPolicy Bypass -File build_installer.ps1`.
5. Install the setup on a clean Windows account and verify:
   - no UAC prompt;
   - Start Menu shortcut;
   - application launch and lesson start;
   - source archive in the installed `source` folder;
   - uninstaller and preservation of user profiles.
6. Record SHA-256 checksums for the setup and source archive:
   ```powershell
   Get-FileHash dist\installer\KeyMaster-1.0.0-Setup.exe -Algorithm SHA256
   Get-FileHash dist\KeyMaster-1.0.0-source.zip -Algorithm SHA256
   ```
7. Commit the release changes.
8. Create and push an annotated tag:
   ```powershell
   git tag -a v1.0.0 -m "KeyMaster 1.0.0"
   git push origin main
   git push origin v1.0.0
   ```
9. Create the GitHub release from tag `v1.0.0`, using
   `docs/release-notes-1.0.0.md` as the body.
10. Upload the release assets:
    - `KeyMaster-1.0.0-Setup.exe`
    - `KeyMaster-1.0.0-source.zip`
    - optional `SHA256SUMS.txt`
11. Verify the release page, download links, checksums and source link.
12. Do not claim KDE endorsement in the release text, repository description
    or social posts.

## Release assets

| Asset | Purpose |
| --- | --- |
| `KeyMaster-1.0.0-Setup.exe` | Per-user Windows installer |
| `KeyMaster-1.0.0-source.zip` | Complete corresponding source |
| `SHA256SUMS.txt` | Optional checksums for both files |

The installer also contains the source archive, so users do not need a
separate download to exercise their GPL rights.

## GitHub CLI alternative

If `gh` is installed and authenticated, the release can be created with:

```powershell
gh release create v1.0.0 `
  "dist\installer\KeyMaster-1.0.0-Setup.exe" `
  "dist\KeyMaster-1.0.0-source.zip" `
  --title "KeyMaster 1.0.0" `
  --notes-file "docs\release-notes-1.0.0.md"
```

This command publishes immediately. Only run it after the checklist above is
complete.

## Suggested social/release summary

> KeyMaster 1.0.0 is a free, open-source touch-typing tutor for Windows 10/11.
> It includes 46 KTouch-compatible courses, 48 keyboard layouts, an adaptive
> on-screen keyboard, progress charts and a per-user installer with no admin
> prompt. Source code is included and published under GPL-2.0-or-later.
> KeyMaster is independent and not affiliated with KDE.

## Privacy

KeyMaster does not include telemetry, advertising or network services. All
profiles and results stay in `%APPDATA%\KeyMaster` on the user's computer.
Links in the About dialog open the user's browser only when clicked.
