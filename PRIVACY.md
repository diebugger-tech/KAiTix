# Privacy policy

KAiTix has no server of its own on the internet, no user accounts, no analytics, no tracking and
no ads. It does not collect personal data.

## What stays on your device

Everything you document in KAiTix - racks, devices, cables, PDUs, UPS data, runbooks, rebuild
records and the editor name you enter - is stored in a local SQLite database:

| Installation | Location |
|---|---|
| Desktop app, Windows | `%APPDATA%\kaitix\` |
| Desktop app, Linux | `~/.local/share/kaitix/` |
| Container or manual installation | `data/kaitix.db` on the computer or server you run it on |

The same folder holds database backups, the hardware catalogue, cable colour rules and the
server log. Exports (PDF, Excel, CSV) are saved where you choose or in your download folder.
Nothing is uploaded.

The desktop apps run their server on `127.0.0.1` only; other computers cannot reach it.

## Network connections

Like any web request, each connection below shows the other side your IP address and the
browser or app version. KAiTix sends no other data to these services.

| Service | When | What |
|---|---|---|
| GitHub (`api.github.com`) | installed desktop apps: only when you click "Nach Updates suchen" | reads the number of the latest release; never in the background |
| GitHub (`github.com`, `git fetch`) | Linux installation from the Git checkout: only when you click "Nach Updates suchen" or "Jetzt aktualisieren" | asks for and downloads new versions of the source code |

Links to GitHub (release page, installers, changelog, manual) open in your browser. "Fehler
melden" and "Idee vorschlagen" (ⓘ in the header) open a GitHub issue form in your browser with
the KAiTix version, the kind of installation and the operating system filled in; nothing is
sent until you submit the form on GitHub yourself, which needs a GitHub account. KAiTix never contacts the
devices it documents (no SNMP, no device APIs).

The fonts (DM Sans, IBM Plex Mono, Share Tech Mono) ship with KAiTix; nothing is loaded from
font services.

The privacy policy of GitHub applies to what it receives.

## Questions

https://github.com/diebugger-tech/KAiTix/issues
