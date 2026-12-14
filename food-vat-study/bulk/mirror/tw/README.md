# Taiwan→Japan trade mirror (pre-reform baseline)

2024-01 to 2026-10, 34 months. Two independent reporter sides. Taiwan reports exports to last known destination (FOB, in thousand US dollars); Japan reports imports by origin (CIF, in thousand yen). Comparison is of scope, not a one-to-one shipment link. Do not add mirror sides, overlapping categories or cumulative periods to monthly totals. Do not interpret the basket as tax eligible or changes as tax effects.

## Files and reproducibility

```sh
python download_tw_mof.py
python parse_tw_mof.py --jp-original ../japan-trade/original
```

Run from this directory; point `--jp-original` at the Japanese nationwide item-by-partner originals with their adjacent parent `manifest.csv`, or omit the flag to produce only Taiwanese records. Standard library Python. Input downloads validate public Excel/ODS/CSV format. The two 34-month sets of XLSX inputs, plus official mapping and time-series downloads, have separate SHA-256 manifests. Historical snapshots can differ from the refreshed database; this is tracked per observation. Original taxpayer declarations are not collected.

- `tw-mof-monthly.csv` is the Taiwan series. Four wide chapter groups use the more precise (US$ thousand) refreshed [Taiwan MOF open dataset 28538](https://data.gov.tw/dataset/28538). Aquatic products (chapter HS03) use monthly workbook table 3-3, rounded at source to US$100,000. Total and live/fresh/chilled/frozen fish (HS0301–0304) use table 8, independently cross-checked against the public i9203 CSV. Fisheries codes and HS section group definitions have been asserted from the [Taiwan MOF concordances](https://www.mof.gov.tw/multiplehtml/232). The full 2001-01 onward [open dataset 28538](https://data.gov.tw/dataset/28538), Government Data Open License v1.0, can be filtered with `--start 2001-01 --end 2026-11` if needed; historical coverage of the detailed fish/workbooks in this capture is only 2024–2026.
- `tw-jp-scope-matched.csv` joins calendar month × equivalent HS coverage. Japan data aggregates the JPN national customs originals for partner code 106. Japanese kg sums only those lines where one source quantity is stated in kg; else their value remains in `JP_value_without_kg_1000_JPY`. Quantities are reported, not estimated or converted from count/litres. Value coverage is reported explicitly. HS03 and HS0301–0304 are fully weight-covered in the current matched series; other groups can contain non-kg measurements.
- Taiwan-side net weights remain unfilled (empty is not zero). Foreign-side quantities are not substituted. Taiwan Agriculture Ministry listings [export weight](https://data.gov.tw/dataset/47599) / [value](https://data.gov.tw/dataset/44748) identify product × country × date fields; the linked Taiwan endpoints and Taiwan Customs [CSV query](https://portal.sw.nat.gov.tw/APGA/GA30E) timed out in this environment. The Taipei trade bureau alternate imposes a CAPTCHA; it was not bypassed. [Taiwan Agriculture Ministry CCC query](https://agrstat.moa.gov.tw/moasdweb/inquire/TradeCcc.aspx) accepts JP and arbitrary official HS/CCC code lists, indicating an authorized follow-up for a network that can access it. Query monthly exports for JP, 2024-01 to 2026-10, HS03 or exact disjoint headings 0301–0304, select unit kg and USD. Do not assume an agricultural subset contains every line in major HS sections.
- UN Comtrade public preview (reporter 490, partner 392) returned no monthly record for 2024-10 for selected headings. Its annual 2024 HS03 response did contain a value but reported a zero estimated net weight. It was not used.

## Example

January–October HS0301–0304 2025 vs 2026: Taiwan FOB US$229.445m → $236.174m (+2.93%); Japan CIF ¥35.595bn → ¥49.995bn (+40.45%), Japan import kg 50.764m → 49.991m (−1.52%). The gaps must not be interpreted as a direct tax or margin effect. An exchange-rate-adjusted bridge and commodity/route comparisons are separate follow-up work.
