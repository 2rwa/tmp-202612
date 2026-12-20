# Audio Scope

公開先: https://2rwa.github.io/tmp-202612/audio-scope/

**ブラウザ内で完結する音声分析器。** 「440 Hz テスト音を解析」または手元の音声ファイルを選ぶ。マイク権限は不要で、音声データはアップロードしない。チャンネルとスライダーで分析位置を変更する。上限32 MiB、対応形式とデコード後のサンプルレートはブラウザの Web Audio に従う。フルファイルをデコードするため、極端に長い音声には不向き。

## 分担と理由

- Freestanding C を Clang/LLD で WebAssembly にコンパイル。追加ライブラリなし、Wasm にホスト関数の import はない。線形メモリに1フレーム分の Float32 PCM を渡す。
- C が RMS・絶対ピーク、Hann窓と重み付き直流除去、4096点 radix-2 FFT、正周波数の振幅と支配的周波数（ピーク周辺の放物線補間）、振幅加重スペクトル重心を計算。残りが短いときはゼロ埋め。RMSとピークは入力の有効サンプルのみを使う。信号なしでは周波数を表示しない。
- 48 kHzで1フレーム約85.3 ms、FFTのビン間隔11.71875 Hz。表示小数は補間値で、分解能の保証ではない。支配的周波数は楽音の基本周波数とは限らない。
- JS はファイルのデコード、内蔵PCMの生成、Wasmとの受け渡し、UI と描画に限定。波形は選択中のフレーム。スペクトルの縦軸は 0〜−100 dBFS（振幅1が0 dBFS）、横軸は対数。

## ビルドとテスト

必要: Clang 18 と LLD 18（wasm32 ターゲット）、Node.js 20 以上。

```sh
CC_WASM=clang-18 bash tools/audio-scope/build.sh
node --test tools/audio-scope/analyzer.test.mjs
python3 -m http.server 8000
```

ローカルでは `http://localhost:8000/tools/audio-scope/` を開く。CIは同一コンパイラで2回ビルドしてバイト一致をチェックする。テストは実際の Wasm を Node の WebAssembly ランタイムにロードし、ビン中心とビン間の正弦波、無音、直流、ノイズ、短い区間と異常入力を検証。既存3作もテストし、通過したときだけ検証済みバイナリを Pages の公開物に含める。生成物は Git に置かない。
