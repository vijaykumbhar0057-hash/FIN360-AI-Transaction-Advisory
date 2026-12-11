import unittest,tempfile,shutil,json,sqlite3,math
from contextlib import closing
from pathlib import Path
import pipeline,build_powerbi
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.t=pipeline.calculate()
    def test_fy25(self):self.assertAlmostEqual(self.t['history'][0]['operating_ebitda'],-62.87)
    def test_fy26(self):self.assertAlmostEqual(self.t['history'][1]['operating_ebitda'],102.82)
    def test_cash_conversion(self):self.assertAlmostEqual(self.t['history'][1]['cash_after_capex'],-134.43)
    def test_negative_multiple(self):self.assertIsNone(self.t['deal'][0]['ev_ebitda'])
    def test_qoe(self):self.assertAlmostEqual(sum(r['amount'] for r in self.t['qoe']),105.82)
    def test_nwc(self):self.assertAlmostEqual(self.t['nwc'][0]['price_trueup'],81.425)
    def test_debt(self):self.assertAlmostEqual(self.t['history'][0]['net_debt'],341.36)
    def test_ppa(self):self.assertAlmostEqual(self.t['ppa'][0]['nci_residual'],383.51)
    def test_equity(self):self.assertAlmostEqual(self.t['deal'][0]['implied_full_equity']*.5308,820.01)
    def test_ipo(self):self.assertEqual(self.t['ipo'][0]['post_shares'],64285720)
    def test_ipo_net(self):self.assertAlmostEqual(self.t['ipo'][0]['net_proceeds'],169.087)
    def test_eps(self):self.assertLess(self.t['ma'][1]['recurring_eps'],self.t['ma'][1]['base_eps'])
    def test_lbo(self):self.assertAlmostEqual(self.t['lbo_summary'][0]['irr'],.18122001570691038)
    def test_lbo_exit_multiple(self):
        _,_,a,_=pipeline.inputs(pipeline.ROOT);_,x=pipeline.lbo(a,exit_multiple=6);_,y=pipeline.lbo(a,exit_multiple=10);self.assertGreater(y['irr'],x['irr'])
    def test_lbo_unfunded(self):
        _,_,a,_=pipeline.inputs(pipeline.ROOT);a['lbo_rate']=2;_,r=pipeline.lbo(a);self.assertEqual(r['status'],'UNFUNDED');self.assertIsNone(r['irr'])
    def test_cash_after_debt(self):
        _,_,a,_=pipeline.inputs(pipeline.ROOT);a['lbo_debt_fraction']=.01;p,r=pipeline.lbo(a);self.assertEqual(r['exit_debt'],0);self.assertGreater(r['exit_cash'],0)
    def test_sensitivity(self):self.assertEqual(len(self.t['lbo_sensitivity']),12)
    def test_checks(self):self.assertEqual(len(self.t['validation']),55);self.assertTrue(all(r['status']=='PASS' for r in self.t['validation']))
    def copy(self,tmp):
        root=Path(tmp);shutil.copytree(pipeline.ROOT/'data',root/'data');return root
    def reject(self,key,value):
        with tempfile.TemporaryDirectory() as tmp:
            r=self.copy(tmp);p=r/'data/assumptions.json';a=json.loads(p.read_text());a[key]=value;p.write_text(json.dumps(a));self.assertRaises(ValueError,pipeline.calculate,r)
    def test_bad_fraction(self):self.reject('cash_fraction',2)
    def test_bad_haircut(self):self.reject('receivable_haircut',10000)
    def test_bad_rate(self):self.reject('debt_rate',-1)
    def test_nan(self):self.reject('lbo_growth',float('nan'))
    def test_bad_years(self):self.reject('lbo_years',0)
    def test_bad_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=self.copy(tmp);p=r/'data/history.csv';p.write_text(p.read_text().replace('-119.24','-999'));self.assertRaises(ValueError,pipeline.calculate,r)
    def test_sqlite_close(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=self.copy(tmp);pipeline.run(r);p=r/'output/fin360_m6.sqlite'
            with closing(sqlite3.connect(p)) as db:self.assertEqual(db.execute('select count(*) from validation').fetchone()[0],55)
            p.unlink();pipeline.run(r);self.assertTrue(p.exists())
    def test_pbip(self):
        with tempfile.TemporaryDirectory() as tmp:
            z=build_powerbi.build(pipeline.ROOT,Path(tmp));self.assertEqual(z['pages'],10);self.assertEqual(z['tables'],17)
if __name__=='__main__':unittest.main()
