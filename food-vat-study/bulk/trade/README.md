財務省「普通貿易統計 品別国別表」（全国、輸出入）のe-Stat公表表を加工。HS01〜24（酒類・たばこ・花等を含むため食品税率の対象とは一致しない）。2025年は確定年計を、2026年は10月累計までを使用。元の16表、合計43,532行について数量・金額の年計／期間計と月計の一致を検算した。公開するのはHS2×相手国の金額集計（千円）、コード表、取得台帳、取得・検算コード。HS9原表と数量はRunnerのローカルHDDで保管し、必要なら台帳のURLとハッシュで再現可能。公表前の月は空白。HS2集計と元HS9を加算しない。
出典: [財務省 貿易統計（e-Stat）](https://www.e-stat.go.jp/stat-search/files?toukei=00350300)、[e-Stat利用規約](https://www.e-stat.go.jp/terms-of-use)。本リポジトリで加工。
```
python3 trade.py --years 2025,2026 --manifest manifest.csv --out /path/to/private/archive
gzip -dc chapter-country.csv.gz > chapter-country.csv
```
