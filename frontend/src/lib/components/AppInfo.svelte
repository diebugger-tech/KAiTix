<!--
  „Über KAiTix“ (ⓘ in der Kopfzeile): Version und Installationsart, Datenordner, „Nach
  Updates suchen“ (nur Desktop-App) und Links zu GitHub: Fehler melden, Idee vorschlagen,
  Änderungen, Anleitung, Datenschutz, Lizenz. Links öffnen im Browser bzw. in der
  Desktop-App im System-Browser; KAiTix sendet dabei nichts selbst.
-->
<script lang="ts">
  import { desktopInfo, type DesktopInfo } from '$lib/desktopApi';
  import { LINKS, installationText, issueUrl, versionText } from '$lib/appInfo';
  import DesktopUpdate from '$lib/components/DesktopUpdate.svelte';
  import { BookOpen, Bug, Check, Copy, ExternalLink, Info, Lightbulb, ScrollText, X } from '@lucide/svelte';

  let offen = $state(false);
  let geladen = $state(false);
  let info = $state<DesktopInfo | null>(null);
  let kopiert = $state(false);

  async function oeffnen() {
    offen = true;
    if (!geladen) {
      info = await desktopInfo();
      geladen = true;
    }
  }

  async function ordnerKopieren() {
    if (!info?.daten) return;
    try {
      await navigator.clipboard.writeText(info.daten);
      kopiert = true;
      setTimeout(() => (kopiert = false), 2000);
    } catch {
      kopiert = false; // Zwischenablage gesperrt: Pfad steht markierbar daneben
    }
  }

  // Das Fenster hängt direkt an <body>: in der Kopfzeile wäre sie (backdrop-filter) der
  // Bezugsrahmen für position: fixed, und das Fenster säße abgeschnitten oben.
  function anBody(knoten: HTMLElement) {
    document.body.appendChild(knoten);
    return { destroy: () => knoten.remove() };
  }

  function tasten(event: KeyboardEvent) {
    if (offen && event.key === 'Escape') offen = false;
  }

  const agent = typeof navigator === 'undefined' ? '' : navigator.userAgent;
  const verweis =
    'flex items-center gap-2 px-3 min-h-11 rounded-lg border border-[var(--color-border2)] text-[var(--color-text)] hover:border-[#1D9E75] hover:bg-[#1D9E75]/10 transition';
</script>

<svelte:window onkeydown={tasten} />

<button
  type="button"
  onclick={oeffnen}
  class="p-2 rounded-lg border border-[var(--color-border2)] global-search-input hover:border-[#1D9E75] hover:opacity-80 transition-all focus:outline-none"
  title="Über KAiTix: Version, Updates, Fehler melden"
  aria-label="Über KAiTix"
>
  <Info class="w-4 h-4" />
</button>

{#if offen}
  <div use:anBody class="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4" role="presentation" onclick={(e) => e.target === e.currentTarget && (offen = false)}>
    <div class="bg-[var(--color-bg2)] border border-[var(--color-border)] rounded-xl max-w-lg w-full shadow-2xl" role="dialog" aria-modal="true" aria-labelledby="app-info-titel">
      <div class="flex items-center gap-3 px-5 pt-5 pb-3">
        <h3 id="app-info-titel" class="flex-1 text-lg font-bold font-outfit text-[var(--color-text)]">Über KAiTix</h3>
        <button type="button" onclick={() => (offen = false)} aria-label="Schließen" class="min-w-11 min-h-11 flex items-center justify-center rounded-lg text-[var(--color-text3)] hover:bg-[var(--color-border)]">
          <X class="w-5 h-5" />
        </button>
      </div>

      <div class="px-5 pb-5 space-y-4 text-sm text-[var(--color-text2)]">
        <dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5">
          <dt class="text-[var(--color-text3)]">Version</dt>
          <dd class="font-mono text-[var(--color-text)]">{geladen ? versionText(info) : '…'}</dd>
          <dt class="text-[var(--color-text3)]">Installation</dt>
          <dd>{geladen ? installationText(info) : '…'}{info?.system ? ` · ${info.system}` : ''}</dd>
          {#if info?.daten}
            <dt class="text-[var(--color-text3)]">Daten</dt>
            <dd class="flex items-center gap-2 min-w-0">
              <span class="font-mono text-xs truncate select-all" title={info.daten}>{info.daten}</span>
              <button type="button" onclick={ordnerKopieren} class="shrink-0 min-w-9 min-h-9 flex items-center justify-center rounded-md hover:bg-[var(--color-border)]" title="Pfad kopieren" aria-label="Pfad des Datenordners kopieren">
                {#if kopiert}<Check class="w-4 h-4 text-emerald-400" />{:else}<Copy class="w-4 h-4" />{/if}
              </button>
            </dd>
          {/if}
        </dl>

        {#if info}
          <DesktopUpdate ansicht="knopf" />
        {/if}

        <div class="grid grid-cols-2 gap-2">
          <a href={issueUrl('fehler', info, agent)} target="_blank" rel="noopener noreferrer" class={verweis}>
            <Bug class="w-4 h-4 text-red-400" /> Fehler melden
          </a>
          <a href={issueUrl('idee', info, agent)} target="_blank" rel="noopener noreferrer" class={verweis}>
            <Lightbulb class="w-4 h-4 text-amber-400" /> Idee vorschlagen
          </a>
          <a href={LINKS.aenderungen} target="_blank" rel="noopener noreferrer" class={verweis}>
            <ScrollText class="w-4 h-4" /> Änderungen
          </a>
          <a href={LINKS.anleitung} target="_blank" rel="noopener noreferrer" class={verweis}>
            <BookOpen class="w-4 h-4" /> Anleitung
          </a>
        </div>

        <p class="text-xs text-[var(--color-text3)]">
          „Fehler melden“ öffnet ein Formular auf GitHub, Version und System sind vorausgefüllt.
          Gesendet wird erst, wenn du es dort abschickst; dafür braucht es ein GitHub-Konto.
        </p>

        <p class="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-[var(--color-text3)] border-t border-[var(--color-border)] pt-3">
          <a href={LINKS.datenschutz} target="_blank" rel="noopener noreferrer" class="hover:text-[var(--color-text)] hover:underline">Datenschutz</a>
          <a href={LINKS.lizenz} target="_blank" rel="noopener noreferrer" class="hover:text-[var(--color-text)] hover:underline">Lizenz AGPL-3.0</a>
          <a href={LINKS.repo} target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1 hover:text-[var(--color-text)] hover:underline">
            GitHub <ExternalLink class="w-3 h-3" />
          </a>
        </p>
      </div>
    </div>
  </div>
{/if}
