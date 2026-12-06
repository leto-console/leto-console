<div align="center">

# LETO Console

<img src="assets/leto-cover.jpg" alt="LETO" width="120" align="right" />

**A portable game console built on STM32**

[![Hardware](https://img.shields.io/badge/STM32F411%20%C2%B7%20F401-ST7735%20%C2%B7%20SSD1306-orange)](leto-console.ioc)
[![C++17](https://img.shields.io/badge/C%2B%2B-17-blue?logo=cplusplus&logoColor=white)](CMakeLists.txt)
[![CMake](https://img.shields.io/badge/CMake-3.21%2B-064F8C?logo=cmake&logoColor=white)](CMakePresets.json)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![CI](https://github.com/leto-console/leto-console/actions/workflows/build.yml/badge.svg)](https://github.com/leto-console/leto-console/actions/workflows/build.yml)

[Quick start](#-1-quick-start-) ·
[Hardware](#2-hardware) ·
[Building](#3-building) ·
[Goals](#4-goals) ·
[Documentation](#5-documentation) ·
[Contributing](#6-contributing) ·
[License](#7-license)

🌐 <b>English</b> • <a href="./README_ru.md" title="Версия на русском">Русский</a>

</div>

---

<div align="center">

## What is this?

</div>

<div align="center">
  <img src="assets/1.jpg" alt="LETO Console" width="450px"/><br/>
  <sub>What the console's debug prototype looks like</sub>
</div>
<br>

**LETO** is a portable game console, inspired by:
- the *retro aesthetics* of the second half of the last century (sometimes of the first one as well)
- the *spirit of the enthusiasts* who were creating genuinely brilliant things
- the wish *to understand the `C++` language more deeply*
- an existential need *to take part in creating* something

The project follows the principles of free and open source software: it can be studied, run,
modified, broken, fixed, and so on.

<div align="center">

## Features

<div align="center">
  <img src="assets/6_1.jpg" alt="LETO Console" width="450px"/><br/>
  <sub>"Battleship", launched from an SD card</sub>
</div>
<br>

</div>

- **System shell** — accounts with avatars, a main menu, a game center, a file manager,
  system / debug scenes and settings pages.
- **Games as external modules** — applications are loaded on the fly through the ABI
  and the versioned API of `LetoAPI`.
- **Reusable UI layer** — object tree, containers, buttons, labels and input catchers
  live in the separate `LetoUI` library.
- **Wireless multiplayer** — a radio module with configurable channels and ready-made
  high-level data routing.
- **CI builds** — GitHub Actions builds the software for the STM32 target platform, for
  Windows and for the Linux / macOS emulators, publishing ready-to-use artifacts.

<div align="right">

## ⚡ 1. Quick start ⚡

</div>

Your first game for the LETO Console can be written and tested right on a computer — you don't even
need the physical device for that.

> For now the development environment is available for Windows only — together with the console
> emulator. Support for other platforms is coming later.

Setting up the Leto SDK and running the project is described in the [setup guide](guide/deploy/README.md).

<div align="center">
  <img src="assets/win-debug.png" alt="LETO Console"/><br/>
  <sub>Debugging in VS Code — <i>a breakpoint on opening a scene</i></sub>
</div>
<br>

<div align="center">
  <img src="assets/win-debug2.png" alt="LETO Console"/><br/>
  <sub>Debugging in VS Code — <i>a breakpoint on selecting a menu item</i></sub>
</div>
<br>

<div align="center">
  <img src="assets/win-debug3.png" alt="LETO Console"/><br/>
  <sub>Debugging in VS Code — <i>stepping into a function of the LetoCore library</i></sub>
</div>
<br>

<div align="right">

## 2. Hardware

</div>

🚧 The board schematic will be added later.

The game console consists of the following components:

| | |
| --- | --- |
| **MCU** | • `STM32F411CE` (512 KB flash / 128 KB RAM) <br> • `STM32F401CC` (256 KB / 64 KB) — a cut-down version |
| **Display** | • `ST7735` 160×128 color over SPI <br> • `SSD1306` 128×64 monochrome over I²C |
| **Input** | • 4 direction buttons <br> • 2 action buttons (A and B) <br> • a "Menu" button <br> • an encoder |
| **Memory** | • 32 KB EEPROM over I²C (settings, accounts, saves) <br> • micro-SD over SPI through FatFs |
| **Radio** | • `nRF24L01` over SPI |
| **Other** | • a debug console over UART <br> • a UART channel between the consoles <br> • RTC fed from LSE <br> • hardware CRC, TIM, DMA |

<div align="right">

## 3. Building

</div>

The emulator and the firmware are built for the various configurations through **CMake presets**:

```
cmake --preset win-st7735-debug
cmake --build --preset win-st7735-debug -j
```

The following presets are available for `leto-console`:

| Preset family | Platform | Purpose |
| --- | --- | --- |
| • `win-st7735-debug` <br>• `win-st7735-release` <br>• `win-ssd1306-debug` | Windows | the emulator on Windows (MSVC) |
| • `macos-st7735-debug` | macOS (arm64) | the emulator on macOS (Apple Clang) |
| • `linux-st7735-debug` | Linux | the emulator on Linux (GCC) |
| • `stm32f411xe-st7735-debug` <br>• `stm32f401xc-ssd1306-debug` <br>• `stm32f401xc-st7735-debug` | any (cross-compiled) | STM32F4 firmware |

`win-*` and `macos-*` are hidden on other hosts by a `condition` in `CMakePresets.json`;
`linux-*` and `stm32-*` are visible everywhere. The list for the current machine is what
`cmake --list-presets` reports.

### Running the emulator

```bat
:: a plain run
leto-console.exe
:: a run with auto-login and auto-launch of an application
leto-console.exe --user 0 --game %LETO_PATH%Apps\win-debug\Battleship\Battleship.dll
```

`LETO_PATH` is provided by the SDK setup and already ends with a separator, which is why no extra
backslash follows it in the path above.

| Flag | Effect |
| --- | --- |
| `--client` / `-c` | a client node: uses the `client.eeprom` / `client.img` files instead of `server.*` |
| `--user <n>` | automatically authenticate account *n* at start-up (default `0`) |
| `--game <path>` | load and start the application right after login; handled inside the `--user` branch, so `--user` has to be given as well |

<div align="right">

## 4. Goals

</div>

Planned for version 1.0:

- Provide full support for application development on `Linux`
- Add an API for working with fonts on the application side
- Set up a mechanism for adding new fonts to the system
- Move to `C++20`
- Add a `Dirty rectangles` rendering algorithm
- Add a pleasant retro-style system UI
- Make the interface multilingual, with language switching
- Design a power system for the device based on a rechargeable battery
- Extend the game collection

<div align="right">

## 5. Documentation

</div>

The source is split into independent clones that have to sit side by side in one
`LETO_PATH` folder (there are no submodules):

| Repository | Role |
| --- | --- |
| [`LetoAPI`](https://github.com/leto-console/LetoAPI) | the frozen C ABI shared by the console and the games |
| [`LetoCore`](https://github.com/leto-console/LetoCore) | the engine: rendering, scenes, game infrastructure |
| [`LetoUI`](https://github.com/leto-console/LetoUI) | the interface layer: `UI_Object`, containers, buttons, labels, input catchers |
| [`LetoOS`](https://github.com/leto-console/LetoOS) | the system layer: `AppLoader`, `SystemSceneManager`, the display |
| [`leto-console`](https://github.com/leto-console/leto-console) | the entry point: `main()` and scene registration |

🚧 A detailed description of the system is still in progress. Design notes live in
`docs/UI`, decisions in `docs/adr`, and agent-facing rules in `AGENTS.md`.

<div align="right">

## 6. Contributing

</div>

To contribute a change you need to:
- create an issue describing the change (or pick up an existing one)
- branch off `main` into a `NN-task-name` branch (the issue number and its name)
- commit the changes with a `feature:`, `fix:`, `docs:` or other prefix
- open a pull request and make sure that all CI operations pass
- go through code review and, after the approval, merge the changes into the main branch

🚧 Detailed contribution rules will appear later in `CONTRIBUTING.md`.

<div align="right">

## 7. License

</div>

Published under the **MIT License** — see [`LICENSE`](LICENSE). The STMicroelectronics CMSIS and HAL
sources placed in `Drivers/` are distributed under their own STM32 license terms (`Drivers/*/LICENSE.txt`).

<div align="center">
<br>

<i>Created by the LETO community</i>

</div>
