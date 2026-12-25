# -*- coding: utf-8 -*-
# ============================================================================
#  AVITO // MOD  —  Nothing OS style.  Один файл.
#
#  Локальный предпросмотр :  python main.py
#  Сгенерить конфиги сборки:  python main.py --emit
#  Собрать pack.zip        :  python main.py --pack
#  Самопроверка без Kivy   :  python main.py --selftest
#
#  Зависимости для запуска: kivy, certifi (certifi не обязателен)
# ============================================================================
import os
import sys
import io
import json
import time
import hashlib
import zipfile
import ssl
import threading
import urllib.request

APP_TITLE = "AVITO MOD"
PKG_NAME = "avitomod"
PKG_DOMAIN = "org.nothingstyle"
APP_VERSION = "1.0.0"

# URL пака. Меняется прямо в приложении (профиль) и хранится локально.
DEFAULT_PACK_URL = "https://github.com/USER/avito-mod/releases/latest/download/pack.zip"

# ---------------------------------------------------------------------------
#  ПАЛИТРА (Nothing OS: монохром + одна красная точка)
# ---------------------------------------------------------------------------
BLACK = (0, 0, 0, 1)
FG = (1, 1, 1, 1)
GREY = (0.54, 0.54, 0.56, 1)
DIM = (0.30, 0.30, 0.32, 1)
SURF = (0.078, 0.078, 0.086, 1)
SURF2 = (0.125, 0.125, 0.137, 1)
RED = (0.843, 0.098, 0.129, 1)


def hex2rgba(h, a=1.0):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    n = int(h, 16)
    return (((n >> 16) & 255) / 255.0, ((n >> 8) & 255) / 255.0, (n & 255) / 255.0, a)


# ---------------------------------------------------------------------------
#  ТОЧЕЧНО-МАТРИЧНЫЙ ШРИФТ (свой, без внешних ttf — NDot-подобный)
#  5x7 : заголовки, проценты.  3x5 : цены.
# ---------------------------------------------------------------------------
DOT5 = {
    " ": (0, 0, 0, 0, 0, 0, 0),
    "0": (14, 17, 19, 21, 25, 17, 14), "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 2, 4, 8, 31), "3": (31, 2, 4, 2, 1, 17, 14),
    "4": (2, 6, 10, 18, 31, 2, 2), "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14), "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14), "9": (14, 17, 17, 15, 1, 2, 12),
    "A": (14, 17, 17, 31, 17, 17, 17), "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14), "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31), "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15), "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14), "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17), "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17), "N": (17, 25, 21, 19, 17, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14), "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13), "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30), "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14), "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 27, 17), "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4), "Z": (31, 1, 2, 4, 8, 16, 31),
    ".": (0, 0, 0, 0, 0, 12, 12), ",": (0, 0, 0, 0, 12, 12, 8),
    ":": (0, 12, 12, 0, 12, 12, 0), "-": (0, 0, 0, 31, 0, 0, 0),
    "_": (0, 0, 0, 0, 0, 0, 31), "/": (1, 2, 2, 4, 8, 8, 16),
    "%": (25, 26, 4, 8, 22, 6, 0), "+": (0, 4, 4, 31, 4, 4, 0),
    "!": (4, 4, 4, 4, 4, 0, 4), "?": (14, 17, 1, 2, 4, 0, 4),
    "*": (0, 10, 4, 31, 4, 10, 0), "(": (2, 4, 8, 8, 8, 4, 2),
    ")": (8, 4, 2, 2, 2, 4, 8), "=": (0, 0, 31, 0, 31, 0, 0),
    "\u20bd": (30, 17, 17, 30, 16, 28, 16),
}
DOT3 = {
    " ": (0, 0, 0, 0, 0),
    "0": (7, 5, 5, 5, 7), "1": (2, 6, 2, 2, 7), "2": (7, 1, 7, 4, 7),
    "3": (7, 1, 7, 1, 7), "4": (5, 5, 7, 1, 1), "5": (7, 4, 7, 1, 7),
    "6": (7, 4, 7, 5, 7), "7": (7, 1, 1, 1, 1), "8": (7, 5, 7, 5, 7),
    "9": (7, 5, 7, 1, 7), ".": (0, 0, 0, 0, 2), "-": (0, 0, 7, 0, 0),
    "/": (1, 1, 2, 4, 4), "%": (5, 1, 2, 4, 5),
    "\u20bd": (6, 5, 6, 7, 4),
}

# ---------------------------------------------------------------------------
#  ДАННЫЕ ЛЕНТЫ (используются и как содержимое пака)
# ---------------------------------------------------------------------------
SEED = [
    ["iPhone 13 128 ГБ, синий", 32500, "ТехноМаркет", "Москва", "Электроника", "phone", 0.78, 1240, 1],
    ["Велосипед горный Stels Navigator", 12500, "Ринат", "Казань", "Транспорт", "bike", 0.75, 860, 0],
    ["Диван угловой IKEA Friheten", 18000, "Марина", "Санкт-Петербург", "Для дома", "sofa", 1.25, 2100, 1],
    ["PlayStation 5 Slim + 2 геймпада", 41900, "GameZone", "Москва", "Электроника", "game", 1.00, 3400, 0],
    ["Куртка зимняя The North Face", 7400, "Аня", "Екатеринбург", "Одежда", "jacket", 0.72, 410, 0],
    ["Гитара Fender Squier Strat", 21000, "Павел", "Новосибирск", "Хобби", "guitar", 0.68, 720, 0],
    ["Шины зимние Nokian R16, 4 шт", 14200, "Шинный двор", "Пермь", "Транспорт", "tire", 1.10, 530, 0],
    ["Кроссовки Nike Air Max 90", 6900, "Кирилл", "Москва", "Одежда", "shoe", 1.00, 980, 0],
    ["Кофемашина DeLonghi Magnifica", 24500, "Ольга", "Краснодар", "Для дома", "coffee", 0.80, 1520, 1],
    ["Палатка Tramp 4-местная", 8300, "Дмитрий", "Уфа", "Спорт", "tent", 1.20, 340, 0],
    ['Монитор LG 27" 165 Гц', 19900, "ТехноМаркет", "Москва", "Электроника", "monitor", 1.30, 2750, 0],
    ["Самокат электро Kugoo M4", 27000, "Ильдар", "Самара", "Транспорт", "scooter", 0.74, 1180, 0],
    ["Часы Casio G-Shock", 9800, "Артём", "Ростов", "Одежда", "watch", 1.00, 640, 0],
    ["Монстера 120 см", 4500, "Цветы у моря", "Сочи", "Для дома", "plant", 0.70, 290, 0],
    ["MacBook Air M1 8/256", 54000, "ТехноМаркет", "Москва", "Электроника", "laptop", 1.28, 4300, 1],
    ["Фотоаппарат Canon R50", 58900, "ФотоПро", "Москва", "Электроника", "camera", 0.95, 1870, 0],
]
CATS = ["Все", "Электроника", "Транспорт", "Для дома", "Одежда", "Спорт", "Хобби"]

DEFAULT_THEME = {
    "accent": "#D71921",
    "bg": "#000000",
    "fg": "#FFFFFF",
    "stroke": 2.2,
    "bar_h": 64,
    "gap": 8,
    "thumb_radius": 12,
    "price_dot": 1.9,
    "show_views": True,
}


def money(n):
    return "{:,}".format(int(n)).replace(",", " ") + "\u20bd"


def seed_items():
    out = []
    for i, r in enumerate(SEED):
        out.append({
            "id": i, "title": r[0], "price": r[1], "seller": r[2], "city": r[3],
            "cat": r[4], "kind": r[5], "aspect": r[6], "views": r[7], "top": r[8],
            "likes": 20 + (i * 37) % 180,
        })
    return out


# ---------------------------------------------------------------------------
#  ПАК: сборка / чтение / запись
# ---------------------------------------------------------------------------
def make_pack_bytes():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("theme.json", json.dumps(DEFAULT_THEME, ensure_ascii=False, indent=2))
        z.writestr("seed.json", json.dumps(seed_items(), ensure_ascii=False, indent=2))
        z.writestr("manifest.json", json.dumps(
            {"version": APP_VERSION, "built": int(time.time())}, ensure_ascii=False, indent=2))
    return buf.getvalue()


BUILDOZER_SPEC = """[app]
title = {title}
package.name = {name}
package.domain = {domain}
source.dir = .
source.include_exts = py,json,png,jpg,kv,ttf
version = {version}
requirements = python3,kivy==2.3.0,certifi
orientation = portrait
fullscreen = 0
presplash.color = #000000
android.api = 34
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = True
android.permissions = INTERNET
# android.ndk = 25b
# android.archs = arm64-v8a, armeabi-v7a

[buildozer]
log_level = 2
warn_on_root = 1
"""

WORKFLOW_YML = """name: build-apk
on:
  workflow_dispatch:
  push:
    branches: [main]
    tags: ['v*']
permissions:
  contents: write
jobs:
  build:
    runs-on: ubuntu-22.04
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: '17'
      - name: system deps
        run: |
          sudo apt-get update
          sudo apt-get install -y zip unzip autoconf automake libtool pkg-config \\
            zlib1g-dev libncurses-dev libffi-dev libssl-dev libltdl-dev ccache
          python -m pip install --upgrade pip wheel setuptools
          pip install buildozer cython==0.29.36
      - name: emit build config
        run: python main.py --emit
      - name: make pack
        run: python main.py --pack
      - name: cache buildozer
        uses: actions/cache@v4
        with:
          path: |
            ~/.buildozer
            .buildozer
          key: buildozer-${{ hashFiles('main.py') }}
      - name: build apk
        run: buildozer -v android debug
      - uses: actions/upload-artifact@v4
        with:
          name: avito-mod
          path: |
            bin/*.apk
            dist/pack.zip
      - name: release
        if: startsWith(github.ref, 'refs/tags/')
        uses: softprops/action-gh-release@v2
        with:
          files: |
            bin/*.apk
            dist/pack.zip
"""


def do_emit():
    spec = BUILDOZER_SPEC.format(title=APP_TITLE, name=PKG_NAME,
                                 domain=PKG_DOMAIN, version=APP_VERSION)
    with open("buildozer.spec", "w", encoding="utf-8") as f:
        f.write(spec)
    os.makedirs(os.path.join(".github", "workflows"), exist_ok=True)
    p = os.path.join(".github", "workflows", "build.yml")
    with open(p, "w", encoding="utf-8") as f:
        f.write(WORKFLOW_YML)
    print("OK  buildozer.spec")
    print("OK  " + p)
    return 0


def do_pack():
    os.makedirs("dist", exist_ok=True)
    data = make_pack_bytes()
    p = os.path.join("dist", "pack.zip")
    with open(p, "wb") as f:
        f.write(data)
    print("OK  {}  {} bytes".format(p, len(data)))
    print("sha256 " + hashlib.sha256(data).hexdigest())
    return 0


def do_selftest():
    assert len(DOT5["A"]) == 7 and len(DOT3["7"]) == 5
    for ch, g in DOT5.items():
        assert all(0 <= b < 32 for b in g), ch
    for ch, g in DOT3.items():
        assert all(0 <= b < 8 for b in g), ch
    data = make_pack_bytes()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = z.namelist()
        assert "theme.json" in names and "seed.json" in names
        assert len(json.loads(z.read("seed.json"))) == len(SEED)
    assert money(12500).startswith("12 500")
    print("OK  fonts {} / {}".format(len(DOT5), len(DOT3)))
    print("OK  pack {} bytes, {} items".format(len(data), len(SEED)))
    return 0


# ===========================================================================
#  НИЖЕ — GUI. Kivy импортируется только здесь, чтобы --emit/--pack/--selftest
#  работали на голом python3 (в CI это критично).
# ===========================================================================
def run_app():
    from kivy.config import Config
    Config.set("graphics", "multisamples", "0")
    Config.set("input", "mouse", "mouse,multitouch_on_demand")

    from kivy.app import App
    from kivy.core.window import Window
    from kivy.clock import Clock
    from kivy.metrics import dp, sp
    from kivy.utils import platform
    from kivy.graphics import (Color, Rectangle, RoundedRectangle, Ellipse, Line,
                               PushMatrix, PopMatrix, Rotate)
    from kivy.uix.widget import Widget
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.floatlayout import FloatLayout
    from kivy.uix.anchorlayout import AnchorLayout
    from kivy.uix.scrollview import ScrollView
    from kivy.uix.label import Label
    from kivy.uix.textinput import TextInput
    from kivy.uix.screenmanager import ScreenManager, Screen, NoTransition
    from kivy.uix.behaviors import ButtonBehavior

    try:
        import certifi
        CA = certifi.where()
    except Exception:
        CA = None

    if platform != "android":
        Window.size = (400, 800)
    Window.clearcolor = BLACK
    try:
        Window.softinput_mode = "below_target"
    except Exception:
        pass

    TH = dict(DEFAULT_THEME)
    ACC = hex2rgba(TH["accent"])
    STROKE = dp(1.15)

    # ---------------------------------------------------------------- utils
    def lbl(text, size=12.5, color=FG, bold=False, halign="left", height=None,
            lines=0, width=None):
        L = Label(text=text, font_size=sp(size), color=color, bold=bold,
                  halign=halign, valign="middle", markup=False)
        L.bind(size=lambda w, *a: setattr(w, "text_size", (w.width, w.height)))
        if height is not None:
            L.size_hint_y = None
            L.height = dp(height)
        if lines:
            L.max_lines = lines
            L.shorten = True
            L.shorten_from = "right"
        if width is not None:
            L.size_hint_x = None
            L.width = dp(width)
        return L

    class Hair(Widget):
        """Волосяная линия 1px."""
        def __init__(self, color=DIM, vertical=False, **kw):
            super().__init__(**kw)
            self.color = color
            self.vertical = vertical
            if vertical:
                self.size_hint_x = None
                self.width = dp(1)
            else:
                self.size_hint_y = None
                self.height = dp(1)
            self.bind(pos=self._d, size=self._d)

        def _d(self, *a):
            self.canvas.clear()
            with self.canvas:
                Color(*self.color)
                Rectangle(pos=self.pos, size=self.size)

    class DotText(Widget):
        """Точечно-матричный текст. Свой рендер — внешние шрифты не нужны."""
        def __init__(self, text="", small=False, dot=4.2, color=FG,
                     autofit=True, height=None, **kw):
            super().__init__(**kw)
            self._t = text.upper() if not small else text
            self.small = small
            self.dot = dp(dot)
            self.color = color
            self.autofit = autofit
            if height is not None:
                self.size_hint_y = None
                self.height = dp(height)
            self.bind(pos=self._d, size=self._d)
            Clock.schedule_once(self._d, 0)

        def set_text(self, t):
            t = t.upper() if not self.small else t
            if t != self._t:
                self._t = t
                self._d()

        def set_color(self, c):
            self.color = c
            self._d()

        def natural(self):
            cols, rows = (3, 5) if self.small else (5, 7)
            pitch = self.dot * 1.9
            n = max(1, len(self._t))
            return (n * (cols + 1) * pitch - pitch, rows * pitch)

        def _d(self, *a):
            self.canvas.clear()
            if not self._t:
                return
            tbl = DOT3 if self.small else DOT5
            cols, rows = (3, 5) if self.small else (5, 7)
            n = len(self._t)
            pitch = self.dot * 1.9
            need = n * (cols + 1) * pitch - pitch
            avail = self.width if self.width > 2 else need
            if self.autofit and need > avail:
                pitch = max(dp(0.7), avail / float(n * (cols + 1) - 1))
            d = pitch / 1.9
            w = n * (cols + 1) * pitch - pitch
            h = rows * pitch
            x0 = self.x + max(0.0, (self.width - w) / 2.0)
            y0 = self.y + max(0.0, (self.height - h) / 2.0)
            with self.canvas:
                Color(*self.color)
                for i, ch in enumerate(self._t):
                    g = tbl.get(ch) or tbl.get("?") or (0,) * rows
                    for r in range(rows):
                        bits = g[r] if r < len(g) else 0
                        if not bits:
                            continue
                        for c in range(cols):
                            if bits & (1 << (cols - 1 - c)):
                                Ellipse(pos=(x0 + i * (cols + 1) * pitch + c * pitch,
                                             y0 + (rows - 1 - r) * pitch),
                                        size=(d, d))

    # ------------------------------------------------------------- иконки
    def heart_pts(cx, cy, s, n=44):
        import math
        pts = []
        for i in range(n + 1):
            t = math.pi * 2 * i / n
            x = 16 * math.sin(t) ** 3
            y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            pts += [cx + x * s / 17.0, cy + y * s / 17.0]
        return pts

    class Icon(Widget):
        def __init__(self, name, size=26, color=FG, width=None, fill=False, **kw):
            super().__init__(**kw)
            self.size_hint = (None, None)
            self.size = (dp(size), dp(size))
            self.name = name
            self.color = color
            self.lw = dp(width) if width else STROKE
            self.fill = fill
            self.bind(pos=self._d, size=self._d)
            Clock.schedule_once(self._d, 0)

        def _d(self, *a):
            self.canvas.clear()
            x, y, S = self.x, self.y, self.width
            u = S / 24.0

            def P(px, py):
                return (x + px * u, y + (24 - py) * u)

            def L(pts, close=False, w=None):
                flat = []
                for i in range(0, len(pts), 2):
                    flat += list(P(pts[i], pts[i + 1]))
                Line(points=flat, width=w or self.lw, close=close,
                     cap="round", joint="round")

            def C(cx, cy, r, w=None):
                px, py = P(cx, cy)
                Line(circle=(px, py, r * u), width=w or self.lw)

            with self.canvas:
                Color(*self.color)
                n = self.name
                if n == "home":
                    L([3, 11.3, 12, 4, 21, 11.3, 21, 20, 15.5, 20, 15.5, 14.5,
                       8.5, 14.5, 8.5, 20, 3, 20], close=True)
                    if self.fill:
                        Color(*self.color)
                        Rectangle(pos=P(3, 20), size=(18 * u, 8.7 * u))
                elif n == "heart":
                    px, py = P(12, 12.4)
                    pts = heart_pts(px, py, 10.2 * u)
                    if self.fill:
                        Line(points=pts, width=self.lw * 1.9, close=True,
                             cap="round", joint="round")
                    else:
                        Line(points=pts, width=self.lw, close=True,
                             cap="round", joint="round")
                elif n == "cart":
                    L([3.5, 5, 6, 5, 7.8, 15.2, 18.6, 15.2, 20.5, 8.4, 7, 8.4])
                    C(9.6, 19.2, 1.35)
                    C(17.2, 19.2, 1.35)
                elif n == "user":
                    C(12, 8.2, 4.0)
                    L([4, 21, 5.4, 17.4, 8.6, 15.4, 15.4, 15.4, 18.6, 17.4, 20, 21])
                elif n == "people":
                    C(9, 8.4, 3.2)
                    L([2.6, 20.4, 3.8, 17.2, 6.4, 15.6, 11.6, 15.6, 14.2, 17.2, 15.4, 20.4])
                    C(17.2, 8.0, 2.4)
                    L([17.4, 15.4, 20, 16.6, 21.4, 19.6])
                elif n == "search":
                    C(11, 10.6, 6.6)
                    L([15.8, 15.4, 20.6, 20.2])
                elif n == "clock":
                    C(12, 12, 8.6)
                    L([12, 6.8, 12, 12, 15.4, 14.2])
                elif n == "x":
                    L([6.5, 6.5, 17.5, 17.5])
                    L([17.5, 6.5, 6.5, 17.5])
                elif n == "back":
                    L([20, 12, 4.6, 12])
                    L([10.4, 5.8, 4.2, 12, 10.4, 18.2])
                elif n == "play":
                    L([8.5, 5.6, 18, 12, 8.5, 18.4], close=True)
                elif n == "tag":
                    L([3.4, 12.6, 3.4, 3.6, 12.4, 3.6, 20.8, 12, 12.4, 20.4], close=True)
                    C(7.6, 7.8, 1.1)
                elif n == "box":
                    L([12, 3.2, 20.4, 7.6, 20.4, 16.4, 12, 20.8, 3.6, 16.4, 3.6, 7.6], close=True)
                    L([3.6, 7.6, 12, 12, 20.4, 7.6])
                    L([12, 12, 12, 20.8])
                elif n == "down":
                    L([12, 3.6, 12, 15.4])
                    L([6.6, 10.2, 12, 15.6, 17.4, 10.2])
                    L([4.4, 20.2, 19.6, 20.2])
                elif n == "check":
                    L([4.6, 12.4, 9.6, 17.4, 19.4, 6.6])
                elif n == "warn":
                    L([12, 3.6, 21.2, 19.6, 2.8, 19.6], close=True)
                    L([12, 9.4, 12, 14.2])
                    C(12, 17.0, 0.55)

    class Tap(ButtonBehavior, FloatLayout):
        """Nothing-кнопка: волосяная рамка, при нажатии заливается белым."""
        def __init__(self, text="", primary=False, height=52, dot=2.5,
                     on_tap=None, small=False, **kw):
            super().__init__(**kw)
            self.size_hint_y = None
            self.height = dp(height)
            self.primary = primary
            self.on_tap = on_tap
            self.dt = DotText(text, small=small, dot=dot, height=height,
                              color=BLACK if primary else FG)
            self.dt.size_hint_x = 1
            self.dt.pos_hint = {"x": 0, "center_y": 0.5}
            self.add_widget(self.dt)
            self.bind(pos=self._d, size=self._d)
            Clock.schedule_once(self._d, 0)

        def set_text(self, t):
            self.dt.set_text(t)

        def _d(self, *a):
            self.canvas.before.clear()
            with self.canvas.before:
                if self.primary or self.state == "down":
                    Color(*(FG if self.state == "down" and not self.primary else ACC))
                    RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])
                else:
                    Color(*DIM)
                    Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(14)),
                         width=dp(0.9))
            self.dt.set_color(BLACK if (self.primary or self.state == "down") else FG)

        def on_press(self):
            self._d()

        def on_release(self):
            self._d()
            if self.on_tap:
                self.on_tap()

    class IconTap(ButtonBehavior, FloatLayout):
        def __init__(self, name, size=26, box=40, color=FG, on_tap=None,
                     fill=False, **kw):
            super().__init__(**kw)
            self.size_hint = (None, None)
            self.size = (dp(box), dp(box))
            self.ic = Icon(name, size=size, color=color, fill=fill)
            self.ic.pos_hint = {"center_x": 0.5, "center_y": 0.5}
            self.add_widget(self.ic)
            self.on_tap = on_tap

        def on_release(self):
            if self.on_tap:
                self.on_tap()

    # --------------------------------------------------------- превью товара
    class Thumb(Widget):
        def __init__(self, item, radius=12, **kw):
            super().__init__(**kw)
            self.it = item
            self.radius = dp(radius)
            self.bind(pos=self._d, size=self._d)
            Clock.schedule_once(self._d, 0)

        def _d(self, *a):
            self.canvas.clear()
            x, y, W, H = self.x, self.y, self.width, self.height
            if W < 4 or H < 4:
                return
            it = self.it
            u = min(W, H) / 100.0

            def P(px, py):
                return (x + W * px / 100.0, y + H * py / 100.0)

            def RR(px, py, pw, ph, r=3):
                ax, ay = P(px, py)
                RoundedRectangle(pos=(ax, ay), size=(W * pw / 100.0, H * ph / 100.0),
                                 radius=[dp(r)])

            def CC(px, py, r, w=None):
                ax, ay = P(px, py)
                Line(circle=(ax, ay, r * u), width=w or dp(1.6))

            def LL(pts, close=False, w=None):
                flat = []
                for i in range(0, len(pts), 2):
                    flat += list(P(pts[i], pts[i + 1]))
                Line(points=flat, width=w or dp(1.6), close=close,
                     cap="round", joint="round")

            with self.canvas:
                Color(*SURF)
                RoundedRectangle(pos=(x, y), size=(W, H), radius=[self.radius])
                # точечная сетка — «глиф» Nothing
                Color(1, 1, 1, 0.10)
                seed = it["id"] * 7 + 3
                for r in range(8):
                    for c in range(6):
                        k = (seed + r * 6 + c * 11) % 17
                        if k < 6:
                            continue
                        d = dp(0.9 + (k % 4) * 0.5)
                        ax = x + W * (c + 0.5) / 6.0
                        ay = y + H * (r + 0.5) / 8.0
                        Ellipse(pos=(ax - d / 2, ay - d / 2), size=(d, d))
                Color(1, 1, 1, 0.92)
                k = it["kind"]
                if k == "phone":
                    RR(36, 18, 28, 64, 6); Color(*SURF); RR(40, 26, 20, 46, 3)
                elif k == "bike":
                    CC(28, 34, 17); CC(72, 34, 17)
                    LL([28, 34, 44, 66, 64, 66, 72, 34]); LL([44, 66, 58, 66])
                elif k == "sofa":
                    RR(16, 30, 68, 26, 7); Color(1, 1, 1, 0.55); RR(22, 52, 56, 18, 6)
                elif k == "game":
                    RR(18, 36, 64, 28, 12); Color(*SURF)
                    CC(33, 50, 4, dp(1.2)); CC(67, 54, 3, dp(1.2)); CC(73, 45, 3, dp(1.2))
                elif k == "jacket":
                    LL([38, 82, 50, 74, 62, 82, 80, 70, 72, 54, 66, 58, 66, 20,
                        34, 20, 34, 58, 28, 54, 20, 70], close=True)
                elif k == "guitar":
                    CC(41, 36, 22, dp(2.4)); Color(*SURF); CC(41, 36, 7, dp(1.4))
                    Color(1, 1, 1, 0.92); LL([56, 52, 72, 84], w=dp(3.2))
                elif k == "tire":
                    CC(50, 50, 32, dp(2.6)); Color(*SURF); CC(50, 50, 14, dp(1.6))
                    Color(1, 1, 1, 0.92)
                    LL([50, 82, 50, 68]); LL([50, 32, 50, 18])
                    LL([18, 50, 32, 50]); LL([68, 50, 82, 50])
                elif k == "shoe":
                    LL([14, 32, 14, 46, 28, 54, 42, 64, 50, 54, 64, 50,
                        86, 40, 86, 32], close=True)
                elif k == "coffee":
                    RR(28, 30, 44, 52, 8); Color(*SURF); RR(34, 56, 32, 16, 3)
                    Color(1, 1, 1, 0.6); RR(38, 16, 24, 12, 3)
                elif k == "tent":
                    LL([50, 82, 86, 22, 14, 22], close=True, w=dp(2.0))
                    Color(1, 1, 1, 0.5); LL([50, 82, 50, 22]); LL([50, 54, 32, 22])
                elif k == "monitor":
                    RR(14, 40, 72, 42, 5); Color(*SURF); RR(20, 46, 60, 30, 3)
                    Color(1, 1, 1, 0.92); RR(44, 26, 12, 14, 2); RR(30, 20, 40, 6, 3)
                elif k == "scooter":
                    CC(24, 26, 11); CC(76, 26, 11)
                    LL([24, 26, 62, 26, 76, 74, 64, 74], w=dp(2.4))
                elif k == "watch":
                    CC(50, 50, 20, dp(2.2)); RR(41, 74, 18, 14, 4); RR(41, 12, 18, 14, 4)
                    Color(*SURF); LL([50, 60, 50, 50, 57, 45], w=dp(1.4))
                elif k == "plant":
                    LL([34, 38, 66, 38, 61, 12, 39, 12], close=True)
                    LL([50, 38, 50, 76], w=dp(2.0))
                    LL([50, 58, 30, 66, 28, 80, 46, 74], close=True)
                    LL([50, 62, 70, 70, 72, 84, 54, 78], close=True)
                elif k == "laptop":
                    RR(20, 36, 60, 40, 4); Color(*SURF); RR(26, 42, 48, 28, 2)
                    Color(1, 1, 1, 0.92); LL([12, 32, 88, 32, 82, 24, 18, 24], close=True)
                elif k == "camera":
                    RR(14, 28, 72, 40, 7); RR(34, 68, 24, 10, 3)
                    Color(*SURF); CC(50, 48, 13, dp(1.8)); CC(50, 48, 6, dp(1.2))
                else:
                    CC(50, 50, 24, dp(2.0))
                if TH.get("show_views", True):
                    Color(0, 0, 0, 0.55)
                    RoundedRectangle(pos=(x + dp(5), y + dp(5)),
                                     size=(dp(46), dp(15)), radius=[dp(7)])

    # ------------------------------------------------------------------ карточка
    class Card(BoxLayout):
        def __init__(self, it, colw, app, **kw):
            super().__init__(orientation="vertical", size_hint_y=None,
                             spacing=dp(3), **kw)
            self.it = it
            self.app = app
            th = colw / max(0.35, it["aspect"])
            self.height = th + dp(64)
            self.thumb = Thumb(it, radius=TH["thumb_radius"],
                               size_hint_y=None, height=th)
            self.add_widget(self.thumb)
            t = lbl(it["title"], 12.5, FG, height=32, lines=2)
            t.valign = "top"
            self.add_widget(t)
            p = DotText(money(it["price"]), small=True, dot=TH["price_dot"], height=17)
            p.size_hint_x = 1
            self.add_widget(p)
            meta = BoxLayout(size_hint_y=None, height=dp(20), spacing=dp(5))
            meta.add_widget(lbl(it["seller"], 10.5, GREY))
            self.fav = IconTap("heart", size=15, box=24,
                               color=ACC if app.is_saved(it["id"]) else GREY,
                               fill=app.is_saved(it["id"]),
                               on_tap=lambda: app.toggle_save(it["id"]))
            meta.add_widget(self.fav)
            self.add_widget(meta)
            self.views = DotText(str(it["views"]), small=True, dot=1.5, height=15)
            self.bind(pos=self._pv, size=self._pv)
            Clock.schedule_once(self._pv, 0)

        def _pv(self, *a):
            self.views.pos = (self.thumb.x + dp(9), self.thumb.y + dp(5))
            self.views.width = dp(38)
            if self.views.parent is None and TH.get("show_views", True):
                self.app.overlay.add_widget(self.views)

        def refresh_fav(self):
            on = self.app.is_saved(self.it["id"])
            self.fav.ic.color = ACC if on else GREY
            self.fav.ic.fill = on
            self.fav.ic._d()

    # ------------------------------------------------------------------ masonry
    class Masonry(ScrollView):
        def __init__(self, app, **kw):
            super().__init__(do_scroll_x=False, bar_width=dp(3),
                           bar_color=ACC, bar_inactive_color=DIM, **kw)
            self.app = app
            self.inner = BoxLayout(orientation="horizontal", size_hint_y=None,
                                   spacing=dp(TH["gap"]),
                                   padding=[dp(TH["gap"]), dp(TH["gap"]),
                                            dp(TH["gap"]), dp(TH["bar_h"] + 24)])
            self.add_widget(self.inner)
            self.items = []
            self._lastw = 0
            self.bind(size=self._resize)

        def set_items(self, items):
            self.items = items
            self._lastw = 0
            self.rebuild()

        def _resize(self, *a):
            if abs(self.width - self._lastw) > 2:
                self.rebuild()

        def rebuild(self):
            self.app.clear_overlay()
            self.inner.clear_widgets()
            if self.width < 20:
                Clock.schedule_once(lambda *a: self.rebuild(), 0.05)
                return
            self._lastw = self.width
            g = dp(TH["gap"])
            colw = (self.width - g * 3) / 2.0
            if not self.items:
                box = BoxLayout(orientation="vertical", size_hint_y=None,
                                height=dp(240), padding=[dp(20), dp(60)])
                box.add_widget(lbl(self.app.empty_text(), 13, GREY, halign="center"))
                self.inner.height = dp(240)
                self.inner.add_widget(box)
                return
            buckets = [[0.0, []], [0.0, []]]
            for it in self.items:
                b = buckets[0] if buckets[0][0] <= buckets[1][0] else buckets[1]
                b[1].append(it)
                b[0] += colw / max(0.35, it["aspect"]) + dp(64) + g
            hmax = 0
            cards = []
            for b in buckets:
                col = BoxLayout(orientation="vertical", size_hint_y=None,
                                spacing=g, height=max(dp(1), b[0] - g))
                for it in b[1]:
                    c = Card(it, colw, self.app)
                    col.add_widget(c)
                    cards.append(c)
                self.inner.add_widget(col)
                hmax = max(hmax, col.height)
            self.inner.height = hmax + self.inner.padding[1] + self.inner.padding[3]
            self.app.cards = cards

    # ------------------------------------------------------------------ экраны
    class InstallScreen(Screen):
        def __init__(self, app, **kw):
            super().__init__(**kw)
            self.app = app
            root = BoxLayout(orientation="vertical",
                             padding=[dp(22), dp(18), dp(22), dp(24)], spacing=dp(12))
            top = BoxLayout(size_hint_y=None, height=dp(26))
            top.add_widget(lbl("AVITO / MOD", 10.5, GREY))
            top.add_widget(lbl("V" + APP_VERSION, 10.5, DIM, halign="right"))
            root.add_widget(top)
            root.add_widget(Hair())

            head = AnchorLayout(size_hint_y=None, height=dp(96))
            self.title = DotText("NOTHING TO INSTALL", dot=2.6, height=40)
            head.add_widget(self.title)
            root.add_widget(head)
            root.add_widget(lbl("Основной APK весит 4 МБ. Шрифт, тема и лента "
                                "докачиваются один раз.", 12, GREY, height=dp(40)))

            big = AnchorLayout(size_hint_y=None, height=dp(96))
            self.pct = DotText("0%", dot=5.4, height=80)
            big.add_widget(self.pct)
            root.add_widget(big)

            self.line = Widget(size_hint_y=None, height=dp(2))
            self.line.bind(pos=self._dl, size=self._dl)
            root.add_widget(self.line)

            meta = BoxLayout(size_hint_y=None, height=dp(20))
            self.mb = DotText("0.0 / 0.0 MB", small=True, dot=1.7, height=18, color=GREY)
            self.phase = DotText("IDLE", small=True, dot=1.7, height=18, color=ACC)
            meta.add_widget(self.mb)
            meta.add_widget(self.phase)
            root.add_widget(meta)

            self.files = BoxLayout(orientation="vertical", size_hint_y=None,
                                   height=dp(112), spacing=dp(6),
                                   padding=[0, dp(8), 0, 0])
            root.add_widget(self.files)
            root.add_widget(Hair())

            self.status = lbl("", 11.5, GREY, height=dp(34))
            root.add_widget(self.status)

            self.b_main = Tap("INSTALL", primary=True, height=54, dot=3.0,
                              on_tap=self.app.start_install)
            root.add_widget(self.b_main)
            self.b_alt = Tap("USE LOCAL DATA", height=44, dot=2.1,
                             on_tap=self.app.use_local)
            root.add_widget(self.b_alt)
            self.add_widget(root)
            self._p = 0.0
            Clock.schedule_interval(self._tick, 1 / 24.0)

        def _dl(self, *a):
            w = self.line
            w.canvas.clear()
            with w.canvas:
                Color(*SURF2)
                Rectangle(pos=w.pos, size=w.size)
                Color(*ACC)
                Rectangle(pos=w.pos, size=(w.width * self._p, w.height))

        def _tick(self, *a):
            st = self.app.st
            p = st.get("pct", 0) / 100.0
            if abs(p - self._p) > 0.002:
                self._p = p
                self._dl()
            self.pct.set_text("{}%".format(int(st.get("pct", 0))))
            got = st.get("got", 0) / 1048576.0
            tot = st.get("total", 0) / 1048576.0
            self.mb.set_text("{:.1f} / {:.1f} MB".format(got, tot))
            ph = st.get("phase", "IDLE")
            self.phase.set_text(ph)
            self.phase.set_color(RED if ph == "ERROR" else ACC)
            self.render_files()
            if ph in ("DOWNLOAD", "CONNECT", "VERIFY", "UNPACK"):
                self.b_main.set_text("CANCEL")
                self.b_main.on_tap = self.app.cancel_install
                self.b_alt.disabled = True
                self.b_alt.opacity = 0.35
            elif ph == "ERROR":
                self.b_main.set_text("RETRY")
                self.b_main.on_tap = self.app.start_install
                self.b_alt.disabled = False
                self.b_alt.opacity = 1
                self.status.text = st.get("err", "")[:150]
                self.status.color = hex2rgba("#FF6B85")
            elif ph == "READY":
                self.b_main.set_text("OPEN")
                self.b_main.on_tap = self.app.enter_app
                self.b_alt.disabled = True
                self.b_alt.opacity = 0.35
                self.status.text = "Пак распакован. SHA256: " + st.get("sha", "")[:24] + "…"
                self.status.color = GREY
            else:
                self.b_main.set_text("INSTALL")
                self.b_main.on_tap = self.app.start_install
                self.b_alt.disabled = False
                self.b_alt.opacity = 1
                if not self.status.text:
                    self.status.text = "Источник: " + self.app.url.replace("https://", "")[:60]
                    self.status.color = DIM

        def render_files(self):
            st = self.app.st
            pct = st.get("pct", 0)
            names = [("THEME.JSON", 4), ("SEED.JSON", 62),
                     ("MANIFEST.JSON", 88), ("DONE", 100)]
            self.files.clear_widgets()
            for nm, at in names:
                row = BoxLayout(size_hint_y=None, height=dp(22), spacing=dp(9))
                dot = Widget(size_hint=(None, None), size=(dp(7), dp(7)))
                on = pct >= at or st.get("phase") == "READY"
                with dot.canvas:
                    Color(*(ACC if on else DIM))
                    Ellipse(pos=(0, 0), size=(dp(7), dp(7)))
                dot.bind(pos=lambda w, *a, c=(ACC if on else DIM): self._rd(w, c))
                wrap = AnchorLayout(size_hint=(None, None), size=(dp(9), dp(22)),
                                    anchor_x="left", anchor_y="center")
                wrap.add_widget(dot)
                row.add_widget(wrap)
                row.add_widget(DotText(nm, small=False, dot=1.7,
                                       color=FG if on else DIM))
                self.files.add_widget(row)

        def _rd(self, w, c):
            w.canvas.clear()
            with w.canvas:
                Color(*c)
                Ellipse(pos=(w.x, w.center_y - dp(3.5)), size=(dp(7), dp(7)))

    class FeedScreen(Screen):
        def __init__(self, app, **kw):
            super().__init__(**kw)
            self.app = app
            root = BoxLayout(orientation="vertical")
            head = BoxLayout(size_hint_y=None, height=dp(46),
                             padding=[dp(14), 0, dp(10), 0], spacing=dp(8))
            head.add_widget(DotText("FEED", dot=2.8, height=46))
            head.add_widget(Widget())
            head.add_widget(IconTap("search", size=21, box=38,
                                    on_tap=lambda: app.go("search")))
            root.add_widget(head)
            self.chips = ScrollView(size_hint_y=None, height=dp(38), do_scroll_y=False,
                                    bar_width=0)
            self.chipbox = BoxLayout(size_hint_x=None, spacing=dp(6),
                                     padding=[dp(12), dp(4), dp(12), dp(4)])
            self.chipbox.bind(minimum_width=self.chipbox.setter("width"))
            self.chips.add_widget(self.chipbox)
            root.add_widget(self.chips)
            root.add_widget(Hair())
            self.mas = Masonry(app)
            root.add_widget(self.mas)
            self.add_widget(root)
            self.build_chips()

        def build_chips(self):
            self.chipbox.clear_widgets()
            for c in CATS:
                on = self.app.cat == c
                b = Tap(c.upper() if c.isascii() else "", height=30, dot=1.6,
                        on_tap=lambda x=c: self.pick(x))
                if not c.isascii():
                    b.dt.opacity = 0
                    b.add_widget(lbl(c, 11, BLACK if on else GREY, halign="center"))
                b.primary = on
                b.size_hint_x = None
                b.width = dp(max(56, len(c) * 9 + 22))
                b._d()
                self.chipbox.add_widget(b)
            if self.app.query:
                b = Tap("X " + self.app.query.upper()[:12], height=30, dot=1.6,
                        on_tap=self.app.clear_query)
                b.size_hint_x = None
                b.width = dp(120)
                self.chipbox.add_widget(b)

        def pick(self, c):
            self.app.cat = c
            self.build_chips()
            self.refresh()

        def refresh(self):
            self.mas.set_items(self.app.filtered())

    class SearchScreen(Screen):
        def __init__(self, app, **kw):
            super().__init__(**kw)
            self.app = app
            root = BoxLayout(orientation="vertical",
                             padding=[dp(12), dp(10), dp(12), dp(12)], spacing=dp(10))
            row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
            row.add_widget(IconTap("back", size=21, box=34,
                                   on_tap=lambda: app.go("feed")))
            self.ti = TextInput(hint_text="Поиск", multiline=False,
                                background_color=SURF2, foreground_color=FG,
                                hint_text_color=DIM, cursor_color=ACC,
                                padding=[dp(14), dp(11)], font_size=sp(14),
                                size_hint_y=None, height=dp(42))
            self.ti.bind(on_text_validate=lambda *a: self.app.do_search(self.ti.text))
            row.add_widget(self.ti)
            go = Tap("SEARCH", primary=True, height=42, dot=2.0,
                     on_tap=lambda: self.app.do_search(self.ti.text))
            go.size_hint_x = None
            go.width = dp(84)
            row.add_widget(go)
            root.add_widget(row)
            hh = BoxLayout(size_hint_y=None, height=dp(30))
            hh.add_widget(lbl("История поиска", 14, FG, bold=True))
            cl = Tap("CLEAR", height=26, dot=1.6, on_tap=self.app.clear_history)
            cl.size_hint = (None, None)
            cl.size = (dp(66), dp(26))
            hh.add_widget(cl)
            root.add_widget(hh)
            root.add_widget(Hair())
            self.sv = ScrollView(bar_width=dp(3), bar_color=ACC, bar_inactive_color=DIM)
            self.box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(2))
            self.box.bind(minimum_height=self.box.setter("height"))
            self.sv.add_widget(self.box)
            root.add_widget(self.sv)
            self.add_widget(root)

        def on_pre_enter(self, *a):
            self.render()

        def render(self):
            self.box.clear_widgets()
            if not self.app.history:
                self.box.add_widget(lbl("История пустая", 12.5, DIM, height=dp(60),
                                        halign="center"))
                return
            for i, h in enumerate(self.app.history):
                row = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(10),
                                padding=[dp(4), 0, dp(4), 0])
                nm = "tag" if h.get("k") == "cat" else ("user" if h.get("k") == "seller" else "clock")
                col = ACC if h.get("k") == "seller" else DIM
                ic = Icon(nm, size=18, color=col)
                wrap = AnchorLayout(size_hint=(None, None), size=(dp(22), dp(52)),
                                    anchor_x="center", anchor_y="center")
                wrap.add_widget(ic)
                row.add_widget(wrap)
                tb = BoxLayout(orientation="vertical")
                tt = lbl(h["t"], 13.5, FG, height=dp(24))
                tb.add_widget(tt)
                if h.get("s"):
                    tb.add_widget(lbl(h["s"], 10.5, DIM, height=dp(16)))
                hit = Tap("", height=52, on_tap=lambda x=h["t"]: self.pick(x))
                hit.opacity = 0
                holder = FloatLayout(size_hint_y=None, height=dp(52))
                tb.size_hint_y = None
                tb.height = dp(44)
                tb.pos_hint = {"x": 0, "center_y": 0.5}
                holder.add_widget(tb)
                holder.add_widget(hit)
                row.add_widget(holder)
                row.add_widget(IconTap("x", size=15, box=30, color=DIM,
                                       on_tap=lambda x=i: self.app.del_history(x)))
                self.box.add_widget(row)
                self.box.add_widget(Hair(color=SURF2))

        def pick(self, t):
            self.ti.text = t
            self.app.do_search(t)

    class SavedScreen(Screen):
        def __init__(self, app, **kw):
            super().__init__(**kw)
            self.app = app
            root = BoxLayout(orientation="vertical")
            head = BoxLayout(size_hint_y=None, height=dp(46),
                             padding=[dp(14), 0, dp(14), 0])
            head.add_widget(DotText("CART", dot=2.8, height=46))
            self.cnt = DotText("0", small=True, dot=2.2, height=46, color=ACC)
            self.cnt.size_hint_x = None
            self.cnt.width = dp(50)
            head.add_widget(self.cnt)
            root.add_widget(head)
            root.add_widget(Hair())
            self.mas = Masonry(app)
            root.add_widget(self.mas)
            self.add_widget(root)

        def on_pre_enter(self, *a):
            self.refresh()

        def refresh(self):
            self.cnt.set_text(str(len(self.app.saved)))
            self.mas.set_items(self.app.saved_items())

    class ProfileScreen(Screen):
        def __init__(self, app, **kw):
            super().__init__(**kw)
            self.app = app
            root = BoxLayout(orientation="vertical",
                             padding=[dp(16), dp(12), dp(16), dp(16)], spacing=dp(10))
            root.add_widget(DotText("PROFILE", dot=2.8, height=dp(40)))
            root.add_widget(Hair())
            sv = ScrollView(bar_width=dp(3), bar_color=ACC, bar_inactive_color=DIM)
            box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10),
                            padding=[0, dp(10), 0, dp(90)])
            box.bind(minimum_height=box.setter("height"))

            self.stats = lbl("", 12.5, GREY, height=dp(46))
            box.add_widget(self.stats)
            box.add_widget(Hair(color=SURF2))
            box.add_widget(lbl("Источник пака (GitHub Releases)", 11.5, DIM, height=dp(22)))
            self.url = TextInput(text=app.url, multiline=False, font_size=sp(11),
                                 background_color=SURF2, foreground_color=FG,
                                 cursor_color=ACC, padding=[dp(12), dp(10)],
                                 size_hint_y=None, height=dp(56))
            box.add_widget(self.url)
            box.add_widget(Tap("SAVE URL", height=44, dot=2.0, on_tap=self.save_url))
            box.add_widget(Tap("REINSTALL PACK", height=44, dot=2.0,
                               on_tap=self.app.reinstall))
            box.add_widget(Tap("EXPORT PACK.ZIP", height=44, dot=2.0,
                               on_tap=self.app.export_pack))
            box.add_widget(Hair(color=SURF2))
            self.info = lbl("", 11, DIM, height=dp(90))
            self.info.valign = "top"
            box.add_widget(self.info)
            sv.add_widget(box)
            root.add_widget(sv)
            self.add_widget(root)

        def save_url(self):
            self.app.url = self.url.text.strip() or DEFAULT_PACK_URL
            self.app.persist()
            self.app.toast("URL сохранён")

        def on_pre_enter(self, *a):
            self.stats.text = "Сохранено: {}    История: {}    Объявлений: {}".format(
                len(self.app.saved), len(self.app.history), len(self.app.items))
            m = self.app.manifest
            self.info.text = (
                "Пак: {}\nИсточник: {}\nSHA256: {}\nПапка: {}\n\n"
                "EXPORT PACK.ZIP соберёт архив из текущих данных — "
                "загрузи его в GitHub Release как pack.zip."
            ).format(m.get("version", "—"), m.get("source", "—"),
                     (m.get("sha256") or "—")[:32], self.app.packdir)
            self.url.text = self.app.url

    class Bar(BoxLayout):
        def __init__(self, app, **kw):
            super().__init__(orientation="horizontal", size_hint_y=None,
                             height=dp(TH["bar_h"]), **kw)
            self.app = app
            self.bind(pos=self._d, size=self._d)
            self.slots = []
            for name, scr in (("home", "feed"), ("search", "search"),
                              ("heart", "saved"), ("user", "profile")):
                s = FloatLayout()
                ic = Icon(name, size=25, color=DIM)
                ic.pos_hint = {"center_x": 0.5, "center_y": 0.5}
                s.add_widget(ic)
                btn = IconTap(name, size=25, box=52, color=DIM,
                              on_tap=lambda x=scr: app.go(x))
                btn.pos_hint = {"center_x": 0.5, "center_y": 0.5}
                btn.opacity = 0
                s.add_widget(btn)
                badge = None
                if scr == "saved":
                    badge = Widget(size_hint=(None, None), size=(dp(19), dp(19)))
                    badge.pos_hint = {"center_x": 0.68, "center_y": 0.72}
                    badge.bind(pos=self._bd, size=self._bd)
                    s.add_widget(badge)
                self.add_widget(s)
                self.slots.append((scr, ic, badge))
            Clock.schedule_once(self.refresh, 0)

        def _d(self, *a):
            self.canvas.before.clear()
            with self.canvas.before:
                Color(*BLACK)
                Rectangle(pos=self.pos, size=self.size)
                Color(*DIM)
                Line(points=[self.x, self.top, self.right, self.top], width=dp(0.7))

        def _bd(self, w, *a):
            w.canvas.clear()
            n = len(self.app.saved)
            if not n:
                return
            with w.canvas:
                Color(*ACC)
                Ellipse(pos=w.pos, size=w.size)
                Color(*BLACK)
                Ellipse(pos=(w.x + dp(2), w.y + dp(2)),
                        size=(w.width - dp(4), w.height - dp(4)))
            ic = Icon("cart", size=11, color=ACC, width=1.0)
            ic.pos = (w.x + dp(4), w.y + dp(4))
            w.canvas.add(ic.canvas)

        def refresh(self):
            cur = self.app.sm.current
            for scr, ic, badge in self.slots:
                on = scr == cur
                ic.color = FG if on else DIM
                ic.fill = on and scr == "feed"
                ic._d()
                if badge is not None:
                    self._bd(badge)

    # ------------------------------------------------------------------- App
    class AvitoApp(App):
        title = APP_TITLE

        def build(self):
            self.st = {"phase": "IDLE", "pct": 0.0, "got": 0, "total": 0,
                       "err": "", "sha": "", "cancel": False}
            self.saved = set()
            self.history = [{"t": "велосипед горный", "k": "q"},
                            {"t": "iphone 13", "k": "q"},
                            {"t": "Электроника", "k": "cat", "s": "Категория"},
                            {"t": "ТехноМаркет", "k": "seller", "s": "Продавец · 4.9"}]
            self.query = ""
            self.cat = "Все"
            self.cards = []
            self.url = DEFAULT_PACK_URL
            self.manifest = {}
            self.items = seed_items()
            self.datadir = self.user_data_dir
            self.packdir = os.path.join(self.datadir, "pack")
            os.makedirs(self.packdir, exist_ok=True)
            self.load_state()
            self.load_pack()

            self.root = FloatLayout()
            self.sm = ScreenManager(transition=NoTransition(),
                                    size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
            self.s_install = InstallScreen(self, name="install")
            self.s_feed = FeedScreen(self, name="feed")
            self.s_search = SearchScreen(self, name="search")
            self.s_saved = SavedScreen(self, name="saved")
            self.s_profile = ProfileScreen(self, name="profile")
            for s in (self.s_install, self.s_feed, self.s_search,
                      self.s_saved, self.s_profile):
                self.sm.add_widget(s)
            self.holder = BoxLayout(orientation="vertical", size_hint=(1, 1),
                                    pos_hint={"x": 0, "y": 0})
            self.holder.add_widget(self.sm)
            self.bar = Bar(self)
            self.root.add_widget(self.holder)
            self.overlay = FloatLayout(size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
            self.root.add_widget(self.overlay)
            self.toasts = FloatLayout(size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
            self.root.add_widget(self.toasts)

            if self.manifest:
                self.enter_app()
            else:
                self.holder.remove_widget(self.bar)
                self.sm.current = "install"
            Window.bind(on_keyboard=self._key)
            return self.root

        # ---- состояние
        def statefile(self):
            return os.path.join(self.datadir, "state.json")

        def load_state(self):
            try:
                with open(self.statefile(), encoding="utf-8") as f:
                    d = json.load(f)
                self.url = d.get("url", self.url)
                self.saved = set(d.get("saved", []))
                self.history = d.get("history", self.history)
            except Exception:
                pass

        def persist(self):
            try:
                with open(self.statefile(), "w", encoding="utf-8") as f:
                    json.dump({"url": self.url, "saved": sorted(self.saved),
                               "history": self.history}, f, ensure_ascii=False)
            except Exception:
                pass

        def on_pause(self):
            self.persist()
            return True

        def on_stop(self):
            self.persist()

        def _key(self, win, key, *a):
            if key == 27:
                if self.sm.current in ("search", "saved", "profile"):
                    self.go("feed")
                    return True
                if self.sm.current == "feed":
                    return False
            return False

        # ---- пак
        def load_pack(self):
            mf = os.path.join(self.packdir, "manifest.json")
            if not os.path.exists(mf):
                return
            try:
                with open(mf, encoding="utf-8") as f:
                    self.manifest = json.load(f)
                tf = os.path.join(self.packdir, "theme.json")
                if os.path.exists(tf):
                    with open(tf, encoding="utf-8") as f:
                        TH.update(json.load(f))
                sf = os.path.join(self.packdir, "seed.json")
                if os.path.exists(sf):
                    with open(sf, encoding="utf-8") as f:
                        data = json.load(f)
                    if isinstance(data, list) and data:
                        self.items = data
            except Exception:
                self.manifest = {}

        def apply_theme_globals(self):
            nonlocal ACC, STROKE
            ACC = hex2rgba(TH.get("accent", "#D71921"))
            STROKE = dp(float(TH.get("stroke", 2.2)) / 2.0)

        def start_install(self):
            if self.st["phase"] in ("CONNECT", "DOWNLOAD", "VERIFY", "UNPACK"):
                return
            self.st.update(phase="CONNECT", pct=0.0, got=0, total=0, err="",
                           sha="", cancel=False)
            threading.Thread(target=self._worker, daemon=True).start()

        def cancel_install(self):
            self.st["cancel"] = True
            self.st.update(phase="IDLE", pct=0.0)
            self.toast("Отменено")

        def _worker(self):
            st = self.st
            url = self.url
            try:
                ctx = ssl.create_default_context(cafile=CA) if CA else \
                    ssl.create_default_context()
                req = urllib.request.Request(url, headers={"User-Agent": "AvitoMod/1.0"})
                st["phase"] = "CONNECT"
                with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
                    total = int(r.headers.get("Content-Length") or 0)
                    st["total"] = total
                    st["phase"] = "DOWNLOAD"
                    h = hashlib.sha256()
                    buf = bytearray()
                    while True:
                        if st["cancel"]:
                            return
                        chunk = r.read(65536)
                        if not chunk:
                            break
                        h.update(chunk)
                        buf += chunk
                        st["got"] = len(buf)
                        if total:
                            st["pct"] = min(88.0, len(buf) * 88.0 / total)
                        else:
                            st["pct"] = min(88.0, st["pct"] + 0.6)
                    data = bytes(buf)
                if st["cancel"]:
                    return
                st["phase"] = "VERIFY"
                st["pct"] = 91.0
                st["sha"] = hashlib.sha256(data).hexdigest()
                if not st["total"]:
                    st["total"] = len(data)
                st["got"] = len(data)
                time.sleep(0.25)
                st["phase"] = "UNPACK"
                st["pct"] = 95.0
                self._install_bytes(data, url, st["sha"])
                st["pct"] = 100.0
                st["phase"] = "READY"
            except Exception as e:
                st["err"] = "{}: {}".format(type(e).__name__, e)
                st["phase"] = "ERROR"

        def _install_bytes(self, data, source, sha):
            for n in os.listdir(self.packdir):
                p = os.path.join(self.packdir, n)
                if os.path.isfile(p):
                    os.remove(p)
            if data[:2] == b"PK":
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    for n in z.namelist():
                        if n.startswith("/") or ".." in n:
                            continue
                        z.extract(n, self.packdir)
            elif data[:1] in (b"[", b"{"):
                with open(os.path.join(self.packdir, "seed.json"), "wb") as f:
                    f.write(data)
            else:
                raise ValueError("не zip и не json")
            mf = {"version": APP_VERSION, "source": source, "sha256": sha,
                  "installed": int(time.time())}
            with open(os.path.join(self.packdir, "manifest.json"), "w",
                      encoding="utf-8") as f:
                json.dump(mf, f, ensure_ascii=False)
            self.manifest = mf
            self.load_pack()
            self.apply_theme_globals()

        def use_local(self):
            try:
                data = make_pack_bytes()
                self._install_bytes(data, "local", hashlib.sha256(data).hexdigest())
                self.st.update(phase="READY", pct=100.0,
                               total=len(data), got=len(data),
                               sha=hashlib.sha256(data).hexdigest())
                self.toast("Локальный пак создан")
            except Exception as e:
                self.st.update(phase="ERROR", err=str(e))

        def reinstall(self):
            self.manifest = {}
            self.st.update(phase="IDLE", pct=0.0, got=0, total=0, err="")
            if self.bar.parent is not None:
                self.holder.remove_widget(self.bar)
            self.sm.current = "install"
            self.toast("Пак будет скачан заново")

        def export_pack(self):
            try:
                data = make_pack_bytes()
                p = os.path.join(self.datadir, "pack.zip")
                with open(p, "wb") as f:
                    f.write(data)
                self.toast("pack.zip: " + p[-42:])
            except Exception as e:
                self.toast("Ошибка: " + str(e)[:40])

        def enter_app(self):
            self.apply_theme_globals()
            if self.bar.parent is None:
                self.holder.add_widget(self.bar)
            self.sm.current = "feed"
            self.s_feed.refresh()
            self.bar.refresh()
            self.persist()

        # ---- навигация / данные
        def go(self, scr):
            self.sm.current = scr
            if scr == "feed":
                self.s_feed.refresh()
            if scr == "saved":
                self.s_saved.refresh()
            self.bar.refresh()

        def is_saved(self, i):
            return i in self.saved

        def toggle_save(self, i):
            if i in self.saved:
                self.saved.discard(i)
                self.toast("Убрано из корзины", undo=i)
            else:
                self.saved.add(i)
                self.toast("В корзине · " + money(self.items[i]["price"]))
            self.persist()
            for c in self.cards:
                c.refresh_fav()
            self.bar.refresh()
            if self.sm.current == "saved":
                self.s_saved.refresh()

        def filtered(self):
            out = self.items
            if self.cat != "Все":
                out = [x for x in out if x.get("cat") == self.cat]
            if self.query:
                q = self.query.lower()
                out = [x for x in out if q in (x["title"] + " " + x["seller"] + " " +
                                              x["city"] + " " + x.get("cat", "")).lower()]
            return out

        def saved_items(self):
            return [x for x in self.items if x["id"] in self.saved]

        def empty_text(self):
            if self.sm.current == "saved":
                return "Корзина пустая.\nЖми сердечко на карточке."
            return "Ничего не нашлось.\nСмени запрос или категорию."

        def do_search(self, text):
            self.query = (text or "").strip()
            self.cat = "Все"
            if self.query and not any(h["t"] == self.query for h in self.history):
                self.history.insert(0, {"t": self.query, "k": "q"})
                self.history = self.history[:12]
            self.persist()
            self.s_feed.build_chips()
            self.go("feed")
            self.toast("Нашёл: {}".format(len(self.filtered())) if self.query
                       else "Показываю всё")

        def clear_query(self):
            self.query = ""
            self.s_feed.build_chips()
            self.s_feed.refresh()

        def del_history(self, i):
            if 0 <= i < len(self.history):
                self.history.pop(i)
                self.persist()
                self.s_search.render()

        def clear_history(self):
            self.history = []
            self.persist()
            self.s_search.render()
            self.toast("История очищена")

        # ---- тосты
        def clear_overlay(self):
            for w in list(self.overlay.children):
                if isinstance(w, DotText):
                    self.overlay.remove_widget(w)

        def toast(self, text, undo=None):
            box = FloatLayout(size_hint=(None, None), size=(dp(330), dp(46)),
                              pos_hint={"center_x": 0.5, "y": 0.13})
            with box.canvas.before:
                Color(*SURF2)
                RoundedRectangle(pos=(0, 0), size=box.size, radius=[dp(13)])
                Color(*DIM)
                Line(rounded_rectangle=(0, 0, box.width, box.height, dp(13)),
                     width=dp(0.8))

            def paint(*a):
                box.canvas.before.clear()
                with box.canvas.before:
                    Color(*SURF2)
                    RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(13)])
                    Color(*DIM)
                    Line(rounded_rectangle=(box.x, box.y, box.width, box.height, dp(13)),
                         width=dp(0.8))
            box.bind(pos=paint, size=paint)
            t = lbl(text, 11.5, FG, height=46)
            t.size_hint_x = 1
            t.pos_hint = {"x": 0.03, "center_y": 0.5}
            t.width = dp(300)
            box.add_widget(t)
            if undo is not None:
                u = Tap("UNDO", height=28, dot=1.6,
                        on_tap=lambda: self.undo_save(undo, box))
                u.size_hint = (None, None)
                u.size = (dp(62), dp(28))
                u.pos_hint = {"right": 0.97, "center_y": 0.5}
                box.add_widget(u)
            self.toasts.add_widget(box)
            Clock.schedule_once(lambda *a: self._drop(box), 3.4 if undo is not None else 2.0)

        def _drop(self, box):
            if box.parent is not None:
                self.toasts.remove_widget(box)

        def undo_save(self, i, box):
            self.saved.add(i)
            self.persist()
            for c in self.cards:
                c.refresh_fav()
            self.bar.refresh()
            self._drop(box)
            self.toast("Возвращено")

    AvitoApp().run()


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    args = sys.argv[1:]
    if "--emit" in args:
        sys.exit(do_emit())
    if "--pack" in args:
        sys.exit(do_pack())
    if "--selftest" in args:
        sys.exit(do_selftest())
    run_app()
