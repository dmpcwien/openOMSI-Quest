# openOMSI Quest – Entwicklungsstand 0.1 (OpenXR-Diagnose)

Dies ist ein **Quellcode-Patch**, keine installierbare APK und kein spielbarer VR-Modus.
Er basiert auf openOMSI (AGPL-3.0-only) am Commit
`38ae2eab06854922e77fe0df9e41cd733debf857`:
https://github.com/openOMSI-org/openOMSI/tree/38ae2eab06854922e77fe0df9e41cd733debf857

## Enthalten

- Opt-in Cargo-Feature `quest-probe` für Android, mit Khronos OpenXR-Loader.
- Native Abfrage des HMD, der OpenXR-Version, der Vulkan-Anforderungen und
  der empfohlenen/maximalen Stereo-Auflösungen sowie Sample-Anzahl.
- JSON-Diagnose mit explizitem `immersive_rendering: false`; Fehlermeldungen
  bleiben sichtbar im vorhandenen Log; kein Start einer XR-Sitzung.
- Separates Paket `org.openomsi.questprobe` für den Diagnose-Build.
  Der normale openOMSI-Build bleibt davon getrennt. Die Manifest-Ergänzungen
  gelten nur für den Diagnose-Build; er wird bewusst als 2D-Panel behandelt.
- Manueller GitHub-Actions-Workflow für einen ARM64-Diagnose-APK-Build.
  Der Workflow wurde nicht auf GitHub ausgeführt.
- Keine OMSI-Spielinhalte oder Modelle im Patch.

## Anwenden und bauen

In einer eigenen lokalen Kopie bzw. einem autorisierten Fork der Engine:

```sh
git clone https://github.com/openOMSI-org/openOMSI.git
cd openOMSI
git checkout 38ae2eab06854922e77fe0df9e41cd733debf857
git switch -c quest-probe
git apply --check /pfad/zu/quest-probe.patch
git apply /pfad/zu/quest-probe.patch
```

Der lokale Build benötigt die Rust-Toolchain (Target aarch64-linux-android),
Java 17, Android SDK Platform 35, Build Tools 35.0.0, NDK 28.2.13676358
und CMake. Weitere Voraussetzungen siehe android/env.sh und die
originalen Build-Anleitungen. Anschließend:

```sh
OPENOMSI_QUEST_PROBE=1 OPENOMSI_VERSION=0.1.0-quest-probe sh scripts/build-android.sh
```

Auf einem eigenen Fork kann der Workflow `Quest OpenXR diagnostic`
manuell gestartet werden, sobald dieser Patch als eigener Commit
auf dem gewünschten Branch gespeichert wurde. Für Updates muss dieselbe
Signatur verwendet werden. Dazu kann der gemäß Upstream dokumentierte
eigene Keystore als GitHub-Secret ANDROID_KEYSTORE_B64 verwendet werden;
ohne ihn kann ein neuer Build eine andere Signatur erhalten.

## Diagnose am Headset

Nur nach erfolgreichem Build und Signaturprüfung als Test installieren.
Die Diagnose ist kein VR-Spiel. Sie schreibt `quest-probe.json` in den von
openOMSI gewählten Content-Ordner (typisch /storage/emulated/0/openOMSI,
bei fehlender Speicherberechtigung in den app-eigenen Ersatzordner).
Der Bericht enthält die Eigenschaften des erkannten Laufzeitsystems oder
die tatsächliche Fehlermeldung. Keine erneute Installation von OMSI-Inhalten
für die Diagnose erforderlich. Ein regulärer 2D-Spielstart braucht hingegen
eine eigene rechtmäßige OMSI-2-Installation.

## Noch fehlend für das eigentliche VR-Spiel

1. OpenXR-gesteuerte Vulkan-Instanz und Graphics Device mit exakt passender
   physischer GPU, Queue und Laufzeit-Erweiterungen; wgpu muss dieses Device teilen.
2. Immersive NativeActivity mit korrektem Session-Lifecycle, Fokusbehandlung,
   Stereo-Swapchain-Import und GPU-Synchronisation.
3. Pro Auge asymmetrisches Sichtfrustum und korrekte Augenpose,
   Headtracking, Sitzposition/Recenter und Eingaben der Quest-Controller.
4. Übernahme der bestehenden Bus-/Karten-Schnittstellen und Content-Verzeichnisse.
   Der vorhandene OMSI-2-Ordner kann auf die Quest kopiert werden; Tablet-
   und Quest-Speicher sind getrennt. Kein erneuter Download erforderlich,
   sofern eine vollständige rechtmäßige Kopie vorhanden ist.
5. Profiling am Headset (z. B. 72 Hz = 13,89 ms pro Bild), Simulations-Thread,
   effiziente Fahrgast-/Verkehrsberechnungen, adaptive Augenauflösung und
   VR-kompatible Spiegel. Ziel: gleichmäßige Bildzeiten und hohe Qualität,
   ohne unrealistische FPS-Zusagen. Erst mit funktionierender und flüssiger
   Stereo-Ausgabe wird der VR-Modus aktiviert.

## Prüfstatus

Git-Blobs der geänderten Upstream-Dateien mit dem Original verglichen.
Patch-Rückwärtsprüfung, git diff --check, TOML-Parsing, XML-Manifest-
Transformation und Shell-Syntaxprüfung bestanden. Kein Rust-Compiler,
Android-SDK/NDK oder Quest-Headset in der Ausführungsumgebung verfügbar;
deshalb weder Kompilierung, Signierung noch Laufzeittest abgeschlossen.
Es handelt sich nicht um bestätigte VR-Unterstützung.

## Quellen

- https://openomsi.org/docs/vr/
- https://github.com/openOMSI-org/openOMSI/blob/38ae2eab06854922e77fe0df9e41cd733debf857/scripts/build-android.sh
- https://docs.rs/crate/openxr/0.22.0
- https://registry.khronos.org/OpenXR/specs/1.1/loader.html
- https://developers.meta.com/vr/documentation/native/android/mobile-native-manifest/

Lizenz: AGPL-3.0-only – siehe LICENSE. Upstream-Hinweise und Lizenz bleiben erhalten.
