# 普通貿易統計：品目 × 相手国 × 月

財務省「普通貿易統計」全国・品別国別表の第1〜4部（HS 01–24類）。貿易の相手先と数量、金額、単価の変化をみる原表。**国内食品の減税対象額ではない。** 酒類・飼料・たばこ・花なども含み、対象品の一部が範囲外の類に入ることもある。輸入の課税段階と国内の最終消費は足さない。輸出も国内需要とは別。既存の「概況品別」やこの表の再集計とも足さない。

## ファイル

- `original/*.csv.gz`：e-Stat配布CSVをそのまま可逆圧縮。解凍後のSHA-256、出所URL・公表日・速報/確定・件数は `manifest.csv` に収録。方向は1＝輸出、2＝輸入。年・方向・HS欄・Countryが行キー。数量1、数量2、金額（千円）の年初来累計と各月を含む。通年以外の原表には未公表月も0が入るので、必ず `through_month` 以内のみ使う。
- `chapter-country.csv`：同じ原表の**金額のみ**を年・方向・HS上2桁・相手別に集計。未公表月は空欄、原表に存在しない組み合わせは生成しない。異種単位の数量をまとめない。年計は再掲しない。
- `countries.csv`：日本の統計国名符号を国名等に変換。ISOコードではない。103＝韓国、105＝中国（香港・マカオ除く）、304＝米国。特殊地域等を含む現行表で、廃止符号は除く。歴史系列では適用時点の定義に注意。出典ハッシュは `countries-source.csv`。
- `manifest.csv`：`rows` は原表行数、`masked_rows` は秘匿ID行数（内数）、`active_value_months` は金額非ゼロの行×月数（原表行に加算しない）。`status` が `ok` 以外なら一部欠落。相手先数を部をまたいで単純加算しない。

## 実行

Python 3.9以上、標準ライブラリのみ。dirは新規出力先を使い、複数の版を混ぜない。最大16 MiB/原ファイル、直列1秒以上間隔。途中停止時は同じキャッシュから再開できる。

```sh
python3 trade.py --years 2024,2025,2026 --out dir
python3 countries.py --out dir
# 現在の一覧を使わず manifest 固定IDで再取得・SHA照合
python3 trade.py --years 2024,2025,2026 --manifest dir/manifest.csv --out replay
# 保存済みの生CSVを使い、通信せず検算を再実行
python3 trade.py --years 2024,2025,2026 --manifest dir/manifest.csv --cache dir/raw --offline --out check
```

掲載一覧の各方向から指定年 × 4部を探索。年内は各部につき1版（収録最終月が最も新しく、同月なら新しい公表日）だけを使用する。欠落・読込不良時は終了コード2。検証は、ヘッダ・方向・年・部範囲・品目×相手の一意性・全行の数量1/2および金額の累計＝月和・未公表月の値・圧縮復元・金額の再集計一致。実績のない月と公表前の月、速報・確報・確定、年次改訂の差を区別する。

HS欄は先頭の0を落とさない文字列として、両端のシングルクォートを除いて扱う。X等の非公表化処理を受けた行は原表どおり残す。通常番号として細分に割り振らない。国内細分の末尾3桁は輸出入で同一とは限らない。食品の輸入単価を比較する場合、同一品目・同一国・同一数量単位で数量ゼロを除外し、為替と構成変化に注意。輸出は原則FOB、輸入は原則CIF。いずれも小売価格ではない。

出典：[財務省統計表一覧](https://www.customs.go.jp/toukei/info/tsdl.htm)・[収録期間](https://www.customs.go.jp/toukei/sankou/howto/gaiyou.htm)・[符号・非公表化・公表区分](https://www.customs.go.jp/toukei/sankou/howto/faq.htm)・[利用上の注意](https://www.customs.go.jp/toukei/sankou/howto/riyou.htm)・[統計国名符号表](https://www.customs.go.jp/toukei/sankou/dgorder/a1.htm)。本集計は財務省・e-Statの配布原表から作成。

この公開ブランチには原表アーカイブ（original/）を置きません。公開CSVはgzip圧縮（`gzip -dc chapter-country.csv.gz > chapter-country.csv`）。本リポジトリが [財務省「普通貿易統計」（e-Stat）](https://www.e-stat.go.jp/stat-search/files?toukei=00350300) を加工したデータです。[e-Stat利用規約](https://www.e-stat.go.jp/terms-of-use)参照。
