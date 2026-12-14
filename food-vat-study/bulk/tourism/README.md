# 訪日観光の月次・四半期データ

[観光庁 インバウンド消費動向調査](https://www.mlit.go.jp/kankocho/tokei_hakusyo/gaikokujinshohidoko.html)、[観光庁 宿泊旅行統計調査](https://www.mlit.go.jp/kankocho/tokei_hakusyo/shukuhakutokei.html)、[日本政府観光局（JNTO）訪日外客統計](https://www.jnto.go.jp/statistics/data/visitors-statistics/)の公表数値を加工。公式Excelは公開データ同梱せず、台帳でURL・SHA-256を保持。Python3、openpyxl、xlrdを使用。

    python3 tourism.py --cache /path/on/runner/tourism/raw --out /path/on/runner/tourism/data
    python3 tourism.py --cache /path/on/runner/tourism/raw --out ./data-replay --offline

pack/は同じ表をリポ向けに圧縮。 gzip -dc で読む。全出力に原資料URL・シート・セルが残る。

| CSV | 対象 | 行数 |
|---|---|---:|
| inbound-spending-quarter | 2025 Q3/Q4と2026 Q1〜Q3、国籍・地域×費目、1人1回・円、パック内訳込み観光庁「参考2」 | 5,117 |
| inbound-taxfree-quarter | 同じ5四半期の旧方式における実施率、品目、回答数、免税品購入分、観光庁「表5-1」 | 2,499 |
| lodging-prefecture-month | 2011-01〜2026-09、47都道府県＋全国、全体/日本人/外国人の人泊 | 27,216 |
| lodging-prefecture-detail-2026-09 | 9月第2次速報、47都道府県＋全国、宿泊施設類型 | 672 |
| lodging-national-2026-10 | 10月第1次速報、全国のみ | 2 |
| jnto-visitors-month | 2019-01〜2026-10の国籍・地域別入国数、未公表セル不採録 | 4,958 |
| tourism-sources | 原表台帳 | 9 |

### 増減の区別

- 2026-11-01は[輸出物品販売場のリファンド方式](https://www.nta.go.jp/publication/pamph/shohi/menzei/201805/format/002.htm)の変更。2027-04-01は飲食料品8→1％の別政策。10月もQ3も両変更前。2026年11月の訪日外客公表は[12月16日16:15 JST予定](https://www.jnto.go.jp/statistics/data/20260916.pdf)で、入国人数はリファンド実施率・食品購入額ではない。
- 表5-1の64.0806％は2026Q3全目的一般客のウェイト付き免税手続実施率。免税手続者1人当たり免税品購入総額は税抜58,572円（免税額ではない）。菓子・生鮮・その他食料等は複数回答。足して食品利用率としない。「その他食料品・飲料・たばこ」は食品以外も含む。2025Q3の同率は56.5611％。旧方式下でも動いている。
- 買物代64,367円、飲食費53,600円、宿泊費82,523円（2026Q3・全目的一般客）は別費目。買物すべてが食料品・免税ではなく、飲食費すべてが減税適用取引でもない。全体・大分類・明細を重複加算しない。2025年は21区分、2026年は24区分に変わり、市場「その他」の範囲が異なる。
- 2026年1月に宿泊調査の層化基準が従業者数から客室数へ変更。series_methodで別扱い。全国値に都道府県値を重ねない。外国人宿泊人泊とJNTOの入国人数は単位と母集団が異なる。第1速報と第2速報も同時に足さない。
- 参考2の大分類和と総額は円の丸めを考慮して照合。表5-1の免税実施/未実施のサンプル合計と加重比率を照合。2026年の新方式の都道府県人泊432組で総数と区分和を20人泊以内で確認。10月全国速報の全体56,839,400人泊・外国人16,267,180人泊と、JNTO総数3,912,500人を原表と照合。
