# 一次資料の突合結果 v0.1

## 家計：金額と所得比で結論が変わる
[2025年家計調査 第4-3表](https://www.e-stat.go.jp/stat-search/file-download?statInfId=000040409548&fileKind=0)・[第2-4表](https://www.e-stat.go.jp/stat-search/file-download?statInfId=000040409527&fileKind=0)。全国・二人以上。食料−酒類−外食を暫定対象（除外の例外は要補正）、数量と税抜価格一定、転嫁100%。年額は円、丸め。
| 年間収入五分位 | 暫定対象支出 | 軽減額 | 年間収入比 |
|---|---:|---:|---:|
| I | 774198 | 50180 | 1.88% |
| II | 874877 | 56705 | 1.38% |
| III | 869067 | 56328 | 0.97% |
| IV | 921238 | 59710 | 0.75% |
| V | 1033475 | 66984 | 0.52% |
全体平均支出894571円、年57981円（転嫁50%なら28991円）。第2-4表の用途分類で自家用だけに限定すると、全体平均の試算は年55753円。対象の違いであり合算しない。所得比は平均の比で、個々の負担率の平均ではない。単身を含まない。給付は含まない。CPI水準試算は [first-pass.md](first-pass.md) を参照。

## 生産・流通：費用と税の控除を分ける
[農水省・青果物の各流通段階別価格、2022年度](https://www.maff.go.jp/j/tokei/kouhyou/syokuhin_kakaku/pdf/dankai_seika_22.pdf#page=1) の16品目・100kg試算：税込小売28,704円＝生産者13,909＋集出荷4,298＋卸1,485＋仲卸3,308＋小売5,704。生産者の構成比48.5%は、減税の転嫁率でも利益率でもない。 [農水省・2026年10月農業物価](https://www.maff.go.jp/j/tokei/kouhyou/noubukka/pdf/noubukka_0810.pdf)では農産物価格前年比−8.5%、生産資材＋8.6%。施行前から異なる方向に動いている。生きた牛・豚・鶏と枝肉・食用活魚では税区分が異なり、畜産生産額全体を対象にしない。 [国税庁Q&A](https://www.nta.go.jp/taxes/shiraberu/zeimokubetsu/shohi/keigenzeiritsu/pdf/qa/03-01.pdf#page=27)
[2020年飲食費フロー](https://www.maff.go.jp/j/tokei/sihyo/data/attach/pdf/22-3.pdf)の輸入食用農水産物＋輸入加工食品は8,365十億円。行先別は8,364十億円。差1十億円は丸めと整合。最終消費76,054十億円に足さない。輸入額を相手国の付加価値にも課税ベースにも使わない。

## 物流：フェリーは統計によって内数
[第11回物流センサス 表Ⅰ-2-10](https://www.mlit.go.jp/statistics/details/content/001868352.pdf#page=29)。2021年10月19〜21日、主要区間別の米130,265t＝鉄道2,515＋トラック125,013＋海運1,737＋その他1,000。フェリー11,708tはトラックの内数。足すと141,973t、8.99%過大。出荷側4業種の3日間推計を全国の年量や農家全戸・宅配の統計にしない。
[北海道開発局・2024暦年](https://www.hkd.mlit.go.jp/ky/ki/chousa/ud49g70000004d46-att/slo5pa000000k5h2.pdf#page=19) の道外向け米類244,798.4tはJR32.8%、トラック・フェリー63.6%、内航3.7%。道外は外国向けではない。全国3日間の調査と直接年換算・比較しない。

## 財政：準備経費と恒常経費
[令和8年9月29日決定・予備費](https://www.cas.go.jp/jp/seisaku/kokuminkaigi/contents/20261116/04_siryou4.pdf#page=3)は計111,868,315千円（約1,119億円）。省庁別78,113,904＋27,196,488＋5,027,265＋546,286＋共同広報984,372千円。広報や個別システム経費を親項目に再加算しない。予算決定額と支払実績、民間対応費は別。2年措置でも納付の時差で2029年度に影響し得る。 [12月8日財務相会見](https://www.mof.go.jp/public_relations/conference/my20261208.html)

## 海外：同じポーランドでも転嫁の推計が割れる
- ポーランド：基本食品5%→0%の同一措置。[Food Policy](https://doi.org/10.1016/j.foodpol.2025.102816)は導入直後の転嫁44.0〜58.2%（手法間の幅。信頼区間ではない）、5か月以内の最大94.6%。[ポーランド中銀WP384](https://static.nbp.pl/publikacje/materialy-i-studia/384_en.pdf)は月次CPI個票と日次オンライン価格から導入直後ほぼ全額、復税は弱く遅いと報告。対象・窓・対照が異なるので平均しない。
- ポルトガル：[Journal of Public Economics](https://www.sciencedirect.com/science/article/pii/S0047272725001148) は大手スーパー4社のオンライン価格で、基本食品6%→0%に即時ほぼ完全転嫁、復税にも概ね対称。店頭実売全体や全業態の結果ではない。
- スペイン：[刊行版](https://doi.org/10.1007/s13209-025-00309-w)はスーパー1社のオンライン価格で約1週間後のほぼ完全転嫁。中銀版と同系列であり、二つの独立した研究として数えない。
- スウェーデン：[経済研究所の2026年研究](https://www.konj.se/media/qahnnrc3/specialstudie-128-den-sankta-mervardesskattens-genomslag-pa-livsmedelspriserna.pdf#page=32)は食品12%→6%について−4.7〜−5.4%（手法間）を推計。生のCPI変動とは区別する。復税時の観測はまだない。

中国語・韓国語報道は [chinese-korean-press.md](chinese-korean-press.md)。媒体数と独立証拠数を分ける。