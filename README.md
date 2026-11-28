# SST Ξ NITOKIN — PCM 26 Trainer & Career Editor

**Public Beta v0.9.3 · Windows 10/11 x64 · Single-player only**

[![Version](https://img.shields.io/badge/Version-v0.9.3_Beta-3b82f6)](../../releases)
![Platform](https://img.shields.io/badge/Windows-x64-64748b)
![Languages](https://img.shields.io/badge/Languages-13-3b82f6)

[English](#features) · [Русский](#на-русском) · [Releases / Скачать](../../releases)

Independent companion tool for Pro Cycling Manager 26 with live race energy controls, career condition management and an offline CDB save editor.

## Download

Open [Releases](../../releases) and select the beta release. Download **PCM26_Trainer.exe** from Assets when published. Python, Node.js and Cheat Engine are not required by the packaged EXE. Microsoft Edge WebView2 Runtime is required; the app checks for it at startup and offers the official Microsoft download page if missing.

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

1. Скачайте **PCM26_Trainer.exe** из [Releases](../../releases) после публикации файла.
2. Запустите трейнер и игру в одиночном режиме.
3. Дождитесь проверки совместимости, выберите режим и включите нужные функции.
4. При необходимости подтвердите гонщика или состав команды. Для командной карьеры требуется актуальный CDB для определения состава.
5. Для редактирования CDB сохраните карьеру, полностью закройте игру, откройте сохранение во вкладке «Гонщик» или «Команда», внесите изменения и сохраните новую копию. Загрузите её в игре.

Поддерживаемая сборка: **1.11.3.694 / 26323369**. Только одиночная игра. Командные и некоторые функции CDB экспериментальные. WebView2 обязателен; при его отсутствии приложение предложит официальный сайт Microsoft. Не отключайте системную защиту. Программа не имеет цифровой подписи; проверяйте происхождение файла и контрольную сумму.

## File verification / Проверка файла

SHA-256 of the supplied Windows x64 executable (19,975,024 bytes):

```text
26e2d59e0f7477681eebe0204654ca88cf74f87e03b3001ee19ba0a53ae60398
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
