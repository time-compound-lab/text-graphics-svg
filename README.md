# 『AIとSVGで作る文字装飾』のコード

ブラウザで描ける、AIと相性抜群の文字加工　印象から引くタイポグラフィのレシピ

Time & Compound Lab の本『AIとSVGで作る文字装飾』（ベラ・ファクード）に載っているコードの全部です。

## 手に入れ方

- 緑の「Code」ボタン →「Download ZIP」で、まとめて手に入ります。
- git を使うなら：`git clone https://github.com/time-compound-lab/text-graphics-svg.git`

## 動かし方

必要なもの：SVG をブラウザで開くだけなら、何も要りません（書体は Google Fonts から読み込むので、ネットにつながっていること）。図をまとめて描き直すには、Python 3.9 以上と fontTools（`pip install fonttools`）、書体のファイルが要ります。見本の書体は `python get_fonts.py` でまとめて取ってこられます。ほかに Noto Sans CJK JP と Noto Sans Mono を使います（どれも無料）。Python 3.12・fontTools 4.68 で動かして確かめました。書体はパソコンに入れておきます。場所は fontconfig の `fc-match` で探し、`fc-match` が無いパソコン（Windows など）では `figures.py` と同じ場所にあるファイルを使います（`NotoSansCJKjp-Bold.otf` と `NotoSansMono-Regular.ttf` も同じ場所に置いてください）

例：

```
python figures.py   # 同じ場所の images/ に、本の図を全部描く
```

## フォルダ

本文のいちばん短いコード（`fukuro.svg`・`tajuu.svg` など）と、図を描く `figures.py`・`outline.py` は、いちばん上に置いてあります。`ai/` は、第18章で AI に頼んで返ってきた三枚の HTML（`ai_1`〜`ai_3`）と、はじめにの「夏祭り」の頼み文と返ってきた HTML（`matsuri_1`〜`matsuri_4`）です。`skill/impression-typography/` は付録F の「AI に渡すスキル」です（印象の言葉と重ねの表と SVG の対応表）。フォルダごと AI のスキルの置き場所に入れるか、中のファイルを AI に渡してください。

## 使ってよい範囲

MIT ライセンスです。自由に写し、直し、使ってください。
