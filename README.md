# 『AIとSVGで作る文字デザイン』のコード

ブラウザで描ける、AIと相性抜群の文字装飾　印象から引くタイポグラフィと文字加工のレシピ

Time & Compound Lab の本『AIとSVGで作る文字デザイン』（ベラ・ファクード）に載っているコードの全部です。

## 手に入れ方

- 緑の「Code」ボタン →「Download ZIP」で、まとめて手に入ります。
- git を使うなら：`git clone https://github.com/time-compound-lab/text-graphics-svg.git`

## 動かし方

必要なもの：Python 3.9 以上と fontTools（`pip install fonttools`）、フォントの Noto Sans CJK JP と Noto Sans Mono（どちらも無料）。Python 3.12・fontTools 4.68 で動かして確かめました。フォントは fontconfig の `fc-match` で探します。`fc-match` が無いパソコン（Windows など）では、`NotoSansCJKjp-Bold.otf` と `NotoSansMono-Regular.ttf` を `figures.py` と同じ場所に置いてください。SVG をブラウザで開くだけなら、Python は要りません（字の形を本と同じにするには、Noto Sans CJK JP の Black・Bold・Regular を入れてください）

例：

```
python figures.py   # 同じ場所の images/ に、本の図を全部描く
```

## フォルダ

本文のいちばん短いコード（`fukuro.svg`・`tajuu.svg` など）と、図を描く `figures.py`・`outline.py` は、いちばん上に置いてあります。`ai/` は、第18章で AI に頼んで返ってきた三枚の HTML です。`skill/impression-typography/` は付録F の「AI に渡すスキル」です（印象の言葉と重ねの表と SVG の対応表）。フォルダごと AI のスキルの置き場所に入れるか、中のファイルを AI に渡してください。

## 使ってよい範囲

MIT ライセンスです。自由に写し、直し、使ってください。
