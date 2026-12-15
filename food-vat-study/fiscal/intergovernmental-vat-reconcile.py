#!/usr/bin/env python3
"""Reconcile food-VAT public finance figures without merging incompatible scopes.

Run: python3 intergovernmental-vat-reconcile.py [--test]
Units: 億円 throughout. Decimal arithmetic; no binary floating-point.
Public sources and fact-level inputs only. No estimate in this program is a disbursement.
"""
from decimal import Decimal as D, ROUND_HALF_UP
import argparse
import json

def q(x):
    return x.quantize(D("0.01"), rounding=ROUND_HALF_UP)

def national_bridge(loss):
    # 22% is the local-consumption-tax share; 19.5% is the allocation-tax
    # statutory rate on the national consumption-tax portion.
    lct = loss*D(".22")
    central_before_lat = loss-lct
    lat = central_before_lat*D(".195")
    central_after_lat = central_before_lat-lat
    if lct+lat+central_after_lat != loss:
        raise ValueError("National/municipal consolidation failed")
    return dict(total=loss,local_consumption_tax=lct,central_gross=central_before_lat,
                statutory_allocation_tax=lat,local_with_statutory_allocation_tax=lct+lat,
                central_final_incidence_before_compensation=central_after_lat,
                status="mechanical_annual_not_cash_or_actual_transfers")

def allocate_special_grant(T,c,w,municipal_weights):
    """Article 3-2, before statutory rounding, Tokyo adjustments or ministerial values.
    T is appropriated nationwide total net of collection handling; c is the fee estimate.
    w is prefectural share of notional consumption; p,e municipal population and employment shares.
    """
    if T <= 0 or c < 0 or not (D(0) <= w <= D(1)):
        raise ValueError("Invalid totals or prefectural share")
    if any(not (0 <= p <= 1 and 0 <= e <= 1) for p,e in municipal_weights.values()):
        raise ValueError("Invalid population or employment share")
    if any(sum(v[i] for v in municipal_weights.values()) != 1 for i in range(2)):
        raise ValueError("Municipal population/employment shares must each sum to 1")
    S=(T+c)*D(12)/D(22)
    F=T-S
    if F<0:
        raise ValueError("Ordinary component negative")
    details={}
    def record(s,f):
        return dict(social_security_earmarked=s,ordinary_component=f,
                    grant=s+f,base_fiscal_revenue=s+D(".75")*f)
    for name,(p,e) in municipal_weights.items():
        details[name]=record(w*S*p/2,w*F*(p+e)/4)
    pref=record(w*S/2,w*F/2)
    residual=w*T-pref["grant"]-sum(a["grant"] for a in details.values())
    if abs(residual)>D("1e-20"):
        raise ValueError("Prefecture and municipality allocations fail to reconcile")
    return dict(prefecture_after_distribution=pref,municipal=details,regional_pool=w*T,
                status="scenario_not_confirmed_award")

SOURCES={
 "national_estimate":"https://www.shugiin.go.jp/internet/itdb_kaigiroku.nsf/html/kaigiroku/000122220261020004.htm",
 "national_law":"https://www.shugiin.go.jp/internet/itdb_gian.nsf/html/gian/honbun/houan/g22209001.htm",
 "tax_ratios":"https://www.mof.go.jp/public_relations/finance/202604/202604f.html",
 "fy27_initial_finance":"https://www.mof.go.jp/public_relations/conference/my20261204.html",
 "jri_fy27_assumptions":"https://www.jri.co.jp/MediaLibrary/file/report/researchfocus/pdf/17128.pdf#page=9",
 "shiga":"https://www.pref.shiga.lg.jp/ab00/32493.html",
 "ibaraki_trial":"https://www.pref.ibaraki.jp/bugai/koho/hodo/press/19press/p260806.html",
 "ibaraki_pref_octroi":"https://www.pref.ibaraki.jp/somu/zaisei/kanri/documents/r08kofuzei.pdf",
 "ibaraki_muni_octroi":"https://www.pref.ibaraki.jp/somu/shichoson/zaisei/kofuzei/documents/r08koufugakukettei.pdf",
 "hokkaido_old":"https://www.pref.hokkaido.lg.jp/ss/tkk/hodo/pressconference/r7/246076.html",
 "hokkaido_new":"https://www.pref.hokkaido.lg.jp/ss/tkk/hodo/pressconference/r8/266192.html",
 "saitama_old":"https://www.city.saitama.lg.jp/006/003/003/010/018/p126923_d/fil/kisyakaikennkiroku0130.pdf#page=25",
 "saitama":"https://www.city.saitama.lg.jp/006/003/003/010/019/p133338_d/fil/kaikenkiroku80827.pdf#page=16",
 "saitama_gov":"https://www.pref.saitama.lg.jp/a0001/room-kaiken/kaiken20260804.html",
 "saitama_pref_ordinary":"https://www.pref.saitama.lg.jp/a0103/news/page/news20260724.html",
 "saitama_muni_ordinary":"https://www.pref.saitama.lg.jp/a0107/news/page/news2026072401.html",
 "tokyo_national_ordinary":"https://www.metro.tokyo.lg.jp/information/press/2026/07/2026072412",
 "caa_pos_tender":"https://www.caa.go.jp/notice/procurement/assets/caa_cms209_260212_02.pdf",
 "caa_pos_contract":"https://www.caa.go.jp/notice/procurement/assets/caa_cms209_261125_06.pdf#page=1",
 "nowcast_award":"https://info.gbiz.go.jp/hojin/ichiran?hojinBango=8010001165825",
 "national_memo_fy26":"https://www.mof.go.jp/about_mof/act/kokuji_tsuutatsu/tsuutatsu/r8chihozaiseitaisaku-oboegaki.html",
 "national_line_items_fy26":"https://www.npa.go.jp/policies/budget/r8/yosanmeisai/r8tousyokouhuzei.pdf#page=4",
 "national_diet_fy26":"https://kokkai.ndl.go.jp/txt/122104601X00320260310/202",
 "cabinet_infrastructure":"https://www.cas.go.jp/jp/seisaku/koukyou_infra/dai11/siryou2.pdf#page=5",
 "mlit_road_lines":"https://www.mlit.go.jp/page/content/001994605.pdf#page=5"
}

def crosschecks():
    same_budget_lines = [
        ("FY2026 長沼南幌道路",D("32"),D("32.25"),"cabinet_infrastructure","mlit_road_lines"),
        ("FY2026 遠軽上湧別道路",D("18"),D("18.20"),"cabinet_infrastructure","mlit_road_lines"),
        ("FY2026 生田原道路",D("15"),D("14.60"),"cabinet_infrastructure","mlit_road_lines"),
        ("FY2026 盤の沢道路",D("23"),D("22.60"),"cabinet_infrastructure","mlit_road_lines")
    ]
    matched=[]
    for label,tag,account,a,b in same_budget_lines:
        if account.quantize(D("1"),rounding=ROUND_HALF_UP)!=tag:
            raise ValueError("Rounded amount does not match")
        matched.append(dict(record=label,display=tag,account=account,canonical=account,
             status="same_project_relisted_do_not_sum",source_ids=[a,b]))
    # Shiga's municipality portion is a rounded communicated share, not an exact allocation.
    shiga_gross=D(43)+D(60)
    ib_pref,ib_city=D("2242.18"),D("1763.54")
    pp=D(142)*ib_pref/(ib_pref+ib_city)
    ib2_national=D(44000)*D(".78")*D(".195")
    ib2_den=D(189737)
    lines=list(map(D,[4297,1685,207,296]))
    subtotal=sum(lines)
    return dict(
      prefectures_and_cities=[
        dict(place="滋賀",gross=shiga_gross,municipal_included=D(52),
             prefecture_implied_by_display=shiga_gross-D(52),
             consolidated_loss_before_compensation=shiga_gross,
             status="same_pool_not_additive_not_individual_cities",source_ids=["shiga"]),
        dict(place="茨城",reported_pref=D(71),reported_municipal=D(71),
             reported_total=D(142),counterfactual_allocation_using_FY26_ordinary_shares=[q(pp),q(D(142)-pp)],
             gap_each_side_abs=q(abs(D(71)-pp)),
             alternative_against_national_ordinary_base=[q(ib2_national*ib_pref/ib2_den),q(ib2_national*ib_city/ib2_den)],
             assumption="Ordinary allocation shares do not identify the original total allocation-tax formula.",
             status="different_scope_of_allocation_unresolved",
             source_ids=["ibaraki_trial","ibaraki_pref_octroi","ibaraki_muni_octroi"]),
        dict(place="北海道",old_zero=D(480),new_one=D(430),rate_only_old_rebased=D(480)*D(7)/D(8),
             unexplained_by_rate_only=D(430)-D(480)*D(7)/D(8),
             status="different_dates_and_assumptions_no_error_claim",
             source_ids=["hokkaido_old","hokkaido_new"]),
        dict(place="さいたま市",old_zero_municipal_transfer_loss=D(54),old_rate_only_rebased=D(54)*D(7)/D(8),
             municipal_transfer_loss_about=D(47),rate_only_residual=D(47)-D(54)*D(7)/D(8),combined_lower_reference=D(55),
             combined_is_strictly_over_reference=True,other_channel_separate_exact=None,
             status="combined_contains_47_may_not_add",source_ids=["saitama_old","saitama"]),
        dict(place="埼玉県",headline_prefectural_tax=D(540),headline_allocation_tax=D(115),
             prefectural_allocation_using_FY26_ordinary_share=q(D(7000)*D("3129.55859")/D(189737)),
             municipal_allocation_using_FY26_ordinary_share=q(D(7000)*D("2209.92262")/D(189737)),
             assumption="7000 follows rounded national pool cited by governor. It is not an official payment; whether 540 is before city distribution is not verified.",
             status="matches_prefectural_allocation_side_only",
             source_ids=["saitama_gov","saitama_pref_ordinary","saitama_muni_ordinary","tokyo_national_ordinary"])
      ],
      central_interagency_controls=[
        dict(record="FY2026 local-special-grant comparison, NOT FY2027 food VAT",
             memorandum_equivalent=D(7000),four_line_items=lines,sum_detailed=subtotal,
             difference_against_detailed=D(7000)-subtotal,diet_spoken_total=D(6486),
             diet_difference=D(6486)-subtotal,status="definition_unresolved_not_missing_spending",
             source_ids=["national_memo_fy26","national_line_items_fy26","national_diet_fy26"]),
        dict(record="消費者庁POSデータ同一契約（円を億円に換算）",bid_excl_tax=D(".0675"),
             statutory_tax_rate=D(".10"),award_incl_tax=D(".07425"),
             status="reconciled_tax_exclusive_vs_inclusive_not_additive",source_ids=["caa_pos_tender","nowcast_award","caa_pos_contract"]),
        *matched
      ],
      fiscal_year_bridge=dict(fy27_mof_tax_and_early_benefit=D(42000),jri_full_year_and_local_benefit_booked_centrally=D(49000),
            observed_headline_gap=D(7000),official_bridge_unattributed=None,
            status="scope_and_timing_not_aligned_not_identified_savings",source_ids=["fy27_initial_finance","jri_fy27_assumptions"])
    )

def tests():
    n=national_bridge(D(43000))
    assert n["local_consumption_tax"]==9460
    assert n["statutory_allocation_tax"]==D("6540.3")
    assert n["local_with_statutory_allocation_tax"]==D("16000.3")
    ex=allocate_special_grant(D(1000),D(5),D(".05"),{"A":(D(".7"),D(".45")),"B":(D(".3"),D(".55"))})
    assert ex["regional_pool"]==50
    assert abs(sum(d["grant"] for d in ex["municipal"].values())-D(25))<D("1e-20")
    assert abs(ex["prefecture_after_distribution"]["grant"]-D(25))<D("1e-20")
    try:
        allocate_special_grant(D(1000),D(5),D(".05"),{"A":(D(".7"),D(".45"))})
    except ValueError:
        pass
    else:
        raise AssertionError("Must reject an incomplete municipal roster")
    checks=crosschecks()
    assert [x["status"] for x in checks["central_interagency_controls"]].count("same_project_relisted_do_not_sum")==4
    assert checks["central_interagency_controls"][0]["difference_against_detailed"]==515
    assert checks["central_interagency_controls"][0]["diet_difference"]==1
    assert sum([checks["prefectures_and_cities"][0]["municipal_included"],checks["prefectures_and_cities"][0]["prefecture_implied_by_display"]])==103
    assert checks["prefectures_and_cities"][2]["unexplained_by_rate_only"]==10
    assert checks["fiscal_year_bridge"]["official_bridge_unattributed"] is None
    contract=checks["central_interagency_controls"][1]
    assert contract["bid_excl_tax"]*(1+contract["statutory_tax_rate"])==contract["award_incl_tax"]
    assert checks["prefectures_and_cities"][4]["prefectural_allocation_using_FY26_ordinary_share"]==D("115.46")
    assert checks["prefectures_and_cities"][3]["rate_only_residual"]==D("-.25")
    return 16

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test",action="store_true",help="run invariants without printing report")
    parser.add_argument("--scenario",metavar="FILE",help="JSON with national_total, handling_fee, prefecture_share, municipal_weights (p,e); use decimal strings, all amounts 億円")
    args=parser.parse_args()
    count=tests()
    if args.test:
        print(f"{count} checks passed")
        return
    if args.scenario:
        with open(args.scenario,encoding="utf-8") as f:
            data=json.load(f,parse_float=D)
        result=allocate_special_grant(D(data["national_total"]),D(data["handling_fee"]),
                D(data["prefecture_share"]),{k:tuple(map(D,v)) for k,v in data["municipal_weights"].items()})
        print(json.dumps(result,ensure_ascii=False,indent=2,default=str))
        return
    print(json.dumps(dict(as_of="2026-12-15",amount_unit="100 million JPY",checks_passed=count,
          national=national_bridge(D(43000)),observed_crosschecks=crosschecks(),sources=SOURCES),
          ensure_ascii=False,indent=2,default=lambda n: str(n)))

if __name__=="__main__":
    main()
