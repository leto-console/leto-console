#!/usr/bin/env python3
"""Пересобрать макеты `docs/UI/assets` из спецификаций.

    python3 docs/UI/spec/render.py          # PNG 4x в docs/UI/assets
    python3 docs/UI/spec/render.py --check  # только проверки, без записи

Каждый экран — функция без аргументов, возвращающая `Frame`. Картинка
производная: правка макета — правка числа здесь, а не перерисовка PNG.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import calc  # noqa: E402
import overlays  # noqa: E402
import screens  # noqa: E402
from leto_ui import check  # noqa: E402

ASSETS = os.path.join(os.path.dirname(HERE), "assets")

SPECS = [
    ("screen-list", screens.screen_list),
    ("screen-hero", screens.screen_shelf),
    ("screen-grid", screens.screen_grid),
    ("screen-panel", overlays.screen_panel),
    ("screen-toast", overlays.toast_band),
    ("screen-toast-card", overlays.toast_card),
    ("calc-input", calc.screen_input),
    ("calc-result", calc.screen_result),
] + calc.PROG_SCREENS


def main(argv):
    write = "--check" not in argv
    problems = 0
    if write:
        os.makedirs(ASSETS, exist_ok=True)
    for name, build in SPECS:
        f = build()
        issues = check(f)
        problems += len(issues)
        for issue in issues:
            print("ERROR %s: %s" % (name, issue))
        if write:
            with open(os.path.join(ASSETS, name + ".png"), "wb") as fh:
                fh.write(f.png(4, "paper"))
        print("%-13s %dx%d  ink %.1f%%" % (name, f.w, f.h, f.ink()))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
