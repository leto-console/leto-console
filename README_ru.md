<div align="center">

# LETO Console

<img src="assets/leto-cover.jpg" alt="LETO" width="120" align="right" />

**Портативная игровая консоль на STM32**

[![Hardware](https://img.shields.io/badge/STM32F411%20%C2%B7%20F401-ST7735%20%C2%B7%20SSD1306-orange)](leto-console.ioc)
[![C++17](https://img.shields.io/badge/C%2B%2B-17-blue?logo=cplusplus&logoColor=white)](CMakeLists.txt)
[![CMake](https://img.shields.io/badge/CMake-3.21%2B-064F8C?logo=cmake&logoColor=white)](CMakePresets.json)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![CI](https://github.com/leto-console/leto-console/actions/workflows/build.yml/badge.svg)](https://github.com/leto-console/leto-console/actions/workflows/build.yml)

[Быстрый старт](#-1-быстрый-старт-) ·
[Железо](#2-железо) ·
[Сборка](#3-сборка) ·
[Цели](#4-цели) ·
[Документация](#5-документация) ·
[Участие](#6-участие) ·
[Лицензия](#7-лицензия)

🌐 <a href="./README.md" title="English version">English</a> • <b>Русский</b>

</div>

---

<div align="center">

## Что это?

</div>

<div align="center">
  <img src="assets/1.jpg" alt="LETO Console" width="450px"/><br/>
  <sub>Так выглядит отладочный макет консоли</sub>
</div>
<br>

**LETO** — портативная игровая консоль, вдохновлённая:
- *ретро-эстетикой* второй половины прошлого века (иногда и первой)
- *духом энтузиастов*, которые создавали по-настоящему гениальные вещи
- желанием *глубже понимать язык `C++`*
- экзистенциальной потребностью *прикоснуться к созданию* чего-либо

Проект следует принципам открытого и свободного ПО: его можно изучать, запускать, модифицировать, ломать, чинить и т.д.

<div align="center">

## Возможности

<div align="center">
  <img src="assets/6_1.jpg" alt="LETO Console" width="450px"/><br/>
  <sub>Запущенная с SD-карты игра "Морской бой"</sub>
</div>
<br>

</div>

- **Системная оболочка** — аккаунты с аватарами, главное меню, игровой центр,
  файловый менеджер, системные / отладочные сцены и страницы настроек.
- **Игры как внешние модули** — приложения подгружаются на лету через ABI и версионируемое API из `LetoAPI`.
- **Переиспользуемый слой интерфейса** — дерево объектов, контейнеры, кнопки, метки и перехватчики ввода
  вынесены в отдельную библиотеку `LetoUI`.
- **Беспроводной мультиплеер** — радиомодуль с настраиваемыми каналами и
  готовая высокоуровневая маршрутизация данных.
- **CI-сборка** — GitHub Actions собирает ПО для целевой платформы STM32, для Windows
  и для эмуляторов Linux / macOS, публикуя готовые к использованию артефакты.

<div align="right">

## ⚡ 1. Быстрый старт ⚡

</div>

Первую игру для LETO Console можно написать и протестировать прямо на компьютере — сама консоль для этого не нужна.

> Пока что среда разработки доступна только для Windows — вместе с эмулятором консоли. Другие платформы появятся позже.

Настройка Leto SDK и запуск проекта описаны в [руководстве по развёртыванию](guide/deploy/README_ru.md).

<div align="center">
  <img src="assets/win-debug.png" alt="LETO Console"/><br/>
  <sub>Отладка в VS Code — <i>breakpoint на открытии сцены</i></sub>
</div>
<br>

<div align="center">
  <img src="assets/win-debug2.png" alt="LETO Console"/><br/>
  <sub>Отладка в VS Code — <i>breakpoint на выборе элемента меню</i></sub>
</div>
<br>

<div align="center">
  <img src="assets/win-debug3.png" alt="LETO Console"/><br/>
  <sub>Отладка в VS Code — <i>Step Into в функцию из библиотеки LetoCore</i></sub>
</div>
<br>

<div align="right">

## 2. Железо

</div>

🚧 Схема платы будет добавлена позже.

Игровая консоль состоит из следующих компонентов:

| | |
| --- | --- |
| **MCU** | • `STM32F411CE` (512 КБ flash / 128 КБ RAM) <br> • `STM32F401CC` (256 КБ / 64 КБ) — урезанная версия |
| **Дисплей** | • `ST7735` 160×128 цветной по SPI <br> • `SSD1306` 128×64 монохромный по I²C |
| **Ввод** | • 4 кнопки направления  <br> • 2 кнопки действия (A и B) <br> • кнопка "Меню" <br> • энкодер |
| **Память** | • 32 КБ EEPROM по I²C (настройки, аккаунты, сохранения) <br> • micro-SD по SPI через FatFs |
| **Радио** | • `nRF24L01` по SPI |
| **Прочее** | • отладочная консоль по UART <br> • UART-канал между консолями <br> • RTC от LSE <br> • аппаратный CRC, TIM, DMA |

<div align="right">

## 3. Сборка

</div>

Эмулятор и прошивка собираются для разных конфигураций через **пресеты CMake**:

```
cmake --preset win-st7735-debug
cmake --build --preset win-st7735-debug -j
```

Для `leto-console` доступны следующие пресеты:

| Семейство пресетов | Платформа | Предназначение |
| --- | --- | --- |
| • `win-st7735-debug` <br>• `win-st7735-release` <br>• `win-ssd1306-debug` | Windows | эмулятор на Windows (MSVC) |
| • `macos-st7735-debug` | macOS (arm64) | эмулятор на macOS (Apple Clang) |
| • `linux-st7735-debug` | Linux | эмулятор на Linux (GCC) |
| • `stm32f411xe-st7735-debug` <br>• `stm32f401xc-ssd1306-debug` <br>• `stm32f401xc-st7735-debug` | любой (кросс-сборка) | прошивка STM32F4 |

`win-*` и `macos-*` скрыты на остальных хостах через `condition` в `CMakePresets.json`,
а `linux-*` и `stm32-*` видны везде. Список для текущей машины отдаёт
`cmake --list-presets`.

### Запуск эмулятора

```bat
:: обычный запуск
leto-console.exe
:: запуск с авто-входом и авто-запуском приложения
leto-console.exe --user 0 --game %LETO_PATH%Apps\win-debug\Battleship\Battleship.dll
```

`LETO_PATH` задаётся при развёртывании SDK и уже заканчивается разделителем, поэтому обратный слэш
после неё в пути не пишется.

| Флаг | Действие |
| --- | --- |
| `--client` / `-c` | клиентский узел: использует `client.eeprom` / `client.img` вместо файлов `server.*` |
| `--user <n>` | автоматически аутентифицировать аккаунт *n* при запуске (по умолчанию `0`) |
| `--game <path>` | сразу загрузить и запустить приложение после входа; обрабатывается внутри ветки `--user`, поэтому `--user` тоже нужно указать |

<div align="right">

## 4. Цели

</div>

К версии 1.0 запланировано:

- Добавить полноценную поддержку разработки приложений на `Linux`
- Добавить API для работы со шрифтами на стороне приложения
- Настроить механизм добавления новых шрифтов в систему
- Перейти на `C++20`
- Добавить алгоритм отрисовки `Dirty rectangles`
- Добавить приятный UI системы в ретро-стиле
- Реализовать мультиязычность интерфейса с переключением языка
- Спроектировать систему питания устройства от перезаряжаемого аккумулятора
- Расширить коллекцию игр

<div align="right">

## 5. Документация

</div>

Исходники разложены по независимым клонам, которые должны лежать рядом в одной папке `LETO_PATH`
(подмодулей нет):

| Репозиторий | Роль |
| --- | --- |
| [`LetoAPI`](https://github.com/leto-console/LetoAPI) | замороженный C ABI, общий для консоли и игр |
| [`LetoCore`](https://github.com/leto-console/LetoCore) | движок: отрисовка, сцены, инфраструктура игр |
| [`LetoUI`](https://github.com/leto-console/LetoUI) | слой интерфейса: `UI_Object`, контейнеры, кнопки, метки, перехватчики ввода |
| [`LetoOS`](https://github.com/leto-console/LetoOS) | системный слой: `AppLoader`, `SystemSceneManager`, дисплей |
| [`leto-console`](https://github.com/leto-console/leto-console) | точка входа: `main()` и регистрация сцен |

🚧 Подробное описание системы всё ещё в разработке. Заметки по дизайну — в `docs/UI`,
решения — в `docs/adr`, правила для агентов — в `AGENTS.md`.

<div align="right">

## 6. Участие

</div>

Для внесения изменений необходимо:
- создать issue с описанием изменений (или взять существующее)
- ответвиться от `main` в ветку `NN-task-name` (номер задачи и её название)
- закоммитить изменения с префиксом `feature:`, `fix:`, `docs:` или иным
- открыть pull request и убедиться, что все CI-операции прошли успешно
- пройти код-ревью и после аппрува влить изменения в основную ветку

🚧 Подробные правила участия появятся позже в файле `CONTRIBUTING.md`.

<div align="right">

## 7. Лицензия

</div>

Опубликовано под **MIT License** — см. [`LICENSE`](LICENSE). Исходники STMicroelectronics CMSIS и HAL,
помещённые в `Drivers/`, распространяются по собственной лицензии STM32 (`Drivers/*/LICENSE.txt`).

<div align="center">
<br>

<i>Создано сообществом LETO</i>

</div>
