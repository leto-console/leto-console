#!/usr/bin/env python3
"""Макет и экспорт экранов LETO: 160x128 (ST7735, RGB565) и 128x64 (SSD1306, 1 бит).

Зависимостей нет — только стандартная библиотека, чтобы работать и в CI, и на
машине без Pillow. Три режима:

    leto_ui.py render  <spec.py> <out_dir>     # PNG 1x/4x + C++ массив битмапов
    leto_ui.py check   <spec.py> [--display ssd1306]
    leto_ui.py example <out_dir>               # макет из examples/menu_spec.py

Макет описывается питоном через Frame: сетка, элементы, палитра. Битмап
выгружается в формате BitmapData — по столбцам, младший бит = верхний пиксель.
"""
from __future__ import annotations

import math
import os
import struct
import sys
import zlib

DISPLAYS = {"st7735": (160, 128), "ssd1306": (128, 64)}

BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))

# 5x7, по одной строке на линию сетки. Достаточно для чисел и латиницы;
# кириллицу для прошивки берите из Base_6x6_Font, а не рисуйте заново.
FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11111", "00010", "00100", "00010", "00001", "10001", "01110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    " ": ["00000"] * 7,
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ",": ["00000", "00000", "00000", "00000", "01100", "00100", "01000"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "%": ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "[": ["01110", "01000", "01000", "01000", "01000", "01000", "01110"],
    "]": ["01110", "00010", "00010", "00010", "00010", "00010", "01110"],
    "<": ["00001", "00010", "00100", "01000", "00100", "00010", "00001"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "?": ["01110", "10001", "00001", "00010", "00100", "00000", "00100"],
    "*": ["00000", "10101", "01110", "11111", "01110", "10101", "00000"],
    "=": ["00000", "00000", "11111", "00000", "11111", "00000", "00000"],
    "'": ["00100", "00100", "00000", "00000", "00000", "00000", "00000"],
    '"': ["01010", "01010", "00000", "00000", "00000", "00000", "00000"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    "#": ["01010", "01010", "11111", "01010", "11111", "01010", "01010"],
}

# Палитры проверены на схлопывание в RGB565: соседние тона не сливаются.
PALETTES = {
    # Светлая тема: белый фон, чёрные чернила. На солнце контраст чёрного по
    # белому выше, чем наоборот, поэтому системный интерфейс рисуется так.
    "paper": {"fg": (0x00, 0x00, 0x00), "bg": (0xFF, 0xFF, 0xFF), "dim": (0x96, 0x96, 0x96),
              "accent": (0x00, 0x00, 0x00)},
    "mono": {"fg": (0xE8, 0xEA, 0xE6), "bg": (0x0D, 0x0F, 0x11), "dim": (0x7B, 0x81, 0x7B),
             "accent": (0xE8, 0xEA, 0xE6)},
    "phosphor": {"fg": (0x9B, 0xE3, 0x9B), "bg": (0x07, 0x12, 0x07), "dim": (0x4C, 0x7C, 0x4C),
                 "accent": (0xD9, 0xFF, 0xD9)},
    "amber": {"fg": (0xFF, 0xB0, 0x2E), "bg": (0x14, 0x0B, 0x00), "dim": (0x8A, 0x5C, 0x14),
              "accent": (0xFF, 0xE0, 0x9A)},
}


def to565(rgb):
    r, g, b = rgb
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def from565(value):
    r = (value >> 11) & 0x1F
    g = (value >> 5) & 0x3F
    b = value & 0x1F
    return (r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2)


class Frame:
    """Экран как сетка 1-битных точек + журнал закрашенных прямоугольников.

    Журнал нужен проверке: она знает, где стоит текст и элементы, не разбирая
    картинку пиксель за пикселем.
    """

    def __init__(self, width=160, height=128):
        self.w, self.h = width, height
        self.px = [[0] * width for _ in range(height)]
        self.marks = []

    # --- примитивы ---------------------------------------------------
    def p(self, x, y, v=1):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = v

    def rect(self, x0, y0, x1, y1, v=1):
        for y in range(max(int(y0), 0), min(int(y1), self.h - 1) + 1):
            row = self.px[y]
            for x in range(max(int(x0), 0), min(int(x1), self.w - 1) + 1):
                row[x] = v

    def frame(self, x0, y0, x1, y1, v=1):
        self.rect(x0, y0, x1, y0, v)
        self.rect(x0, y1, x1, y1, v)
        self.rect(x0, y0, x0, y1, v)
        self.rect(x1, y0, x1, y1, v)

    def shade(self, x0, y0, x1, y1, level, v=1):
        """Заполнение Байером 4x4. level 1..4 — 25/50/75/100 %."""
        if level <= 0:
            return
        limit = level * 4
        for y in range(max(int(y0), 0), min(int(y1), self.h - 1) + 1):
            brow = BAYER[y & 3]
            row = self.px[y]
            for x in range(max(int(x0), 0), min(int(x1), self.w - 1) + 1):
                if brow[x & 3] < limit:
                    row[x] = v

    def dotted(self, x0, x1, y, step=3, v=1, phase=0):
        for x in range(int(x0), int(x1) + 1):
            if (x + phase) % step == 0:
                self.p(x, y, v)

    def line(self, x0, y0, x1, y1, v=1):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.p(x0, y0, v)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, v=1, filled=True, level=None):
        for y in range(int(cy) - r, int(cy) + r + 1):
            for x in range(int(cx) - r, int(cx) + r + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + r:
                    if level is None:
                        self.p(x, y, v)
                    elif BAYER[y & 3][x & 3] < level * 4:
                        self.p(x, y, v)

    def round_rect(self, x0, y0, x1, y1, r=6, v=1, fill=True, t=2):
        """Скруглённый прямоугольник — основной блок системного интерфейса.

        Углы считаются по окружности, а не «ступенькой»: на радиусах 6–9 px
        ступенька на 1 бите читается как скол. `t` — толщина рамки при
        `fill=False`; внутренний радиус уменьшается на ту же величину, иначе
        рамка в углах расползается в две линии.
        """
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        if fill:
            for y in range(y0, y1 + 1):
                i = _round_inset(y, y0, y1, r)
                self.rect(x0 + i, y, x1 - i, y, v)
            return
        for y in range(y0, y1 + 1):
            oi = _round_inset(y, y0, y1, r)
            ii = _round_inset(y, y0 + t, y1 - t, max(0, r - t))
            a, b = x0 + oi, x1 - oi
            ia, ib = x0 + t + ii, x1 - t - ii
            if y < y0 + t or y > y1 - t or ib < ia:
                self.rect(a, y, b, y, v)
            else:
                self.rect(a, y, ia - 1, y, v)
                self.rect(ib + 1, y, b, y, v)

    def bitmap(self, rows, x, y, v=1, scale=1, name="sprite", optical=False):
        for j, line in enumerate(rows):
            for i, ch in enumerate(line):
                if ch in "#1":
                    if scale == 1:
                        self.p(x + i, y + j, v)
                    else:
                        self.rect(x + i * scale, y + j * scale,
                                  x + i * scale + scale - 1,
                                  y + j * scale + scale - 1, v)
        # Спрайт, а не блок компоновки: 11x9 не бывает кратен 4, и требование
        # сетки к глифу заставило бы растягивать значок под сетку.
        # `optical` — выравнивание по видимым чернилам: у кольца аватара
        # верхняя и нижняя строки пустые, и по рамке он встаёт на 1 px ниже.
        self.marks.append({"kind": "sprite", "name": name, "x": int(x), "y": int(y),
                           "w": len(rows[0]) * scale, "h": len(rows) * scale,
                           "optical": bool(optical)})

    def cover(self, x0, y0, x1, y1, name="overlay"):
        """Непрозрачный слой: то, что под ним, не читается и не проверяется.

        Панель и тост закрывают сцену целиком, поэтому наложение текста под
        ними — не ошибка, а смысл слоя. Проверяется только то, что нарисовано
        до слоя: элементы самого слоя живут по общим правилам.
        """
        self.marks.append({"kind": "cover", "name": name, "x": int(x0), "y": int(y0),
                           "w": int(x1) - int(x0) + 1, "h": int(y1) - int(y0) + 1,
                           "idx": len(self.marks)})

    def text(self, x, y, s, v=1, scale=1):
        for i, ch in enumerate(s.upper()):
            g = FONT.get(ch, FONT["?"])
            gx = x + i * 6 * scale
            if gx > self.w:
                break
            for j, line in enumerate(g):
                for k, c in enumerate(line):
                    if c == "1":
                        if scale == 1:
                            self.p(gx + k, y + j, v)
                        else:
                            self.rect(gx + k * scale, y + j * scale,
                                      gx + k * scale + scale - 1,
                                      y + j * scale + scale - 1, v)
        self.marks.append({"kind": "text", "name": s, "x": int(x), "y": int(y),
                           "w": text_width(s, scale), "h": 7 * scale})

    def block(self, name, x, y, w, h):
        """Элемент компоновки: для него действуют сетка 4 px и safe area.

        `strip=True` помечает полосу на всю ширину (строка меню с инверсией):
        такая полоса специально касается краёв экрана, поля применяются к
        содержимому внутри неё.
        """
        self.marks.append({"kind": "block", "name": name, "x": int(x), "y": int(y),
                           "w": int(w), "h": int(h), "strip": int(w) >= self.w})

    def text_right(self, x_right, y, s, v=1, scale=1):
        # x_right — последний допустимый пиксель, поэтому вычитаем полную
        # ширину: с `- w + 1` текст выходил на 1 px за поле.
        self.text(x_right - text_width(s, scale), y, s, v, scale)

    def text_center(self, cx, y, s, v=1, scale=1):
        self.text(cx - text_width(s, scale) // 2, y, s, v, scale)

    def crop(self, w, h):
        """Проверка макета в меньшем режиме: тот же макет, усечённый экран."""
        small = Frame(w, h)
        for y in range(min(h, self.h)):
            small.px[y] = self.px[y][:w] + [0] * max(0, w - self.w)
        small.marks = [m for m in self.marks if m["x"] < w and m["y"] < h]
        return small

    # --- экспорт -----------------------------------------------------
    def column_major(self):
        """Байты в порядке BitmapData: по столбцам, младший бит — верхний."""
        bpc = (self.h + 7) >> 3
        out = bytearray(bpc * self.w)
        for x in range(self.w):
            for y in range(self.h):
                if self.px[y][x]:
                    out[bpc * x + (y >> 3)] |= 1 << (y & 7)
        return bytes(out)

    def png(self, scale=1, palette="mono", display="st7735"):
        pal = PALETTES[palette]
        # Палитра задаёт цвета, display — только размер кадра. Жёсткая
        # «белым по чёрному» для ssd1306 молча теряла светлую тему.
        fg, bg = pal["fg"], pal["bg"]
        rows = []
        for y in range(self.h):
            line = bytearray()
            for x in range(self.w):
                colour = fg if self.px[y][x] else bg
                line.extend(colour * scale)
            for _ in range(scale):
                rows.append(bytes(line))
        return _png(self.w * scale, self.h * scale, rows)

    def ink(self):
        on = sum(sum(row) for row in self.px)
        return 100.0 * on / (self.w * self.h)


def text_width(s, scale=1):
    return max(0, len(s) * 6 * scale - scale)


def _round_inset(y, y0, y1, r):
    """Насколько строка y уже прямоугольника в скруглённых углах."""
    if r <= 0:
        return 0
    if y < y0 + r:
        dy = y0 + r - y
        return r - math.isqrt(max(0, r * r - dy * dy))
    if y > y1 - r:
        dy = y - (y1 - r)
        return r - math.isqrt(max(0, r * r - dy * dy))
    return 0


def _png(width, height, rows):
    raw = b"".join(b"\x00" + row for row in rows)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


# ---------------------------------------------------------------------------
# проверки
# ---------------------------------------------------------------------------
def check(frame, display="st7735", margin=4):
    """Возвращает список замечаний: выход за поле, наложения, некратность 4."""
    w, h = DISPLAYS[display]
    problems = []
    if (frame.w, frame.h) != (w, h):
        problems.append("макет %dx%d, а %s это %dx%d" % (frame.w, frame.h, display, w, h))

    covers = [m for m in frame.marks if m["kind"] == "cover"]

    def covered(m, idx):
        """Элемент нарисован до непрозрачного слоя и полностью им закрыт.

        Сравнение по порядку обязательно: слой скрывает только то, что уже
        нарисовано. Элементы самого слоя лежат в тех же координатах, и без
        этой проверки наложения внутри слоя проходили незамеченными.
        """
        return any(c["idx"] > idx and c["x"] <= m["x"] and c["y"] <= m["y"]
                   and m["x"] + m["w"] <= c["x"] + c["w"]
                   and m["y"] + m["h"] <= c["y"] + c["h"] for c in covers)

    hidden = set()
    for idx, m in enumerate(frame.marks):
        if m["kind"] == "cover":
            continue
        if covered(m, idx):
            hidden.add(idx)
            continue
        # safe area и сетка 4 px — про блоки компоновки и спрайты. Базовая
        # линия текста внутри полосы может стоять на 3 px: это оптическая
        # компенсация, а не нарушение сетки.
        left = 0 if m.get("strip") else margin
        right = w if m.get("strip") else w - margin
        if m["kind"] in ("block", "sprite"):
            if (m["x"] < left or m["y"] < margin) and not m.get("optical"):
                problems.append("%s в (%d,%d) заходит в safe area %d px"
                                % (m["name"], m["x"], m["y"], margin))
        if m["kind"] == "block":
            if not (m["x"] % 4 == 0 and m["y"] % 4 == 0
                    and m["w"] % 4 == 0 and m["h"] % 4 == 0):
                problems.append("%s: (%d,%d) %dx%d — не кратнo 4"
                                % (m["name"], m["x"], m["y"], m["w"], m["h"]))
        if m["x"] < left or m["x"] + m["w"] > right + (1 if m.get("strip") else 0):
            problems.append("%s (%dx%d) выходит за поле: x=%d..%d"
                            % (m["name"], m["w"], m["h"], m["x"], m["x"] + m["w"]))
        if m["y"] + m["h"] > h - margin:
            problems.append("%s (%dx%d) выходит за нижнее поле: низ %d"
                            % (m["name"], m["w"], m["h"], m["y"] + m["h"]))

    texts = [m for idx, m in enumerate(frame.marks)
             if m["kind"] == "text" and idx not in hidden]
    for i, a in enumerate(texts):
        for b in texts[i + 1:]:
            if (a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"]
                    and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]):
                problems.append("наложение текста: «%s» и «%s»" % (a["name"], b["name"]))
    return problems


def _build_for(spec, display):
    """Макет собирается под конкретный экран, а не обрезается: обрезка скрывает
    элементы, которые на 128x64 просто не помещаются."""
    w, h = DISPLAYS[display]
    return spec["build"](w, h)


def _load_spec(path):
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    namespace = {"__file__": path}
    with open(path, encoding="utf-8") as fh:
        exec(compile(fh.read(), path, "exec"), namespace)
    return namespace


def _render(spec_path, out_dir):
    spec = _load_spec(spec_path)
    frame = spec["build"]()
    os.makedirs(out_dir, exist_ok=True)
    name = spec.get("NAME", os.path.splitext(os.path.basename(spec_path))[0])
    palette = spec.get("PALETTE", "mono")
    display = spec.get("DISPLAY", "st7735")

    with open(os.path.join(out_dir, name + "_1x.png"), "wb") as fh:
        fh.write(frame.png(1, palette, display))
    with open(os.path.join(out_dir, name + "_4x.png"), "wb") as fh:
        fh.write(frame.png(4, palette, display))

    data = frame.column_major()
    header = os.path.join(out_dir, name + "_bitmap.h")
    with open(header, "w", encoding="utf-8") as fh:
        fh.write("/* %s: %dx%d, формат BitmapData (по столбцам, младший бит — верх) */\n"
                 % (name, frame.w, frame.h))
        fh.write("#pragma once\n#include <stdint.h>\n\n")
        fh.write("static const uint8_t %s_bitmap[%d] = {\n" % (name, len(data)))
        for i in range(0, len(data), 20):
            fh.write("    " + ",".join("0x%02X" % b for b in data[i:i + 20]) + ",\n")
        fh.write("};\n")
    print("%s: %dx%d, %d байт, ink %.1f%%" % (name, frame.w, frame.h, len(data), frame.ink()))

    warnings = check(frame, display)
    for w in warnings:
        print("WARN " + w)
    return 1 if warnings else 0


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    command = argv[1]
    if command == "render" and len(argv) >= 4:
        return _render(argv[2], argv[3])
    if command == "example":
        here = os.path.dirname(os.path.abspath(__file__))
        return _render(os.path.join(here, "..", "examples", "menu_spec.py"),
                       argv[2] if len(argv) > 2 else "out")
    if command == "check" and len(argv) >= 3:
        spec = _load_spec(argv[2])
        display = "st7735"
        if "--display" in argv:
            display = argv[argv.index("--display") + 1]
        frame = _build_for(spec, display)
        problems = check(frame, display)
        for p in problems:
            print("ERROR " + p)
        print("%s: %d замечаний, ink %.1f%%" % (display, len(problems), frame.ink()))
        return 1 if problems else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
