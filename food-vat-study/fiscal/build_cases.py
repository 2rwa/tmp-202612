#!/usr/bin/env python3
"""Emit independently checked fiscal exposure examples with signed JPY values.

Baseline and pre-compensation impact rows must never be summed across groups.
The figures in this file are factual amounts transcribed from listed sources.
"""
from decimal import Decimal
from csv import writer
from pathlib import Path

# geo, kind, report_date, FY, period_basis, metric, amount_as_printed,
# original_unit, qualifier, offset_applied, duplicate_group, source_type, source_url, note
cases=[
("政府・全国地方","national_local_governments","2026-06-22","","typical_year","local_vat_gross_loss",-10000,"oku_jpy","rounded","no","national_local_20260622","diet_official_minutes","https://kokkai.ndl.go.jp/simple/detail?minId=122105261X01520260622","8→1%の機械試算。当該全国総額1.6兆円の内数。"),
("政府・全国地方","national_local_governments","2026-06-22","","typical_year","local_allocation_tax_statutory_pool_loss",-7000,"oku_jpy","rounded","no","national_local_20260622","diet_official_minutes","https://kokkai.ndl.go.jp/simple/detail?minId=122105261X01520260622","国税の法定率分の機械試算。実際の地方交付税総額・個々の配分ではない。"),
("政府・全国地方","national_local_governments","2026-06-22","","typical_year","total_with_local_allocation_tax_loss",-16000,"oku_jpy","rounded","no","national_local_20260622","diet_official_minutes","https://kokkai.ndl.go.jp/simple/detail?minId=122105261X01520260622","総務相は四捨五入により合計約1.6兆円と明示。1.0+0.7の表示和で上書きせず、市町村別も足さない。"),
("京都市","municipality","2026-08-17","","mechanical_once","local_direct_revenue_loss",-57,"oku_jpy","mechanical","no","kyoto_city_20260817","mayor_official_transcript","https://www.city.kyoto.lg.jp/sogo/page/0000357489.html","8→1案への市長回答。地方交付税の配分への影響は別、金額未公表。会見が参照する京都府200億は2月の旧0%案の府内総額なので足さない。"),
("仙台市","municipality","2026-08-18","","single_year","gross_local_fiscal_loss_unallocated",-60,"oku_jpy","estimate","no","sendai_city_20260818","mayor_official_transcript","https://www.city.sendai.jp/sesakukoho/gaiyo/shichoshitsu/kaiken/2026/08/18outou.html","市の単年度見込み。地方消費税交付金・地方交付税の内訳はこの回答に記載なし。"),
("長野市","municipality","2026-08-05","","annual","local_vat_allocation_loss",-15,"oku_jpy","approx","no","nagano_city_20260805","mayor_official_transcript","https://www.city.nagano.nagano.jp/n042000/contents/p016469.html","会見の約110億円の年規模に対する減収。別経路の地方交付税は試算外。"),
("さいたま市","municipality","2026-08-27","","single_year","local_vat_allocation_loss",-47,"oku_jpy","approx","no","saitama_city_20260827","mayor_official_pdf","https://www.city.saitama.lg.jp/006/003/003/010/019/p133338_d/fil/kaikenkiroku80827.pdf#page=16","地方消費税交付金だけ。55億円超の内数。"),
("さいたま市","municipality","2026-08-27","","single_year","total_with_local_allocation_tax_loss",-55,"oku_jpy","loss_more_than_approx","no","saitama_city_20260827","mayor_official_pdf","https://www.city.saitama.lg.jp/006/003/003/010/019/p133338_d/fil/kaikenkiroku80827.pdf#page=16","公表表現は約55億円超。47億円を含むため加算不可。8億円ちょうどの別経路試算を意味しない。"),
("宮城県","prefecture","2026-06-23","","single_year","local_vat_prefecture_component_loss","-93.5","oku_jpy","approx","no","miyagi_20260623","governor_official_transcript","https://www.pref.miyagi.jp/site/chiji-kaiken/kk-260623.html","県分。県内地方消費税分全体187億円の内数。"),
("宮城県内市町村合計","prefecture_municipal_aggregate","2026-06-23","","single_year","local_vat_municipal_component_loss","-93.5","oku_jpy","approx","no","miyagi_20260623","governor_official_transcript","https://www.pref.miyagi.jp/site/chiji-kaiken/kk-260623.html","市町村分の合計で特定市の額ではない。県内地方消費税分全体187億円の内数。"),
("宮城県内合計","prefecture_plus_municipal","2026-06-23","","single_year","local_vat_distribution_loss",-187,"oku_jpy","approx","no","miyagi_20260623","governor_official_transcript","https://www.pref.miyagi.jp/site/chiji-kaiken/kk-260623.html","県分93.5億＋市町村分93.5億。地方交付税は含まない。"),
("宮城県","prefecture","2026-06-23","","single_year","local_allocation_tax_loss",-59,"oku_jpy","approx","no","miyagi_20260623","governor_official_transcript","https://www.pref.miyagi.jp/site/chiji-kaiken/kk-260623.html","県への地方交付税の試算。県単体の総影響153億円の内数。"),
("宮城県","prefecture","2026-06-23","","single_year","total_with_local_allocation_tax_loss",-153,"oku_jpy","approx_rounded","no","miyagi_20260623","governor_official_transcript","https://www.pref.miyagi.jp/site/chiji-kaiken/kk-260623.html","県単体93.5億＋59億を丸めた公表額、市町村分を含まない。仙台市増減に重ねて県内総額を求めない。"),
]
bases=[
("さいたま市","2026","local_vat_distribution_initial_budget",36774000,"thousand_jpy","published","https://www.city.saitama.lg.jp/001/153/004/006/p065397_d/fil/R8shizeinoshiori.pdf#page=5","一般会計当初。地方消費税交付金の減収約47億の比較用。地方交付税を含む55億超の分母には使わない。"),
("神戸市","2026","local_vat_distribution_initial_budget",42595450,"thousand_jpy","published","https://www.city.kobe.lg.jp/documents/14508/2026yosannogaiyou.pdf#page=107","一般会計歳入内訳、千円。"),
("横浜市","2026","local_vat_distribution_initial_budget",107301000,"thousand_jpy","published","https://www.city.yokohama.lg.jp/shikai/kiroku/kekka/gianR08-1.files/r8_1t_si76.pdf#page=3","一般会計歳入 款8。"),
("川崎市","2026","local_vat_distribution_initial_budget",41938935,"thousand_jpy","published","https://www.city.kawasaki.jp/230/cmsfiles/contents/0000186/186101/26zentaiban3-antore.pdf#page=40","令和8年度一般会計予算額 款8、千円。"),
("札幌市","2026","local_vat_distribution_initial_budget",63032000,"thousand_jpy","published","https://www.city.sapporo.jp/gikai/html/documents/08_1t_g01.pdf#page=3","一般会計歳入 款8。"),
("仙台市","2026","local_vat_distribution_initial_budget",355,"oku_jpy","approx","https://www.city.sendai.jp/shiminkoho/shise/koho/koho/shisedayori/2026-04/yosan/documents/2026-04yosanP01-12.pdf#page=7","歳入の内訳、億円表示。60億円試算は内訳未公表のためこの分母による機械率は出さない。"),
("福岡市","2026","local_vat_distribution_initial_budget_proposal",496,"oku_jpy","approx","https://www.city.fukuoka.lg.jp/zaisei/zaisei/shisei/documents/03_R8_gaiyou.pdf#page=17","当初予算案概要、億円表示。"),
("広島市","2026","legacy_vat_hike_share_of_distribution_initial_budget","198.88","oku_jpy","published","https://www.city.hiroshima.lg.jp/www/koho/shimintoshiseir080415/shimintoshisei/special/index.html","これまでの税率引上げ分に対応する社会保障財源、交付金全体でも今回の減税影響でもない。"),
("名古屋市","2026","legacy_vat_hike_share_of_distribution_initial_budget",388,"oku_jpy","approx","https://www.city.nagoya.jp/_res/projects/default_project/_page_/001/048/904/r8yosannnoaramashi001.pdf#page=5","過去の税率引上げに係る社会保障財源。交付金全体でも今回の減税影響でもない。"),
("大阪市","2026","legacy_vat_hike_share_of_distribution_initial_budget",451,"oku_jpy","approx","https://www.city.osaka.lg.jp/zaisei/cmsfiles/contents/0000671/671888/R8.tousyoyosan.pdf#page=18","過去の5→10%引上げ分に係る社会保障財源。交付金全体ではない。"),
("長野市","","local_vat_distribution_annual_scale",110,"oku_jpy","approx","https://www.city.nagano.nagano.jp/n042000/contents/p016469.html","市長会見の年間規模。FYを特定した当初予算・決算額ではない。"),
]

def yen(x,u):
    m={"oku_jpy":Decimal(10**8),"thousand_jpy":Decimal(10**3)}
    r=Decimal(str(x))*m[u]
    assert r==r.to_integral_value()
    return str(int(r))
d=Path(__file__).parent
with (d/'policy-estimates.csv').open('w',encoding='utf-8',newline='') as f:
    w=writer(f,lineterminator='\n')
    w.writerow("area area_type publication_date fiscal_year period_basis scenario metric original_amount original_unit signed_jpy qualifier compensation_included overlap_group source_type source_url note".split())
    for a,k,date,fy,p,m,v,u,q,offset,g,t,url,n in cases:
        assert v and Decimal(str(v))<0 and offset in ('no','unknown')
        w.writerow((a,k,date,fy,p,'8_to_1_policy_as_discussed',m,v,u,yen(v,u),q,offset,g,t,url,n))
with (d/'budget-baselines.csv').open('w',encoding='utf-8',newline='') as f:
    w=writer(f,lineterminator='\n')
    w.writerow("area fiscal_year metric original_amount original_unit jpy qualifier source_url note".split())
    for a,fy,m,v,u,q,url,n in bases:
        w.writerow((a,fy,m,v,u,yen(v,u),q,url,n))
assert yen(107301000,'thousand_jpy')=='107301000000'
assert yen('-93.5','oku_jpy')=='-9350000000'
