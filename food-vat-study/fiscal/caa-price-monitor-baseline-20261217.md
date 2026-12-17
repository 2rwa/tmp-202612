# 価格転嫁の比較系列：消費者庁の税抜POSと年度境界（2026-12-17）

[前の調査設計](retail-panel-hs-validation-20261216.md)に対する追補。RDSの2月標本拡張とは別の系列・別の確認事項。

| 系列 | 何を測るか | 税率変更前後の扱い |
|---|---|---|
| [消費者庁・生活関連物資](https://www.caa.go.jp/policies/policy/consumer_partnerships/price_measures/trends/trends_survey_001/) | Nowcastの約1,200スーパーの月次POS。販売額÷個数を2025年平均で指数化。税抜・特売含む。2024-01〜2026-11、食品19・日用品7 | 税抜の市場動向。商品構成と販促によって動く。同じ店舗・JANを追う公開パネルや税込支払額ではない |
| [総務省・小売物価統計](https://www.stat.go.jp/data/kouri/handbook/pdf/hanashi07_2025.pdf#page=1) | 指定銘柄等の税込価格。7日以内の短期特売を除外 | 通常価格の補助系列。特売込みのPOSとは直接差し引かない |
| 固定店舗・JAN・容量のレシート | 税込の実支払額。点数、値引き、ポイント等を区別 | 転嫁を推定する主系列の候補。観測がなければ欠測扱い |

[2026-12-10版 XLSX](https://www.caa.go.jp/policies/policy/consumer_partnerships/price_measures/trends/trends_survey_001/assets/price_measures_20261210_00.xlsx)は原表の取得先。原表のバイト数・SHA・セルは未検証。[公式グラフ](https://www.caa.go.jp/policies/policy/consumer_partnerships/price_measures/trends/trends_survey_001/graph_001.html)の説明では、2026年11月の前月差は牛乳+0.19指数ポイント、卵−0.10指数ポイント。増減率・円額・転嫁率ではない。

[令和8年度入札公告2(5)](https://www.caa.go.jp/notice/procurement/assets/caa_cms209_260212_02.pdf#page=1)の履行期間は2027-03-31まで。4月1日の減税前後を比較するには、次年度の提供元・標本・品目定義・過去系列改訂の有無を確認する。現行公告の満了は公表停止や標本変更の証拠ではない。[Gビズインフォ](https://info.gbiz.go.jp/hojin/ichiran?hojinBango=8010001165825)の落札額は675万円、公告の10%加算を適用すると742.5万円。別支出にしない。令和7年度にも同名事業があり、通常の価格把握用。減税実装コストには計上しない。

[10月27日衆院財金委会議録](https://www.shugiin.go.jp/Internet/itdb_kaigiroku.nsf/html/kaigiroku/009522220261027004.htm)では通常の物価上昇と減税反映を区別して把握する方針が示されたが、頻度・手法はその答弁では確定していない。消費者庁系列が政府の転嫁監視プログラムに指定されたとは扱わない。
