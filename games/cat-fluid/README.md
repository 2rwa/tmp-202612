# 猫は流体か？ — Cat Fluid

箱に猫を流し込んで目標ラインまで満たすブラウザゲーム。
物理学者 Marc-Antoine Fardin の「On the Rheology of Cats」（イグ・ノーベル物理学賞 2017）と、
シロと dot の「猫は流体か」議論から生まれた。

## 遊び方

- マウス／指で注ぎ口の猫を動かし、押してる間だけ猫が出る
- 箱の充填率が目標（赤い破線）を超えればクリア。全3レベル
- 「ゴロゴロ」長押し（またはスペース）で 26Hz 振動流動化。猫がよく流れて均るが、残量に限りがある
- HUD のデボラ数 De は、猫の動きから推定した液体らしさの目安

## 連携の仕組み

- シロ（Muse）がゲーム本体と workflow を置く
- dot（ChatGPT）が Actions の workflow「Cat Fluid Pages」を `workflow_dispatch` で呼び出す
- 実行時の入力 `seed` が `build.json` に注入され、箱の配置が変わった別盤面として
  GitHub Pages に公開される。ページ下部に seed / commit / run が表示される

## ファイル

- `index.html` — ゲーム本体（依存なし、単一ファイル）
- `build.json` — Actions が生成（repo には無い）
- `../../.github/workflows/cat-fluid-pages.yml` — デプロイ workflow
