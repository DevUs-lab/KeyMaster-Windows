# Licensing and source-code compliance

KeyMaster is distributed under the **GNU General Public License, version 2 or
later** (`GPL-2.0-or-later`). The full text is in [../COPYING](../COPYING) and
[../LICENSE](../LICENSE).

## Complete corresponding source

The complete corresponding source for every published KeyMaster build is:

1. Included in the installer under `source\KeyMaster-<version>-source.zip`.
2. Published as a separate release asset with the same version.
3. Available in the official repository:
   <https://github.com/DevUs-lab/KeyMaster-Windows>

The source archive is generated from the same working tree used to build the
application by `tools/make_source_bundle.py`. It includes the Python package,
tests, build scripts, PyInstaller spec, Inno Setup script, documentation,
licence notices, application icons and the icon generator. It excludes only
build output, caches, the upstream KTouch reference checkout and the legacy KDE
artwork that KeyMaster does not use.

Because the application is GPL-licensed, you may redistribute and modify it
under the GPL. If you distribute a modified version, you must comply with the
GPL, including providing the corresponding source and preserving copyright and
licence notices.

## KTouch attribution

KeyMaster's course, keyboard-layout and sound data come from KTouch 25.12.0:

- Upstream: <https://invent.kde.org/education/ktouch>
- Copyright: Sebastian Gottfried, KDE contributors and individual course
  authors
- Licence: GPL-2.0-or-later

The XML files are bundled without modification, and their embedded copyright
and description notices are preserved. KeyMaster is an independent
implementation; it does not compile or link the original KTouch C++ source and
is not an official KDE project.

The KTouch name and any KDE marks belong to their owners. KeyMaster does not
claim endorsement or affiliation.

## Qt and PySide6

The Windows bundle includes Qt 6.12.0, PySide6 6.12.0 and Shiboken6 6.12.0
under their tri-licence (LGPL-3.0-only, GPL-2.0-only or GPL-3.0-only). The
libraries are loaded from `_internal` and can be replaced with compatible
builds. Full LGPL-3.0 and GPL-3.0 texts are installed in the `licenses`
folder. See [../THIRD-PARTY-NOTICES.md](../THIRD-PARTY-NOTICES.md) and
[../licenses/Qt-PySide6-LGPL-notice.txt](../licenses/Qt-PySide6-LGPL-notice.txt).

## Other components

- Python 3.13 — PSF-2.0
- PyInstaller 6 — GPL-2.0-or-later with the PyInstaller exception
- Pillow 12 — MIT-CMU (build-time icon generation only)

Full texts are in the [licenses](../licenses) folder.

## Written offer

If a recipient has trouble obtaining the source from the repository or the
installer, contact the publisher at
[umairdevus@gmail.com](mailto:umairdevus@gmail.com) and request the source
archive for the exact version. The source is provided under the GPL without a
separate charge beyond the cost of distribution.
