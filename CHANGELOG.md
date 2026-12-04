# Changelog

All notable changes to KeyMaster are documented here. The project uses
semantic versioning for public releases.

## [1.0.0] - 2026-12-03

### Added

- First public release of KeyMaster – Touch Typing Tutor for Windows 10/11.
- 46 bundled KTouch-compatible courses with more than 1,200 lessons and 48
  keyboard layouts.
- Guided training sheet with responsive practice text, blinking caret,
  automatic wrapping and scrolling, Backspace correction and error hints.
- Live elapsed-time, characters-per-minute and accuracy statistics.
- Adaptive on-screen keyboard with finger colour zones, next-key highlighting,
  modifier hints and haptic home-key markers.
- Beginner and advanced profiles, multiple profiles per installation, lesson
  unlocking and session history.
- Result screen with pass/fail requirements, progress and error charts, and
  Repeat/Next actions.
- Custom lessons, course editing and keyboard-layout editing with KTouch XML
  import/export.
- Bundled typewriter, error, success and failure sounds, with a mute option.
- Pause menu, inactivity detection, full-screen mode and remembered window
  geometry.
- Original KeyMaster application icon and About screen with developer,
  publisher, support email and a clickable GitHub source link.
- Per-user Inno Setup installer with no administrator requirement, optional
  desktop shortcut and uninstaller.
- Complete corresponding source archive included with the installer and
  published as a release asset.
- Documentation for installation, building, licensing and GitHub releases.
- GPL-2.0-or-later licensing and third-party notices preserving KTouch
  attribution.

### Changed

- Rebranded the application from the working KTouch Replica name to KeyMaster.
- Renamed the Python package from `ktouch_replica` to `keymaster`.
- User data now lives in `%APPDATA%\KeyMaster`; legacy KTouch Replica data is
  copied automatically on first launch.
- Windows application ID is now `com.devuspk.keymaster`.
- Practice text scales with screen width: approximately 18 pt at 1024 px,
  25 pt at 1366 px and 34 pt at 1920 px.
- Error markers use a sharp red-outlined chip with dark-red text and underline.

### Fixed

- Fixed a silent dead-end when a full practice line contained an uncorrected
  error.
- Ensured Return is refused while a line still contains a mistake, with a
  persistent hint explaining how to recover.
- Kept extra keystrokes from corrupting a completed but incorrect line.
- Preserved lesson text after XML round trips.
- Prevented the practice text from using `QTextLayout`.

### Security

- The application contains no telemetry, advertising or network services.
- Crash logs are written locally to `%APPDATA%\KeyMaster\keymaster-crash.log`.
