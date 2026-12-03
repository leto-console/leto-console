"""Системные слои: панель быстрых настроек (D) и уведомления (E1–E2).

Панель — скруглённая карточка поверх сцены. Скругления, поля и белая
подложка здесь не декор: на 1 бите это единственные признаки того, что
карточка лежит *над* экраном, а не является его частью.
"""
import kit
import screens

PANEL_X0, PANEL_Y0 = 74, 26
PANEL_X1, PANEL_Y1 = 159, 118
PANEL_R = 10


def _card(f, x0, y0, x1, y1, r, halo=3, to_edge=False):
    """Карточка поверх сцены: белая подложка, рамка 2 px, скруглённые углы.

    Белая подложка шире карточки на `halo` — это замена тени. Настоящая тень
    на 1 бите невозможна: дизеринг читается как грязь, а сплошной силуэт —
    как вторая рамка. Подложка делает то же, что тень: рвёт линии сцены,
    которые иначе сходятся с контуром карточки в одну линию.
    """
    rx1 = f.w - 1 if to_edge else x1 + halo
    f.cover(x0 - halo, y0 - halo, rx1, y1 + halo, "card")
    # Края подложки скруглены, как и сама карточка. У прижатой к кромке
    # панели правые углы уводятся за кадр: иначе скругление срезает подложку
    # у кромки и в углах остаются куски сцены, читающиеся как мусор.
    hx1 = f.w + halo if to_edge else x1 + halo
    f.round_rect(x0 - halo, y0 - halo, hx1, y1 + halo, r + halo, 0, fill=True)
    f.round_rect(x0, y0, x1, y1, r, 1, fill=False, t=2)


def screen_panel():
    f = screens.screen_list()

    # 86x93 — чуть больше половины кадра по ширине, вплотную к правой кромке. Начинается под пунктиром статус-
    # строки, поэтому аватар, модули и заряд остаются видны: переключатель
    # NRF24 оказывается прямо под своим значком, действие и результат рядом.
    _card(f, PANEL_X0, PANEL_Y0, PANEL_X1, PANEL_Y1, PANEL_R, to_edge=True)

    x = PANEL_X0 + 10
    f.bitmap(kit.BM_AVA0_ROUND, x, PANEL_Y0 + 5, 1, 1, "p-ava", optical=True)
    f.text(x + 24, PANEL_Y0 + 5, "RTIMUR", 1)
    f.text(x + 24, PANEL_Y0 + 14, "LOBBY 1", 1)
    f.dotted(x, PANEL_X1 - 12, PANEL_Y0 + 25, 3, 1)

    rows = [
        ("NRF24", "on"),
        ("SOUND", "off"),
        ("LIGHT", "3"),
        ("ACCOUNT", ">"),
        ("SYSTEM", ">"),
    ]
    y = PANEL_Y0 + 26
    for label, state in rows:
        f.text(x, y + 2, label, 1)
        if state == ">":
            f.bitmap(kit.ICON_CHEVRON_R, PANEL_X1 - 20, y + 1, 1)
        elif state in ("on", "off"):
            kit.check(f, PANEL_X1 - 20, y + 1, state == "on", 1, "chk:" + label)
        else:
            f.text_right(PANEL_X1 - 12, y + 2, state, 1)
        y += 11

    f.dotted(x, PANEL_X1 - 10, PANEL_Y1 - 13, 3, 1)
    f.text(x, PANEL_Y1 - 10, "B CLOSE", 1)
    return f


# ---------------------------------------------------------------------------
# E. Уведомление об игроке рядом — три способа всплыть
# ---------------------------------------------------------------------------
def toast_band():
    """E1. Полоса под статус-строкой — «системное событие».

    Укрывает ровно одну строку списка и зазор до следующей, поэтому под
    полосой не остаётся обрезанной строки. `A` ведёт в профиль игрока и
    уведомление не закрывает: полоса уходит сама по таймауту. У кнопки только
    значок: подпись `A — OPEN` уже стоит в подвале экрана, и второй раз в
    полосе она занимает 25 px ради того, чтобы повторить видимое.
    """
    f = screens.screen_list()
    ty0, ty1 = 23, 48
    f.cover(0, ty0, 159, ty1, "band")
    f.rect(0, ty0, 159, ty1, 0)
    f.rect(0, ty1, 159, ty1, 1)

    f.bitmap(kit.BM_AVA0_ROUND, 8, ty0 + 4, 1, 1, "b-ava", optical=True)
    f.text(32, ty0 + 3, "PLAYER NEAR", 1)
    f.text(32, ty0 + 12, "LOBBY 1", 1)

    f.bitmap(kit.NRF_READY, 120, ty0 + 8, 1, 1, "b-nrf")
    kit.button(f, 148, ty0 + 11, "A", 1)
    return f


def toast_card():
    """E2. Скруглённая карточка по центру верха — язык панели, но по центру."""
    f = screens.screen_list()
    x0, y0, x1, y1 = 12, 26, 147, 56
    _card(f, x0, y0, x1, y1, 9)

    f.bitmap(kit.BM_AVA0_ROUND, x0 + 7, y0 + 6, 1, 1, "c-ava", optical=True)
    f.text(x0 + 31, y0 + 6, "PLAYER NEAR", 1)
    f.text(x0 + 31, y0 + 15, "LOBBY 1", 1)

    f.bitmap(kit.NRF_READY, x1 - 40, y0 + 12, 1, 1, "c-nrf")
    kit.button(f, x1 - 10, y0 + 15, "A", 1)
    return f


SCREENS = [
    ("screen-panel", screen_panel),
    ("screen-toast", toast_band),
    ("screen-toast-card", toast_card),
]
