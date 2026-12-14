# 農業産出額：都道府県計と全国推計を分ける

[農水省・都道府県別累年統計](https://www.e-stat.go.jp/stat-search/files?layout=datalist&lid=000001478948&page=1) の各県表を結合。単位は億円。生乳は乳用牛、鶏卵は鶏の内数。都道府県名は原表の略称（東京、神奈川など）。1960～2024年、沖縄は1973年開始。原表の「…」は0に置換していない。雑穀・豆・いも等の合算扱いや養蚕の分類は年次で変わるため、長期比較時には原表注記を確認する。

- `farm-output-prefs.csv.gz`（未圧縮時は farm-output-prefs.csv）: 都道府県別の金額。表・Excel行番号で出典を参照。
- `regional-sources.csv`: 取得状態・原表URL・SHA-256。更新するときは `python3 regional_output.py --manifest domestic-sources.csv --cache raw --out regional --national out/farm-output-national.csv --fetch`。Python 3 と xlrd が必要。
- `farm-output-reconciliation.csv`: 全国表を指定した場合、47県が揃う年だけ「都道府県別の公表値合計－全国推計」を計算。公表値は億円丸めなので数値の差は概数。入力や件数に再加算しない。

**違いは不整合ではない。** [農水省の統計作成方法](https://www.maff.go.jp/j/tokei/kouhyou/nougyou_sansyutu/gaiyou/) では、都道府県別は県外へ販売された種子・子豚等の中間生産物を含み、全国推計では除く。牛馬の育成段階の扱いにも差がある。両表の差は同一の取引が二重計上された金額だと断定できない。農家庭先価格は消費税込みであり、産出額の名目変化だけでは、税抜価格・生産数量・所得のどれが変化したのかは識別できない。

2024年は、47都道府県の公表額を合計すると108,201億円、全国推計は107,801億円。前者が400億円（全国値比0.3711%）大きい。2023年は592億円、2022年は131億円と幅があり、固定比率でもない。集計範囲の選択で動く額を減税効果と取り違えないための照合表である。
