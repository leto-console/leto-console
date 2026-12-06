#!/bin/bash

echo "[leto-console] Собираем проект..."
set -e

(
    cd "$(dirname "${BASH_SOURCE}")" || exit 1

    case "$(uname -s)" in
        Darwin) ./preset_setup.sh leto-console macos-st7735-debug ;;
        *)      ./preset_setup.sh leto-console linux-st7735-debug ;;
    esac

    ./preset_setup.sh leto-console stm32f411xe-st7735-debug
)
