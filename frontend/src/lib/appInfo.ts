// „Über KAiTix“: Version, Installationsart und Links zu GitHub (Anleitung, Änderungen,
// Fehler melden). Links öffnen im Browser; KAiTix selbst sendet nichts. Die Formulare
// liegen in .github/ISSUE_TEMPLATE/ (fehler.yml, idee.yml); deren Feld-IDs werden hier
// per URL vorausgefüllt.
import type { DesktopInfo } from '$lib/desktopApi';

export const REPO_URL = 'https://github.com/diebugger-tech/KAiTix';

export const LINKS = {
  anleitung: `${REPO_URL}#readme`,
  aenderungen: `${REPO_URL}/blob/main/CHANGELOG.md`,
  releases: `${REPO_URL}/releases`,
  datenschutz: `${REPO_URL}/blob/main/PRIVACY.md`,
  lizenz: `${REPO_URL}/blob/main/LICENSE`,
  repo: REPO_URL
} as const;

/** null = keine Desktop-App (Container oder manuelle Installation). */
export function installationText(info: DesktopInfo | null): string {
  if (!info) return 'Server-Installation (Container oder manuell)';
  return info.modus === 'paket' ? 'Desktop-App (Installer)' : 'Desktop-App aus dem Git-Checkout';
}

export function versionText(info: DesktopInfo | null): string {
  if (!info) return 'unbekannt';
  if (info.modus === 'paket') return info.version ?? 'unbekannt';
  const commit = info.commit ?? 'unbekannt';
  return info.branch ? `${commit} (${info.branch})` : commit;
}

/** Grobes Betriebssystem aus dem User-Agent, wenn das Backend keins nennt (Server-Installation). */
export function browserSystem(userAgent: string): string {
  if (/Windows/i.test(userAgent)) return 'Windows';
  if (/Mac OS X|Macintosh/i.test(userAgent)) return 'macOS';
  if (/Android/i.test(userAgent)) return 'Android';
  if (/Linux/i.test(userAgent)) return 'Linux';
  return '';
}

/** Link auf ein neues GitHub-Issue mit vorausgefülltem Formular. */
export function issueUrl(art: 'fehler' | 'idee', info: DesktopInfo | null, userAgent = ''): string {
  const felder = new URLSearchParams({ template: `${art}.yml`, version: versionText(info) });
  if (art === 'fehler') {
    felder.set('installation', installationText(info));
    felder.set('system', info?.system || browserSystem(userAgent));
  }
  return `${REPO_URL}/issues/new?${felder.toString()}`;
}
