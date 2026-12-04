# KeyMaster – Touch Typing Tutor

**Master Your Keyboard. One Key at a Time.**

KeyMaster is a free, open-source touch-typing tutor for Windows 10 and 11.
It combines a calm practice sheet, an adaptive on-screen keyboard, structured
lessons and detailed progress tracking in a native desktop application built
with Python and PySide6 (Qt 6).

[![License: GPL-2.0-or-later](https://img.shields.io/badge/license-GPL--2.0--or--later-blue.svg)](https://www.gnu.org/licenses/old-licenses/gpl-2.0.html)
[![Platform: Windows 10 / 11](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D4.svg)](#windows-installation)
[![Built with PySide6](https://img.shields.io/badge/built%20with-PySide6%20%7C%20Qt%206-41CD52.svg)](https://pyside.org)

## Overview

- **46 bundled courses** with more than 1,200 lessons, plus **48 keyboard
  layouts** covering many languages and alternative layouts.
- **Guided touch-typing practice** with a blinking caret, wrapped lesson text,
  error correction and live speed/accuracy statistics.
- **Adaptive keyboard display** with finger-colour zones, next-key highlighting,
  modifier hints and home-key markers.
- **Profiles and progress** for beginners and advanced learners, with lesson
  unlocking, result history and charts.
- **Custom content** through a built-in course and keyboard-layout editor.
- **Per-user Windows installer** with no administrator prompt, plus complete
  corresponding source code included with the installed application.

KeyMaster is an independent project. It is not affiliated with, sponsored by or
endorsed by KDE.

## Screenshots

![KeyMaster home screen](docs/screenshots/01-home.png)

![KeyMaster training screen](docs/screenshots/02-training.png)

![KeyMaster training results](docs/screenshots/03-score.png)

## Windows installation

1. Open the [Releases](https://github.com/DevUs-lab/KeyMaster-Windows/releases)
   page and download the latest `KeyMaster-<version>-Setup.exe`.
2. Run the installer. It installs for the current Windows account only, under
   `%LOCALAPPDATA%\Programs\KeyMaster`, and does not require administrator
   rights.
3. Launch **KeyMaster** from the Start Menu. A desktop shortcut is optional.
4. To remove the application, use **Settings → Apps → Installed apps →
   KeyMaster → Uninstall**, or the uninstaller in the installation folder.

Windows SmartScreen may show an “Unknown publisher” warning because the
installer is not code-signed. Choose **More info → Run anyway** only if you
downloaded the file from the official Releases page above.

Your profiles and custom lessons are stored in `%APPDATA%\KeyMaster`. Existing
data from the earlier KTouch Replica name is copied automatically on first
launch; the old folder is left untouched. Uninstalling the application does not
delete your typing profiles.

See [Windows installation](docs/windows-installation.md) for more detail.

## Source code and licence

The complete source code is at:

**https://github.com/DevUs-lab/KeyMaster-Windows**

KeyMaster is licensed under the **GNU General Public License, version 2 or
later** (`GPL-2.0-or-later`). The installer includes a complete corresponding
source archive in its `source` folder, and the repository contains the same
source. You may study, modify and redistribute the program under the GPL.

KeyMaster is based on the KTouch learning experience. KTouch was originally
developed by Sebastian Gottfried and KDE contributors. KTouch course,
keyboard-layout and sound data are distributed under the GPL; their original
notices are preserved in the bundled XML files and in
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md). KTouch itself is available at
<https://invent.kde.org/education/ktouch>.

KeyMaster is **not** an official KDE application and does not claim KDE
endorsement or affiliation.

## Run from source

Requirements: Windows 10/11, Python 3.10 or newer (Python 3.13 recommended),
and the packages in `requirements.txt`.

```powershell
python -m pip install -r requirements.txt
python main.py
```

On Windows, `KeyMaster.pyw` starts the application without a console window.
A source checkout can also be started with `Launch KeyMaster.bat`, which
prefers a packaged build when one exists and falls back to Python otherwise.

## Build and package

```powershell
python -m pip install -r requirements.txt pyinstaller
powershell -ExecutionPolicy Bypass -File build_windows.ps1
```

This produces the standalone application in `dist\KeyMaster` and the complete
source archive `dist\KeyMaster-<version>-source.zip`.

To compile the per-user installer, install [Inno Setup 7](https://jrsoftware.org/isinfo.php)
(or 6) and run:

```powershell
powershell -ExecutionPolicy Bypass -File build_installer.ps1
```

The installer is written to `dist\installer\KeyMaster-<version>-Setup.exe`.
See [Building KeyMaster](docs/building.md) for the full instructions, test
commands and output layout.

## Documentation

- [Windows installation](docs/windows-installation.md)
- [Building and packaging](docs/building.md)
- [Licensing and source-code compliance](docs/licensing-and-source.md)
- [GitHub repository and release setup](docs/github-repository.md)
- [Release notes for 1.0.0](docs/release-notes-1.0.0.md)
- [Changelog](CHANGELOG.md)
- [Third-party notices](THIRD-PARTY-NOTICES.md)

## Support

- Developer: **Umair Saeed**
- Publisher: **DevUsPK**
- Email: [umairdevus@gmail.com](mailto:umairdevus@gmail.com)
- Issues: <https://github.com/DevUs-lab/KeyMaster-Windows/issues>

Please include your Windows version, KeyMaster version and the steps needed to
reproduce a problem. Crash details are written to
`%APPDATA%\KeyMaster\keymaster-crash.log`.

## License

Copyright © 2026 Umair Saeed / DevUsPK.

This program is free software: you can redistribute it and/or modify it under
the terms of the GNU General Public License as published by the Free Software
Foundation, either version 2 of the License, or (at your option) any later
version. It is distributed in the hope that it will be useful, but **without
any warranty**, without even the implied warranty of merchantability or fitness
for a particular purpose. See [COPYING](COPYING) and [LICENSE](LICENSE) for the
full licence text.
