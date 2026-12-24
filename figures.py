"""『AIとSVGで作る文字装飾』の図を images/ に SVG で書き出す。

使い方：python figures.py
図はすべてこのファイルのコードから描く（本文の作例と同じ数字・同じ字）。
見本の字は FONT_WORDS のウェブフォント（python get_fonts.py で取ってくる）、図の札は Noto Sans CJK JP と Noto Sans Mono。
どれもパソコンに入れておく（図の SVG は、入っている書体で描かれる）。字の寸法を読むファイルは fontconfig の fc-match で探す。
fc-match が無いパソコン（Windows など）では、書体のファイルを、このファイルと同じ場所にも置く。
"""
from __future__ import annotations

import math
import re
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont


_HERE = Path(__file__).resolve().parent
# 図は、このファイルが code/ の中にあればその隣の images/ に、そうでなければ同じ場所の images/ に書く
OUT = _HERE.parent / "images" if _HERE.name == "code" else _HERE / "images"

INK = "#1a1a1a"
GRAY = "#6b6b6b"
LIGHT = "#bdbdbd"
PALE = "#ececec"
SANS = "Noto Sans CJK JP"
SERIF = "Noto Serif CJK JP"
MONO = "Noto Sans Mono"


def font_file(family: str, style: str, name: str) -> str:
    """フォントのファイルの場所。同じ場所に name のファイルがあれば、それを使う"""
    here = _HERE / name
    if here.exists():
        return str(here)
    q = f"{family}:style={style}" if style else family
    try:
        path, found = subprocess.run(["fc-match", "-f", "%{file}|%{family}", q],
                                     capture_output=True, text=True, check=True).stdout.split("|", 1)
    except (OSError, subprocess.CalledProcessError, ValueError):
        sys.exit(f"フォントを探す fc-match が使えません。{name} を {_HERE} に置いてください。")
    # fc-match は、無いフォントを頼まれると黙って別のフォントを返す
    if family not in found.split(","):
        sys.exit(f"フォント「{family}」が見つかりません。入れるか、{name} を {_HERE} に置いてください。")
    return path


SANS_BOLD = font_file(SANS, "Bold", "NotoSansCJKjp-Bold.otf")
MONO_FILE = font_file(MONO, "", "NotoSansMono-Regular.ttf")


def glyph_path(path: str, ch: str):
    """字 ch の輪郭（フォントの単位のまま）・送り幅・1 em の単位数・em の上端"""
    font = TTFont(path)
    gs = font.getGlyphSet()
    name = font.getBestCmap()[ord(ch)]
    pen = SVGPathPen(gs)
    gs[name].draw(pen)
    return pen.getCommands(), gs[name].width, font["head"].unitsPerEm, font["OS/2"].sTypoAscender


def svg(w: int, h: int, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">\n'
            f'<rect x="0" y="0" width="{w}" height="{h}" fill="#ffffff"/>\n'
            f'{body}\n</svg>\n')


def text(x, y, s, size=14, family=SANS, fill=INK, anchor="start", weight=400, extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>'
            f'{escape(s)}</text>')


def save(name: str, content: str) -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(content, encoding="utf-8")
    print("wrote", name)


# ---------------------------------------------------------------- 濃さで描く（ASCII の球）

RAMP = ".:-=+*#%@"   # 左ほど薄い（地の白に近い）、右ほど濃い。球の外は空白


def ascii_sphere(cols: int, rows: int, aspect: float = 0.6) -> list[str]:
    """光を左上から当てた球を、文字の濃さで描く。aspect は字の幅 ÷ 行の高さ。"""
    lx, ly, lz = -0.5, -0.6, 0.62
    n = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / n, ly / n, lz / n
    out = []
    for r in range(rows):
        line = ""
        y = (r + 0.5) / rows * 2 - 1
        for c in range(cols):
            x = (c + 0.5) / cols * 2 - 1
            if x * x + y * y > 1:
                line += " "
                continue
            z = math.sqrt(1 - x * x - y * y)
            light = max(0.0, x * lx + y * ly + z * lz)
            dark = 1 - light                       # 暗いほど濃い字
            # いちばん明るい所も「.」にして、球の縁を残す（空白にすると穴に見える）
            line += RAMP[min(len(RAMP) - 1, int(dark * len(RAMP)))]
        out.append(line)
    return out


def ascii_block(x, y, lines, size, step):
    parts = ['<g data-art="1">']
    for i, line in enumerate(lines):
        if line.strip():
            parts.append(f'<text x="{x:.1f}" y="{y + i * step:.1f}" font-family="{MONO}" '
                         f'font-size="{size}" fill="{INK}" xml:space="preserve">'
                         f'{escape(line)}</text>')
    parts.append('</g>')
    return "\n".join(parts)


# ---------------------------------------------------------------- 付録A（SVG で文字を置く土台）

def figA_1():
    """同じ字を text と path で置く。右は輪郭の節も打つ。"""
    W, H = 560, 300
    ch = "字"
    d, adv, em, asc = glyph_path(SANS_BOLD, ch)
    size = 200
    s = size / em
    base = 40 + asc * s
    left = 60
    right = 320
    body = [text(left, base, ch, size, SANS, INK, weight=700)]
    body.append(f'<path transform="translate({right} {base:.1f}) scale({s} {-s})" '
                f'd="{d}" fill="{PALE}" stroke="{INK}" stroke-width="{1.2 / s:.2f}"/>')
    # 輪郭の節（曲線の端の点）を打つ
    font = TTFont(SANS_BOLD)
    gs = font.getGlyphSet()
    pen = RecordingPen()
    gs[font.getBestCmap()[ord(ch)]].draw(pen)
    pts = []
    for op, args in pen.value:
        if args:
            pts.append(args[-1])
    for px, py in pts:
        body.append(f'<circle cx="{right + px * s:.1f}" cy="{base - py * s:.1f}" r="2.6" fill="{INK}"/>')
    yl = H - 22
    body.append(text(left + adv * s / 2, yl, "text 要素（字のまま）", 18, SANS, INK, "middle"))
    body.append(text(right + adv * s / 2, yl, f"path 要素（輪郭。点は節 {len(pts)} 個）", 18, SANS, INK, "middle"))
    save("figA-1_text_path.svg", svg(W, H, "\n".join(body)))
    return len(pts)


def figA_4():
    """同じ一行を、三つの font-family で組む。三つ目は無いフォント。"""
    W, H = 560, 250
    rows = [(SANS, f'"{SANS}"'), (SERIF, f'"{SERIF}"'), ("存在しないフォント", '"存在しないフォント"')]
    body = []
    for i, (fam, label) in enumerate(rows):
        y = 34 + i * 76
        body.append(text(20, y, f"font-family={label}", 18, MONO, GRAY))
        body.append(f'<text x="20" y="{y + 42}" font-family="{escape(fam)}" font-size="34" '
                    f'fill="{INK}">文字は形である Ag</text>')
    save("figA-4_fallback.svg", svg(W, H, "\n".join(body)))


def figA_2():
    """字の箱：em の上端・ベースライン・下端と送り幅。数字はフォントから読む。"""
    font = TTFont(SANS_BOLD)
    em = font["head"].unitsPerEm
    asc = font["OS/2"].sTypoAscender
    desc = font["OS/2"].sTypoDescender
    W, H = 560, 260
    size = 150
    s = size / em
    x0 = 170
    top = 40
    base = top + asc * s
    bottom = base - desc * s
    body = []
    from fontTools.pens.boundsPen import BoundsPen
    gs = font.getGlyphSet()
    lows = {}
    for ch in "Ag字":
        bp = BoundsPen(gs)
        gs[font.getBestCmap()[ord(ch)]].draw(bp)
        lows[ch] = bp.bounds[1]
    label_y = base - min(min(lows.values()), desc) * s + 24
    x = x0
    advs = []
    for ch in "Ag字":
        d, adv, _, _ = glyph_path(SANS_BOLD, ch)
        advs.append(adv)
        # 箱の縦の辺。隣の箱との境は一本だけ引く（二度引くと、破線の切れ目が埋まって実線に見える）
        for ex in ([x, x + adv * s] if ch == "A" else [x + adv * s]):
            body.append(f'<line x1="{ex:.1f}" y1="{top:.1f}" x2="{ex:.1f}" y2="{bottom:.1f}" '
                        f'stroke="{GRAY}" stroke-width="1" stroke-dasharray="4 3"/>')
        body.append(f'<path transform="translate({x:.1f} {base:.1f}) scale({s} {-s})" d="{d}" fill="{INK}"/>')
        body.append(text(x + adv * s / 2, label_y, f"{adv}", 18, SANS, GRAY, "middle"))
        x += adv * s
    x1 = x
    for y, label in [(top, f"上端 {asc}"), (base, "ベースライン 0"), (bottom, f"下端 {desc}")]:
        sw = 1.6 if label.startswith("ベース") else 1
        col = INK if label.startswith("ベース") else GRAY
        body.append(f'<line x1="{x0 - 8}" y1="{y:.1f}" x2="{x1 + 8:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="{sw}"/>')
        # ベースラインと下端は 18 しか離れていない。札を上下へ逃がして、触れないようにする
        dy = 6 + {base: -5, bottom: 7}.get(y, 0)
        body.append(text(x0 - 16, y + dy, label.replace("-", "−"), 18, SANS, col, "end"))
    body.append(text(x0 - 16, label_y, "送り幅", 18, SANS, GRAY, "end"))
    save("figA-2_metrics.svg", svg(W, H, "\n".join(body)))
    return em, asc, desc, advs, lows


def figA_3():
    """だめ：y="0" で置くと、字は枠の上へ出て消える。直し：y を上端の高さにする。"""
    font = TTFont(SANS_BOLD)
    em = font["head"].unitsPerEm
    asc = font["OS/2"].sTypoAscender
    W, H = 560, 200
    size = 64
    fixed_y = round(size * asc / em)
    body = ['<defs>'
            '<clipPath id="c1"><rect x="30" y="30" width="230" height="110"/></clipPath>'
            '<clipPath id="c2"><rect x="300" y="30" width="230" height="110"/></clipPath>'
            '</defs>']
    for i, (cx, clip, y, label) in enumerate([
            (30, "c1", 0, 'だめ：y="0"'),
            (300, "c2", fixed_y, f'直し：y="{fixed_y}"')]):
        body.append(f'<rect x="{cx}" y="30" width="230" height="110" fill="none" stroke="{GRAY}" stroke-width="1"/>')
        body.append(f'<g clip-path="url(#{clip})"><g transform="translate({cx + 16} 30)">'
                    + text(0, y, "Ag字", size, SANS, INK, weight=700) + '</g></g>')
        body.append(text(cx + 115, 172, label, 18, SANS, INK, "middle"))
    save("figA-3_baseline_bad.svg", svg(W, H, "\n".join(body)))
    return fixed_y




# ---------------------------------------------------------------- 文字装飾（はじめに・第1章・第2章）
# 色は Kindle では色のまま、紙では灰の濃さで見分けられるように明るさを離して選ぶ。

NAVY = "#1d3557"
RED = "#e63946"
YELLOW = "#ffd23f"
CREAM = "#fff6e0"
WHITE = "#ffffff"
NIGHT = "#14213d"
CYAN = "#7df9ff"

# 見本の字は、その装飾が与える印象の言葉にする。
# 同じ図の「だめ」と「直し」は、装飾だけを見比べられるように同じ言葉にし、変種の図は、変わった印象の言葉に替える。
W_HERO = "楽しい"       # はじめに・第1章・図17-1
W_RIM = "元気"          # 袋文字
W_MULTI = "にぎやか"    # 第3章
W_OUT = "上品"          # 中抜き
W_INLINE = "昭和"       # インライン（図4-2 は「レトロ」）
W_GRAD = "ぷる"         # 第5章（図5-1 は「ぷるん」。字の頭がそろう言葉にする：「つや」は「つ」の頭が低く、塗りの黄が見えない）
W_GARA = "陽気"         # 第6章
W_PHOTO = "真夏"        # 絵や写真で塗る
W_KAGE = "浮く"         # 第7章
W_OSHI = "重い"         # 第8章
W_NEON = "特別"         # 第9章
W_HAN = "古い"          # 第10章
BLACK_W = 900

# 見本の言葉ごとの書体。書体も印象の一部なので、言葉と装飾の印象に合うウェブフォントを選ぶ
# （見本を一つのゴシック体に偏らせない）。
# どれも Google Fonts の書体で、OFL 1.1。同じ言葉は、どの図でも同じ書体にする（「だめ」と「直し」を、装飾だけで見比べられる）。
# 「違うのは〜だけ」と言う図は、違う言葉でも書体をそろえる（図5-5・14-5。check_examples.py の (48)）。
# ここに無い言葉（図3-3 の「明」）と図の札は、Noto Sans CJK JP で描く。
FONT_WORDS = {
    ("Mochiy Pop One", 400): "楽しい 楽 もっと楽しく 幼い 新発売 真夏 笑 わは",
    ("RocknRoll One", 400): "元気 元 気",
    ("Potta One", 400): "にぎやか 陽気 わくわくする ねえ 懐古",
    ("Dela Gothic One", 400): "重い 派手 強い ドン 特売 注意 沈む レトロ 昭和",
    ("Reggae One", 400): "勢い 勢いよく進む 鋭い 古い",   # 図5-5 の「勢い」だけは、書体をそろえて比べるので Shippori Mincho B1
    ("Zen Maru Gothic", 900): "ぷる ぷるん ぷ る 浮く お知らせ",
    ("Zen Maru Gothic", 400): "特別",
    ("Hachi Maru Pop", 400): "甘い",
    ("Kiwi Maru", 500): "軽い 遠くへ消える",
    ("Zen Antique", 400): "上品 豪華 上等",
    ("Shippori Mincho B1", 800): "高級 動き 涼風 表彰 確か",
    ("Kaisei Decol", 700): "和風 立つ",
    ("Yuji Boku", 400): "新茶",
    ("Zen Kurenaido", 400): "孤 独",
    ("DotGothic16", 400): "不穏",
    ("Yusei Magic", 400): "ぐるぐる",
}
WORD_FONT = {w: f for f, ws in FONT_WORDS.items() for w in ws.split()}


def font_of(word: str) -> tuple[str, int]:
    """見本の言葉の書体と太さ"""
    return WORD_FONT.get(word, (SANS, BLACK_W))


_STYLE = {400: "Regular", 500: "Medium", 700: "Bold", 800: "ExtraBold", 900: "Black"}


def word_file(word: str) -> str:
    """見本の言葉の書体のファイル"""
    fam, w = font_of(word)
    name = "NotoSansCJKjp" if fam == SANS else fam.replace(" ", "")
    return font_file(fam, _STYLE[w], f"{name}-{_STYLE[w]}." + ("otf" if fam == SANS else "ttf"))


# 太い縁でふさがるはずなのに、ブラウザが真ん中に地の色の点を残す穴の直径（字の大きさ 1 に対して。check_examples.py が書体から測って照らす）。
# 同じ色で、穴の直径と同じ幅の細い線を重ねて埋める（描き足しであって、層ではない。重ねの表には書かない）。
# 点が出たら、core/svg_figures.py の blank_spots が図を作るときに知らせる。
HOLES = {"ぷ": (0.075,), "る": (0.067,), "ぷる": (0.075, 0.067), "陽気": (0.063, 0.052), "軽い": (0.054,)}


class Stack:
    """アピアランスの重ね。同じ字を <defs> に一度だけ書き、層ごとに <use> で重ねる。
    layers は下の層から順に。1 層は dict：fill・stroke・sw（線の幅）・dx・dy（ずらし）・
    filter・join（角）・blend・extra（そのほかの属性）。"""

    _n = 0

    def __init__(self, word, x, y, size, anchor="start", spacing=0, font=None):
        family, weight = font or font_of(word)
        Stack._n += 1
        self.id = f"w{Stack._n}"
        ls = f' letter-spacing="{spacing}"' if spacing else ""
        self.defs = (f'<text data-art="1" id="{self.id}" x="{x:.1f}" y="{y:.1f}" font-size="{size}" '
                     f'font-family="{family}" font-weight="{weight}" text-anchor="{anchor}"{ls}>'
                     f'{escape(word)}</text>')
        self.layers: list[str] = []
        self.size = size
        self.holes = HOLES.get(word, ()) if font is None else ()

    def add(self, fill="none", stroke=None, sw=0, dx=0, dy=0, filter=None, join="round", blend=None, extra=""):
        a = [f'href="#{self.id}"', f'fill="{fill}"']
        if stroke:
            a += [f'stroke="{stroke}"', f'stroke-width="{sw:g}"', f'stroke-linejoin="{join}"']
        if dx or dy:
            a.append(f'x="{dx:g}" y="{dy:g}"')
        if filter:
            a.append(f'filter="url(#{filter})"')
        if blend:
            a.append(f'style="mix-blend-mode:{blend}"')
        if extra:
            a.append(extra)
        self.layers.append(f'<use {" ".join(a)}/>')
        if stroke and not (dx or dy or filter):
            self._plug(stroke, sw, extra)
        return self

    def _plug(self, stroke, sw, extra=""):
        """穴の塗り残しを埋める（HOLES）。2026-12-24 読者レビュー：図5-1・5-3・5-4【誤り】のあと、
        図2-1・3-5・5-2・6-3 にも残っていたので、図ごとに手で足すのをやめて、どの図でも足す。"""
        for hole in self.holes:
            w = round(hole * self.size, 1)
            if w < sw:
                self.layers.append(f'<use href="#{self.id}" fill="none" stroke="{stroke}" stroke-width="{w:g}" '
                                   f'stroke-linejoin="round"{" " + extra if extra else ""}/>')
        return self

    def extrude(self, steps, dx, dy, colors, sw=2):
        """押し出し：少しずつずらした写しを奥から手前へ重ねる。colors(t) は t=1 が奥、0 に近いほど手前。
        sw は写しの線の幅（袋文字の上に重ねるなら、いちばん外の線と同じ幅にする）。"""
        for k in range(steps, 0, -1):
            t = k / steps
            self.add(fill=colors(t), stroke=colors(t), sw=sw, dx=dx * t, dy=dy * t)
        return self

    def body(self):
        return '<g data-art="1">' + "".join(self.layers) + "</g>"


def mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(p + (q - p) * t):02x}" for p, q in zip(a, b))


GRAD_DEFS = (
    f'<linearGradient id="g_fill" x1="0" y1="0" x2="0" y2="1">'
    f'<stop offset="0.15" stop-color="{YELLOW}"/><stop offset="0.85" stop-color="{RED}"/></linearGradient>'
    f'<linearGradient id="g_line" x1="0" y1="0" x2="1" y2="0">'
    f'<stop offset="0" stop-color="{RED}"/><stop offset="1" stop-color="{NAVY}"/></linearGradient>'
    f'<pattern id="p_stripe" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
    f'<rect width="8" height="8" fill="{YELLOW}"/><rect width="4" height="8" fill="{RED}"/></pattern>'
    f'<filter id="f_soft" x="-30%" y="-30%" width="160%" height="160%">'
    f'<feGaussianBlur stdDeviation="3"/></filter>'
)

# はじめにの一枚（図0-1）の重ね。下の層から。第1章の表と同じ。
HERO_LAYERS = [
    ("押し出し", "暗い紺。塗り＋線 30。右下へ 1 ずつずらした写しを 14 枚"),
    ("外の線", "紺。線 30"),
    ("内の線", "白。線 16"),
    ("塗り", "上の黄から下の赤へのグラデーション"),
]


def hero(st: Stack, depth=14, outer=30, inner=16):
    st.extrude(depth, depth, depth, lambda t: "#0b1a2e", sw=outer)  # 外の線より暗い紺
    st.add(fill=NAVY, stroke=NAVY, sw=outer)
    st.add(fill=WHITE, stroke=WHITE, sw=inner)
    st.add(fill="url(#g_fill)")
    return st


def fig0_1():
    W, H = 560, 260
    st = hero(Stack(W_HERO, W / 2 - 8, 190, 150, anchor="middle"))
    save("fig0-1_tanoshii.svg", svg(W, H, f'<rect width="{W}" height="{H}" fill="{CREAM}"/>'
                                     f'<defs>{GRAD_DEFS}{st.defs}</defs>{st.body()}'))


MATSURI = ["にぎやか", "夜・特別", "懐かしい", "涼しく上品"]   # 図0-2 の四枚（code/ai/matsuri_1〜4）


def fig0_2():
    """この本の頼み方で AI に頼んだ「夏祭り」。返ってきた HTML（code/ai/matsuri_N.html）の絵を、直さずに並べる。
    四枚の CSS と id がぶつからないように、名前だけを枚ごとに替える。"""
    W, H = 560, 324
    k = 272 / 560
    body = [f'<rect width="{W}" height="{H}" fill="{WHITE}"/>']
    for i, label in enumerate(MATSURI, 1):
        src = re.sub(r"<!--.*?-->", "", (_HERE / "ai" / f"matsuri_{i}.html").read_text(encoding="utf-8"), flags=re.S)
        css = re.sub(r"/\*.*?\*/", "", re.search(r"<style>(.*?)</style>", src, re.S)[1], flags=re.S)
        inner = re.search(r"<svg[^>]*>(.*?)</svg>", src, re.S)[1]
        ground = re.search(r"background: (#[0-9a-f]{6})", css)[1]
        for name in set(re.findall(r'\bid="([^"]+)"', inner)):
            inner = inner.replace(f'id="{name}"', f'id="m{i}{name}"').replace(f'"#{name}"', f'"#m{i}{name}"').replace(f"url(#{name})", f"url(#m{i}{name})")
            css = re.sub(rf"#{name}\b(?=\s*{{)", f"#m{i}{name}", css)
        # <use> で呼び出した字には「#m1 .ji」のような親つきの指定が効かないので、class の名前のほうを枚ごとに替える
        inner = re.sub(r'class="([^"]+)"', lambda m: 'class="' + " ".join(f"m{i}{c}" for c in m[1].split()) + '"', inner)
        rules = []
        for sel, decl in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
            sel = sel.strip()
            if sel == "body":
                continue
            if re.search(r"--\w+:", decl) or sel.endswith(" svg"):   # 色の変数と、<svg> に書いた字の指定は、枚ごとの <g> に付ける
                keep = ";".join(d for d in decl.split(";") if re.match(r"\s*(--|font|text-anchor|stroke-line)", d))
                rules.append(f"#m{i} {{{keep}}}")
            elif re.search(r"fill|stroke|font|text-anchor", decl):
                rules.append(re.sub(r"\.(?=[a-z])", f".m{i}", sel) + f" {{{decl}}}")
        x, y = 4 + (i - 1) % 2 * 280, 4 + (i - 1) // 2 * 162
        body.append(f'<style>{"".join(rules)}</style>'
                    f'<svg x="{x}" y="{y}" width="272" height="{260 * k:.1f}" viewBox="0 0 560 260">'
                    f'<rect data-art="1" width="560" height="260" rx="12" fill="{ground}"/><g id="m{i}" data-art="1">{inner}</g></svg>')
        body.append(text(x + 136, y + 148, label, 18, SANS, INK, "middle"))
    save("fig0-2_matsuri.svg", svg(W, H, "".join(body)))


def fig1_1():
    """分解図：図0-1 の層を一枚ずつ並べ、下で重ねる。字は「楽」一字。"""
    W, H = 560, 320
    size = 72
    defs = [GRAD_DEFS]
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    bw = 122
    names = [n for n, _ in HERO_LAYERS]
    for i in range(4):
        x = 16 + i * (bw + 12)
        st = Stack("楽", x + bw / 2 - 4, 112, size, anchor="middle")
        if i == 0:
            st.extrude(7, 7, 7, lambda t: "#0b1a2e", sw=16)
        elif i == 1:
            st.add(fill=NAVY, stroke=NAVY, sw=16)
        elif i == 2:
            st.add(fill=WHITE, stroke=WHITE, sw=8)
        else:
            st.add(fill="url(#g_fill)")
        defs.append(st.defs)
        # 白い層は地の上で見えないので、台を灰にする
        body.append(f'<rect x="{x}" y="20" width="{bw}" height="120" rx="6" fill="{LIGHT if i == 2 else WHITE}" '
                    f'stroke="{LIGHT}" stroke-width="1"/>')
        body.append(st.body())
        body.append(text(x + bw / 2, 168, f"{i + 1} {names[i]}", 18, SANS, INK, "middle"))
    body.append(text(W / 2, 206, "1 から順に重ねると ↓", 18, SANS, GRAY, "middle"))
    st = hero(Stack("楽", W / 2 - 4, 290, 72, anchor="middle"), depth=7, outer=16, inner=8)
    defs.append(st.defs)
    body.append(st.body())
    save("fig1-1_layers.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig1_2():
    """線は輪郭の内と外に半分ずつ。上に置くと字がやせ、下に置くと袋文字になる。"""
    W, H = 560, 230
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, (label, order) in enumerate([("線が上：字がやせる", "top"), ("線が下：袋文字", "under")]):
        x = 40 + i * 270
        st = Stack(W_RIM, x, 150, 100)
        if order == "top":
            st.add(fill=RED)
            st.add(stroke=NAVY, sw=10)
        else:
            st.add(fill=NAVY, stroke=NAVY, sw=10)
            st.add(fill=RED)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(x + 100, 212, label, 18, SANS, INK, "middle"))
    save("fig1-2_order.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def without_import(src: str) -> str:
    """ウェブフォントを読む <style> を外す。図は、この機械に入れた同じ書体で描く（ネットにつながなくても描ける）"""
    return re.sub(r'  <style>\n  @import .*?</style>\n', "", src, flags=re.S)


def fig1_3():
    """本文のいちばん短いコード（code/fukuro.svg）を、そのまま図にする。"""
    src = without_import((Path(__file__).parent / "fukuro.svg").read_text(encoding="utf-8"))
    m = re.search(r'width="(\d+)" height="(\d+)"', src)
    w, h = m.group(1), m.group(2)
    inner = src[src.index(">", src.index("<svg")) + 1: src.rindex("</svg>")]
    body = (f'<rect width="{w}" height="{h}" fill="{CREAM}"/>'
            + inner.replace("<!-- 下の層から順に書く -->", "")
                   .replace('<use href="#w"', '<g data-art="1"><use href="#w"', 1)
                   .replace("</svg>", ""))
    body = body.rstrip() + "</g>"
    save("fig1-3_fukuro.svg", svg(int(w), int(h), body))


def fig1_4():
    """だめな例：多重袋文字の角を尖らせる（miter）と、鋭い角からトゲが出る。"""
    W, H = 560, 230
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, (label, join) in enumerate([("だめ：角が miter", "miter"), ("直し：角が round", "round")]):
        x = 70 + i * 270
        st = Stack("楽", x, 160, 120)
        st.add(fill=NAVY, stroke=NAVY, sw=30, join=join)
        st.add(fill=WHITE, stroke=WHITE, sw=16, join=join)
        st.add(fill=RED)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(x + 60, 216, label, 18, SANS, INK, "middle"))
    save("fig1-4_miter.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


# 第2章：装飾の家族。（家族, 名前, 回すつまみ, 章, 見本の言葉＝その装飾が与える印象）
DECOS = [
    ("縁取る", "袋文字", "線の幅", 3, "元気"),
    ("縁取る", "多重袋文字", "線の幅", 3, "派手"),
    ("縁取る", "中抜き", "線の幅", 4, "上品"),
    ("塗る", "グラデ塗り", "塗るもの", 5, "ぷる"),
    ("塗る", "線のグラデ", "塗るもの", 5, "勢い"),
    ("塗る", "柄で塗る", "塗るもの", 6, "陽気"),
    ("立てる", "落ち影", "ずらし", 7, "浮く"),
    ("立てる", "押し出し", "ずらし", 8, "重い"),
    ("立てる", "シェード", "ずらし", 8, "確か"),
    ("光らせる", "ネオン", "ぼかし", 9, "特別"),
    ("ずらす", "版ずれ", "ずらし", 10, "古い"),
    ("曲げる", "線に乗る", "並び", 11, "わくわくする"),
]


def deco_tile(name, word, x, y, size):
    # ネオンの「特別」だけは、管に見えるように並の太さの字にする（第9章。FONT_WORDS）
    st = Stack(word, x, y, size, anchor="middle")
    if name == "袋文字":
        st.add(fill=NAVY, stroke=NAVY, sw=12).add(fill=RED)
    elif name == "多重袋文字":
        st.add(fill=NAVY, stroke=NAVY, sw=15).add(fill=YELLOW, stroke=YELLOW, sw=10) \
          .add(fill=WHITE, stroke=WHITE, sw=5).add(fill=RED)
    elif name == "中抜き":
        st.add(stroke=NAVY, sw=3)
    elif name == "グラデ塗り":
        st.add(fill=NAVY, stroke=NAVY, sw=8).add(fill="url(#g_fill)")
    elif name == "線のグラデ":
        st.add(fill="url(#g_line)", stroke="url(#g_line)", sw=14).add(fill=WHITE)
    elif name == "柄で塗る":
        st.add(fill=NAVY, stroke=NAVY, sw=8).add(fill="url(#p_stripe)")
    elif name == "落ち影":
        st.add(fill=NAVY, dx=5, dy=5, filter="f_soft", extra='opacity="0.6"').add(fill=RED)
    elif name == "押し出し":
        st.extrude(9, 9, 9, lambda t: NAVY).add(fill=RED, stroke=NAVY, sw=1.5)
    elif name == "シェード":
        st.extrude(9, 9, 9, lambda t: mix("#e0a100", "#6b3d00", t)).add(fill=YELLOW)
    elif name == "ネオン":
        neon(st)   # 図9-1 と同じ作り（にじみ二枚・白に近い管）
    elif name == "版ずれ":
        hanzure(st, 1.6)   # 図10-1（120 に 4）と同じ割合
    return st


def fig2_1():
    """十二の装飾を、それぞれの印象の言葉で。"""
    cols, rows = 4, 3
    cw, chh, gap = 130, 132, 8
    W = cols * cw + (cols + 1) * gap
    H = rows * chh + (rows + 1) * gap
    defs = [GRAD_DEFS, NEON_DEFS, f'<path id="arch" d="M 12,92 Q 65,10 118,92"/>']
    body = [f'<rect width="{W}" height="{H}" fill="{WHITE}"/>']
    for i, (fam, name, knob, ch, word) in enumerate(DECOS):
        x = gap + (i % cols) * (cw + gap)
        y = gap + (i // cols) * (chh + gap)
        bg = NIGHT if name == "ネオン" else CREAM
        fg = WHITE if name == "ネオン" else INK
        body.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{chh}" rx="6" fill="{bg}"/>')
        if name == "線に乗る":
            body.append(f'<g transform="translate({x} {y})"><g data-art="1">'
                        f'<text font-family="{font_of(word)[0]}" font-size="19" font-weight="{font_of(word)[1]}" fill="{RED}" '
                        f'stroke="{NAVY}" stroke-width="4" paint-order="stroke" stroke-linejoin="round">'
                        f'<textPath href="#arch" startOffset="50%" text-anchor="middle">{word}</textPath>'
                        f'</text></g></g>')
        else:
            st = deco_tile(name, word, x + cw / 2 - (4 if name in ("押し出し", "シェード") else 0), y + 80, 50)
            defs.append(st.defs)
            body.append(st.body())
        body.append(text(x + cw / 2, y + chh - 12, name, 18, SANS, fg, "middle"))
    save("fig2-1_decos.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


FACES = ["Dela Gothic One", "Mochiy Pop One", "Shippori Mincho B1", "Yuji Boku", "Zen Maru Gothic", "DotGothic16"]


def fig2_2():
    """同じ言葉・同じ層で、書体だけを替える。"""
    W, H = 560, 300
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    weight = {f: max(w for g, w in FONT_WORDS if g == f) for f in FACES}
    for i, fam in enumerate(FACES):
        cx, y = 96 + i % 3 * 184, 84 + i // 3 * 146
        st = Stack("夏の夜", cx, y, 50, anchor="middle", font=(fam, weight[fam]))
        st.add(fill=NAVY, stroke=NAVY, sw=8).add(fill=YELLOW)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(cx, y + 46, fam, 18, SANS, INK, "middle"))
    save("fig2-2_faces.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


# ---------------------------------------------------------------- 第3章　袋文字と多重袋文字

GREEN = "#2a9d8f"

# 第3章の重ねの表（code/tajuu.svg と同じ）。（名前, 色の名, 色, 線の幅）。線の幅 0 は塗りだけ。
MULTI_LAYERS = [
    ("外の縁", "紺", NAVY, 36),
    ("中の縁", "白", WHITE, 24),
    ("内の縁", "赤", RED, 12),
    ("塗り", "黄", YELLOW, 0),
]
# だめな例（図3-2）：中の縁を緑にすると、緑と赤の明るさがほぼ同じで、白黒では一本に溶ける
MULTI_BAD = [("外の縁", "紺", NAVY, 36), ("中の縁", "緑", GREEN, 24), ("内の縁", "赤", RED, 12), ("塗り", "黄", YELLOW, 0)]


def gray(c: str) -> int:
    """白黒にしたときの明るさ（0〜255）。テレビの白黒と同じ重み 0.299・0.587・0.114。"""
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return round(0.299 * r + 0.587 * g + 0.114 * b)


GRAY_FILTER = ('<filter id="f_gray" color-interpolation-filters="sRGB">'
               '<feColorMatrix type="matrix" values="0.299 0.587 0.114 0 0  0.299 0.587 0.114 0 0  '
               '0.299 0.587 0.114 0 0  0 0 0 1 0"/></filter>')


def stack_layers(st: Stack, layers, scale=1.0):
    for _, _, col, sw in layers:
        if sw:
            st.add(fill=col, stroke=col, sw=sw * scale)
        else:
            st.add(fill=col)
    return st


def code_figure(src_name: str, out_name: str, bg=CREAM):
    """本文に載せた SVG（code/ のファイル）を、そのまま図にする。"""
    src = without_import((Path(__file__).parent / src_name).read_text(encoding="utf-8"))
    m = re.search(r'width="(\d+)" height="(\d+)"', src)
    w, h = int(m.group(1)), int(m.group(2))
    inner = src[src.index(">", src.index("<svg")) + 1: src.rindex("</svg>")]
    inner = re.sub(r"<!--.*?-->", "", inner, flags=re.S)
    i = inner.index("<use", inner.index("</defs>"))
    inner = inner.replace("<pattern ", '<pattern data-art="1" ')
    body = f'<rect width="{w}" height="{h}" fill="{bg}"/>' + inner[:i] + '<g data-art="1">' + inner[i:].rstrip() + "</g>"
    save(out_name, svg(w, h, body))


def fig3_1():
    code_figure("tajuu.svg", "fig3-1_tajuu.svg")


def fig3_2():
    """色の順。上の段は色、下の段は同じものを白黒にした。"""
    W, H = 560, 330
    defs = [GRAY_FILTER]
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, (label, layers) in enumerate([("だめ：緑と赤が隣り合う", MULTI_BAD), ("直し：明・暗を交互に", MULTI_LAYERS)]):
        cx = 150 + i * 270
        for row, flt in enumerate([None, "f_gray"]):
            st = stack_layers(Stack(W_MULTI, cx, 118 + row * 140, 60, anchor="middle"), layers, 0.5)
            defs.append(st.defs)
            g = st.body()
            body.append(f'<g filter="url(#{flt})">{g}</g>' if flt else g)
        body.append(text(cx, H - 14, label, 18, SANS, INK, "middle"))
    body.append(text(14, 30, "色", 18, SANS, GRAY))
    body.append(text(14, 170, "白黒", 18, SANS, GRAY))
    save("fig3-2_order.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig3_3():
    """穴が埋まる。同じ大きさの字に、いちばん外の線を太くしていく。"""
    W, H = 560, 222
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, (outer, label) in enumerate(HOLE_STEPS):
        cx = 96 + i * 184
        layers = [("", "", NAVY, outer), ("", "", WHITE, outer * 2 / 3), ("", "", RED, outer / 3), ("", "", YELLOW, 0)]
        st = stack_layers(Stack(HOLE_CHAR, cx, 148, HOLE_SIZE, anchor="middle"), layers)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(cx, H - 16, label, 18, SANS, INK, "middle"))
    save("fig3-3_holes.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


HOLE_CHAR = "明"   # 「明るい」の「明」。四角い穴が四つある
HOLE_SIZE = 120
HOLE_STEPS = [(9, "外の線 9"), (30, "外の線 30"), (48, "外の線 48")]


def fig3_4():
    """語全体で重ねるか、字ごとに重ねるか。"""
    W, H = 560, 200
    size = 60
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    panels = [("語全体", 0, False), (f"字ごと・字間 {TIGHT}".replace("-", "−"), TIGHT, True),
              (f"字ごと・字間 {SPACING}", SPACING, True)]
    for i, (label, sp, each) in enumerate(panels):
        cx = 96 + i * 184
        if not each:
            st = stack_layers(Stack(W_RIM, cx, 120, size, anchor="middle"), MULTI_LAYERS, 0.5)
            defs.append(st.defs)
            body.append(st.body())
        else:
            total = size * len(W_RIM) + sp * (len(W_RIM) - 1)
            x = cx - total / 2
            for ch in W_RIM:
                st = stack_layers(Stack(ch, x, 120, size), MULTI_LAYERS, 0.5)
                defs.append(st.defs)
                body.append(st.body())
                x += size + sp
        body.append(text(cx, H - 16, label, 18, SANS, INK, "middle"))
    save("fig3-4_spacing.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


SPACING = 28
TIGHT = -14

# 図3-5 の変種。縁の見える太さ（内から外へ）と色。線の幅は、内から順に見える太さを足して 2 倍にしたもの。
VARIANTS = [
    ("等しい段", [(3, RED), (3, WHITE), (3, NAVY)]),
    ("外ほど太い", [(2, RED), (3, WHITE), (6, NAVY)]),
    ("外を白に（シール）", [(4, NAVY), (7, WHITE)]),
]


def rims_to_widths(rims):
    out, acc = [], 0
    for r, col in rims:
        acc += r
        out.append((col, acc * 2))
    return out   # 内から外へ（線の幅）


def fig3_5():
    W, H = 560, 200
    defs = [f'<filter id="f_drop" x="-20%" y="-20%" width="140%" height="160%">'
            f'<feGaussianBlur stdDeviation="2.5"/></filter>']
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, (label, rims) in enumerate(VARIANTS):
        word = ("元気", "強い", "軽い")[i]
        cx = 96 + i * 184
        st = Stack(word, cx, 124, 74, anchor="middle")
        widths = rims_to_widths(rims)
        if label.startswith("外を白"):
            st.add(fill=INK, stroke=INK, sw=widths[-1][1], dx=3, dy=4, filter="f_drop", extra='opacity="0.35"')
        for col, sw in reversed(widths):
            st.add(fill=col, stroke=col, sw=sw)
        st.add(fill=YELLOW)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(cx, H - 16, label, 18, SANS, INK, "middle"))
    save("fig3-5_variants.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


# ---------------------------------------------------------------- 第4章　中抜きとインライン

# インラインの重ねの表（code/inline.svg と同じ）。（名前, 色の名, 色, 線の幅, 内側だけか）
INLINE_LAYERS = [
    ("塗り", "赤", RED, 0, False),
    ("光の筋", "白", WHITE, 10, True),
    ("縁の帯", "赤", RED, 6, True),
]
OUTLINE_SW = 4          # 図4-1 の中抜きの線の幅
INLINE_GOOD = (6, 2)    # 縁の帯（線の幅）6・光の筋 2
INLINE_SMALL = (3.6, 1.2)   # 図4-4：字の大きさ 72 に合わせて、120 用の 6・2 を 0.6 倍にする（4.6 節の決まり）
INLINE_DEEP = (14, 4)   # 図4-3 だめな例


def inline_layers(st: Stack, clip_id: str, band: float, line: float, col=RED, light=WHITE):
    """band＝内側の縁の帯の線の幅、line＝光の筋の太さ（見える幅）。どちらも字の内側だけに出す。"""
    st.add(fill=col)
    st.add(stroke=light, sw=band + 2 * line, extra=f'clip-path="url(#{clip_id})"', join="round")
    st.add(stroke=col, sw=band, extra=f'clip-path="url(#{clip_id})"', join="round")
    return st


def fig4_1():
    """中抜きとインライン。"""
    W, H = 560, 210
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    st = Stack(W_OUT, 140, 130, 110, anchor="middle")
    st.add(stroke=NAVY, sw=OUTLINE_SW)
    defs.append(st.defs)
    body.append(st.body())
    body.append(text(140, H - 16, "中抜き", 18, SANS, INK, "middle"))
    st = Stack(W_INLINE, 420, 130, 110, anchor="middle")
    defs.append(st.defs + f'<clipPath id="c41"><use href="#{st.id}"/></clipPath>')
    inline_layers(st, "c41", *INLINE_GOOD)
    body.append(st.body())
    body.append(text(420, H - 16, "インライン", 18, SANS, INK, "middle"))
    save("fig4-1_outline_inline.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig4_2():
    code_figure("inline.svg", "fig4-2_inline.svg")


# 図4-3：中抜きを小さくしていく（線の幅は同じ）
SMALL_SIZES = [96, 48, 24]


def fig4_3():
    """だめな例。上：中抜きを小さくすると、線どうしがくっつく。下：インラインを深くしすぎると、細い所が白く抜ける。"""
    W, H = 560, 330
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    x = 30
    for size in SMALL_SIZES:
        st = Stack(W_OUT, x, 110, size)
        st.add(stroke=NAVY, sw=OUTLINE_SW)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(x + size, 150, f"大きさ {size}", 18, SANS, INK, "middle"))
        x += size * 2 + 40
    for i, (band, line) in enumerate([INLINE_GOOD, INLINE_DEEP]):
        label = f"白の線 {band + 2 * line}・赤の線 {band}"
        cx = 140 + i * 280
        st = Stack(W_INLINE, cx, 270, 100, anchor="middle")
        cid = f"c43_{i}"
        defs.append(st.defs + f'<clipPath id="{cid}"><use href="#{st.id}"/></clipPath>')
        inline_layers(st, cid, band, line)
        body.append(st.body())
        body.append(text(cx, H - 12, label, 18, SANS, INK, "middle"))
    save("fig4-3_too_thin.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig4_4():
    """変種：ずらした塗り・二重線・袋文字のインライン。"""
    W, H = 560, 200
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    labels = ["ずらした塗り", "二重線", "袋文字＋インライン"]
    for i, label in enumerate(labels):
        word = ("懐古", "上等", "昭和")[i]
        cx = 96 + i * 184
        st = Stack(word, cx, 120, 72, anchor="middle")
        if i == 0:
            st.add(fill=YELLOW, dx=OFFSET, dy=OFFSET)
            st.add(stroke=NAVY, sw=3)
        elif i == 1:
            st.add(stroke=NAVY, sw=DOUBLE[0])
            st.add(stroke=CREAM, sw=DOUBLE[1])
        else:
            st.add(fill=NAVY, stroke=NAVY, sw=14)
            cid = "c44"
            defs.append(f'<clipPath id="{cid}"><use href="#{st.id}"/></clipPath>')
            inline_layers(st, cid, *INLINE_SMALL)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(cx, H - 16, label, 18, SANS, INK, "middle"))
    save("fig4-4_variants.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


OFFSET = 6
DOUBLE = (9, 3)   # 紺の線 9 の上に、地の色の線 3 と塗り


# ---------------------------------------------------------------- 第5章　塗りと線のグラデーション

# 第5章の重ねの表（code/grad.svg と同じ）。（名前, 中身, 線の幅）
GRAD_LAYERS = [
    ("外の縁", "紺", 30),
    ("内の縁", "上の赤から下の黄へのグラデーション（塗りと逆向き）", 16),
    ("塗り", "上の黄から下の赤へのグラデーション", 0),
]
GRAD_STOPS = (0.15, 0.85)
PU_HOLE = 9 / 120   # 「ぷ」の右上の丸い穴の直径（字の大きさ 1 に対して。grad.svg の線 9 と同じ）


def lin(gid, stops, x2=0, y2=1, x1=0, y1=0, units=None):
    """stops は [(位置, 色)]。units="userSpaceOnUse" なら x1… は画面の座標。"""
    u = f' gradientUnits="{units}"' if units else ""
    st = "".join(f'<stop offset="{o:g}" stop-color="{c}"/>' for o, c in stops)
    return f'<linearGradient id="{gid}" x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}"{u}>{st}</linearGradient>'


def fig5_1():
    code_figure("grad.svg", "fig5-1_grad.svg")


STOP_SETS = [
    ("止まり 0 と 1", [(0, YELLOW), (1, RED)]),
    ("止まり 0.15 と 0.85", [(0.15, YELLOW), (0.85, RED)]),
    ("止まり 0.5 と 0.5", [(0.5, YELLOW), (0.5, RED)]),
]


def fig5_2():
    """止まりの位置。どれも上の黄から下の赤へ。"""
    W, H = 560, 200
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, (label, stops) in enumerate(STOP_SETS):
        cx = 96 + i * 184
        defs.append(lin(f"g52_{i}", stops))
        st = Stack(W_GRAD, cx, 122, 68, anchor="middle")
        st.add(fill=NAVY, stroke=NAVY, sw=10).add(fill=f"url(#g52_{i})")
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(cx, H - 16, label, 18, SANS, INK, "middle"))
    save("fig5-2_stops.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig5_3():
    """語全体か字ごとか。どちらも左の黄から右の赤への横のグラデーション。"""
    W, H = 560, 210
    defs = [lin("g53", [(0, YELLOW), (1, RED)], x2=1, y2=0)]
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    size = 96
    for i, label in enumerate(["語全体", "字ごと"]):
        cx = 140 + i * 280
        if i == 0:
            st = Stack(W_GRAD, cx, 132, size, anchor="middle")
            st.add(fill=NAVY, stroke=NAVY, sw=12).add(fill="url(#g53)")
            defs.append(st.defs)
            body.append(st.body())
        else:
            x = cx - size
            for ch in W_GRAD:
                st = Stack(ch, x, 132, size)
                st.add(fill=NAVY, stroke=NAVY, sw=12).add(fill="url(#g53)")
                defs.append(st.defs)
                body.append(st.body())
                x += size
        body.append(text(cx, H - 16, label, 18, SANS, INK, "middle"))
    save("fig5-3_units.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig5_4():
    """だめな例：縁と塗りを同じ向きにすると、境目が消える。下の段は白黒。"""
    W, H = 560, 330
    defs = [GRAY_FILTER,
            lin("g54f", [(0.15, YELLOW), (0.85, RED)]),
            lin("g54r", [(0.15, RED), (0.85, YELLOW)])]
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, (label, rim) in enumerate([("だめ：縁と塗りが同じ向き", "g54f"), ("直し：縁と塗りが逆向き", "g54r")]):
        cx = 150 + i * 270
        for row, flt in enumerate([None, "f_gray"]):
            st = Stack(W_GRAD, cx, 118 + row * 140, 84, anchor="middle")
            st.add(fill=NAVY, stroke=NAVY, sw=22).add(fill=f"url(#{rim})", stroke=f"url(#{rim})", sw=12)
            st.add(fill="url(#g54f)")
            defs.append(st.defs)
            g = st.body()
            body.append(f'<g filter="url(#{flt})">{g}</g>' if flt else g)
        body.append(text(cx, H - 14, label, 18, SANS, INK, "middle"))
    body.append(text(14, 30, "色", 18, SANS, GRAY))
    body.append(text(14, 170, "白黒", 18, SANS, GRAY))
    save("fig5-4_same_dir.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


# 両端の止まりは、字の形の上の端（「高級」は箱の約 0.21）と下の端（約 0.87）に置く。0 と 1 では、明るい金が字に出ない（5.4 節）
GOLD = [(0.21, "#fff4c2"), (0.5, "#c88a00"), (0.5, "#ffe27a"), (0.87, "#8a5a00")]


def fig5_5():
    """変種：横・斜め・金属。書体は三つとも同じ。"""
    W, H = 560, 200
    defs = [lin("g55a", [(0, YELLOW), (1, RED)], x2=1, y2=0),
            lin("g55b", [(0.2, YELLOW), (0.8, RED)], x2=1, y2=1),
            lin("g55c", GOLD)]
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, (label, gid) in enumerate([("横", "g55a"), ("斜め", "g55b"), ("金属（止まり 4 つ）", "g55c")]):
        word = ("勢い", "動き", "高級")[i]
        cx = 96 + i * 184
        st = Stack(word, cx, 122, 68, anchor="middle", font=font_of("高級"))   # 塗りだけを見比べるので、書体はそろえる
        st.add(fill=NAVY, stroke=NAVY, sw=10).add(fill=f"url(#{gid})")
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(cx, H - 16, label, 18, SANS, INK, "middle"))
    save("fig5-5_variants.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


# ---------------------------------------------------------------- 第6章　柄と絵で塗る

# 第6章の重ねの表（code/gara.svg と同じ）。（名前, 中身, 線の幅）
GARA_LAYERS = [
    ("外の縁", "紺", 20),
    ("内の縁", "白", 8),
    ("塗り", "斜めの縞（黄の地に赤の帯。札 12、帯 6、45 度）", 0),
]
STRIPE_TILE, STRIPE_BAND = 12, 6


def stripe(pid, tile, band, a=YELLOW, b=RED, angle=45):
    return (f'<pattern id="{pid}" width="{tile:g}" height="{tile:g}" patternUnits="userSpaceOnUse" '
            f'patternTransform="rotate({angle})"><rect width="{tile:g}" height="{tile:g}" fill="{a}"/>'
            f'<rect width="{band:g}" height="{tile:g}" fill="{b}"/></pattern>')


def dots(pid, tile=14, r=4, a=YELLOW, b=RED):
    return (f'<pattern id="{pid}" width="{tile}" height="{tile}" patternUnits="userSpaceOnUse">'
            + (f'<rect width="{tile}" height="{tile}" fill="{a}"/>' if a else "") +   # a が None なら玉の間は透ける
            f'<circle cx="{tile / 4:g}" cy="{tile / 4:g}" r="{r}" fill="{b}"/>'
            f'<circle cx="{tile * 3 / 4:g}" cy="{tile * 3 / 4:g}" r="{r}" fill="{b}"/></pattern>')


def check(pid, tile=16, a=WHITE, b=RED):
    h = tile / 2
    return (f'<pattern id="{pid}" width="{tile}" height="{tile}" patternUnits="userSpaceOnUse">'
            f'<rect width="{tile}" height="{tile}" fill="{a}"/>'
            f'<rect width="{h:g}" height="{h:g}" fill="{b}"/><rect x="{h:g}" y="{h:g}" width="{h:g}" '
            f'height="{h:g}" fill="{b}"/></pattern>')


def scene(x, y, w, h, gid, band=0.45, yellow=0.62):
    """写真の代わりに描いた夕焼けの海。左上が (x, y)。band は空の橙の帯、yellow は黄に変わり切る高さ（空の中の割合）。"""
    sky = lin(gid, [(0, "#2b2d6e"), (band, "#e8572a"), (yellow, "#ffd23f")])
    hy = y + h * 0.62
    parts = [f'<rect x="{x}" y="{y}" width="{w}" height="{h * 0.62:.1f}" fill="url(#{gid})"/>',
             f'<circle cx="{x + w * 0.62:.1f}" cy="{hy:.1f}" r="{h * 0.2:.1f}" fill="#fff1a8"/>',
             f'<path d="M {x},{hy:.1f} L {x + w * 0.18:.1f},{hy - h * 0.16:.1f} L {x + w * 0.34:.1f},{hy - h * 0.05:.1f} '
             f'L {x + w * 0.48:.1f},{hy - h * 0.2:.1f} L {x + w * 0.56:.1f},{hy:.1f} Z" fill="#3a1f3d"/>',
             f'<rect x="{x}" y="{hy:.1f}" width="{w}" height="{h * 0.38:.1f}" fill="#1f3b6e"/>']
    for k in range(7):
        yy = hy + 5 + k * h * 0.05
        ww = w * (0.10 + 0.05 * k)
        parts.append(f'<rect x="{x + w * 0.62 - ww / 2:.1f}" y="{yy:.1f}" width="{ww:.1f}" height="2.5" fill="#ffd23f" opacity="0.8"/>')
    return sky, "".join(parts)


def fig6_1():
    code_figure("gara.svg", "fig6-1_gara.svg")


def fig6_2():
    """絵で塗る：左は絵、真ん中は字の形で切り抜いた、右は縁を足した。"""
    W, H = 560, 210
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    labels = ["絵（写真の代わり）", "字の形で切り抜く", "縁を足す"]
    for i, label in enumerate(labels):
        x0 = 12 + i * 184
        sky, pic = scene(x0, 30, 168, 120, f"sky{i}")
        defs.append(sky)
        if i == 0:
            body.append(f'<g data-art="1">{pic}</g>')
        else:
            st = Stack(W_PHOTO, x0 + 84, 132, 80, anchor="middle")
            cid = f"c62_{i}"
            defs.append(st.defs + f'<clipPath id="{cid}"><use href="#{st.id}"/></clipPath>')
            if i == 2:
                st.add(fill=NAVY, stroke=NAVY, sw=14).add(fill=WHITE, stroke=WHITE, sw=6)
            body.append(st.body())
            body.append(f'<g data-art="1" clip-path="url(#{cid})">{pic}</g>')
        body.append(text(x0 + 84, H - 16, label, 18, SANS, INK, "middle"))
    save("fig6-2_picture.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


STRIPE_STEPS = [(6, 3), (16, 8), (40, 20)]   # （札, 帯）
STRIPE_SIZE = 72


def fig6_3():
    """柄の細かさ。同じ字に、帯の幅を変えた縞。"""
    W, H = 560, 200
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, (tile, band) in enumerate(STRIPE_STEPS):
        cx = 96 + i * 184
        defs.append(stripe(f"s63_{i}", tile, band))
        st = Stack(W_GARA, cx, 122, STRIPE_SIZE, anchor="middle")
        st.add(fill=NAVY, stroke=NAVY, sw=10).add(fill=f"url(#s63_{i})")
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(cx, H - 16, f"帯の幅 {band}", 18, SANS, INK, "middle"))
    save("fig6-3_scale.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig6_4():
    """変種：水玉・市松・縁を柄に。"""
    W, H = 560, 200
    defs = [dots("d64"), check("k64"), stripe("s64", 8, 4, NAVY, YELLOW)]
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, label in enumerate(["水玉", "市松", "縁を柄に"]):
        word = ("幼い", "和風", "注意")[i]
        cx = 96 + i * 184
        st = Stack(word, cx, 122, 68, anchor="middle")
        if i == 0:
            st.add(fill=NAVY, stroke=NAVY, sw=10).add(fill="url(#d64)")
        elif i == 1:
            st.add(fill=NAVY, stroke=NAVY, sw=10).add(fill="url(#k64)")
        else:
            st.add(fill="url(#s64)", stroke="url(#s64)", sw=18).add(fill=NAVY, stroke=NAVY, sw=4).add(fill=WHITE)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(cx, H - 16, label, 18, SANS, INK, "middle"))
    save("fig6-4_variants.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


# ---------------------------------------------------------------- 第7章　影を落とす

# 第7章の重ねの表（code/kage.svg と同じ）。（名前, 中身, 線の幅）
KAGE_LAYERS = [
    ("影", "黒。塗り＋線 14。右下へ 8・8 ずらし、ぼかし 4、不透明度 0.45", 14),
    ("縁", "紺。塗り＋線 14", 14),
    ("塗り", "黄", 0),
]
SHADOW = (8, 4, 0.45)   # ずらし・ぼかし・不透明度
LONG_STEPS = 40         # 長い影の写しの枚数（1 ずつ）


def blur_filter(fid, sd):
    return (f'<filter id="{fid}" x="-30%" y="-50%" width="160%" height="200%">'
            f'<feGaussianBlur stdDeviation="{sd:g}"/></filter>')


def fig7_1():
    code_figure("kage.svg", "fig7-1_kage.svg")


def fig7_2():
    """影の三つ：くっきり・ぼかし・長い影。"""
    W, H = 560, 200
    defs = [blur_filter("b72", 3)]
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, label in enumerate(["くっきりした影", "ぼかした影", f"長い影（{LONG_STEPS} 枚）"]):
        cx = 96 + i * 184 - (15 if i == 2 else 0)   # 長い影は右下へ 40 伸びるので、左へ寄せて枠に収める
        st = Stack(W_KAGE, cx, 106, 66, anchor="middle")
        if i == 0:
            st.add(fill=NAVY, stroke=NAVY, sw=6, dx=5, dy=5)
        elif i == 1:
            st.add(fill=INK, stroke=INK, sw=6, dx=6, dy=6, filter="b72", extra='opacity="0.5"')
        else:
            for k in range(LONG_STEPS, 0, -1):
                st.add(fill="#c9b48a", stroke="#c9b48a", sw=6, dx=k, dy=k)
        st.add(fill=NAVY, stroke=NAVY, sw=6).add(fill=YELLOW)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(96 + i * 184, H - 16, label, 18, SANS, INK, "middle"))
    save("fig7-2_kinds.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig7_3():
    """だめな例：影が遠すぎる・光が二つ。右が直し。"""
    W, H = 560, 200
    defs = [blur_filter("b73", 3),
            lin("g73bad", [(0.15, RED), (0.85, YELLOW)], x2=1, y2=1),
            lin("g73ok", [(0.15, YELLOW), (0.85, RED)], x2=1, y2=1)]
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    panels = [("だめ：影が遠い", 18, 0, 0.85, f"url(#g73ok)"),
              ("だめ：光が二つ", 6, 3, 0.5, "url(#g73bad)"),
              ("直し", 6, 3, 0.5, "url(#g73ok)")]
    for i, (label, d, blur, op, fill) in enumerate(panels):
        cx = 96 + i * 184 - 6
        st = Stack(W_KAGE, cx, 112, 66, anchor="middle")
        st.add(fill=INK, stroke=INK, sw=6, dx=d, dy=d, filter="b73" if blur else None, extra=f'opacity="{op}"')
        st.add(fill=NAVY, stroke=NAVY, sw=6).add(fill=fill)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(96 + i * 184, H - 16, label, 18, SANS, INK, "middle"))
    save("fig7-3_bad.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


INSET = 4   # 内側の影のずらし
FLOOR = (0.35, 0.6)    # 床の影：縦の縮み・横への倒れ


def fig7_4():
    """変種：床に落ちる影・シールの影・内側の影。"""
    W, H = 560, 200
    defs = [blur_filter("b74", 3), blur_filter("b74s", 2.5),
            '<filter id="b74i" x="-10%" y="-10%" width="120%" height="120%">'
            '<feGaussianBlur stdDeviation="2"/></filter>']
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    base = 122
    for i, label in enumerate(["床に落ちる影", "シールの影", "内側の影"]):
        word = ("立つ", "軽い", "沈む")[i]
        cx = 96 + i * 184
        st = Stack(word, cx - (16 if i == 0 else 0), base, 66, anchor="middle")
        if i == 0:
            k, s = FLOOR
            st.add(fill=INK, stroke=INK, sw=6, filter="b74", extra=f'opacity="0.35" transform="matrix(1 0 {-s} {-k} {s * base:g} {(1 + k) * base:g})"')
            st.add(fill=NAVY, stroke=NAVY, sw=6).add(fill=YELLOW)
        elif i == 1:
            st.add(fill=INK, stroke=INK, sw=16, dx=3, dy=4, filter="b74s", extra='opacity="0.35"')
            st.add(fill=WHITE, stroke=WHITE, sw=16).add(fill=RED)
        else:
            cid = "c74"
            defs.append(f'<clipPath id="{cid}"><use href="#{st.id}"/></clipPath>'
                        f'<mask id="m74"><rect x="0" y="0" width="{W}" height="{H}" fill="white"/>'
                        f'<use href="#{st.id}" x="{INSET}" y="{INSET}" fill="black"/></mask>')
            st.add(fill=YELLOW)
            st.layers.append(f'<g clip-path="url(#{cid})"><g filter="url(#b74i)">'
                             f'<rect x="0" y="0" width="{W}" height="{H}" fill="{INK}" opacity="0.6" mask="url(#m74)"/></g></g>')
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(cx, H - 16, label, 18, SANS, INK, "middle"))
    save("fig7-4_variants.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


# ---------------------------------------------------------------- 第8章　押し出しとシェード

# 第8章の重ねの表（code/oshidashi.svg と同じ）
OSHI_STEP, OSHI_N, OSHI_SW = 2, 6, 4
OSHI_BACK, OSHI_FRONT = "#5a3300", "#c27600"


def oshi_colors():
    """奥（t=1）から手前へ。code/oshidashi.svg の色と同じ。"""
    return [mix(OSHI_FRONT, OSHI_BACK, (k - 1) / (OSHI_N - 1)) for k in range(OSHI_N, 0, -1)]


def fig8_1():
    code_figure("oshidashi.svg", "fig8-1_oshidashi.svg")


STEP_SETS = [(6, 2), (2, 6), (1, 12)]   # （一歩, 枚数）。どれも奥行き 12


def fig8_2():
    """写しの一歩と枚数。奥行きはどれも 12。"""
    W, H = 560, 200
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, (step, n) in enumerate(STEP_SETS):
        cx = 92 + i * 184
        st = Stack(W_OSHI, cx, 112, 66, anchor="middle")
        for k in range(n, 0, -1):
            c = mix(OSHI_FRONT, OSHI_BACK, (k - 1) / max(1, n - 1))
            st.add(fill=c, stroke=c, sw=OSHI_SW, dx=step * k, dy=step * k)
        st.add(fill=YELLOW)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(96 + i * 184, H - 16, f"一歩 {step}・{n} 枚", 18, SANS, INK, "middle"))
    save("fig8-2_steps.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig8_3():
    """側面の明暗：一色・奥ほど暗い・手前ほど暗い。"""
    W, H = 560, 200
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    shades = [("一色", lambda t: OSHI_BACK), ("奥ほど暗い", lambda t: mix(OSHI_FRONT, OSHI_BACK, t)),
              ("手前ほど暗い", lambda t: mix(OSHI_BACK, OSHI_FRONT, t))]
    for i, (label, f) in enumerate(shades):
        cx = 92 + i * 184
        st = Stack(W_OSHI, cx, 112, 66, anchor="middle")
        st.extrude(12, 12, 12, f, sw=2)
        st.add(fill=YELLOW)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(96 + i * 184, H - 16, label, 18, SANS, INK, "middle"))
    save("fig8-3_shade.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


DEPTH_SIZE = 72
DEPTHS = [9, 30]


def fig8_4():
    """だめな例：奥行きが深すぎる。"""
    W, H = 560, 220
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, d in enumerate(reversed(DEPTHS)):   # ほかの図と同じく、左がだめ・右が直し
        cx = 140 + i * 270 - d / 2
        st = Stack(W_OSHI, cx, 112, DEPTH_SIZE, anchor="middle")
        st.extrude(d, d, d, lambda t: mix(OSHI_FRONT, OSHI_BACK, t), sw=2)
        st.add(fill=YELLOW)
        defs.append(st.defs)
        body.append(st.body())
        label = f"直し：奥行き {d}" if d == DEPTHS[0] else f"だめ：奥行き {d}"
        body.append(text(140 + i * 270, H - 16, label, 18, SANS, INK, "middle"))
    save("fig8-4_depth.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig8_5():
    """変種：袋文字の外に押し出す・押し出しに縁・影も足す。"""
    W, H = 560, 210
    defs = [GRAD_DEFS, blur_filter("b85", 4)]
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, label in enumerate(["袋文字の外へ", "押し出しに縁", "影も落とす"]):
        word = ("派手", "ドン", "確か")[i]
        cx = 90 + i * 184
        st = Stack(word, cx, 112, 62, anchor="middle")
        if i == 0:
            hero(st, depth=9, outer=16, inner=8)
        elif i == 1:
            st.extrude(9, 9, 9, lambda t: NAVY, sw=8)
            st.extrude(9, 9, 9, lambda t: mix(OSHI_FRONT, OSHI_BACK, t), sw=2)
            st.add(fill=NAVY, stroke=NAVY, sw=4).add(fill=YELLOW)
        else:
            st.add(fill=INK, stroke=INK, sw=2, dx=16, dy=16, filter="b85", extra='opacity="0.45"')
            st.extrude(9, 9, 9, lambda t: mix(OSHI_FRONT, OSHI_BACK, t), sw=2)
            st.add(fill=YELLOW)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(96 + i * 184, H - 16, label, 18, SANS, INK, "middle"))
    save("fig8-5_variants.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


# ---------------------------------------------------------------- 第9章　光らせる

NEON_LAYERS = [
    ("遠いにじみ", "水色。塗り＋線 6、ぼかし 10", 6),
    ("近いにじみ", "水色。塗り＋線 3、ぼかし 3", 3),
    ("管", "白に近い水色。塗り（字の太さは並）", 0),
]
TUBE = "#e8feff"


def neon(st: Stack, col=CYAN, far="f_far", near="f_near", core=TUBE, far_sw=6, near_sw=3):
    if far:
        st.add(fill=col, stroke=col, sw=far_sw, filter=far)
    if near:
        st.add(fill=col, stroke=col, sw=near_sw, filter=near)
    if core:
        st.add(fill=core)
    else:
        st.add(fill=col)
    return st


NEON_DEFS = blur_filter("f_far", 10) + blur_filter("f_near", 3)


def fig9_1():
    code_figure("neon.svg", "fig9-1_neon.svg")


def fig9_2():
    """暗い地が要る：同じネオンを夜の地と生成りの地に。"""
    W, H = 560, 210
    body = []
    defs = [NEON_DEFS]
    for i, (bg, label) in enumerate([(NIGHT, "夜の紺の地"), (CREAM, "生成りの地")]):
        x0 = i * 280
        body.append(f'<rect x="{x0}" y="0" width="280" height="{H}" fill="{bg}"/>')
        st = neon(Stack(W_NEON, x0 + 140, 128, 100, anchor="middle"))
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(x0 + 140, H - 14, label, 18, SANS, WHITE if bg == NIGHT else INK, "middle"))
    save("fig9-2_ground.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig9_3():
    """ぼかしの層：一枚だけ・二枚・芯なし。"""
    W, H = 560, 200
    defs = [NEON_DEFS]
    body = [f'<rect width="{W}" height="{H}" fill="{NIGHT}"/>']
    panels = [("にじみ一枚", dict(far=None)), ("にじみ二枚", {}), ("白い芯なし", dict(core=None))]
    for i, (label, kw) in enumerate(panels):
        cx = 96 + i * 184
        st = neon(Stack(W_NEON, cx, 118, 70, anchor="middle"), **kw)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(cx, H - 16, label, 18, SANS, WHITE, "middle"))
    save("fig9-3_layers.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


PINK = "#ff6ec7"


def fig9_4():
    """変種：袋文字に後光・桃色のネオン・消えかけ。"""
    W, H = 560, 200
    defs = [NEON_DEFS, blur_filter("f_halo", 8)]
    body = [f'<rect width="{W}" height="{H}" fill="{NIGHT}"/>']
    for i, label in enumerate(["袋文字に後光", "桃色の管", "消えかけの一字"]):
        cx = 96 + i * 184
        if i == 0:
            st = Stack("豪華", cx, 118, 66, anchor="middle")
            st.add(fill="#ff9f1c", stroke="#ff9f1c", sw=16, filter="f_halo")
            st.add(fill=NAVY, stroke=NAVY, sw=8).add(fill=YELLOW)
            defs.append(st.defs)
            body.append(st.body())
        elif i == 1:
            st = neon(Stack("甘い", cx, 118, 70, anchor="middle"), col=PINK, core="#ffe8f6")
            defs.append(st.defs)
            body.append(st.body())
        else:
            st = neon(Stack("孤", cx - 70, 118, 70))
            st2 = Stack("独", cx, 118, 70)
            st2.add(fill="#3a5a6a")
            defs += [st.defs, st2.defs]
            body += [st.body(), st2.body()]
        body.append(text(cx, H - 16, label, 18, SANS, WHITE, "middle"))
    save("fig9-4_variants.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


# ---------------------------------------------------------------- 第10章　ずらす・削る

HAN_LAYERS = [
    ("版 1", "水色の塗り。左上へ 4・3 ずらす。乗算", 0),
    ("版 2", "桃色の塗り。右下へ 4・3 ずらす。乗算", 0),
]
# 紙（白黒）でも二枚の版が見分けられるように、明るさを 50 以上離す（水色 175・桃色 123）
CYAN_INK, PINK_INK = "#3ddcf2", "#f53d7d"
SHIFTS = [0.5, 2, 12]   # 図10-2（字の大きさ 70）。真ん中は、図10-1 の 120 に 4 を、大きさに合わせて減らした数
MULTIPLY_SHIFT = 3      # 図10-3（字の大きさ 96）


def fig10_1():
    code_figure("hanzure.svg", "fig10-1_hanzure.svg")


def hanzure(st: Stack, d, blend="multiply"):
    st.add(fill=CYAN_INK, dx=-d, dy=-d * 0.75, blend=blend)
    st.add(fill=PINK_INK, dx=d, dy=d * 0.75, blend=blend)
    return st


def fig10_2():
    """ずれの量。"""
    W, H = 560, 200
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, d in enumerate(SHIFTS):
        cx = 96 + i * 184
        st = hanzure(Stack(W_HAN, cx, 118, 70, anchor="middle"), d)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(cx, H - 16, f"ずらし {d}", 18, SANS, INK, "middle"))
    save("fig10-2_amount.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig10_3():
    """乗算しない・する。"""
    W, H = 560, 210
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, (label, blend) in enumerate([("だめ：ふつうに重ねる", None), ("直し：乗算で重ねる", "multiply")]):
        cx = 140 + i * 280
        st = hanzure(Stack(W_HAN, cx, 128, 96, anchor="middle"), MULTIPLY_SHIFT, blend)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(cx, H - 16, label, 18, SANS, INK, "middle"))
    save("fig10-3_multiply.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


KASURE = ('<filter id="f_kasure" x="0" y="0" width="100%" height="100%">'
          '<feTurbulence type="fractalNoise" baseFrequency="0.35" numOctaves="2" seed="7" result="n"/>'
          '<feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -9 6.3" result="m"/>'
          '<feComposite in="SourceGraphic" in2="m" operator="in"/></filter>')
CUT = 9   # 切り込みのずらし


def fig10_4():
    """変種：かすれ・切り込み・グリッチ。"""
    W, H = 560, 200
    defs = [KASURE]
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    base, size = 118, 66
    for i, label in enumerate(["かすれ", "切り込み", "グリッチ"]):
        word = ("古い", "鋭い", "不穏")[i]
        cx = 96 + i * 184
        st = Stack(word, cx, base, size, anchor="middle")
        if i == 0:
            st.add(fill=RED, filter="f_kasure")
            defs.append(st.defs)
            body.append(st.body())
        elif i == 1:
            mid = base - size * 0.36
            defs.append(st.defs + f'<clipPath id="c104u"><rect x="0" y="0" width="{W}" height="{mid:.1f}"/></clipPath>'
                        f'<clipPath id="c104d"><rect x="0" y="{mid + 3:.1f}" width="{W}" height="{H}"/></clipPath>')
            body.append(f'<g data-art="1"><use href="#{st.id}" fill="{NAVY}" clip-path="url(#c104u)"/>'
                        f'<g transform="translate({CUT} 0)"><use href="#{st.id}" fill="{NAVY}" clip-path="url(#c104d)"/></g></g>')
        else:
            defs.append(st.defs)
            parts = ['<g data-art="1">']
            top = base - size * 1.05
            bands = [(0, 0.36, 0), (0.36, 0.48, -7), (0.48, 0.74, 3), (0.74, 0.82, 9), (0.82, 1.3, -2)]
            for j, (a, b, dx) in enumerate(bands):
                y0, y1 = top + a * size, top + b * size
                cid = f"c104g{j}"
                defs.append(f'<clipPath id="{cid}"><rect x="0" y="{y0:.1f}" width="{W}" height="{y1 - y0:.1f}"/></clipPath>')
                parts.append(f'<g clip-path="url(#{cid})"><g transform="translate({dx} 0)">'
                             f'<use href="#{st.id}" x="-2" fill="{CYAN_INK}" style="mix-blend-mode:multiply"/>'
                             f'<use href="#{st.id}" x="2" fill="{PINK_INK}" style="mix-blend-mode:multiply"/></g></g>')
            parts.append("</g>")
            body.append("".join(parts))
        body.append(text(cx, H - 16, label, 18, SANS, INK, "middle"))
    save("fig10-4_variants.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


# ---------------------------------------------------------------- 第11章　線に乗る文字とゆがみ

ARCH_LAYERS = [
    ("外の縁", "紺。塗り＋線 14", 14),
    ("内の縁", "白。塗り＋線 7", 7),
    ("塗り", "赤", 0),
]
PHRASE = "わくわくする"


def fig11_1():
    code_figure("arch.svg", "fig11-1_arch.svg")


def on_path(pid, d, s, size, offset="50%", anchor="middle", rims=(10, 5), fill=RED):
    """道 d に字 s を乗せ、紺・白の縁を付ける。"""
    tid = pid + "t"
    family, weight = font_of(PHRASE)
    defs = (f'<path id="{pid}" d="{d}"/>'
            f'<text id="{tid}" font-size="{size}" font-family="{family}" font-weight="{weight}">'
            f'<textPath href="#{pid}" startOffset="{offset}" text-anchor="{anchor}">{escape(s)}</textPath></text>')
    body = '<g data-art="1">'
    if rims[0]:
        body += f'<use href="#{tid}" fill="{NAVY}" stroke="{NAVY}" stroke-width="{rims[0]}" stroke-linejoin="round"/>'
    if rims[1]:
        body += f'<use href="#{tid}" fill="{WHITE}" stroke="{WHITE}" stroke-width="{rims[1]}" stroke-linejoin="round"/>'
    body += f'<use href="#{tid}" fill="{fill}"/></g>'
    return defs, body


def arc(cx, cy, r, a0, a1, sweep=1):
    """中心 (cx, cy)・半径 r の円の、角 a0 から a1 まで（度。0 が右、時計回り）。"""
    p = lambda a: (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
    (x0, y0), (x1, y1) = p(a0), p(a1)
    large = 1 if abs(a1 - a0) > 180 else 0
    return f"M {x0:.1f},{y0:.1f} A {r},{r} 0 {large} {sweep} {x1:.1f},{y1:.1f}"


def fig11_2():
    """アーチ・笑い・円。"""
    W, H = 560, 210
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    d0 = arc(96, 190, 80, 200, 340)
    d1 = arc(280, 20, 80, 160, 20, sweep=0)
    cx, cy, r = 464, 86, 58
    d2 = f"M {cx - r},{cy} A {r},{r} 0 1 1 {cx + r},{cy} A {r},{r} 0 1 1 {cx - r},{cy}"
    for i, (d, s, label, off) in enumerate([(d0, PHRASE, "アーチ", "50%"), (d1, PHRASE, "笑い", "50%"),
                                            (d2, (PHRASE + "・") * 3, "円", "0")]):
        dd, bb = on_path(f"p112_{i}", d, s, 22 if i < 2 else 17, off, "middle" if off == "50%" else "start", rims=(5, 2.5))
        defs.append(dd)
        body.append(bb)
        body.append(text(96 + i * 184, H - 16, label, 18, SANS, INK, "middle"))
    save("fig11-2_shapes.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig11_3():
    """だめな例：道が短い・曲がりがきつい。右が直し。"""
    W, H = 560, 210
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    panels = [("だめ：道が短い", arc(96, 190, 70, 240, 300), "0", "start", 24, (6, 3)),
              ("だめ：きつい曲がり", arc(280, 82, 38, 212, -32, sweep=0), "50%", "middle", 24, (6, 3)),
              ("直し", arc(464, 200, 86, 205, 335), "50%", "middle", 24, (6, 3))]
    for i, (label, d, off, anchor, size, rims) in enumerate(panels):
        dd, bb = on_path(f"p113_{i}", d, PHRASE, size, off, anchor, rims)
        defs.append(dd)
        body.append(bb)
        body.append(text(96 + i * 184, H - 16, label, 18, SANS, INK, "middle"))
    save("fig11-3_bad.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def wave(x0, x1, y, amp, waves, n=60):
    pts = []
    for k in range(n + 1):
        x = x0 + (x1 - x0) * k / n
        pts.append(f"{x:.1f},{y - amp * math.sin(2 * math.pi * waves * k / n):.1f}")
    return "M " + " L ".join(pts)


def fig11_4():
    """変種：波・遠ざかる・倒す。"""
    W, H = 560, 200
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    dd, bb = on_path("p114w", wave(12, 180, 108, 10, 1), PHRASE, 24, "50%", "middle", (6, 3))
    defs.append(dd)
    body.append(bb)
    # 遠ざかる：字ごとに小さく、ベースラインを上げる
    parts = ['<g data-art="1">']
    x, y, s = 210, 130, 44
    family, weight = font_of("遠くへ消える")
    for ch in "遠くへ消える":
        for col, sw in [(NAVY, s * 0.22), (WHITE, s * 0.11), (RED, 0)]:
            st = f' stroke="{col}" stroke-width="{sw:.1f}" stroke-linejoin="round"' if sw else ""
            parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{s:.1f}" font-family="{family}" '
                         f'font-weight="{weight}" fill="{col}"{st}>{ch}</text>')
        x += s * 0.98
        y -= s * 0.14
        s *= 0.8
    parts.append("</g>")
    body.append("".join(parts))
    st = Stack("勢いよく進む", 464, 116, 26, anchor="middle")
    st.add(fill=NAVY, stroke=NAVY, sw=6).add(fill=WHITE, stroke=WHITE, sw=3).add(fill=RED)
    defs.append(st.defs)
    body.append(f'<g transform="translate(464 116) skewX(-18) translate(-464 -116)">{st.body()}</g>')
    for i, label in enumerate(["波に乗る", "遠ざかる", "斜めに倒す"]):
        body.append(text(96 + i * 184, H - 16, label, 18, SANS, INK, "middle"))
    save("fig11-4_variants.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


# ---------------------------------------------------------------- 第12章　文字で絵を描く

UME_LAYERS = [
    ("縁", "紺。塗り＋線 8", 8),
    ("塗り", "小さな「わは」の札（紺の地に黄の字。24×28、字の大きさ 12）", 0),
]
SPHERE = (40, 24, 16)   # 列・行・字の大きさ


def fig12_1():
    code_figure("ume.svg", "fig12-1_ume.svg")


def fig12_2():
    """濃さで描く：光を左上から当てた球を、九つの字の濃さで。右は字の並び。"""
    cols, rows, size = SPHERE
    cw = size * 0.6
    step = cw * cols / rows  # 球が丸く見える行の送り
    W, H = 560, int(rows * step + 70)
    lines = ascii_sphere(cols, rows)
    body = [f'<rect width="{W}" height="{H}" fill="{WHITE}"/>', ascii_block(20, 30, lines, size, step)]
    x = 440
    body.append(text(x + 40, 30, "薄い", 18, SANS, GRAY, "middle"))
    for i, ch in enumerate(RAMP):
        yy = 64 + i * 30
        body.append(f'<g data-art="1"><text x="{x + 40}" y="{yy}" font-family="{MONO}" font-size="24" '
                    f'fill="{INK}" text-anchor="middle">{escape(ch)}</text></g>')
    body.append(text(x + 40, 64 + len(RAMP) * 30 + 4, "濃い", 18, SANS, GRAY, "middle"))
    save("fig12-2_density.svg", svg(W, H, "".join(body)))
    return lines


BOX_WORD = "きっちり枠"


def box_lines(cells_per_kana):
    inner = len(BOX_WORD) * cells_per_kana
    return ["┌" + "─" * (inner + 2) + "┐", "│ " + BOX_WORD + " │", "└" + "─" * (inner + 2) + "┘"]


def fig12_3():
    """罫線：和文を 1 マスと数えた・2 マスと数えたが幅のまま並べた・マスに置いた。"""
    W, H = 560, 150
    size = 16
    cell = size * 0.6
    body = [f'<rect width="{W}" height="{H}" fill="{WHITE}"/>']
    labels = ["1 マスと数えた", "幅のまま並べた", "マスに置いた"]
    for i, label in enumerate(labels):
        x0 = 20 + i * 184
        lines = box_lines(1 if i == 0 else 2)
        parts = ['<g data-art="1">']
        for r, line in enumerate(lines):
            y = 50 + r * size * 1.25
            if i < 2:
                parts.append(f'<text x="{x0}" y="{y:.1f}" font-family="{MONO}, {SANS}" font-size="{size}" '
                             f'fill="{INK}" xml:space="preserve">{escape(line)}</text>')
            else:
                c = 0
                for ch in line:
                    wide = 2 if ord(ch) > 0x3000 else 1
                    parts.append(f'<text x="{x0 + (c + wide / 2) * cell:.1f}" y="{y:.1f}" font-family="{MONO}, {SANS}" '
                                 f'font-size="{size}" fill="{INK}" text-anchor="middle">{escape(ch)}</text>')
                    c += wide
        parts.append("</g>")
        body.append("".join(parts))
        body.append(text(x0 + 76, H - 16, label, 18, SANS, INK, "middle"))
    save("fig12-3_box.svg", svg(W, H, "".join(body)))


SPIRAL_TEXT = "ぐるぐるまわる、すいこまれる。" * 7


def fig12_4():
    """カリグラム：渦に沿って文を流す。"""
    W, H = 560, 330
    cx, cy = W / 2, 160
    pts = []
    turns, r0, r1 = 3.2, 150, 22
    n = 400
    for k in range(n + 1):
        t = k / n
        a = 2 * math.pi * turns * t
        r = r0 + (r1 - r0) * t
        pts.append(f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a) * 0.95:.1f}")
    d = "M " + " L ".join(pts)
    defs = (f'<path id="spiral" d="{d}"/>'
            f'<text id="sp" font-size="17" font-family="{font_of('ぐるぐる')[0]}" font-weight="400">'
            f'<textPath href="#spiral">{escape(SPIRAL_TEXT)}</textPath></text>')
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>',
            f'<g data-art="1"><use href="#sp" fill="{NAVY}"/></g>']
    save("fig12-4_calligram.svg", svg(W, H, f'<defs>{defs}</defs>' + "".join(body)))


# ---------------------------------------------------------------- 第13章　場に置く（背景と枠）

ORANGE = "#ff9f1c"
PALE_YELLOW = "#ffecb0"   # 弱い縞の帯
GOLD_DARK = "#c88a00"
MID = 0.38                # 字の真ん中は、ベースラインから字の大きさの 0.38 倍だけ上（太いゴシック体の漢字・かな）


def plate(cx, cy, w, h, fill, rx=0, extra=""):
    return f'<rect data-art="1" x="{cx - w / 2:.1f}" y="{cy - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" {extra}/>'


def word_at(word, cx, cy, size, fill, extra=""):
    """字の見た目の真ん中を (cx, cy) に置く"""
    st = Stack(word, cx, cy + MID * size, size, anchor="middle")
    st.add(fill=fill, extra=extra)
    return st


def fig13_1():
    code_figure("waku.svg", "fig13-1_waku.svg")


PADS = [("きつい", 3, 4), ("ちょうど", 13, 20), ("広い", 26, 32)]   # （札, 上下の余白, 左右の余白）
PAD_SIZE = 26


def fig13_2():
    """板の余白。字の大きさは同じで、余白だけを替える。"""
    W, H = 560, 170
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, (label, v, h) in enumerate(PADS):
        cx = 96 + i * 184
        body.append(plate(cx, 66, PAD_SIZE * 4 + 2 * h, PAD_SIZE + 2 * v, NAVY, 6))
        st = word_at("お知らせ", cx, 66, PAD_SIZE, WHITE)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(cx, H - 16, label, 18, SANS, INK, "middle"))
    save("fig13-2_padding.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


BACK_BAND = 14   # 背景の縞の帯の幅（図13-3）


def fig13_3():
    """背景の縞。強い縞は字と喧嘩し、弱い縞は後ろへ下がる。"""
    W, H = 560, 200
    defs = [stripe("s133a", BACK_BAND * 2, BACK_BAND, YELLOW, RED), stripe("s133b", BACK_BAND * 2, BACK_BAND, CREAM, PALE_YELLOW)]
    body = [f'<rect width="{W}" height="{H}" fill="{WHITE}"/>']
    for i, (label, pid) in enumerate([("だめ：背景が強い", "s133a"), ("直し：背景を弱く", "s133b")]):
        cx = 146 + i * 268
        body.append(plate(cx, 82, 248, 136, f"url(#{pid})"))
        st = word_at("特売", cx, 82, 84, NAVY)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(cx, H - 16, label, 18, SANS, INK, "middle"))
    save("fig13-3_back.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig13_4():
    """枠の変種：リボン・吹き出し・二重の枠。"""
    W, H = 560, 190
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    # リボン：奥の折り返しを先に、手前の帯をあとに
    cx, cy = 98, 74
    for s in (-1, 1):
        x = cx + s * 82
        body.append(f'<path data-art="1" d="M {cx + s * 52},{cy - 12} L {x},{cy - 12} L {x - s * 11},{cy + 13} L {x},{cy + 38} L {cx + s * 52},{cy + 38} Z" fill="{GOLD[3][1]}"/>')
    body.append(plate(cx, cy, 132, 52, ORANGE))
    # 吹き出し
    bx = 280
    body.append(f'<path data-art="1" d="M {bx - 34},{cy + 24} L {bx - 46},{cy + 58} L {bx - 4},{cy + 24} Z" fill="{WHITE}" stroke="{NAVY}" stroke-width="4" stroke-linejoin="round"/>')
    body.append(f'<rect data-art="1" x="{bx - 74}" y="{cy - 36}" width="148" height="68" rx="26" fill="{WHITE}" stroke="{NAVY}" stroke-width="4"/>')
    body.append(f'<path data-art="1" d="M {bx - 32},{cy + 27} L {bx - 43},{cy + 52} L {bx - 7},{cy + 27} Z" fill="{WHITE}"/>')
    # 二重の枠
    fx = 462
    body.append(plate(fx, cy, 150, 96, WHITE, 0, f'stroke="{GOLD_DARK}" stroke-width="5"'))
    body.append(plate(fx, cy, 132, 78, "none", 0, f'stroke="{GOLD_DARK}" stroke-width="1.5"'))
    for word, x, y, size, col in (("新発売", cx, cy, 34, NAVY), ("ねえ", bx, cy - 2, 38, NAVY), ("表彰", fx, cy, 44, NAVY)):
        st = word_at(word, x, y, size, col)
        defs.append(st.defs)
        body.append(st.body())
    for x, label in ((cx, "リボン"), (bx, "吹き出し"), (fx, "二重の枠")):
        body.append(text(x, H - 16, label, 18, SANS, INK, "middle"))
    save("fig13-4_variants.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


# ---------------------------------------------------------------- 第14章　なじませる（透過と配色）

def fig14_1():
    code_figure("suke.svg", "fig14-1_suke.svg")


def busy(cx, cy, w, h, gid):
    """図14-1 と同じ地：水色から紺へのグラデーションと、黄の丸"""
    return (lin(gid, [(0, "#3ddcf2"), (1, NAVY)]),
            plate(cx, cy, w, h, f"url(#{gid})") + f'<circle data-art="1" cx="{cx + w * 0.26:.1f}" cy="{cy - h * 0.14:.1f}" r="{h * 0.24:.1f}" fill="{YELLOW}"/>')


ALPHAS = [0.3, 0.6, 0.9]


def fig14_2():
    """板の不透明度。"""
    W, H = 560, 180
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, a in enumerate(ALPHAS):
        cx = 96 + i * 184
        g, pic = busy(cx, 74, 168, 124, f"b142_{i}")
        defs.append(g)
        body.append(pic + plate(cx, 74, 128, 72, WHITE, 8, f'fill-opacity="{a}"'))
        st = word_at("涼風", cx, 74, 46, NAVY)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(cx, H - 16, f"不透明度 {a}", 18, SANS, INK, "middle"))
    save("fig14-2_alpha.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


GROUP_ALPHA = 0.5   # 図14-3


def fig14_3():
    """だめ：板と字をまとめて透かす。直し：板だけを透かす。"""
    W, H = 560, 210
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    for i, label in enumerate(["だめ：字ごと透かす", "直し：板だけ透かす"]):
        cx = 146 + i * 268
        g, pic = busy(cx, 88, 248, 150, f"b143_{i}")
        defs.append(g)
        st = word_at("涼風", cx, 88, 72, NAVY)
        defs.append(st.defs)
        if i == 0:
            body.append(pic + f'<g opacity="{GROUP_ALPHA}">' + plate(cx, 88, 188, 96, WHITE, 10) + st.body() + "</g>")
        else:
            body.append(pic + plate(cx, 88, 188, 96, WHITE, 10, f'fill-opacity="{GROUP_ALPHA}"') + st.body())
        body.append(text(cx, H - 16, label, 18, SANS, INK, "middle"))
    save("fig14-3_group.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def card(cx, cy, w, h, word, size, ground, face, ink, accent):
    """同じ形の一枚を、四つの色で塗る：地・面（板）・字・差し色（下の線）"""
    st = word_at(word, cx, cy - 6, size, ink)
    return st.defs, (plate(cx, cy, w, h, ground) + plate(cx, cy, w * 0.78, h * 0.68, face, 8) + st.body()
                     + plate(cx, cy + size * 0.5 + 4, size * 1.6, 6, accent))


def fig14_4():
    """強い色が四つ（だめ）と、強い色が一つ（直し）。"""
    W, H = 560, 210
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{WHITE}"/>']
    for i, (label, cols) in enumerate([("だめ：どれも強い色", (YELLOW, RED, GREEN, ORANGE)), ("直し：強い色は一つ", (CREAM, WHITE, NAVY, RED))]):
        cx = 146 + i * 268
        d, b = card(cx, 88, 248, 150, "新茶", 64, *cols)
        defs.append(d)
        body.append(b + text(cx, H - 16, label, 18, SANS, INK, "middle"))
    save("fig14-4_roles.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


MOODS = [("静か", (CREAM, WHITE, "#3a5a6a", "#c9b48a")), ("元気", (YELLOW, WHITE, RED, NAVY)), ("深夜", (NAVY, NIGHT, "#e8feff", CYAN))]


W_MOOD = "新茶"   # 図14-4 と同じ言葉。三枚とも同じ字にして、色だけを見比べる


def fig14_5():
    """形も言葉も書体も同じで、配色だけを替える。"""
    W, H = 560, 180
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{WHITE}"/>']
    for i, (mood, cols) in enumerate(MOODS):
        cx = 96 + i * 184
        d, b = card(cx, 74, 168, 124, W_MOOD, 40, *cols)
        defs.append(d)
        body.append(b + text(cx, H - 16, mood, 18, SANS, INK, "middle"))
    save("fig14-5_moods.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


# ---------------------------------------------------------------- 第15章　どの装飾を選ぶか

SIZE_PANELS = [(120, 1.0), (40, 1.0), (40, 1 / 3)]   # （字の大きさ, 縁の倍率）。縁は MULTI_LAYERS（36・24・12）


def fig15_1():
    """字の大きさと縁：大きな字の縁を、小さな字にそのまま使うと、穴が埋まり、縁が字に勝つ。"""
    W, H = 560, 240
    defs, body = [], [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    xs = [140, 340, 480]
    for i, (size, k) in enumerate(SIZE_PANELS):
        st = stack_layers(Stack(W_RIM, xs[i], 138 if size > 60 else 124, size, anchor="middle"), MULTI_LAYERS, k)
        defs.append(st.defs)
        body.append(st.body())
        widths = "・".join(f"{sw * k:g}" for *_, sw in MULTI_LAYERS if sw)
        body.append(text(xs[i], H - 40, f"大きさ {size}", 18, SANS, INK, "middle"))
        body.append(text(xs[i], H - 14, f"線 {widths}", 18, SANS, GRAY, "middle"))
    save("fig15-1_size.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig15_2():
    """にぎやかな地の上：そのまま・落ち影・袋文字。"""
    W, H = 560, 200
    defs = [blur_filter("b132", 3)]
    body = []
    for i, label in enumerate(["そのまま", "落ち影", "袋文字"]):
        x0 = 8 + i * 184
        sky, pic = scene(x0, 8, 176, 150, f"sky132_{i}", band=0.6, yellow=0.8)   # 橙の帯を字の頭に重ねる
        defs.append(sky)
        body.append(f'<g data-art="1">{pic}</g>')
        st = Stack(W_PHOTO, x0 + 88, 110, 64, anchor="middle")
        if i == 1:
            st.add(fill=INK, dx=5, dy=5, filter="b132", extra='opacity="0.7"')
        if i == 2:
            st.add(fill=NAVY, stroke=NAVY, sw=14).add(fill=WHITE, stroke=WHITE, sw=6)
        st.add(fill=RED if i == 0 else (WHITE if i == 1 else RED))
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(x0 + 88, H - 14, label, 18, SANS, INK, "middle"))
    save("fig15-2_ground.svg", svg(W, H, f'<rect width="{W}" height="{H}" fill="{CREAM}"/><defs>{"".join(defs)}</defs>' + "".join(body)))


# ---------------------------------------------------------------- 第16章　足しすぎない

def fig16_1():
    """全部のせと、引いたもの。"""
    W, H = 560, 230
    defs = [GRAD_DEFS, blur_filter("b141", 6), dots("d141", 10, 2, None, NAVY)]
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    st = Stack(W_RIM, 132, 140, 96, anchor="middle")
    cid = "c141"
    defs.append(f'<clipPath id="{cid}"><use href="#{st.id}"/></clipPath>')
    st.add(fill="#ff9f1c", stroke="#ff9f1c", sw=34, filter="b141")
    st.extrude(10, 10, 10, lambda t: mix("#2a9d8f", "#0b3d38", t), sw=30)
    st.add(fill=NAVY, stroke=NAVY, sw=30).add(fill=GREEN, stroke=GREEN, sw=22)
    st.add(fill=WHITE, stroke=WHITE, sw=14).add(fill="url(#p_stripe)", stroke="url(#g_line)", sw=8)
    st.add(fill="url(#d141)")
    st.add(stroke=WHITE, sw=4, extra=f'clip-path="url(#{cid})"')
    defs.append(st.defs)
    body.append(st.body())
    body.append(text(132, H - 14, "全部のせ（八層）", 18, SANS, INK, "middle"))
    st = Stack(W_RIM, 412, 140, 96, anchor="middle")
    st.add(fill=NAVY, stroke=NAVY, sw=22).add(fill=WHITE, stroke=WHITE, sw=10).add(fill="url(#g_fill)")
    defs.append(st.defs)
    body.append(st.body())
    body.append(text(412, H - 14, "引いたもの（三層）", 18, SANS, INK, "middle"))
    save("fig16-1_too_much.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


# 2 型の色覚（緑を感じにくい）の見え方。Machado ほか（2009）の行列、強さ 1.0
DEUTAN = ("0.367322 0.860646 -0.227968 0 0  0.280085 0.672501 0.047413 0 0  "
          "-0.011820 0.042940 0.968881 0 0  0 0 0 1 0")
DEUTAN_FILTER = f'<filter id="f_deutan"><feColorMatrix type="matrix" values="{DEUTAN}"/></filter>'
THUMB = 18   # サムネイルの字の大きさ


def fig16_2():
    """三つの確かめ：白黒・色弱・小さく。上はだめ、下は直し。"""
    W, H = 560, 260
    defs = [GRAY_FILTER, DEUTAN_FILTER]
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    heads = ["もとの色", "白黒", "2 型の色覚", "小さく"]
    rows = [("だめ", [(GREEN, 14), (RED, 0)]), ("直し", [(NAVY, 14), (YELLOW, 0)])]
    for c, hd in enumerate(heads):
        body.append(text(120 + c * 124, 30, hd, 18, SANS, INK, "middle"))
    for r, (label, layers) in enumerate(rows):
        y = 112 + r * 104
        body.append(text(10, y - 20, label, 18, SANS, INK))
        for c in range(4):
            cx = 120 + c * 124
            size = THUMB if c == 3 else 50
            st = Stack(W_RIM, cx, y - (14 if c == 3 else 0), size, anchor="middle")
            for col, sw in layers:
                if sw:
                    st.add(fill=col, stroke=col, sw=sw * size / 50)
                else:
                    st.add(fill=col)
            defs.append(st.defs)
            g = st.body()
            flt = {1: "f_gray", 2: "f_deutan"}.get(c)
            body.append(f'<g filter="url(#{flt})">{g}</g>' if flt else g)
    save("fig16-2_checks.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


# ---------------------------------------------------------------- 第17章　一枚を仕上げる

SHIAGE_LAYERS = [
    ("塗り", "上の黄から下の赤へのグラデーション"),
    ("内の縁", "白。塗り＋線 10"),
    ("外の縁", "紺。塗り＋線 22"),
    ("押し出し", "暗い紺。塗り＋線 22。右下へ 2 ずつ 4 枚"),
    ("影", "黒。塗り＋線 22。右下へ 12・14、ぼかし 5、不透明度 0.35"),
]


def fig17_1():
    """白紙から一枚へ：重ねの表を一行ずつ足す。"""
    W, H = 560, 330
    defs = [GRAD_DEFS, blur_filter("b151", 2.5)]
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    steps = ["字だけ", "1 塗り", "2 内の縁", "3 外の縁", "4 押し出し", "5 影"]
    for i, label in enumerate(steps):
        cx = 96 + (i % 3) * 184
        cy = 100 + (i // 3) * 160
        st = Stack(W_HERO, cx - (3 if i >= 4 else 0), cy, 48, anchor="middle")
        k = 48 / 76
        if i >= 5:
            st.add(fill=INK, stroke=INK, sw=22 * k, dx=12 * k, dy=14 * k, filter="b151", extra='opacity="0.35"')
        if i >= 4:
            st.extrude(4, 8 * k, 8 * k, lambda t: "#0b1a2e", sw=22 * k)
        if i >= 3:
            st.add(fill=NAVY, stroke=NAVY, sw=22 * k)
        if i >= 2:
            st.add(fill=WHITE, stroke=WHITE, sw=10 * k)
        st.add(fill="url(#g_fill)" if i >= 1 else INK)
        defs.append(st.defs)
        body.append(st.body())
        body.append(text(96 + (i % 3) * 184, cy + 50, label, 18, SANS, INK, "middle"))
    save("fig17-1_steps.svg", svg(W, H, f'<defs>{"".join(defs)}</defs>' + "".join(body)))


def fig17_2():
    code_figure("shiage.svg", "fig17-2_shiage.svg")


def fig18_1():
    """AI に頼んだ一往復。code/ai/ の三つの HTML（返ってきたまま）から、見出しの絵だけを取り出して並べる。"""
    here = _HERE / "ai"
    W, H = 560, 560
    body = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    # 1 枚め：あいまいに頼んだもの。字は HTML、絵は SVG。動きが終わったあとの姿を描く
    src = (here / "ai_1.html").read_text(encoding="utf-8")
    art = re.search(r"<svg[^>]*>(.*?)</svg>", src, re.S)[1]
    for cls, attrs in (("trail", 'fill="none" stroke="#25206b" stroke-width="5" stroke-linecap="round" stroke-dasharray="0.1 15"'),
                       ("spark", 'fill="none" stroke="#df2b2b" stroke-width="7" stroke-linecap="round"')):
        art = art.replace(f'class="{cls}"', attrs)
    art = re.sub(r'\bid="[^"]*"', "", re.sub(r"<!--.*?-->", "", art, flags=re.S))
    letters = ""
    for cls, x, y, s, r, ch in re.findall(r'<span( class="raku")? style="--x:(\d+);--y:(\d+);--s:(\d+)(?:;--r:(-?\d+)deg)?">(.)</span>', src):
        x, y, s, r = float(x), float(y), float(s), float(r or 0)
        # 行の高さ 1 の箱の中の、ベースラインの位置（フォントの上端 1.16・下端 0.288）
        letters += (f'<text x="{x:g}" y="{y + s * 0.936:.1f}" font-size="{s:g}" font-family="{SANS}" font-weight="900" '
                    f'fill="{"#df2b2b" if cls else "#25206b"}" transform="rotate({r:g} {x + s / 2:g} {y + s * 0.97:.1f})">{ch}</text>')
    body.append('<rect x="60" y="12" width="440" height="152" rx="6" fill="#ffd02e"/>')
    body.append(f'<g data-art="1" transform="translate(108 18) scale(0.29)">{letters}{art}</g>')
    body.append(text(W / 2, 188, "1 「楽しい感じで」とだけ頼んだ", 18, SANS, INK, "middle"))
    # 2・3 枚め：頼み方の型で頼んだもの、つまみの言葉で言い直したもの
    for i, (name, label) in enumerate([("ai_2.html", "2 頼み方の型を埋めて頼んだ"), ("ai_3.html", "3 つまみの言葉で言い直した")]):
        src = (here / name).read_text(encoding="utf-8")
        art = re.sub(r"<!--.*?-->", "", re.search(r"<svg[^>]*>(.*?)</svg>", src, re.S)[1], flags=re.S)
        art = art.replace('class="word"', f'font-family="{SANS}" font-size="76" font-weight="900"')
        art = art.replace('class="edge"', 'stroke-linejoin="round" stroke-linecap="round"')
        for k in ("word", "fill", "blur"):
            art = art.replace(f'id="{k}"', f'id="{k}16{i}"').replace(f"#{k}", f"#{k}16{i}")
        y = 200 + i * 180
        body.append(f'<rect x="60" y="{y}" width="440" height="142" rx="6" fill="#F6EFDF" stroke="{LIGHT}" stroke-width="1"/>')
        body.append(f'<g data-art="1" transform="translate(66 {y - 6}) scale(0.82)">{art}</g>')
        body.append(text(W / 2, y + 166, label, 18, SANS, INK, "middle"))
    save("fig18-1_round.svg", svg(W, H, "".join(body)))


if __name__ == "__main__":
    fig0_1()
    fig0_2()
    fig1_1()
    fig1_2()
    fig1_3()
    fig1_4()
    fig2_1()
    fig2_2()
    fig3_1()
    fig3_2()
    fig3_3()
    fig3_4()
    fig3_5()
    fig4_1()
    fig4_2()
    fig4_3()
    fig4_4()
    fig5_1()
    fig5_2()
    fig5_3()
    fig5_4()
    fig5_5()
    fig6_1()
    fig6_2()
    fig6_3()
    fig6_4()
    fig7_1()
    fig7_2()
    fig7_3()
    fig7_4()
    fig8_1()
    fig8_2()
    fig8_3()
    fig8_4()
    fig8_5()
    fig9_1()
    fig9_2()
    fig9_3()
    fig9_4()
    fig10_1()
    fig10_2()
    fig10_3()
    fig10_4()
    fig11_1()
    fig11_2()
    fig11_3()
    fig11_4()
    fig12_1()
    fig12_2()
    fig12_3()
    fig12_4()
    fig13_1()
    fig13_2()
    fig13_3()
    fig13_4()
    fig14_1()
    fig14_2()
    fig14_3()
    fig14_4()
    fig14_5()
    fig15_1()
    fig15_2()
    fig16_1()
    fig16_2()
    fig17_1()
    fig17_2()
    fig18_1()
    nodes = figA_1()
    em, asc, desc, advs, lows = figA_2()
    fixed_y = figA_3()
    figA_4()
    print(f"節の数={nodes} em={em} asc={asc} desc={desc} 送り幅={advs} 字の下端={lows} 直しのy={fixed_y}")
