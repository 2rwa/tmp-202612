# New Zealand to Japan: independent monthly mirror

Exports reported by Stats NZ, restricted to Japan destination and HS chapters 01–24. May–October 2026: six successful monthly files, 1,031 country-HS10 rows, 653 NZ-reported monthly HS6 rows. The full outer join has 846 keys: 469 both, 184 NZ only, 193 Japan only. January–April were not acquired in this snapshot; see coverage.csv. August–October remain provisional. HS 01–24 includes items such as alcohol and tobacco, not the tax-defined scope. Source [Stats NZ Overseas merchandise trade datasets](https://www.stats.govt.nz/large-datasets/csv-files-for-download/overseas-merchandise-trade-datasets/). This work uses Stats NZ data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([attribution guidance](https://www.stats.govt.nz/about-us/copyright/)), filtered and aggregated by this project. Japan source: Ministry of Finance trade statistics, e-Stat, filtered and aggregated. Raw source files stay on local storage.

```bash
python3 nz.py --years 2026 --japan-original /private/archive/trade/original --out output
```

Japanese import origin 606 is New Zealand. New Zealand's domestic exports and re-exports are separate. Do not add these flows to Japan's recorded imports. FOB NZD and CIF thousand JPY are not directly comparable. Weight is numeric only when every contributing reported code has a weight unit, not an assumed conversion from litres or count. Same-month discrepancies are expected and alone do not identify logistics delay or tax effects. Example October HS040510 butter: 575,490 kg in NZ export month, 127,819 kg in Japan import month. October 2026 is a pre-policy observation. Coverage and release versions differ across authorities.
