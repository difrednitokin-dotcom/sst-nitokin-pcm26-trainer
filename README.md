# SST Ξ NITOKIN — PCM 26 Trainer & Career Editor

**Public Beta v0.9.4 · Windows 10/11 x64 · Single-player only**

[![Version](https://img.shields.io/badge/Version-v0.9.4_Beta-3b82f6)](../../releases)
![Platform](https://img.shields.io/badge/Windows-x64-64748b)
![Languages](https://img.shields.io/badge/Languages-13-3b82f6)

[English](#features) · [Русский](#на-русском) · [Releases / Скачать](../../releases)

Independent companion tool for Pro Cycling Manager 26 with live race energy controls, career condition management and an offline CDB save editor.

## v0.9.8 Liquid Glass — in preparation / готовится

The new source snapshot includes the Liquid Glass interface, a yellow-stripes application icon, updated team-career and CDB editor layouts, and compact controls. Existing game logic is retained. The Windows build and in-game validation of this interface are still pending; the downloadable executable below remains the previously published beta. No v0.9.8 executable is available in Releases yet.

Новый дизайн Liquid Glass, фирменная иконка из двух жёлтых полос, компактные элементы интерфейса и обновлённое оформление командной карьеры и CDB. Игровое ядро сохранено. Исходники подготовлены к публикации; сборка Windows и проверка нового интерфейса в игре ещё не завершены. Ссылки на ранее опубликованный EXE пока не меняются.

## v0.9.5 Multi-Version Preview — Patch 8

A new compatibility profile for **1.12.0.706 (Build 26869579)** has been prepared; the previous profile and v0.9.4 team-career features are retained. The profile can also recognize identical code/layout despite metadata changes. Unknown changed code remains read-only. The new build has passed static adaptation checks, but in-game testing and Windows packaging are still pending.

**Download status:** v0.9.5 is not yet available as a Windows executable in Releases. The currently published asset belongs to tag v0.9.4 and does not support Patch 8.

### Обновление v0.9.5

Подготовлена поддержка Patch 8 (1.12.0.706 / 26869579), сохранён прежний профиль и функции командной карьеры v0.9.4. Неизвестный изменённый код допускает диагностику без записи. Статическая адаптация не заменяет проверку в игре; Windows EXE ещё не собран и не опубликован. Для Patch 8 дождитесь отдельного Preview-релиза.

[Changelog / История изменений](CHANGELOG.md)

## Download

Open [Releases](../../releases) and select the beta release. Download **PCM26_Trainer.exe** from Assets from the v0.9.4 release. Python, Node.js and Cheat Engine are not required by the packaged EXE. Microsoft Edge WebView2 Runtime is required; the app checks for it at startup and offers the official Microsoft download page if missing.

## Features

- Road races, individual time trials (ITT) and experimental team time trials (TTT).
- Three independent energy reserves, one-time refill, automatic attachment and game mode detection.
- Pro Cyclist: live fitness, fatigue and freshness controls.
- Team Career / Quick Race: experimental individual rider selection and team energy controls.
- Team Career: experimental live fitness, fatigue, freshness and negative morale-event controls for selected riders. A current CDB is required to identify the roster.
- Offline CDB editor: rider attributes, identity, height/weight, potential, experience, skill points and skill tree, contracts, finances and staff. Experimental rider creation, transfers and injury removal.
- Automatic save discovery, search, change preview, undo, SHA-256-verified backups and save-as-copy.
- Light/dark theme, always-on-top, system tray and remembered window position.

## Quick start

1. Run the EXE and launch PCM 26 in single-player mode.
2. Wait for the connection and compatibility check.
3. Select the game mode and race type. Enable the desired energy controls; confirm the rider or selected roster if prompted.
4. For Pro Cyclist career controls, load your career, open Career and confirm your rider.
5. For team career controls, open the current CDB to identify the roster and confirm the selected riders. The live controls write to memory, not the CDB.
6. For offline CDB editing, save and exit the game, open your current save under Rider or Team, edit, review changes, save a new copy, then load that copy in the game.

## Compatibility

| Item | Details |
| --- | --- |
| Game version | 1.11.3.694 |
| Game build | 26323369 |
| OS | Windows 10 / 11 x64 |
| Runtime | Microsoft Edge WebView2 |
| Release status | Public Beta |

Unknown DLLs are blocked from live writes. Other builds are not confirmed. CDB support depends on the tables in the save file. Live controls may need confirmation after changing context; the in-game UI may display cached values. Team modes and advanced CDB operations remain experimental. Back up your career before use. This beta is not validated on all Windows configurations.

Official WebView2 download: https://developer.microsoft.com/microsoft-edge/webview2/

## Languages

Russian, English, Ukrainian, German, Spanish, Italian, Polish, Danish, Norwegian Bokmål, Dutch, Portuguese, Czech, Swedish.

## На русском

**Трейнер и редактор карьеры Pro Cycling Manager 26.**

- Бесконечная энергия в шоссейной гонке, ITT и экспериментально TTT.
- Управление формой, усталостью и свежестью в реальном времени.
- Выбор отдельных гонщиков команды и управление их показателями.
- Нейтрализация отрицательных событий морали в командной карьере (экспериментально).
- Редактор CDB: характеристики, имя, рост, вес, потенциал, опыт, навыки, контракты, финансы и персонал.
- Экспериментальные создание гонщиков, трансферы и снятие травм.
- Поиск сохранений, сравнение изменений, история, отмена правок и резервные копии.
- Светлая и тёмная темы, 13 языков, режим поверх окон и системный трей.

### Запуск

1. Скачайте **PCM26_Trainer.exe** из [Releases](../../releases) из релиза v0.9.4.
2. Запустите трейнер и игру в одиночном режиме.
3. Дождитесь проверки совместимости, выберите режим и включите нужные функции.
4. При необходимости подтвердите гонщика или состав команды. Для командной карьеры требуется актуальный CDB для определения состава.
5. Для редактирования CDB сохраните карьеру, полностью закройте игру, откройте сохранение во вкладке «Гонщик» или «Команда», внесите изменения и сохраните новую копию. Загрузите её в игре.

Поддерживаемая сборка: **1.11.3.694 / 26323369**. Только одиночная игра. Командные и некоторые функции CDB экспериментальные. WebView2 обязателен; при его отсутствии приложение предложит официальный сайт Microsoft. Не отключайте системную защиту. Программа не имеет цифровой подписи; проверяйте происхождение файла и контрольную сумму.

## File verification / Проверка файла

SHA-256 of the supplied Windows x64 executable (19,985,284 bytes):

```text
695bc119e4bf2fdbb561e94355bf85865aba2af8eaa366a2b2fcd9b964190e50
```

```powershell
Get-FileHash .\PCM26_Trainer.exe -Algorithm SHA256
```

See [SHA256SUMS.txt](SHA256SUMS.txt). A matching checksum verifies file identity, not antivirus safety.

## Feedback / Обратная связь

Use [Issues](../../issues) to report problems. Include trainer version, game build, mode, steps to reproduce and relevant logs. Remove personal paths and save files from public reports.

## Related project / Русификатор

[PCM 26 Russian Localization](https://github.com/difrednitokin-dotcom/sst-nitokin-pcm26-russian)

Unofficial project by SST Ξ NITOKIN; not affiliated with Cyanide Studio or NACON.
