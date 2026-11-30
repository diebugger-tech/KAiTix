// „Nach Updates suchen“ im installierten Desktop-Paket (.deb, AppImage, Windows):
// fragt beim Klick einmal GitHub nach dem neuesten Release. Nie im Hintergrund.
// Ausnahme von „Intranet-Only“, festgelegt in AGENTS.md (Abschnitt Desktop-App).
// Releases entstehen in .github/workflows/desktop.yml aus Tags desktop-vX.Y.Z.

const REPO = 'diebugger-tech/KAiTix';
export const RELEASE_API = `https://api.github.com/repos/${REPO}/releases/latest`;
export const RELEASE_SEITE = `https://github.com/${REPO}/releases/latest`;
const DOWNLOAD = `https://github.com/${REPO}/releases/latest/download`;

/** Feste Dateinamen je Release (der Workflow lädt sie zusätzlich hoch). */
export const DOWNLOADS = [
  { name: 'Windows (Installer .exe)', url: `${DOWNLOAD}/KAiTix-windows-x64-setup.exe` },
  { name: 'Linux Debian/Ubuntu (.deb)', url: `${DOWNLOAD}/KAiTix-linux-amd64.deb` },
  { name: 'Linux AppImage', url: `${DOWNLOAD}/KAiTix-linux-x86_64.AppImage` }
] as const;

export interface ReleaseStand {
  version: string;
  name: string;
  datum: string | null;
  notizen: string;
  url: string;
}

/** "desktop-v1.2.3" oder "v1.2.3" -> "1.2.3"; sonst null. */
export function versionAusTag(tag: string): string | null {
  const treffer = /^(?:desktop-)?v?(\d+\.\d+\.\d+)$/.exec(tag.trim());
  return treffer ? treffer[1] : null;
}

function teile(version: string): number[] {
  const treffer = /^(\d+)\.(\d+)\.(\d+)/.exec(version);
  return treffer ? treffer.slice(1, 4).map(Number) : [0, 0, 0];
}

/** Ist `neu` eine höhere Version als `installiert`? Unlesbare Versionen zählen als 0.0.0. */
export function istNeuer(neu: string, installiert: string): boolean {
  const a = teile(neu);
  const b = teile(installiert);
  for (let i = 0; i < 3; i++) {
    if (a[i] !== b[i]) return a[i] > b[i];
  }
  return false;
}

/** Neuestes veröffentlichtes Release (keine Entwürfe, keine Vorabversionen). */
export async function neuestesRelease(): Promise<ReleaseStand> {
  let antwort: Response;
  try {
    antwort = await fetch(RELEASE_API, { headers: { Accept: 'application/vnd.github+json' } });
  } catch {
    throw new Error('GitHub ist nicht erreichbar. Ohne Internet gibt es keine Update-Prüfung.');
  }
  if (antwort.status === 404) {
    throw new Error('Auf GitHub gibt es noch kein KAiTix-Release.');
  }
  if (!antwort.ok) {
    throw new Error(`GitHub antwortet mit Status ${antwort.status}. Später erneut versuchen.`);
  }
  const daten = (await antwort.json()) as {
    tag_name?: string;
    name?: string;
    published_at?: string | null;
    body?: string | null;
    html_url?: string;
  };
  const version = versionAusTag(daten.tag_name ?? '');
  if (!version) {
    throw new Error(`Unbekanntes Release-Format: ${daten.tag_name ?? '—'}`);
  }
  return {
    version,
    name: daten.name || `KAiTix ${version}`,
    datum: daten.published_at ?? null,
    notizen: daten.body ?? '',
    url: daten.html_url ?? RELEASE_SEITE
  };
}
