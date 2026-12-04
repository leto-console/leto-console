"""Три варианта монохромного стартового экрана 160x128 в ретро-стиле.

Белый фон, чёрный как второй цвет. Общая часть: статус-строка с аватаркой
пользователя и батареей, ниже — системный интерфейс (список, обложки, сетка).
Варианты различаются иерархией, а не декором.

    python3 retro-ui-poc/render.py
"""
import kit as p
from leto_ui import Frame

W, H = 160, 128
PAD = 6            # поля: 6 px, иначе скругления прилипают к рамке
STATUS_H = 23      # аватар 18 px + 2 px воздуха сверху и снизу
USER = "RTIMUR"

# Тулбар: аватар по центру вертикали, справа статусы модулей.
# Шаг между значками 13 px = 11 px ширина nRF + 2 px зазор.
# Кольцо 18 px содержит пустые строки сверху и снизу, поэтому по рамке
# центрировать нельзя: по видимым чернилам (16 px) сдвиг на 1 px вверх.
AVATAR_Y = 1


def status_bar(f, level=3, battery_x=139, nrf=True, sd=True):
    """Аватар и имя слева, статусы nRF24L01 / SD-карты и батарея справа.

    Аватар — BM_Ava0 в круглой маске: исходный ассет квадратный по углам
    (они залиты чёрным на 60-75 пикселей из 36), и на белом фоне диск
    читался как квадрат. Кольцо перерисовано окружностью, лицо — из ассета.

    Значки устройств отражают ExtDevicestatus: READY рисуется целиком,
    DISCONNECTED — вырезанным контуром того же габарита, чтобы строка
    не меняла ширину при отвале модуля.
    """
    f.bitmap(p.BM_AVA0_ROUND, PAD, AVATAR_Y, 1, 1, "avatar", optical=True)
    f.text(PAD + 24, 8, USER, 1)

    f.bitmap(p.NRF_READY if nrf else p.NRF_OFF, 106, 7, 1, 1, "nrf")
    f.bitmap(p.SD_READY if sd else p.SD_GAP, 123, 7, 1, 1, "sd")
    p.battery(f, battery_x, 8, 1, level)


def hairline(f, y, x0=0, x1=W - 1):
    f.rect(x0, y, x1, y, 1)


def dotted(f, y, x0=0, x1=W - 1):
    f.dotted(x0, x1, y, 3, 1)


# ---------------------------------------------------------------------------
# A. Список: строка на всю ширину, фокус инверсией
# ---------------------------------------------------------------------------
def screen_list():
    f = Frame(W, H)
    status_bar(f)
    dotted(f, 22)

    # Полоса 18 px + зазор 4 px = шаг 22. Четыре строки = 88 px: от y=25
    # до 113, подвал 115..127. Высота 20 px оставляла подвал без воздуха.
    rows = [("GAMES", "12", True), ("FILES", "", False),
            ("SYSTEM", "", False), ("DEBUG", "", False)]
    y = 25
    for label, badge, active in rows:
        if active:
            p.rr_fill(f, 3, y, W - 4, y + 17, 6, 1)
        else:
            p.rr_frame(f, 3, y, W - 4, y + 17, 6, 1, 2)
        v = 0 if active else 1
        f.text(11, y + 5, label, v)
        f.text_right(W - 11, y + 5, badge, v) if badge else None
        p.icon_chevron(f, W - 14, y + 4, v, "right")
        y += 22

    # подсказки кнопок: A — вход, B — назад
    p.button(f, PAD + 4, H - 12, "A", 1)
    f.text(PAD + 12, H - 15, "OPEN", 1)
    p.button(f, W - PAD - 30, H - 12, "B", 1)
    f.text(W - PAD - 22, H - 15, "BACK", 1)
    return f


# ---------------------------------------------------------------------------
# B. Обложки: главный экран консоли, фокус рамкой и приподнятой карточкой
# ---------------------------------------------------------------------------
ICON_NOISE = [
    "........",
    "..####..",
    ".#....#.",
    "#.##.##.",
    "#.#..#.#",
    "#.##.##.",
    ".#....#.",
    "..####..",
]

ICON_MAZE = [
    "########",
    "#......#",
    "#.####.#",
    "#.#..#.#",
    "#.#.##.#",
    "#......#",
    "########",
    "........",
]

ICON_TANK = [
    "...##...",
    "..####..",
    ".#####..",
    "#######.",
    "..#.#...",
    ".#####..",
    ".#.#.#..",
    "........",
]

ICON_SHIP = [
    "...#....",
    "..###...",
    ".#####..",
    "#######.",
    ".#####..",
    "..#.#...",
    ".#...#..",
    "........",
]


def card(f, x, y, w, h, icon, label, active):
    """Карточка с обложкой и подписью. Подпись внутри карточки, не поверх."""
    if active:
        p.rr_fill(f, x, y, x + w - 1, y + h - 1, 8, 1)
    else:
        p.rr_frame(f, x, y, x + w - 1, y + h - 1, 8, 1, 2)
    v = 0 if active else 1
    f.bitmap(icon, x + (w - 8) // 2, y + 6, v, 2)
    f.text_center(x + w // 2, y + h - 12, label, v)


def screen_shelf():
    """Герой-раскладка: крупная обложка слева, данные справа."""
    f = Frame(W, H)
    status_bar(f, level=2)
    dotted(f, 22)

    f.text(PAD, 24, "MY GAMES", 1)
    f.text_right(W - PAD, 24, "04", 1)

    # крупная обложка 48x64
    p.rr_fill(f, PAD, 33, PAD + 47, 33 + 60, 9, 1)
    f.bitmap(ICON_SHIP, PAD + 16, 45, 0, 2)

    tx = PAD + 56
    f.text(tx, 36, "BATTLESHIP", 1, 1)
    f.text(tx, 46, "TWO PLAYERS", 1)
    hairline(f, 56, tx, W - PAD)

    rows = [("LAST", "3 SEPT"), ("PLAYS", "128"), ("BEST", "07:42")]
    y = 61
    for key, val in rows:
        f.text(tx, y, key, 1)
        f.text_right(W - PAD, y, val, 1)
        y += 10

    p.dots(f, W // 2, 99, 3, 0)
    p.icon_chevron(f, W - PAD - 6, 93, 1, "right")

    p.button(f, PAD + 4, H - 9, "A", 1)
    f.text(PAD + 12, H - 12, "PLAY", 1)
    p.button(f, W - PAD - 30, H - 9, "B", 1)
    f.text(W - PAD - 22, H - 12, "BACK", 1)
    return f


# ---------------------------------------------------------------------------
# C. Сетка: три плитки в ряд, фокус — инверсия целой плитки
# ---------------------------------------------------------------------------
TILES = [
    ("SHIP", ICON_SHIP, True),
    ("MAZE", ICON_MAZE, False),
    ("TANK", ICON_TANK, False),
    ("NOISE", ICON_NOISE, False),
    ("MUSIC", ICON_MAZE, False),
    ("FILES", ICON_NOISE, False),
]


def screen_grid():
    f = Frame(W, H)
    status_bar(f, level=3)
    dotted(f, 22)

    tw, th, gap = 44, 36, 8          # 3*44 + 2*8 = 148 = ширина минус поля
    x0, y0 = PAD, 25
    for i, (label, icon, active) in enumerate(TILES):
        col, row = i % 3, i // 3
        x = x0 + col * (tw + gap)
        y = y0 + row * (th + gap)
        if active:
            p.rr_fill(f, x, y, x + tw - 1, y + th - 1, 9, 1)
        else:
            p.rr_frame(f, x, y, x + tw - 1, y + th - 1, 9, 1, 2)
        v = 0 if active else 1
        f.bitmap(icon, x + 14, y + 4, v, 2)
        f.text_center(x + tw // 2, y + 24, label, v)

    p.dots(f, W // 2, 104, 2, 0)
    hairline(f, H - 18)
    p.button(f, PAD + 4, H - 10, "A", 1)
    f.text(PAD + 12, H - 13, "OPEN", 1)
    f.text_right(W - PAD, H - 13, "MENU", 1)
    return f


SCREENS = [
    ("a_list", "A. Список — строка на всю ширину, фокус инверсией", screen_list),
    ("b_shelf", "B. Полка — приподнятая карточка, ряд превью", screen_shelf),
    ("c_grid", "C. Сетка — плитки 2x4, фокус целой плиткой", screen_grid),
]
