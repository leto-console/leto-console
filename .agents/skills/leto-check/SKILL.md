---
name: leto-check
description: Прогнать проверки LETO перед коммитом — сборка затронутых репозиториев, ctest и проверка выгрузки DSO. Использовать как Definition of Done, для воспроизведения падения CI, при вопросе «что запускать перед коммитом».
---

# Проверки

Одна точка входа: `leto-console/scripts/leto-check.sh`.

```sh
./scripts/leto-check.sh          # затронутые репозитории: configure+build+ctest
./scripts/leto-check.sh --full   # вся цепочка + nm-проверка выгрузки .so
```

## Что внутри

1. `leto-sync`-инвариант: сборка идёт по цепочке `LetoAPI → LetoCore → LetoOS → leto-console`;
   `LetoUI` в неё не входит, пока её не подключит `leto-console`.
2. Пресет и наличие тестов скрипт не хранит: пресет хоста берётся из
   `cmake --list-presets` (`linux-*` или `macos-*` по `uname -s`), `ctest`
   запускается, если в каталоге сборки есть `CTestTestfile.cmake`.
   `LETO_PRESET=<имя>` переопределяет выбор.
3. Проверка выгрузки игры (только `--full` и только на Linux: `STB_GNU_UNIQUE` —
   свойство glibc, в Mach-O такой категории нет; нужен собранный
   `Apps/linux-debug/<Game>/`):

```sh
nm -C "$LETO_PATH/Apps/linux-debug/Battleship/libBattleship.so" | grep ' u ' | wc -l   # 0
```

Ненулевой вывод означает, что `-fno-gnu-unique` не попал в финальный `.so`
(наследование опции цели и пресета игры — разные вещи).

## Правила

- Не запускать полный прогон в цикле. Итерация — сборка одного репозитория;
  `leto-check` — перед коммитом; `--full` — перед PR и при правках загрузчика/CMake.
- CI собирает STM32, Windows, Linux и macOS одной матрицей `build-and-pack`.
  Ветку загрузчика на `dlopen` компилируют строки `linux-st7735-debug` и
  `macos-st7735-debug`; STM32 и Windows её не видят. Правка загрузчика без
  локального Unix-прогона непроверена.
- Зависимости в этой джобе приходят через `FetchContent` (без `LETO_PATH`), поэтому
  она же прогоняет тесты `LetoOS` из `_deps/letoos-build`. `LETO_TEST_CONSOLE`
  указывает на эмулятор из той же сборки и делает E2E загрузчика обязательными: без
  него они пропускаются, не найдя консоль, и джоба зеленеет, не проверив загрузку игры.
- Задача готова, когда проверка зелёная. Дальше не перепроверять.

## Перезапуск упавшей джобы

- Только полный: `gh run rerun <id>`. `gh run rerun <id> --failed` на матричной
  `build-and-pack` отдаёт ложный `success`: в попытке выполняются лишь
  `Configure CMake` и `Build`, а `Run LetoOS tests`, `Install and Organize SDK` и
  `Upload Artifact` отсутствуют. Проверка — число шагов у джобы (14, не 5) и строка
  `100% tests passed out of N` в логе; зелёный чек без шага тестов ничего не значит.
- `FetchContent` тянет `LetoAPI`/`LetoCore`/`LetoOS` по `main` в момент configure.
  Красная джоба может быть от чужого коммита, который доехал после старта прогона:
  сверять сборку `_deps/*-src` с `origin/main` до поиска причины в своём диффе.
  Полный перезапуск переклонирует `main` и лечит такую рассинхронизацию сам.
