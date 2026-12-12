---
name: leto-build
description: Собрать LETO — цепочку LetoAPI → LetoCore → LetoUI → LetoOS → leto-console или один репозиторий нужным пресетом. Использовать при сборке, при ошибке конфигурации/линковки, при добавлении зависимости, при вопросах про пресеты, LETO_PATH, SDL2, toolchain.
---

# Сборка

Порядок обязателен: `LetoAPI` → `LetoCore` → `LetoUI` → `LetoOS` → `leto-console`.
Каждый следующий шаг собирается против артефактов предыдущего, поэтому
последовательность задаётся скриптом, а не набором команд в этом файле.

## Локальная сборка

Порядок цепочки и имена пресетов держать в голове не нужно — их знает
`scripts/leto-check.sh`:

```sh
export LETO_PATH="$HOME/leto/"
./scripts/leto-check.sh --full    # вся цепочка, конфигурация при первом запуске
```

Один репозиторий: пресет берётся из `cmake --list-presets` (пресет хоста в
каждом ровно один — `linux-*` на Linux, `macos-*` на macOS).

```sh
cd "$LETO_PATH/LetoCore"
cmake --list-presets                      # пресет хоста в репозитории один
cmake --preset <пресет-хоста>
```

Зависимости: `cmake`, `ninja-build`, `libsdl2-dev` (на macOS — `brew install sdl2`).
`LETO_PATH` читается как `$ENV{LETO_PATH}`: задан — берутся локальные include/lib
соседних репозиториев, не задан — зависимости тянутся через `FetchContent`
(так собирает CI, порядок там не нужен).

## Пресеты

Источник правды — `CMakePresets.json` в каждом репозитории, не память и не этот файл.
Список спрашивать у CMake, а не читать манифест самому:

```sh
for repo in LetoAPI LetoCore LetoUI LetoOS leto-console; do
    echo "== $repo"; ( cd "$LETO_PATH/$repo" && cmake --list-presets )
done
```

Ориентиры: прошивка — `stm32f401xc-*`/`stm32f411xe-*`, ПК — `win-*`, `linux-*`,
`macos-*`. macOS собирается по ветке `__LINUX__` (Unix-бэкенд), см. ADR 0003:
пресет `macos-*` есть во всех шести репозиториях, включая игры.

## Инкрементально

Уже сконфигурированный репозиторий пересобирается без `--preset`:

```sh
cmake --build build/linux-debug -j
```

`--preset` вызывает переконфигурацию: для одной правки это лишние секунды и шум.

`LetoUI` — библиотека интерфейса для приложений (консоль и игры). В цепочке
`leto-check` она стоит между `LetoCore` и `LetoOS`: её линкуют и `LetoOS`, и
`leto-console`, поэтому правка `LetoUI` пересобирает оба.
Свои пресеты называются иначе — `stm32f401xc-debug`, `stm32f411xe-debug`, `win-debug`,
`win-release`, `linux-debug`, `macos-debug` — и спрашиваются тем же
`cmake --list-presets`. Собирается против `Common/<preset>` как `STATIC` (на `WIN32`
с `LETO_PATH` — `.dll`), поэтому сначала нужны артефакты `LetoAPI` и `LetoCore`.

## Проверки после сборки

Не считать сборку доказательством поведения: `leto-check`, `leto-run-game`.
