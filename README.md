# SST Ξ NITOKIN — PCM 26 Trainer & Career Editor

**Public Beta v0.9.8 · Windows 10/11 x64 · Single-player only**

[![Version](https://img.shields.io/badge/Version-v0.9.8_Beta-3b82f6)](../../releases)
![Platform](https://img.shields.io/badge/Windows-x64-64748b)
![Languages](https://img.shields.io/badge/Languages-13-3b82f6)

[English](#features) · [Русский](#на-русском) · [Releases / Скачать](../../releases)

Independent companion tool for Pro Cycling Manager 26 with live race energy controls, career condition management and an offline CDB save editor.

## v0.9.8 Liquid Glass — Public Beta / опубликовано

Published on December 7, 2026: Liquid Glass UI, yellow-stripes icon, compact controls and updated team-career and CDB editor layouts. The Windows executable and source archive with build scripts are available. Full in-game validation of this beta is not independently confirmed.

Новый дизайн Liquid Glass, фирменная иконка, компактные элементы интерфейса и обновлённое оформление командной карьеры и CDB. EXE и исходники со сборщиком опубликованы. Полная проверка всех игровых функций этой бета-версии не подтверждена.

[Download EXE / Скачать EXE](https://github.com/difrednitokin-dotcom/sst-nitokin-pcm26-trainer/releases/download/v0.9.8/SST_NITOKIN_PCM26_Trainer.exe) · [Source & build scripts / Исходники и сборщик](https://github.com/difrednitokin-dotcom/sst-nitokin-pcm26-trainer/releases/download/v0.9.8/sst-nitokin-pcm26-trainer-v0.9.8-SOURCE.zip) · [Release](https://github.com/difrednitokin-dotcom/sst-nitokin-pcm26-trainer/releases/tag/v0.9.8)

## v0.9.5 Multi-Version Preview — Patch 8

A new compatibility profile for **1.12.0.706 (Build 26869579)** has been prepared; the previous profile and v0.9.4 team-career features are retained. The profile can also recognize identical code/layout despite metadata changes. Unknown changed code remains read-only. This compatibility profile was prepared and statically checked; full in-game validation is not confirmed.

**Download status:** v0.9.5 is available as a historical release; v0.9.8 is the current public beta.

### Обновление v0.9.5

Подготовлена поддержка Patch 8 (1.12.0.706 / 26869579), сохранён прежний профиль и функции командной карьеры v0.9.4. Неизвестный изменённый код допускает диагностику без записи. Статическая адаптация не заменяет проверку в игре. Актуальная бета-версия — v0.9.8.

[Changelog / История изменений](CHANGELOG.md)

## Download

Open [Releases](../../releases) and select the beta release. Download **SST_NITOKIN_PCM26_Trainer.exe** from the [v0.9.8 release](https://github.com/difrednitokin-dotcom/sst-nitokin-pcm26-trainer/releases/tag/v0.9.8). Python, Node.js and Cheat Engine are not required by the packaged EXE. Microsoft Edge WebView2 Runtime is required; the app checks for it at startup and offers the official Microsoft download page if missing.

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
| Game version | 1.11.3.694; 1.12.0.706 (Patch 8 profile, experimental) |
| Game build | 26323369; 26869579 (experimental) |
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

1. Скачайте **SST_NITOKIN_PCM26_Trainer.exe** из [релиза v0.9.8](https://github.com/difrednitokin-dotcom/sst-nitokin-pcm26-trainer/releases/tag/v0.9.8).
2. Запустите трейнер и игру в одиночном режиме.
3. Дождитесь проверки совместимости, выберите режим и включите нужные функции.
4. При необходимости подтвердите гонщика или состав команды. Для командной карьеры требуется актуальный CDB для определения состава.
5. Для редактирования CDB сохраните карьеру, полностью закройте игру, откройте сохранение во вкладке «Гонщик» или «Команда», внесите изменения и сохраните новую копию. Загрузите её в игре.

Профили совместимости: **1.11.3.694 / 26323369** и **1.12.0.706 / 26869579** (экспериментальный профиль Patch 8). Только одиночная игра. Командные и некоторые функции CDB экспериментальные. WebView2 обязателен; при его отсутствии приложение предложит официальный сайт Microsoft. Не отключайте системную защиту. Программа не имеет цифровой подписи; проверяйте происхождение файла и контрольную сумму.

## File verification / Проверка файла

SHA-256 of the supplied Windows x64 executable (19,949,295 bytes):

```text
9f1f99772786bea81195f456b1f53c71ac7b1294458f00193d85d911be233795
```

```powershell
Get-FileHash .\SST_NITOKIN_PCM26_Trainer.exe -Algorithm SHA256
```

The executable SHA-256 above is the digest reported by GitHub Releases. A matching checksum verifies file identity, not antivirus safety.

## Feedback / Обратная связь

Use [Issues](../../issues) to report problems. Include trainer version, game build, mode, steps to reproduce and relevant logs. Remove personal paths and save files from public reports.

## Related projects / Другие проекты

[PCM 26 Russian Localization](https://github.com/difrednitokin-dotcom/sst-nitokin-pcm26-russian) · [Race Modifier](https://github.com/difrednitokin-dotcom/sst-nitokin-pcm26-race-modifier) · [Russian Flag Fix](https://github.com/difrednitokin-dotcom/sst-nitokin-pcm26-flag-fix) · [PCM Hub](https://difrednitokin-dotcom.github.io/nitokin-pcm26/)

Unofficial project by SST Ξ NITOKIN; not affiliated with Cyanide Studio or NACON.
