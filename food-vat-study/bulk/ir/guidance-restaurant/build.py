#!/usr/bin/env python3
"""Rebuild the manually transcribed company forecast register from primary-source locators."""
from datetime import date
from pathlib import Path
import csv

ROOT=Path(__file__).resolve().parent
START=date(2027,4,1); END=date(2029,3,31)
SRC={
'kura':'https://www.kurasushi.co.jp/company/ir/upload_file/tdnrelease/2695_20261209594109_P01_.pdf',
'kura_slides':'https://www.kurasushi.co.jp/company/ir/upload_file/tdnrelease/2695_2026121110274105_P01_.pdf',
'kura_gap':'https://www.kurasushi.co.jp/company/ir/upload_file/tdnrelease/2695_20261208593271_P01_.pdf',
'sai':'https://www.saizeriya.co.jp/files/544q%E6%B1%BA%E7%AE%97%E7%9F%AD%E4%BF%A17.pdf',
'sai_slides':'https://www.saizeriya.co.jp/files/544q%E6%B1%BA%E7%AE%97%E8%AA%AC%E6%98%8E%E8%B3%87%E6%96%99-%E7%A4%BE%E5%A4%96%E7%94%A88.pdf',
'eh':'https://tdnet-pdf.kabutan.jp/20261211/140120261211595012.pdf',
'eh_orig':'https://www2.jpx.co.jp/disc/31930/081220260911535131_tse-acedjpsm-31930-20260911331930-ixbrl.htm',
'zen':'https://www.zensho.co.jp/jp/ir/ir_news/resource/JP20261112P1.pdf',
'tori':'https://www2.jpx.co.jp/disc/33970/140120261112576510.pdf',
'wata':'https://www2.jpx.co.jp/disc/75220/140120261113580290.pdf',
'mac':'https://www2.jpx.co.jp/disc/27020/140120261110570970.pdf',
'sky':'https://www2.jpx.co.jp/disc/31970/140120261112574996.pdf',
'sky_voice':'https://corp.skylark.co.jp/ir/library/shareholder_newsletter/2026.html',
'eat':'https://www2.jpx.co.jp/disc/28820/140120261014550244.pdf',
'eat_slides':'https://www2.jpx.co.jp/disc/28820/140120261014550279.pdf',
'yama':'https://www2.jpx.co.jp/disc/33990/140120261211595195.pdf',
'yama_qa':'https://fs2.magicalir.net/tdnet/2026/3399/20261130588760.pdf',
'toyo_slides':'https://www.maruchan.co.jp/irnews/upload/other/documents/bcd881b44d2fd24e6ad41e6ae93d6b964376c1fe.pdf',
'every_qa':'https://www2.jpx.co.jp/disc/607A0/140120261124585102.pdf',
'nichirei_qa':'https://www.nichirei.co.jp/sites/default/files/inline-images/ir/pdf_file/pres/261110kettsan.qa.pdf',
'showa_slides':'https://www.showa-sangyo.co.jp/LinkClick.aspx?fileticket=Av%2Fx1B8ck5Y%3D',
}
# No null is imputed as zero. Business profit/segment profit never goes into operating profit.
# scope and geography are independent. “Japan-only segment forecast” is not implied by a group forecast.
# code,issuer,scope,geography,published,start,end,sales,op,ordinary,business,net,sale_yoy,op_yoy,
# forecast status, primary source, PDF page, policy evidence code.
DATA=[
('2695','くら寿司','連結','日本・米国・アジア','2026-12-10','2026-11-01','2027-10-31',263000,1500,1700,'',500,1.6,-63.1,'forecast','kura',1,'action_after'),
('7581','サイゼリヤ','連結','全地域','2026-10-14','2026-09-01','2027-08-31',333700,21200,20800,'',13400,10.7,29.1,'forecast','sai',1,'not_identified'),
('7581','サイゼリヤ','説明会の地域別予算','国内','2026-10-14','2026-09-01','2027-08-31',218000,10000,'','','','','','forecast','sai_slides',33,'not_identified'),
('7581','サイゼリヤ','説明会内訳から集計','海外','2026-10-14','2026-09-01','2027-08-31',115700,11200,'','','','','','forecast','sai_slides',33,'not_identified'),
('7581','サイゼリヤ','親会社単体','国内と同義と仮定しない','2026-10-14','2026-09-01','2027-08-31',218000,'',16200,'',10800,7.2,'','forecast','sai',2,'not_identified'),
('3193','エターナルホスピタリティG（鳥貴族）','連結','国内・海外','2026-12-11','2026-08-01','2027-07-31',57231,3078,3050,'',1891,11.7,10.0,'unchanged','eh',1,'not_identified'),
('7550','ゼンショーHD','連結','国内・海外','2026-11-12','2026-04-01','2027-03-31',1405000,105500,98000,'',57600,'','','revised','zen',1,'not_identified'),
('3397','トリドールHD','連結（IFRS）','国内・海外','2026-11-13','2026-04-01','2027-03-31',287000,17000,'',22000,7000,3.0,60.7,'unchanged','tori',2,'not_identified'),
('7522','ワタミ','連結','国内・海外','2026-11-13','2026-04-01','2027-03-31','','','','','','','','not_disclosed','wata',1,'not_identified'),
('2702','日本マクドナルドHD','連結','日本事業','2026-11-10','2026-01-01','2026-12-31',412000,57500,57500,'',36500,-1.1,8.0,'revised','mac',1,'not_identified'),
('3197','すかいらーくHD','連結（IFRS）','国内・海外','2026-11-12','2026-01-01','2026-12-31',500000,35000,'',37000,20500,9.2,16.8,'unchanged','sky',1,'qualitative_risk'),
('2882','イートアンドHD（大阪王将・冷凍食品）','連結','国内・海外','2026-10-14','2026-03-01','2027-02-28',43000,1250,1110,'',455,6.3,9.4,'forecast','eat',1,'mixed_channels'),
('3399','丸千代山岡家','非連結','日本事業','2026-12-11','2026-02-01','2027-01-31',48361,5184,5300,'',3630,12.5,10.8,'unchanged','yama',1,'small_effect_view'),
('2875','東洋水産','セグメント','国内即席麺','2026-11-04','2026-04-01','2027-03-31',104800,8500,'','','','','','forecast','toyo_slides',15,'explicit_anticipation'),
]
EVIDENCE=[
('2695','2026-12-10','kura_slides',12,'action_after','食品減税を見据え、持ち帰り商品の品揃え強化。米価格の下落傾向と魚価上昇も記載。',''),
('2695','2026-12-10','kura',2,'parent_actual','2026年10月期の単体実績売上178011・営業利益3530百万円。2027年10月期の国内のみの利益予想はこの短信で未確認。',''),
('2695','2026-12-10','kura',14,'domestic_actual','2026年10月期の日本セグメント実績外部売上177605・経常ベースのセグメント利益4445百万円。単体売上、グループ予想とは別。',''),
('2695','2026-12-10','kura_gap',1,'exclude_from_policy','26/10期実績が会社予想を下回った要因にキャンペーン中止損失454、減損1256百万円。施行前の実績で税の影響としない。',''),
('7581','2026-10-14','sai_slides',33,'geography','国内既存店売上前年比106.0%（上期107.0%・下期105.0%）。下期3–8月は減税前1か月を含む。減税の寄与は分解せず。',''),
('3193','2026-09-11','eh_orig',0,'prior_same','同額の期初予想は9/11。12/11時点も据え置き。税を織り込んでいないとは断定せず。',''),
('3197','2026-09-16','sky_voice',0,'qualitative_risk','株主通信はインフレ継続・飲食料品減税を外食の厳しい環境として挙げるが、個社の利益額への寄与は示さない。',''),
('7550','2026-11-12','zen',1,'exclude_from_policy','増収・増益方向への11月修正は上期の進捗反映と説明。グローバル中食の一部収益は純額化・遡及適用。',''),
('7522','2026-11-13','wata',1,'not_disclosed','中東・ウクライナ紛争と世界経済の不確実性で通期予想を合理的に算定できず非開示。',''),
('7522','2026-11-13','wata',15,'domestic_base','2026年4～9月の国内外食売上19143・セグメント利益958百万円、宅食21907・2204百万円。実績であり将来予想ではない。',''),
('2882','2026-10-14','eat_slides',17,'mixed_channels','冷凍食品には追い風、大阪王将では持ち帰りの訴求強化、R Bakerも持ち帰り需要の取り込み。連結への純方向はむしろ追い風との見解。',''),
('2882','2026-10-14','eat',5,'domestic_base','2026年3～8月の外食事業売上8773、セグメント利益460百万円。食品事業は売上11481、セグメント利益601百万円（PDF p.4）。外食には海外も含む。',''),
('3399','2026-11-30','yama_qa',2,'small_effect_view','中食の弁当・惣菜とは元々価格差があるため、現時点で大きな影響を見込まない。政府支援策や同業を注視。',''),
('2875','2026-11-04','toyo_slides',15,'explicit_anticipation','施行前Q4に一時的買い控えを想定。数量要因マイナス8億円は通期ブリッジ全体で、税だけの数字ではない。',''),
('2875','2026-11-04','toyo_slides',20,'qualitative_opportunity','買い控え可能性は保存の効く即席麺・加工食品で注視し、施行後は内食拡大に期待。',''),
('607A','2026-11-24','every_qa',3,'management_reported_actual','食品メーカーの一部がプロモーション時期を再検討。Q1売上計上が遅れたという説明。税だけの額は非開示。',''),
('2871','2026-11-10','nichirei_qa',1,'qualitative_opportunity','家庭用食品の増加可能性。外食体験は大幅な代替を見込まず、テイクアウト向け開発。施行前買い控えも注視。',''),
('2004','2026-11-18','showa_slides',19,'small_effect_view','業績への影響は限定的と見る一方、外食でのテイクアウト需要対応商品を提案。',''),
]
def pdf(key,p):
    return SRC[key]+(f'#page={p}' if p else '')
def overlap(d1,d2):
    return max(0,(min(date.fromisoformat(d2),END)-max(date.fromisoformat(d1),START)).days+1)
def write(filename,fields,rows):
    with (ROOT/filename).open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(fields.split());w.writerows(rows)
def main():
    rows=[]
    for k,name,scope,geo,published,start,end,sales,op,ord_,bp,net,sy,oy,status,src,page,policy in DATA:
        if status=='not_disclosed': assert all(x=='' for x in (sales,op,ord_,bp,net,sy,oy))
        assert date.fromisoformat(start)<date.fromisoformat(end) and not (status!='not_disclosed' and sales=='')
        d=overlap(start,end)
        duration=(date.fromisoformat(end)-date.fromisoformat(start)).days+1
        rows.append([k,name,scope,geo,published,start,end,d,round(100*d/duration,2),sales,op,ord_,bp,net,sy,oy,status,policy,'',pdf(src,page)])
    assert overlap('2026-04-01','2027-03-31')==0 and overlap('2026-08-01','2027-07-31')==122 and overlap('2026-11-01','2027-10-31')==214
    assert len(rows)==len({(r[0],r[2],r[3],r[4],r[6]) for r in rows})
    write('company-forecasts.csv','code company scope geography published fy_start fy_end statutory_overlap_days calendar_overlap_pct sales_jpy_mn operating_profit_jpy_mn ordinary_profit_jpy_mn business_profit_jpy_mn attributable_net_profit_jpy_mn sales_yoy_pct operating_profit_yoy_pct guidance_status tax_evidence tax_only_jpy_mn source_url',rows)
    write('tax-evidence.csv','code published category summary tax_only_jpy_mn source_url',[[k,dt,category,summary,tax,pdf(src,p)] for k,dt,src,p,category,summary,tax in EVIDENCE])
    print(f'{len(rows)} forecast scopes / {len(EVIDENCE)} evidence records')
if __name__=='__main__':main()
