# outline.py：字を SVG の path（輪郭）にする
# 使い方（フォントのファイル・字・大きさ・x・y）：
#   python outline.py font.otf ぷるん 120 40 142
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen


def word_path(font_file, word, size, x, y):
    font = TTFont(font_file)
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    s = size / font["head"].unitsPerEm  # 縮める割合
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.2f}")
    for ch in word:
        glyph = gs[cmap[ord(ch)]]
        # 上下を裏返し、(x, y) に置く
        flip = (s, 0, 0, -s, x, y)
        glyph.draw(TransformPen(pen, flip))
        # 次の字は、送り幅だけ右
        x += glyph.width * s
    return pen.getCommands()


if __name__ == "__main__":
    font_file, word = sys.argv[1], sys.argv[2]
    size, x, y = (float(v) for v in sys.argv[3:6])
    d = word_path(font_file, word, size, x, y)
    print(f'<path id="w" d="{d}"/>')
