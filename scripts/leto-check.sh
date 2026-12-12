#!/usr/bin/env bash
# Единая точка проверки LETO: линтер базы знаний, затем сборка затронутых
# репозиториев по цепочке + ctest.
#
# Пресеты не перечислены списком: их отдаёт `cmake --list-presets`; пресет хоста
# в каждом репозитории один, тесты — по наличию CTestTestfile.cmake.
set -u

ROOT=$(cd -- "$(dirname -- "$0")/.." && pwd)

usage() {
    sed -n '2,6p' "$0" | sed 's/^# \{0,1\}//'
    cat <<'TXT'

    ./scripts/leto-check.sh                 ctx_lint + изменённые репозитории и всё, что ниже по цепочке
    ./scripts/leto-check.sh --full          ctx_lint + вся цепочка + проверка выгрузки игры из .so
    ./scripts/leto-check.sh --repo LetoOS   только указанные репозитории (можно несколько)
    ./scripts/leto-check.sh --no-tests      собрать без ctest
    ./scripts/leto-check.sh --issues        линтер дополнительно проверяет ссылки на issue (нужен gh)

Линтер базы знаний запускается всегда, включая --repo и --no-tests.
LETO_PRESET=<имя> переопределяет пресет для всех репозиториев.
TXT
}

LETO_PATH="${LETO_PATH:-$HOME/leto/}"
# Порядок = граф зависимостей: LetoUI линкуют и LetoOS, и leto-console,
# поэтому её правка пересобирает оба.
ORDER=(LetoAPI LetoCore LetoUI LetoOS leto-console)
MODE=changed
RUN_TESTS=1
LINT_ISSUES=
EXPLICIT=()

while [ $# -gt 0 ]; do
    case "$1" in
        --full) MODE=full; shift ;;
        --no-tests) RUN_TESTS=0; shift ;;
        --issues) LINT_ISSUES=1; shift ;;
        --repo) EXPLICIT+=("$2"); shift 2 ;;
        -h|--help) usage; exit 0 ;;
        *) echo "usage: leto-check.sh [--full] [--no-tests] [--issues] [--repo <name>]" >&2; exit 2 ;;
    esac
done

die() { printf 'FAIL %s\n' "$*" >&2; exit 1; }
log=$(mktemp)
trap 'rm -f "$log"' EXIT

run_logged() {   # run_logged <описание> <команда...>
    local desc=$1
    shift
    if ! "$@" >"$log" 2>&1; then
        tail -40 "$log" >&2
        die "$desc: см. лог выше"
    fi
}

# Линтер не зависит от LETO_PATH и соседних клонов, поэтому идёт первым: он же
# проверяет, что этот файл и AGENTS.md не разошлись. `--issues` требует gh и
# токен, поэтому включается флагом и в CI, а не по умолчанию.
lint() {
    echo "[lint] scripts/ctx_lint.py${LINT_ISSUES:+ --issues}"
    python3 "$ROOT/scripts/ctx_lint.py" "$ROOT" ${LINT_ISSUES:+--issues} \
        || die "lint: см. ERROR выше"
}

# Пресет текущей ОС: на Darwin макось, иначе linux. `condition` в пресетах
# прячет чужие платформы не везде (linux-пресеты безусловны), поэтому выбор по
# имени, а не «первый из списка».
host_preset_prefix() {
    case "$(uname -s)" in
        Darwin) printf 'macos' ;;
        *)      printf 'linux' ;;
    esac
}

preset_for() {   # $1 = каталог репозитория
    if [ -n "${LETO_PRESET:-}" ]; then
        printf '%s' "$LETO_PRESET"
        return 0
    fi
    ( cd "$1" && cmake --list-presets 2>/dev/null ) \
        | sed -n 's/^ *"\([^"]*\)".*/\1/p' | grep -m1 -e "^$(host_preset_prefix)"
}

# leto-console берётся из ROOT, а не из LETO_PATH: скрипт лежит в нём, и в worktree
# соседний клон — другая ветка. Иначе проверка собирала бы не тот код, что линтер.
repo_dir() {
    case "$1" in
        leto-console) printf '%s' "$ROOT" ;;
        *)            printf '%s/%s' "${LETO_PATH%/}" "$1" ;;
    esac
}

if [ ${#EXPLICIT[@]} -gt 0 ]; then
    SELECTED=("${EXPLICIT[@]}")
elif [ "$MODE" = full ]; then
    SELECTED=("${ORDER[@]}")
else
    # Изменился LetoCore — пересобирать нужно и всё, что от него зависит.
    first=$((${#ORDER[@]} - 1))
    for repo in "${ORDER[@]}"; do
        dir=$(repo_dir "$repo")
        [ -n "$(git -C "$dir" status --porcelain 2>/dev/null)" ] || continue
        for i in "${!ORDER[@]}"; do
            [ "${ORDER[$i]}" = "$repo" ] && [ "$i" -lt "$first" ] && first=$i
        done
    done
    if [ "$first" -eq $((${#ORDER[@]} - 1)) ]; then
        [ -n "$(git -C "$(repo_dir "${ORDER[-1]}")" status --porcelain 2>/dev/null)" ] \
            || { lint; echo "OK nothing to build (clean tree)"; exit 0; }
    fi
    SELECTED=("${ORDER[@]:$first}")
fi

lint

started=$(date +%s)
for repo in "${ORDER[@]}"; do
    printf '%s\n' "${SELECTED[@]}" | grep -qx "$repo" || continue
    dir=$(repo_dir "$repo")
    [ -d "$dir" ] || die "$repo: нет клона ($dir)"

    preset=$(preset_for "$dir")
    [ -n "$preset" ] || die "$repo: нет пресета $(host_preset_prefix)-* (cmake --list-presets)"
    build="$dir/build/$preset"

    if [ ! -d "$build" ]; then
        echo "[$repo] configure $preset"
        run_logged "$repo" bash -c "cd '$dir' && cmake --preset '$preset'"
    fi

    echo "[$repo] build $preset"
    run_logged "$repo" cmake --build "$build" -j

    if [ "$RUN_TESTS" = 1 ] && [ -f "$build/CTestTestfile.cmake" ]; then
        echo "[$repo] ctest"
        run_logged "$repo" ctest --test-dir "$build" --output-on-failure -Q
    fi
done

# STB_GNU_UNIQUE — свойство glibc: на Darwin такой символьной категории нет,
# и та же проверка там ничего не доказывает. Поэтому она выполняется на Linux.
if [ "$MODE" = full ] && [ "$(host_preset_prefix)" = linux ]; then
    for so in "$LETO_PATH"/Apps/linux-debug/*/*.so; do
        [ -e "$so" ] || continue
        uniques=$(nm -C "$so" | grep -c ' u ')
        [ "$uniques" -eq 0 ] || die "$(basename "$so"): $uniques STB_GNU_UNIQUE (нет -fno-gnu-unique)"
        echo "[dso] $(basename "$so") unloadable"
    done
fi

echo "OK $(( $(date +%s) - started ))s"
