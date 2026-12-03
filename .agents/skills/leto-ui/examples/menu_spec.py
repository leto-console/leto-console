"""Пример макета главного экрана LETO: одна компоновка под оба дисплея.

Макет строится от переданных размеров, поэтому на 128x64 показывает меньше
строк, а не уезжает за край. Служит образцом стиля и регрессией для `check`.

    python3 .agents/skills/leto-ui/tool/leto_ui.py render \
        .agents/skills/leto-ui/examples/menu_spec.py out
"""
import leto_ui as ui

NAME = "menu"
DISPLAY = "st7735"
PALETTE = "mono"

ITEMS = [("GAMES", "12"), ("FILES", ""), ("SYSTEM", ""), ("DEBUG", "")]

STATUS_H = 12     # полоса статуса
CARD_H = 24       # карточка игры
ROW_H = 20        # строка меню


def build(w=160, h=128):
    f = ui.Frame(w, h)

    # Статус-строка: инверсия. Текст на базовой линии 3 — это оптическое
    # выравнивание внутри полосы 12 px, а не нарушение сетки.
    f.rect(0, 0, w - 1, STATUS_H - 1, 1)
    f.text(4, 3, "LETO", 0)
    f.text_center(w // 2 + 8, 3, "GUEST", 0)
    f.frame(w - 22, 3, w - 12, 8, 0)
    f.rect(w - 20, 4, w - 14, 7, 0)
    f.rect(w - 11, 5, w - 10, 6, 0)
    f.dotted(0, w - 1, STATUS_H, 3)

    # Меню: блок 16 px + зазор 4 px = строка 20 px. Число строк считается от
    # высоты, а не задано: иначе макет для 160x128 ломается на 128x64.
    y = 16
    reserve = CARD_H + 8
    rows = max(1, min(len(ITEMS), (h - y - reserve) // ROW_H))
    for i, (label, badge) in enumerate(ITEMS[:rows]):
        active = i == 0
        if active:
            f.rect(0, y, w - 1, y + 15, 1)
        v = 0 if active else 1
        f.text(8, y + 4, label, v)
        f.text_right(w - 8, y + 4, badge or ">", v)
        f.block("row:%s" % label, 0, y, w, 16)
        y += ROW_H

    # Карточка игры идёт сразу за меню, а не прижата к низу: при прижатии
    # между меню и карточкой остаётся немая полоса.
    card_y = y
    if card_y + CARD_H <= h - 4:
        f.dotted(0, w - 1, card_y - 4, 3)
        f.block("card:game", 4, card_y, 32, CARD_H)
        f.frame(4, card_y, 35, card_y + CARD_H - 1)
        f.bitmap(["00011000", "00111100", "01111110", "11011011",
                  "11111111", "01100110", "00111100", "00011000"],
                 12, card_y + 4, 1, 2, "sprite:ship")
        f.text(40, card_y + 3, "BATTLESHIP", 1)
        f.text(40, card_y + 12, "PRESS OK", 1)

    return f
