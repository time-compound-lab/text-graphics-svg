"""figures.py で図を描き直すときに使う書体を、Google Fonts の置き場所から取ってくる。

使い方：python get_fonts.py        （このファイルと同じ場所に置く。figures.py はそこから読む）
        python get_fonts.py 置き場所 （別の場所に置く。OS に入れるなら、開いて「インストール」を押す）

本文の SVG をブラウザで開くだけなら、これは要らない（SVG が自分で書体を読み込む）。
どれも SIL Open Font License 1.1。
"""
import sys
from pathlib import Path
from urllib.request import urlopen

BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FILES = [
    "mochiypopone/MochiyPopOne-Regular.ttf", "rocknrollone/RocknRollOne-Regular.ttf",
    "pottaone/PottaOne-Regular.ttf", "delagothicone/DelaGothicOne-Regular.ttf",
    "reggaeone/ReggaeOne-Regular.ttf", "zenmarugothic/ZenMaruGothic-Black.ttf",
    "zenmarugothic/ZenMaruGothic-Regular.ttf", "hachimarupop/HachiMaruPop-Regular.ttf",
    "kiwimaru/KiwiMaru-Medium.ttf", "zenantique/ZenAntique-Regular.ttf",
    "shipporiminchob1/ShipporiMinchoB1-ExtraBold.ttf", "kaiseidecol/KaiseiDecol-Bold.ttf",
    "yujiboku/YujiBoku-Regular.ttf", "zenkurenaido/ZenKurenaido-Regular.ttf",
    "dotgothic16/DotGothic16-Regular.ttf", "yuseimagic/YuseiMagic-Regular.ttf",
]

if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    out.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        to = out / f.split("/")[1]
        if not to.exists():
            to.write_bytes(urlopen(BASE + f, timeout=60).read())
        print("✓", to.name)
