import csv
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import china_mirror as m


class Mirrors(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def test_synthetic_gacc_two_quantity_fields_are_not_summed(self):
        p=self.root/"synthetic.csv"
        p.write_bytes(("海关测试数据（合成）\n月份,商品编码,贸易伙伴编码,美元,第一数量,第一计量单位,第二数量,第二计量单位,进出口类型\n"
                       "2024年11月,03061711,116,60,60,个,20,千克,出口\n"
                       "2024年11月,'03061712',116,50,30,千克,30000,克,出口\n").encode("gb18030"))
        cols=dict(zip("month hs partner value qty1 unit1 qty2 unit2 flow".split(),
                      "月份 商品编码 贸易伙伴编码 美元 第一数量 第一计量单位 第二数量 第二计量单位 进出口类型".split()))
        d,log=m.gacc_load(p,cols,["202411","202412"],["030617"],"USD")
        self.assertEqual(d["202411","030617"][1],110)
        self.assertEqual(d["202411","030617"][3],50)
        self.assertEqual(log[-1][-1],"no observation in provided export")
        self.assertNotIn(("202412","030617"),d)

    def test_synthetic_gacc_no_mass_is_not_zero(self):
        p=self.root/"synthetic.csv"
        p.write_text("month,hs,partner,value,qty,unit\n202411,030617,116,100,50,個\n",encoding="utf-8-sig")
        cols=dict(zip("month hs partner value qty1 unit1".split(),
                      "month hs partner value qty unit".split()))
        d,_=m.gacc_load(p,cols,["202411"],["030617"],"CNY")
        self.assertIsNone(d["202411","030617"][3])
        p.write_text("month,hs,partner,value,qty,unit\n202411,030617,116,100,50,KG\n"
                     "202411,03061712,116,100,50,KG\n",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"HS6 total to HS8"):
            m.gacc_load(p,cols,["202411"],["030617"],"CNY")

    def test_synthetic_gacc_wrong_partner_and_ambiguous_month(self):
        p=self.root/"synthetic.csv"
        p.write_text("month,hs,partner,value\n202411,030617,0,100\n",encoding="utf-8")
        cols={field:field for field in ("month","hs","partner","value")}
        with self.assertRaisesRegex(ValueError,"Japan"):
            m.gacc_load(p,cols,["202411"],["030617"],"USD")
        for s in ["2024年1-2月","2024","202400","202414"]:
            with self.assertRaises(ValueError):
                m.month(s)

    def test_un_missing_record_is_not_zero(self):
        p=self.root/"202411-030617.json"
        p.write_text('{"count":0,"data":[],"error":""}')
        d,log=m.un_load(self.root,["202411","202412"],["030617"])
        self.assertEqual(d,{})
        self.assertEqual(log[0][-1],"no observation in saved preview")
        self.assertEqual(log[1][-1],"not saved")

    def test_un_filters_not_ignored(self):
        p=self.root/"202411-030617.json"
        data={"typeCode":"C","freqCode":"M","period":"202411","reporterCode":156,
              "partnerCode":0,"flowCode":"X","cmdCode":"030617","classificationSearchCode":"HS",
              "partner2Code":0,"customsCode":"C00","motCode":0}
        p.write_text(json.dumps(dict(count=1,data=[data],error="")))
        with self.assertRaisesRegex(ValueError,"mismatched UN row"):
            m.un_load(self.root,["202411"],["030617"])

    def test_japan_roll_up_and_check_vintage(self):
        month_cols=[f"{measure}-{mo}" for measure in ("Value","Quantity2") for mo in m.MONTHS]
        headings="Year,Exp or Imp,HS,Country,Unit2".split(",")+month_cols
        def row(code,country,unit,value,qty):
            r=dict.fromkeys(month_cols,"0")
            r.update({"Year":"2024","Exp or Imp":"2","HS":code,"Country":country,"Unit2":unit,
                      "Value-Nov":str(value),"Quantity2-Nov":str(qty)})
            return r
        (self.root/"original").mkdir()
        fpath=self.root/"original"/"2024-import-s1-TEST.csv.gz"
        with gzip.open(fpath,"wt",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,headings)
            w.writeheader()
            w.writerows([row("'030617000'","105","KG",200,100),row("'030617002'","105","MT",800,1),
                         row("'030617XX2'","105","MT",800,10),row("'030617000'","103","KG",2000,1000)])
        sha=hashlib.sha256(gzip.decompress(fpath.read_bytes())).hexdigest()
        man=self.root/"manifest.csv"
        row="year,section,estat_id,flow,status,through_month,sha256,vintage\n2024,1,TEST,import,ok,11,{},final\n"
        man.write_text(row.format(sha))
        d,s=m.jp_load(self.root,["202411","202412"],["030617"])
        self.assertEqual(d["202411","030617"],(1000,"KG=100;MT=1",1100))
        self.assertNotIn(("202412","030617"),s)
        man.write_text(row.format("bad"))
        with self.assertRaisesRegex(ValueError,"SHA mismatch"):
            m.jp_load(self.root,["202411"],["030617"])


if __name__=="__main__":
    unittest.main()
