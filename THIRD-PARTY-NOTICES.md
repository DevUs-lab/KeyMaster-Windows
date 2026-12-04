# Third-party notices

KeyMaster is Copyright © 2026 Umair Saeed / DevUsPK and is licensed under the
GNU General Public License, version 2 or later (`GPL-2.0-or-later`). The full
licence text is in [COPYING](COPYING) and [LICENSE](LICENSE).

KeyMaster is an independent application. It is not affiliated with, sponsored
by or endorsed by KDE.

This file records the third-party components and data distributed with (or
used to build) KeyMaster. Full licence texts are in the `licenses` folder and
are installed alongside the application.

## KTouch course, keyboard-layout and sound data

- **Component:** course files, keyboard-layout files and typing sounds from
  KTouch 25.12.0
- **Upstream:** <https://invent.kde.org/education/ktouch>
- **Copyright:** Sebastian Gottfried, KDE contributors and the individual
  course authors identified in each XML file
- **Licence:** GNU General Public License, version 2 or later
- **Use in KeyMaster:** bundled without modification in
  `keymaster/assets/courses`, `keymaster/assets/keyboardlayouts` and
  `keymaster/assets/sounds`

The original copyright and description notices embedded in the XML files are
preserved. Examples include the Daniel Reith notices in `ch2.xml` and
`de2.xml`, the Marc Heyvaert notice in `nl2.xml`, and the public-domain
statement in `us.colemak.xml`. A few courses do not carry a separate notice in
their description; they are distributed as part of the KTouch data set under
the KTouch project's GPL-2.0-or-later licensing.

KeyMaster's own source code and interface are an independent implementation.
The original KTouch C++ source code is not compiled into KeyMaster.

## Qt, PySide6 and Shiboken6

- **Components:** Qt 6.12.0 runtime libraries, PySide6 6.12.0, Shiboken6
  6.12.0
- **Copyright:** The Qt Company Ltd. and Qt contributors; PySide6/Shiboken6
  copyright holders
- **Licence:** LGPL-3.0-only, GPL-2.0-only or GPL-3.0-only (tri-licensed)
- **Upstream:** <https://www.qt.io/>, <https://pyside.org>

The Windows bundle contains unmodified Qt and PySide6 binaries. They are
loaded as shared libraries and may be replaced with compatible builds. The
corresponding source code for KeyMaster is included with the installer and is
also available from the project repository. Qt source code is available from
<https://code.qt.io/>.

The full LGPL-3.0 and GPL-3.0 texts are provided in `licenses/LGPL-3.0.txt`
and `licenses/GPL-3.0.txt`. The application as a whole is distributed under
GPL-2.0-or-later.

## Python

- **Component:** Python 3.13 runtime and standard library
- **Copyright:** Python Software Foundation and contributors
- **Licence:** Python Software Foundation License 2.0
- **Upstream:** <https://www.python.org/>

The full licence text is in `licenses/Python-3.13-PSF-2.0.txt`.

## PyInstaller

- **Component:** PyInstaller 6.22.3 (build tool; its bootloader is included in
  the generated executable)
- **Copyright:** PyInstaller contributors
- **Licence:** GPL-2.0-or-later with a special exception permitting
  distribution of bundled applications under other licences
- **Upstream:** <https://pyinstaller.org/>

The full licence text is in `licenses/PyInstaller-GPL-2.0-with-exception.txt`.

## Pillow

- **Component:** Pillow 12.3.0 (build-time icon generation only; not part of
  the installed application)
- **Copyright:** Pillow contributors
- **Licence:** MIT-CMU
- **Upstream:** <https://python-pillow.org/>

The full licence text is in `licenses/Pillow-MIT-CMU.txt`.

## Microsoft Visual C++ runtime

The Windows bundle may include Microsoft Visual C++ runtime DLLs supplied with
Python and Qt. These files are redistributable components and remain subject
to the Microsoft licence terms under which they were supplied. They are not
modified by KeyMaster.

## Application artwork

The KeyMaster name, logo and application icon were created for this project
and are not derived from KDE or KTouch artwork. The source tree retains two
legacy KTouch artwork files for historical reference only; KeyMaster does not
load, display or package them:

- `keymaster/assets/ktouch-logo.png`
- `keymaster/assets/ktouch.ico`

## No endorsement

KDE, KTouch and Qt are trademarks or registered trademarks of their respective
owners. Their names are used only to describe the origin of data and the
technologies used. Their use does not imply endorsement of KeyMaster.
