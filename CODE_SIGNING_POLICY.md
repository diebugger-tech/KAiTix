# Code signing policy

Free code signing provided by [SignPath.io](https://about.signpath.io), certificate by
[SignPath Foundation](https://signpath.org)

**Status:** the application to the SignPath Foundation has not been submitted yet. Until it is
accepted, the Windows downloads are not signed (Windows warns on the first start, see
[`desktop/tauri/README.md`](desktop/tauri/README.md)).

## What is signed

Only KAiTix's own Windows files of a desktop release:

- the program `kaitix.exe` (the app window, built with Tauri from `desktop/tauri`)
- the local server `kaitix-server.exe` (built with PyInstaller from `desktop/kaitix_server.py`
  and the `app/` directory of this repository)
- the installer `KAiTix-windows-x64-setup.exe`

They are built from this public repository by the GitHub Actions workflow
[`.github/workflows/desktop.yml`](.github/workflows/desktop.yml), started by a version tag
`desktop-vX.Y.Z`; nothing built on a personal computer is signed. Files of other projects that
ship inside the installer (the Python runtime, libraries, WebView2) are never signed with this
certificate. Every signing request is approved by hand by an approver.

## Team roles

- Committers and reviewers: the repository owner [diebugger-tech](https://github.com/diebugger-tech)
  and the collaborators of [diebugger-tech/KAiTix](https://github.com/diebugger-tech/KAiTix)
- Approvers: the repository owner [diebugger-tech](https://github.com/diebugger-tech)

Changes by people outside the team (pull requests) are reviewed by a committer before they are
merged; changes to build scripts, the PyInstaller spec and CI configuration get particular
attention. All team members use multi-factor authentication for GitHub and SignPath.

## Privacy

What KAiTix sends over the network, and to whom: [Privacy policy](PRIVACY.md).

## Installation and removal

The Windows installer installs KAiTix for the current user only and changes no system settings.
At the end it offers to create a desktop shortcut. KAiTix is removed under Windows Settings →
Apps → Installed apps → KAiTix → Uninstall. The database, backups and the log stay in the user's
profile folder (`%APPDATA%\kaitix`) and can be deleted by hand.

## Reporting a problem

Please open an issue: https://github.com/diebugger-tech/KAiTix/issues
