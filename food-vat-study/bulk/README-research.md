# 独立調査の読み合わせ

## 8→1%の分析
- 三井住友信託銀行、2026年12月。減税による2027年度コアCPI（生鮮を除く）の下押しは1.3ポイント。コアCPI上昇率1.8%は別の指標。[原報 p.5](https://www.smtb.jp/-/media/tb/personal/useful/report-economy/pdf/176_1.pdf#page=5)
- 第一生命経済研究所、2026年11月。総合約-1.4ポイント、コア約-1.2ポイント。実質GDP成長率の0.2ポイント強は約0.6兆円の先行給付を含む政策パッケージ。[原報](https://www.dlri.co.jp/english/report_en/202611YS.html)
- 大和総研、2026年10月。2014年の増税前に保存可能食品（飲食料費の約35%）の買い急ぎを観測。粉ミルクや魚介缶は反応が強く、冷凍調理食品は弱かった。増税の観測結果を今回の減税に反転適用しない。[原報](https://www.dir.co.jp/report/research/economics/japan/20261019_026134.html)
- 日本総研、2026年8月。終了後の代替効果消失と、保存食品の復税前の前倒し／復税後の反動を区別。[原報](https://www.jri.co.jp/report/research/detail/16886/)
- J.P. Morgan Asset Management、2026年8月25日。8→1%を踏まえた家計下支えと国債・円のリスク。本文の52.4%は経産省による企業間コスト転嫁であり、食品減税の店頭還元率ではない。[原報](https://am.jpmorgan.com/au/en/asset-management/adv/insights/market-insights/market-updates/on-the-minds-of-investors/japan-reflation-meets-normalization-yen-yields-and-the-equity-appeal/)
- Goldman Sachs Research、2026年11月13日。2027年日本GDP成長率への+0.7ポイントは、減税・防衛支出・政府投資を合算した寄与で、食品減税単独ではない。[原報](https://www.goldmansachs.com/insights/articles/the-global-economy-is-forecast-to-grow-2-point-8-percent-in-2027-as-oil-prices-decline/)
- PwC Japan、2026年10月。42世帯区分・96産業のモデルで減税単独と給付併用を分離。企業別の観測実績ではない。[原報](https://www.pwc.com/jp/ja/services/consulting/intelligence/monthly-economist-report/monthly-economist-report202610-2.html)

## 旧0%案
- J.P. Morgan Private Bank、2026年5月6日。食品税を全停止する旧案の年5兆円。8→1%試算として扱わない。[原報](https://privatebank.jpmorgan.com/apac/en/insights/markets-and-investing/asf/japan-a-delicate-balance)
- みずほリサーチ、2026年1月。食品0%の消費者物価への機械試算はマイナス1.5ポイント。4月適用の1%案や2027年度コアCPIとは別物。[原報 p.5](https://www.mizuhobank.co.jp/corporate/mhri/research/report/pdf/insight-jp260129.pdf#page=5)

## 今回収集したデータでの照合
- 食品値引きと原価ショックを分離する。例：家きん肉・食用くず肉HS0207の輸入平均単価は2025年1〜10月と2026年同期間で353.58→468.90円/kg（約+32.6%、商品構成や為替を含み仕入れ価格ではない）。[再現データ](trade/exposure/)
- 都道府県農業産出額の2024年公表値を加算すると10兆8,201億円、全国推計は10兆7,801億円。県外販売の中間生産物や育成途中の家畜の扱いが異なるので、差の400億円を「減税による波及」や「二重計上の確定額」に転用しない。[照合表](domestic/regional/farm-output-reconciliation.csv)・[農林水産省](https://www.maff.go.jp/j/tokei/kouhyou/nougyou_sansyutu/gaiyou/)
- 月次企業IRは既存店と全店、客数と単価を分ける。鳥貴族の2026年11月は国内直営既存店の客数94.6・単価101.7・売上96.2（前年同月100）。10月の独自値上げ後の値で、未施行の減税による変化ではない。[月次データ・元表参照](ir/)

## 中国語（簡体字）、台湾華語（繁体字）、韓国語
- 中国：上海社会科学院・王夢雪の署名論考（8/30）は円安・輸入コスト・物流、人件費で減税効果が薄まる可能性を指摘。4.4兆円は大和総研引用。中金公司のコアCPI約1ポイント下押しも日本経済研究センター引用。引用系統を独立サンプルに数えない。[上海社会科学院](https://iir.sass.org.cn/2026/0830/c443a590232/page.htm)・[中金公司（転載）](https://finance.sina.com.cn/stock/stockzmt/2026-12-01/doc-inkaqrkn3087511.shtml)・[大和総研、図表1](https://www.dir.co.jp/report/research/economics/japan/20260609_025816.pdf#page=3)。
- 中国の制度：一般課税では自店で調理した食事は店内・持ち帰りとも増値税6%。仕入れてそのまま再販する場合は品目別。日本の「消費税」に対応するのは「增值税」で、中国独自の「消费税」ではない。[江蘇省税務局](https://jiangsu.chinatax.gov.cn/art/2026/8/14/art_22325_1772373.html)
- 台湾：台新銀行は2026年9月に8→1%を織り込み、消費の下支えを予想。凱基投顧はセブン＆アイ、神戸物産を例示し、POSや持ち帰り型企業を挙げる。両者とも政策による増益の実測ではない。神戸物産の2026年10月期は増収・増益でも営業利益率7.2→7.1%。運賃、倉庫賃料、M&A費用を別途扱う。[台新銀行](https://mkp.taishinbank.com.tw/s/2025/WM25/periodical/monthly/2026-Sep/index.html)・[凱基投顧](https://moneyschool.kgi.com.tw/articles/stockcheck-jpstock-advisory-20260831-754)・[神戸物産の決算](https://www.kobebussan.co.jp/upload/ir/IRNews/1024/1024_20261214.pdf#page=3)。
- 台湾の制度：対象の未加工生鮮農林漁畜産品は免税。仕入税額控除・還付がない扱いは、輸出のゼロ税率と区別。[台湾財政部](https://www.etax.nat.gov.tw/etwmain/tax-info/understanding/tax-saving-manual/national/business-tax/8kBPn15)
- 韓国：KB証券は対象CPIウェイト約21.4%、減税全額転嫁なら総合CPI約-1.4ポイント、ドイツを参照した70%転嫁なら総合約-1.0、コア約-0.8ポイント。韓国で日本の価格を測ったわけではない。三星証券も2027年Q2以降の総合を約-1ポイントと試算し、年金改定に波及しうると指摘。KIEPは経済見通しに織り込む。KOTRAには4月の旧案だけでなく、11月に衆院通過後の食品業界を扱う報告がある。[KB証券 p.72](https://rdata.kbsec.com/pdf_data/20261028143323527K.pdf#page=72)・[三星証券 pp.50–52](https://www.samsungpop.com/common.do?cmd=down&contentType=application%2Fpdf&fileName=1050%2F2026112510332440K_02_02.pdf&inlineYn=Y&saveKey=research.pdf#page=50)・[KIEP](https://www.kiep.go.kr/galleryDownload.es?bid=0003&list_no=12701&seq=1#page=85)・[KOTRA](https://dream.kotra.or.kr/kotranews/cms/news/actionKotraBoardDetail.do?CONTENTS_NO=1&MENU_ID=270&SITE_NO=3&bbsSn=306&pNttSn=245154)。
- 韓国の制度：免税農畜水産物を仕入れて課税売上を立てる場合に一定のみなし仕入控除がある。日本の「食品を1%で課税」と同一にしない。[韓国付加価値税法42条](https://www.law.go.kr/LSW/lsLinkCommonInfo.do?chrClsCd=010202&lsJoLnkSeq=1031738937)

## 論文と実施前の測定
- Fuest/Neumeier/Stöhlker、ドイツ2020年、査読版。スーパー日次価格で約70%転嫁。KB証券の仮定と同じ根なので、2つの独立した実測と数えない。[掲載誌](https://doi.org/10.1007/s10797-023-09824-7)・[CESifo公開稿](https://www.ifo.de/cesifo/publikationen/2021/working-paper/pass-through-temporary-vat-rate-cuts-evidence-german-supermarket)
- ポーランド2022年の食品5→0%。初期44.0〜58.2%、5か月以内のピーク約94.6%（動学的差の差）。ポーランド中銀の別研究は減税時のほぼ完全転嫁と復税時の店舗規模別の差を示す。頻度・サンプル・推定対象を合わせず平均しない。[Food Policy](https://doi.org/10.1016/j.foodpol.2025.102816)・[ポーランド中銀 WP384](https://static.nbp.pl/publikacje/materialy-i-studia/384_en.pdf#page=5)
- スペイン2023年、スーパーの日次ウェブ価格から減税転嫁を分析。[スペイン銀行 WP2417](https://www.bde.es/wbe/en/publicaciones/analisis-economico-investigacion/documentos-trabajo/analysing-the-vat-cut-pass-through-in-spain-using-web-scraped-supermarket-data-and-machine-learning.html)
- 日本2019年、RIETIのサーベイでは外食から家計内調理への代替はほぼ見られない。今回の税率の開きとは異なる。2014年の日本POS研究は通常価格と特売で転嫁が異なりうることを示した。[RIETI](https://www.rieti.go.jp/jp/publications/nts/20p008.html)・[J-STAGE](https://www.jstage.jst.go.jp/article/pfsjipf/12/0/12_119/_article/-char/ja/)
- 東京財団の2026年12月の論考は同一JANの日次／週次POSとCPIを比較し、実施前後を追う設計を提示。施行後の推定ではない。成立・施行・復税を別のイベントとして扱い、値札だけでなく特売、容量、販売数量、品揃え、仕入価格・為替、既存店客数と単価を分ける。[東京財団](https://www.tkfd.or.jp/research/detail.php?id=5118)
- 施行前の価格変更：帝国データバンク195社調査は2027年1〜4月に4,144品目の値上げ予定（11月30日集計）。予定件数であり、店頭での実施件数でも減税が原因だった品目数でもない。原材料・エネルギー・物流要因を分け、同じ改定が2–3月へ早まったのか、改定頻度そのものが増えたのかを検証。[帝国データバンク](https://www.tdb.co.jp/report/economic/20261130-neage26y12/)・[野村総合研究所の前倒しシナリオ](https://www.nri.com/jp/media/column/kiuchi/20261130_4.html)。
- KOTRA 11月報告のライフのレジ・販売管理改修費や復税費は報道ベースの見込み。企業による実施・損益の確認値ではない。独立試算を装わず出典確定後に使う。[KOTRA PDF](https://dream.kotra.or.kr/ajaxa/fileCpnt/fileDown.do?gbn=n01&nttSn=245154&atFileSn=121205&pFrontYn=Y)
- 神戸物産の公開月次データは5期60か月831観測を別収録。既存9社と合わせ10社6,494観測。FCの店頭売上、単体の加盟店向け出荷、連結売上を混ぜない。[追加収録](ir/kobe/)
- 中台韓の貿易は1〜10月同期間・HS2で比較。[公開貿易表を加工したデータ](trade/eastasia/)の2026年日本輸入HS03は台湾531.48億円、韓国549.84億円、中国1,358.86億円。金額であり数量でも減税結果でもない。
- 2026-12-15 JSTのarXiv API限定検索では、日本と食品・消費税／付加価値税、及びTakaichiと食品税を組み合わせた2クエリで0件。今回8→1%の先回りを検証したarXiv投稿は未確認。見つからないことは存在しないことの証明ではない。
