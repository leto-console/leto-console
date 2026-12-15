"""Экран калькулятора LETO 160x128, 1 бит, светлая тема.

Верхней строки нет: статус-бар показывается по нажатию кнопки меню, иначе
он тратит 23 px из 128 на то, что калькулятору не нужно.
"""
import kit as p
from leto_ui import FONT, Frame

W, H = 160, 128
PAD = 6

# Латинские `X` и `/` читаются как буква и дробь, а не как операция, поэтому
# умножение и деление — отдельные записи словаря.
EXTRA = {
    "\u00d7": ["00000", "10001", "01010", "00100", "01010", "10001", "00000"],
    "\u00f7": ["00000", "00100", "00000", "11111", "00000", "00100", "00000"],
    "\u00b1": ["00100", "00100", "11111", "00100", "00100", "00000", "11111"],
}


def glyph(ch):
    return EXTRA.get(ch) or FONT.get(ch.upper()) or FONT["?"]


def width(s, scale=1):
    return max(0, len(s) * 6 * scale - scale)


def text(f, x, y, s, v=1, scale=1, align="left"):
    w = width(s, scale)
    if align == "right":
        x -= w
    elif align == "center":
        x -= w // 2
    for i, ch in enumerate(s):
        for j, line in enumerate(glyph(ch)):
            for k, c in enumerate(line):
                if c == "1":
                    gx = x + i * 6 * scale + k * scale
                    gy = y + j * scale
                    f.rect(gx, gy, gx + scale - 1, gy + scale - 1, v)
    f.marks.append({"kind": "text", "name": s, "x": int(x), "y": int(y),
                    "w": w, "h": 7 * scale})


ICON_MENU = [
    "#########",
    ".........",
    "#########",
    ".........",
    "#########",
]

# Клавиатура 4x5: ключ 34x13, шаг 15. 4*34 + 3*2 = 142 = ширина минус поля;
# 5*13 + 4*2 = 73, от y=36 до 108. Дальше 4 px воздуха (109..112),
# подсказка 113..123 и снова 4 px до кромки. Зазор над подсказкой равен
# зазору под ней: именно неравных зазоров не хватало «воздуху» внизу.
KW, KH, GAP = 34, 13, 2
KX, KY = PAD, 36

FOOTER_Y = 115     # верх подписи 5x7: 115..121
FOOTER_CY = 118    # центр кружка r=5: 113..123, до кромки 4 px
TEXT_DY = 3   # (13 - 7) // 2: глиф по центру внутреннего поля, а не на рамке

KEYS = [
    ("AC", "fn"), ("DEL", "fn"), ("%", "fn"), ("\u00f7", "op"),
    ("7", "num"), ("8", "num"), ("9", "num"), ("\u00d7", "op"),
    ("4", "num"), ("5", "num"), ("6", "num"), ("-", "op"),
    ("1", "num"), ("2", "num"), ("3", "num"), ("+", "op"),
    ("\u00b1", "num"), ("0", "num"), (".", "num"), ("=", "eq"),
]


def key(f, x, y, label, pressed):
    """Клавиша 34x13: контур 2 px, нажатая — заливка.

    Инверсия — единственный признак нажатия, поэтому постоянно залитых
    клавиш на экране нет: залитая `=` либо врала бы про нажатие, либо
    делала бы собственное нажатие невидимым.
    """
    if pressed:
        p.rr_fill(f, x, y, x + KW - 1, y + KH - 1, 4, 1)
        text(f, x + KW // 2, y + TEXT_DY, label, 0, 1, "center")
    else:
        p.rr_frame(f, x, y, x + KW - 1, y + KH - 1, 4, 1, 2)
        text(f, x + KW // 2, y + TEXT_DY, label, 1, 1, "center")


def hint(f, letter, label, x, align="left"):
    """Подсказка кнопки: кружок r=5 с вырезанной буквой и подпись 5x7.

    Размер кружка консольный (`kit.button`), а не уменьшенный: в r=4 буква
    упирается в кольцо и на 1 бите сливается с ним в пятно. Подпись стоит на
    одной базовой линии с кружком, а не по его центру.
    """
    if align == "left":
        cx = x
        text(f, cx + 8, FOOTER_Y, label, 1)
    else:
        tx = x - width(label)
        cx = tx - 8
        text(f, tx, FOOTER_Y, label, 1)
    p.button(f, cx, FOOTER_CY, letter, 1, 5)


def status_bar(f):
    """Статус-строка по toolbar.md: аватар, модули, заряд, пунктир на y=22."""
    f.bitmap(p.BM_AVA0_ROUND, PAD, 1, 1, 1, "avatar", optical=True)
    text(f, PAD + 24, 8, "RTIMUR", 1)
    f.bitmap(p.NRF_READY, 106, 7, 1, 1, "nrf")
    f.bitmap(p.SD_READY, 123, 7, 1, 1, "sd")
    p.battery(f, 139, 8, 1, 3)
    f.dotted(0, W - 1, 22, 3, 1)


def screen_calculator(expression="", main="0", pressed=None):
    """`main` — крупная строка: то, что набирают, либо то, что получили.

    До `=` крупным идёт текущий ввод, а набранное выражение уходит мелкой
    строкой наверх. После `=` строки меняются местами по смыслу: мелкая
    показывает, из чего получен ответ, крупная — сам ответ.
    """
    f = Frame(W, H)

    # В строке только кнопка меню. Имя режима не пишется: клавиатура и так
    # показывает режим лучше любого слова, а `BASIC` справа лишь спорил
    # с иконкой за внимание, не отвечая ни на один вопрос.
    f.bitmap(ICON_MENU, PAD, 4, 1, 1, "menu")

    # Дисплей без рамки: контур вокруг чисел на 1 бите читается как ещё одна
    # клавиша. Делит его с клавиатурой воздух, а не линия. Результат в 2x,
    # а не в 3x: 21 px по высоте отжимали клавиатуру к подсказке, и низ
    # выглядел зажатым. 14 px хватает, чтобы результат читался крупнее
    # цифр на клавишах (7 px), но ниже он вдвое не упирается в сетку.
    text(f, W - PAD, 11, expression, 1, 1, "right")
    text(f, W - PAD, 20, main, 1, 2, "right")

    for i, (label, _kind) in enumerate(KEYS):
        row, col = divmod(i, 4)
        key(f, KX + col * (KW + GAP), KY + row * (KH + GAP),
            label, label == pressed)

    # A — выполнить (как `=`), B — удалить последний символ, дублируя DEL.
    # B справа: большой палец достаёт её не отпуская корпус, поэтому стереть
    # опечатку быстрее, чем тянуться к DEL во втором ряду клавиатуры.
    hint(f, "A", "ACTION", PAD + 4)
    hint(f, "B", "DEL", W - PAD, align="right")
    return f


def screen_input():
    """Ввод: 12+34, только что нажата 4."""
    return screen_calculator("12+", "34", "4")


def screen_result():
    """После =: ответ 46, клавиша = ещё подсвечена."""
    return screen_calculator("12+34", "46", "=")


SCREENS = [
    ("calc-input", screen_input),
    ("calc-result", screen_result),
]

# Программистский режим: тот же экран и та же сетка 4x5, но у каждой
# клавиши два значения. `B` — слой FN (у DEL своя клавиша в нижнем ряду),
# поэтому в нижнем ряду помещается циклическая кнопка системы счисления.
PROG_HEADER_Y = 3
PROG_BASES = ["HEX", "DEC", "BIN", "OCT"]
PROG_WORD_LABEL = {
    "INT8": "I8", "UINT8": "U8",
    "INT16": "I16", "UINT16": "U16",
    "INT32": "I32", "UINT32": "U32",
}


def prog_main_keys(base):
    return [
        ["7", "8", "9", "A"],
        ["4", "5", "6", "B"],
        ["1", "2", "3", "C"],
        ["0", "D", "E", "F"],
        ["AC", "DEL", base, "="],
    ]


def prog_fn_keys(base):
    return [
        ["AND", "OR", "I8", "U8"],
        ["XOR", "NOT", "I16", "U16"],
        ["<<", ">>", "I32", "U32"],
        ["+", "-", "\u00d7", "\u00f7"],
        ["AC", "DEL", base, "="],
    ]


def prog_main(f, s):
    """Крупная строка: 2x, если влезает; иначе 1x; длинный BIN — две строки."""
    maxw = W - 2 * PAD
    if width(s, 2) <= maxw:
        text(f, W - PAD, 20, s, 1, 2, "right")
    elif width(s, 1) <= maxw:
        text(f, W - PAD, 23, s, 1, 1, "right")
    else:
        words = s.split(" ")
        half = (len(words) + 1) // 2
        lines = [" ".join(words[:half]), " ".join(words[half:])]
        for y, line in zip((19, 27), lines):
            text(f, W - PAD, y, line, 1, 1, "right")


def screen_programmer(base="HEX", word="INT16", expression="", main="0",
                      pressed=None, layer="main"):
    f = Frame(W, H)
    f.bitmap(ICON_MENU, PAD, 4, 1, 1, "menu")
    text(f, W - PAD, PROG_HEADER_Y, base + " " + word, 1, 1, "right")
    text(f, W - PAD, 11, expression, 1, 1, "right")
    prog_main(f, main)

    rows = prog_fn_keys(base) if layer == "fn" else prog_main_keys(base)
    for r, row in enumerate(rows):
        for c, label in enumerate(row):
            key(f, KX + c * (KW + GAP), KY + r * (KH + GAP),
                label, label == pressed)

    hint(f, "A", "ACTION", PAD + 4)
    hint(f, "B", "FN", W - PAD, align="right")
    return f


def bin_grouped(value, bits):
    bits_str = format(value & ((1 << bits) - 1), "0%db" % bits)
    return " ".join(bits_str[i:i + 4] for i in range(0, bits, 4))


def screen_prog_input():
    """HEX/INT8: ввод операнда 5A после A5 OR, нажата A."""
    return screen_programmer("HEX", "INT8", "A5 OR", "5A", "A")


def screen_prog_fn():
    """Второй слой по B: побитовые, сдвиги, математика и разрядность."""
    return screen_programmer("HEX", "INT8", "A5 OR", "5A", "OR", "fn")


def screen_prog_result():
    """После =: A5 OR 5A = FF, в DEC/INT8 это -1."""
    return screen_programmer("DEC", "INT8", "A5 OR 5A", "-1", "=")


def screen_prog_bin():
    """Тот же ответ в BIN/INT8: байт целиком, по 4 бита."""
    return screen_programmer("BIN", "INT8", "A5 OR 5A",
                             bin_grouped(0xFF, 8), "=")


def screen_prog_oct():
    """Ответ в OCT/UINT16: разрядность видна по ведущим нулям."""
    return screen_programmer("OCT", "UINT16", "A5 OR 5A",
                             format(0xFF, "06o"), "=")


def screen_prog_long():
    """BIN/INT32: 32 бита в две строки 1x по 16 бит."""
    return screen_programmer("BIN", "INT32", "A5 OR 5A",
                             bin_grouped(0xFFFFFFFF, 32), "=")


PROG_SCREENS = [
    ("calc-programmer-input", screen_prog_input),
    ("calc-programmer-fn", screen_prog_fn),
    ("calc-programmer-result", screen_prog_result),
    ("calc-programmer-bin", screen_prog_bin),
    ("calc-programmer-oct", screen_prog_oct),
    ("calc-programmer-long", screen_prog_long),
]
