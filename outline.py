# outline.py：字を SVG の path（輪郭）にする
# 使い方（フォントのファイルと字を渡す）：
#   python outline.py font.otf 字 > out.svg
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

NS = "http://www.w3.org/2000/svg"


def glyph_path(font_file, ch):
    font = TTFont(font_file)
    gs = font.getGlyphSet()
    name = font.getBestCmap()[ord(ch)]
    pen = SVGPathPen(gs)
    gs[name].draw(pen)
    em = font["head"].unitsPerEm  # 1 em の単位数
    asc = font["OS/2"].sTypoAscender  # em の上端
    return pen.getCommands(), gs[name].width, em, asc


if __name__ == "__main__":
    font_file, ch = sys.argv[1], sys.argv[2]
    d, adv, em, asc = glyph_path(font_file, ch)
    size = 200  # 字の大きさ（px）
    s = size / em
    print(f'<svg xmlns="{NS}"'
          f' width="{adv*s:.0f}" height="{size}">')
    print(f'<path transform="translate(0 {asc*s:.1f})'
          f' scale({s} {-s})" d="{d}"/>')
    print('</svg>')
