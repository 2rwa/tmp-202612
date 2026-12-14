# 中国から日本への食品輸出と、日本側輸入の月次照合

対象は月×HS6。中国側の原報告をUN Comtrade経由で取得するか、中国海関総署（GACC）から利用者が取得したCSVを入力する。日本側は財務省の品別国別表（e-Stat原表）を用いる。プログラムはオフラインで、取得やアップロードを行わない。先頭0を保ち、HS9の日本国内細分、またはHS8の中国国内細分をHS6に集計する。

## 実データで確認した範囲

2024年9〜12月のHS030617（その他の冷凍えび類）4件と、11月のHS071080（その他の冷凍野菜）、HS160232（鶏の調製品）、HS160419（その他の調製・保存魚）各1件を照合した。中国側は原分類HS2022（H6）、重量の推定フラグなし。日本側はe-Statの2024年確定版 `000040368855`（第1部原表）。月別の差は再輸出、原産国と仕向地の定義、時差、カバレッジや分類の違いを精査するための観察であり、食品減税の効果や運賃ではない。円CIFとドルFOBをそのまま割らない。**両側を足さない。**

UN Comtradeの中国側2025年1・3月・HS030617の照会は空応答。同月を個別に照会した公式の公開状況APIでも中国側の月データセットは表示されず、対照の2024年12月は564,840行の公開状況が返った。日本側の逆照会（2025年3月）には同分類の実績があった。空応答は貿易ゼロを意味しない。中国の他の月の掲載範囲は [UNのデータ公開状況](https://comtrade.un.org/en/data-availability) で照会する。中国海関総署のポータルはこの実行環境では接続を確立できず、GACCのCSV取り込みは模擬入力で検証した。

## UN Comtrade経由（取得と照合）

[公式API仕様](https://comtrade.un.org/en/api-docs)・[プレビュー上限](https://uncomtrade.org/docs/data/)・[データ利用条件](https://uncomtrade.org/docs/policy-on-comtrade-data-use/) を確認。以下は照会URLを印字するだけ。プレビューは1回につき1品目・1期間。広範な取得が必要なら、公式のサブスクリプション用APIを利用する。制限や障害を避けるために別アカウントや別経路に回さない。

```sh
python3 china_mirror.py --urls --period 202409,202410,202411,202412 --hs6 030617
# 各応答をそのまま local/202409-030617.json 等として保存後：
python3 china_mirror.py --period 202409,202410,202411,202412 --hs6 030617 \
  --un local --japan /path/to/japan-trade-originals --out local/compared
```

日本側フォルダーには `manifest.csv` と `original/*-import-s*-*.csv.gz` が必要。出力は `china-mirror.csv` と `china-mirror-source-log.csv`。月、HS6、出所URL、入力SHA-256、観測なし、未取得、未公表、比較可能な重量の区別を残す。取得した原表、正規化CSV、個別結果の公開は [再配布規定](https://uncomtrade.org/docs/re-dissemination-of-data/) を確認するまでは行わず、`local/` 内に置く。

## GACC経由（手動）

[中国海関総署の公開照会](https://stats.customs.gov.cn/)、[公開を定めた2018年第156号](https://www.mofcom.gov.cn/zcfb/zgdwjjmywg/art/2018/art_66f2fbff1d3a46aba1f24ca125b1f3e2.html)、[CSV出力手順](https://chinacustoms.gmcmonline.com/202405/c/19717.shtml)、[JETROアジア経済研究所の画面例](https://www.ide.go.jp/library/Japanese/Library/Event_report/pdf/20231207_kensyu1-2.pdf#page=32)。CSV出力は利用者が正規のブラウザ画面で行う。検索条件の認証画面やアクセス制限を回避する自動化は行わない。

- **出口、美元（または人民币）、分月展示、商品×贸易伙伴、日本コード116**。期間を年またぎにしない。全取引を比較するので貿易方式・省の分割やフィルターは付けない。日本側コード105、UN側の報告国156・相手392は別体系。
- 月次金額はHS6ごとに画面から取得可。数量は、対象年の国内細分HS8を漏れなく指定し、当該CSVが単位付き数量列を実際に提供するときのみ使用する。数量列のない版は値を空欄にし、別単位やゼロで補わない。直接のCSV確認前に数量の提供可否は断定しない。自助照会で得られない場合は、[海関統計サービスの申請案内](https://online.customs.gov.cn/static/pages/guides/002029004002/002029004002.html) が別にあるが、申請・外部連絡はここでは行わない。
- 金額は通貨の原単位（USD、CNYのみ。千・万単位でないことを検算）。CSVに輸出入種別列があれば `flow` に指定し、列がなければ取得時の照会条件が輸出のみであることを記録。数量1/2は異なる単位で同数量を表し得るので足さない。HS8とそのHS6合計の混入は拒否する。
- 下記の列名は例。元ファイルのヘッダに合わせて正確に指定する。数量・単位は `qty1`/`unit1`、`qty2`/`unit2` を対で指定できる。UTF-8（BOM可）またはGB18030。

```json
{"month":"月份","hs":"商品编码","partner":"贸易伙伴编码","value":"美元"}
```

```sh
python3 china_mirror.py --period 202611 --hs6 030617,071080,160232,160419 \
  --gacc local/china-exports.csv --gacc-columns local/gacc-columns.json --gacc-currency USD \
  --japan /path/to/japan-trade-originals --out local/compared-gacc
python3 -B test_china_mirror.py -v
```

日本の第2数量、相手側の非推定正味重量（GACCは公表単位が質量の法定数量）がいずれも比較可能な場合だけkg比を出す。秘匿行は通常のHS6へ配賦しない。各HS6が全て食品・減税対象と見なさない。WTOの公的月次ダッシュボードは[MTNの集約分類と貿易額のみ](https://data.wto.org/dataset/montrdstat)なので、HS6品目・重量の代替にはしない。
