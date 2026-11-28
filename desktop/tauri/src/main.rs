//! KAiTix-Desktop-App (Linux, Windows): startet den gepackten KAiTix-Server und öffnet
//! ein Fenster darauf. Muster: GoTV desktop/tauri.
//!
//! - Der Server ist ein PyInstaller-Ordner (desktop/pakete), als Ressource im Paket.
//!   Er lauscht nur auf 127.0.0.1:8790 (KAITIX_DESKTOP_PORT ändert den Port).
//! - Daten: Linux ~/.local/share/kaitix, Windows %APPDATA%\kaitix. Log: server.log dort.
//! - Die App öffnet nur ihren eigenen Server: sie gibt ihm bei jedem Start eine neue
//!   Kennung mit und prüft sie in GET /api/v1/desktop/info. Ist der Port belegt,
//!   startet sie nicht (kein fremder Dienst im KAiTix-Fenster).
//! - http(s)-Links nach außen und neue Fenster öffnen im System-Browser, andere
//!   Schemata gar nicht. Downloads nur von KAiTix selbst; sie landen im Download-Ordner,
//!   Export-Dateitypen (PDF, Excel, CSV …) werden danach geöffnet.
//! - Beim Beenden der App endet auch der Server.
//! - Linux: beim ersten Start einmal eine Verknüpfung auf den Schreibtisch (Windows: das
//!   Häkchen „Desktop-Verknüpfung“ im Installer). Gelöscht bleibt gelöscht.

// Kein Konsolenfenster unter Windows im Release-Build.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::collections::hash_map::RandomState;
use std::fs::{self, File, OpenOptions};
use std::hash::{BuildHasher, Hasher};
use std::io::{Read, Write};
use std::net::{SocketAddr, TcpStream};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::thread;
use std::time::{Duration, Instant};

use tauri::webview::{DownloadEvent, NewWindowResponse};
use tauri::{AppHandle, Manager, RunEvent, Url, WebviewUrl, WebviewWindow, WebviewWindowBuilder};

const STANDARD_PORT: u16 = 8790;
/// Erster Start mit Demo-Daten braucht am längsten.
const START_WARTEN: Duration = Duration::from_secs(120);
const PRUEF_TAKT: Duration = Duration::from_millis(500);
/// Downloads mit diesen Endungen öffnet die App nach dem Speichern (Exporte von KAiTix).
const OEFFNEN_ENDUNGEN: [&str; 9] = [
    "pdf", "csv", "xlsx", "ods", "md", "txt", "json", "svg", "png",
];

/// Der Server, den diese App gestartet hat (None: noch nicht gestartet).
struct Server(Mutex<Option<Child>>);

fn main() {
    let app = tauri::Builder::default()
        .manage(Server(Mutex::new(None)))
        .setup(|app| {
            let port = port();
            let basis: Url = format!("http://127.0.0.1:{port}/").parse()?;
            let fenster = fenster_bauen(app.handle(), basis.clone())?;
            #[cfg(target_os = "linux")]
            if let Ok(daten) = daten_ordner(app.handle()) {
                desktop_verknuepfung(app.handle(), &daten);
            }
            // Starten im Haupt-Thread: unter Linux endet der Server mit dem Thread, der
            // ihn gestartet hat (PR_SET_PDEATHSIG), also mit der App. Warten im Hintergrund.
            let instanz = kennung();
            let gestartet = starten(app.handle(), port, &instanz);
            let handle = app.handle().clone();
            thread::spawn(move || {
                match gestartet.and_then(|log| warten(&handle, port, &log, &instanz)) {
                    Ok(()) => {
                        if let Err(err) = fenster.navigate(basis) {
                            eprintln!("KAiTix: Fenster lädt nicht: {err}");
                        }
                    }
                    Err(meldung) => fehler_zeigen(&fenster, &meldung),
                }
            });
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("KAiTix konnte nicht starten");

    app.run(|handle, event| {
        if let RunEvent::Exit = event {
            beenden(handle);
        }
    });
}

fn port() -> u16 {
    std::env::var("KAITIX_DESKTOP_PORT")
        .ok()
        .and_then(|wert| wert.parse().ok())
        .unwrap_or(STANDARD_PORT)
}

/// Hauptfenster: zeigt erst die Startseite (static/index.html), dann KAiTix.
fn fenster_bauen(handle: &AppHandle, basis: Url) -> tauri::Result<WebviewWindow> {
    let navigation_basis = basis.clone();
    let download_basis = basis.clone();
    WebviewWindowBuilder::new(handle, "main", WebviewUrl::App("index.html".into()))
        .title("KAiTix")
        .inner_size(1440.0, 900.0)
        .min_inner_size(800.0, 500.0)
        .resizable(true)
        // Im Fenster bleiben nur KAiTix und die eigene Startseite; http(s) nach außen
        // öffnet der System-Browser, andere Schemata (file:, Programm-Handler) gar nicht.
        .on_navigation(move |url| {
            if ist_lokal(url, &navigation_basis) {
                return true;
            }
            if ist_web(url) {
                extern_oeffnen(url.as_str());
            }
            false
        })
        // window.open und target=_blank: immer im System-Browser.
        .on_new_window(|url, _features| {
            if ist_web(&url) {
                extern_oeffnen(url.as_str());
            }
            NewWindowResponse::Deny
        })
        // Exporte: nur von KAiTix (auch blob:/data: aus der Seite). Ziel ist schon
        // „Downloads/<Dateiname>“; danach öffnen, wenn es ein Export-Dateityp ist.
        .on_download(move |_webview, event| match event {
            DownloadEvent::Requested { url, .. } => {
                url.origin() == download_basis.origin() || url.scheme() == "data"
            }
            DownloadEvent::Finished {
                path: Some(pfad),
                success: true,
                ..
            } => {
                if ist_export(&pfad) {
                    extern_oeffnen(&pfad.to_string_lossy());
                }
                true
            }
            _ => true,
        })
        .build()
}

fn ist_web(url: &Url) -> bool {
    matches!(url.scheme(), "http" | "https")
}

fn ist_export(pfad: &Path) -> bool {
    pfad.extension()
        .and_then(|endung| endung.to_str())
        .map(|endung| OEFFNEN_ENDUNGEN.contains(&endung.to_ascii_lowercase().as_str()))
        .unwrap_or(false)
}

fn ist_lokal(url: &Url, basis: &Url) -> bool {
    url.origin() == basis.origin()
        || matches!(url.scheme(), "tauri" | "about")
        || url.host_str() == Some("tauri.localhost")
}

// --- Server -----------------------------------------------------------------------

/// Zufällige Kennung je Start (RandomState ist je Prozess zufällig initialisiert).
fn kennung() -> String {
    let teil = || RandomState::new().build_hasher().finish();
    format!("{:016x}{:016x}", teil(), teil())
}

/// Eigenen Server starten. Ok(log): gestartet. Err: Text für das Fenster.
fn starten(handle: &AppHandle, port: u16, instanz: &str) -> Result<PathBuf, String> {
    if port_belegt(port) {
        return Err(format!(
            "Port {port} ist belegt.\n\
             Ist KAiTix schon offen, das vorhandene Fenster verwenden. Läuft noch ein alter \
             KAiTix-Server, ihn beenden (Windows: Task-Manager, „kaitix-server“).\n\
             Sonst einen anderen Port wählen: Umgebungsvariable KAITIX_DESKTOP_PORT, z. B. 8795."
        ));
    }
    let daten = daten_ordner(handle)?;
    let log = daten.join("server.log");
    let programm = server_programm(handle)?;
    let version = handle.package_info().version.to_string();

    let kind = server_starten(&programm, port, &daten, &log, &version, instanz)
        .map_err(|err| format!("Server startet nicht ({}): {err}", programm.display()))?;
    *handle
        .state::<Server>()
        .0
        .lock()
        .map_err(|_| "Sperre defekt")? = Some(kind);
    Ok(log)
}

/// Warten, bis der eigene Server (mit dieser Kennung) antwortet.
fn warten(handle: &AppHandle, port: u16, log: &Path, instanz: &str) -> Result<(), String> {
    let ende = Instant::now() + START_WARTEN;
    while Instant::now() < ende {
        if eigener_server_antwortet(port, instanz) {
            return Ok(());
        }
        if let Some(status) = server_beendet(handle) {
            return Err(format!(
                "Der KAiTix-Server hat sich beendet ({status}).\nLog: {}",
                log.display()
            ));
        }
        thread::sleep(PRUEF_TAKT);
    }
    Err(format!(
        "Der KAiTix-Server antwortet nicht.\nLog: {}",
        log.display()
    ))
}

fn daten_ordner(handle: &AppHandle) -> Result<PathBuf, String> {
    let ordner = handle
        .path()
        .data_dir()
        .map_err(|err| format!("Datenordner unbekannt: {err}"))?
        .join("kaitix");
    fs::create_dir_all(&ordner)
        .map_err(|err| format!("Datenordner {} fehlt: {err}", ordner.display()))?;
    Ok(ordner)
}

fn server_programm(handle: &AppHandle) -> Result<PathBuf, String> {
    let name = if cfg!(windows) {
        "kaitix-server.exe"
    } else {
        "kaitix-server"
    };
    let programm = handle
        .path()
        .resource_dir()
        .map_err(|err| format!("Programmordner unbekannt: {err}"))?
        .join("kaitix-server")
        .join(name);
    if programm.is_file() {
        Ok(programm)
    } else {
        Err(format!("Server fehlt im Paket: {}", programm.display()))
    }
}

fn server_starten(
    programm: &Path,
    port: u16,
    daten: &Path,
    log: &Path,
    version: &str,
    instanz: &str,
) -> std::io::Result<Child> {
    let ausgabe = OpenOptions::new().create(true).append(true).open(log)?;
    let fehler: File = ausgabe.try_clone()?;
    let mut befehl = Command::new(programm);
    befehl
        .arg("--port")
        .arg(port.to_string())
        .arg("--daten")
        .arg(daten)
        .arg("--version")
        .arg(version)
        .arg("--instanz")
        .arg(instanz)
        .stdin(Stdio::null())
        .stdout(ausgabe)
        .stderr(fehler);
    #[cfg(target_os = "linux")]
    {
        use std::os::unix::process::CommandExt;
        // Endet die App (auch durch Absturz), bekommt der Server SIGTERM.
        // SAFETY: zwischen fork und exec nur ein async-signal-sicherer Systemaufruf.
        unsafe {
            befehl.pre_exec(|| {
                if libc::prctl(libc::PR_SET_PDEATHSIG, libc::SIGTERM) == -1 {
                    return Err(std::io::Error::last_os_error());
                }
                Ok(())
            });
        }
    }
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        const CREATE_NO_WINDOW: u32 = 0x0800_0000;
        befehl.creation_flags(CREATE_NO_WINDOW);
    }
    befehl.spawn()
}

/// Some(Status), wenn der eigene Server schon beendet ist.
fn server_beendet(handle: &AppHandle) -> Option<String> {
    let zustand = handle.state::<Server>();
    let mut server = zustand.0.lock().ok()?;
    let kind = server.as_mut()?;
    match kind.try_wait() {
        Ok(Some(status)) => Some(status.to_string()),
        _ => None,
    }
}

fn beenden(handle: &AppHandle) {
    let zustand = handle.state::<Server>();
    let Ok(mut server) = zustand.0.lock() else {
        return;
    };
    if let Some(mut kind) = server.take() {
        let _ = kind.kill();
        let _ = kind.wait();
    }
}

fn adresse(port: u16) -> SocketAddr {
    SocketAddr::from(([127, 0, 0, 1], port))
}

fn port_belegt(port: u16) -> bool {
    TcpStream::connect_timeout(&adresse(port), Duration::from_millis(300)).is_ok()
}

/// Antwortet auf dem Port der eigene Server (GET /api/v1/desktop/info mit der Kennung)?
fn eigener_server_antwortet(port: u16, instanz: &str) -> bool {
    let Ok(mut verbindung) = TcpStream::connect_timeout(&adresse(port), Duration::from_millis(300))
    else {
        return false;
    };
    let _ = verbindung.set_read_timeout(Some(Duration::from_secs(2)));
    let anfrage = format!(
        "GET /api/v1/desktop/info HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n"
    );
    if verbindung.write_all(anfrage.as_bytes()).is_err() {
        return false;
    }
    let mut antwort = String::new();
    let _ = verbindung.read_to_string(&mut antwort);
    antwort.starts_with("HTTP/1.1 200") && antwort.contains(&format!("\"instanz\":\"{instanz}\""))
}

// --- Fenster und System -----------------------------------------------------------

/// Linux: einmalig KAiTix.desktop auf den Schreibtisch legen. Die Markierungsdatei im
/// Datenordner sorgt dafür, dass eine gelöschte Verknüpfung nicht wiederkommt.
#[cfg(target_os = "linux")]
fn desktop_verknuepfung(handle: &AppHandle, daten: &Path) {
    use std::os::unix::fs::PermissionsExt;

    let markierung = daten.join("desktop-verknuepfung");
    if markierung.exists() {
        return;
    }
    let Ok(schreibtisch) = handle.path().desktop_dir() else {
        return;
    };
    if !schreibtisch.is_dir() {
        return;
    }
    // AppImage: der Pfad der .AppImage-Datei; .deb: /usr/bin/kaitix.
    let programm = std::env::var_os("APPIMAGE")
        .map(PathBuf::from)
        .or_else(|| std::env::current_exe().ok());
    let Some(programm) = programm else {
        return;
    };
    let icon = daten.join("kaitix.png");
    if fs::write(&icon, include_bytes!("../icons/128x128@2x.png")).is_err() {
        return;
    }
    let ziel = schreibtisch.join("KAiTix.desktop");
    let inhalt = format!(
        "[Desktop Entry]\nType=Application\nName=KAiTix\n\
         Comment=Serverraum planen, simulieren und dokumentieren\n\
         Exec=\"{}\"\nIcon={}\nTerminal=false\nCategories=Utility;\n",
        programm.display(),
        icon.display()
    );
    if fs::write(&ziel, inhalt).is_ok() {
        let _ = fs::set_permissions(&ziel, fs::Permissions::from_mode(0o755));
        // GNOME (Ubuntu): startbar erst als „vertrauenswürdig“; fehlt gio, bleibt der
        // Rechtsklick „Start erlauben“.
        let _ = Command::new("gio")
            .arg("set")
            .arg(&ziel)
            .args(["metadata::trusted", "true"])
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .status();
    }
    let _ = fs::write(&markierung, "");
}

fn fehler_zeigen(fenster: &WebviewWindow, meldung: &str) {
    eprintln!("KAiTix: {meldung}");
    let Ok(mut url) = fenster.url() else {
        return;
    };
    url.set_fragment(Some(&format!("fehler={meldung}")));
    let _ = fenster.navigate(url);
}

/// URL oder Datei mit dem Standardprogramm des Systems öffnen.
fn extern_oeffnen(ziel: &str) {
    let mut befehl = if cfg!(windows) {
        // explorer.exe gibt URLs an den Standard-Browser und Dateien an ihr Programm.
        let mut befehl = Command::new("explorer.exe");
        befehl.arg(ziel);
        befehl
    } else {
        let mut befehl = Command::new("xdg-open");
        befehl.arg(ziel);
        befehl
    };
    let ergebnis = befehl
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn();
    if let Err(err) = ergebnis {
        eprintln!("KAiTix: {ziel} lässt sich nicht öffnen: {err}");
    }
}
