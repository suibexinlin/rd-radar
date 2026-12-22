"""仅用虚拟记录完成测试。可在仓库根目录执行 python -B -m unittest discover -s tests -v。"""
from pathlib import Path
import datetime as dt
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

import pandas as pd
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]/'skills'/'rd-radar'
DATA=ROOT/'assets'
sys.path.insert(0,str(ROOT/'scripts'))
import inputs as iv
import scoring as sc
from followup import project_log, schedule

CUT=dt.date(2024,6,30)
END=dt.date(2025,6,30)


class Portfolio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table=iv.load_file(DATA/'虚拟示例.xlsx')
        cls.later=iv.load_file(DATA/'次年核对示例.xlsx')

    def compare(self,table=None,**opts):
        raw=self.table if table is None else table
        g,check=iv.prepare(raw,2023,CUT)
        p=dict(group='both',strict=True,risk_limit=None,follow_limit=None,ratio=.2)
        p.update(opts)
        return sc.run_groups(g,SimpleNamespace(**p)),check

    def test_rankings(self):
        groups,_=self.compare()
        self.assertEqual([o for _,_,_,o in groups],[
            ['全样本',15,3,2,3,1,0,'8'],['小巨人',10,2,1,2,1,0,'3+6']])
        for g,r,f,o in groups:
            self.assertEqual(len(f.columns),45)
            self.assertEqual(len(r.columns),45)
            self.assertEqual(g.loc[g['落选复查'],iv.ID].tolist(),['700015'])
            for table,combo in [(r,'5+8'),(f,'3+6')]:
                a,b=combo.split('+')
                self.assertEqual((table[a]+table[b]).rank(method='first').tolist(),table[combo].tolist())
            self.assertEqual(g.loc[g['入选续投'],'续投名次'].min(),1)
        self.assertEqual(groups[0][0].loc[14,'经营名次'],1)
        self.assertEqual(groups[0][0].loc[14,'续投名次'],4)
        self.assertEqual(groups[1][0].iloc[-1]['续投名次'],6)

    def test_industry_dates(self):
        x=self.table.copy()
        x['行业']='非金融业'
        x.loc[0,'行业']='银行业'
        x.loc[1,'行业']='资本市场服务'
        x.loc[2,iv.DATE]='2024-07-01'
        x.loc[3,iv.DATE]=20240630.0
        x.loc[4,'研发投入']=0
        x.loc[5,iv.BATCH]=2016
        x.loc[6,iv.BATCH]=2023
        g,c=iv.prepare(x,2023,CUT)
        self.assertEqual(len(g),11)
        self.assertEqual(iv.parse_date(pd.NaT),None)
        self.assertTrue(c.loc[4,iv.ISSUE])
        self.assertFalse(g[g[iv.ID].isin(['700006','700007'])]['巨人'].any())

    def test_duplicates(self):
        x=pd.concat([self.table,self.table.iloc[:2]],ignore_index=True)
        x.loc[15,'研发人数']=101
        g,_=iv.prepare(x,2023,CUT)
        self.assertEqual(len(g),14)
        self.assertNotIn('700001',g[iv.ID].tolist())
        x=self.table.copy()
        x.loc[[0,1],'法人标识']='同一法人'
        self.assertEqual(len(iv.prepare(x,2023,CUT)[0]),13)

    def test_empty_single_limits(self):
        for n in (0,1,4):
            gr,_=self.compare(self.table.iloc[:n],group='all')
            self.assertEqual(gr[0][3][2],0)
            self.assertEqual(gr[0][3][4],0)
            if n==1:self.assertTrue(gr[0][0]['续投名次'].isna().all())
        gr,_=self.compare(self.table.iloc[:4],group='all',strict=False)
        self.assertEqual(gr[0][3][2],1)
        gr,_=self.compare(group='all',risk_limit=0,follow_limit=1)
        self.assertEqual(gr[0][3][2:5],[0,0,1])

    def test_schedule(self):
        gr,_=self.compare(group='all')
        self.assertEqual(schedule(gr,4)[iv.ID].tolist(),['700001','700002','700003','700014'])
        gr,_=self.compare(group='all',risk_limit=15,follow_limit=15)
        s=schedule(gr,None)
        self.assertEqual(len(s),15)
        self.assertTrue(s[iv.ID].is_unique)
        self.assertTrue(s['本轮任务'].str.contains('考察续投').all())

    def test_ties(self):
        x=self.table.copy()
        for c in iv.F:x[c]=x[c].iloc[0]
        gr,_=self.compare(x.iloc[::-1],group='all')
        self.assertEqual(gr[0][1]['5+8'].tolist(),list(range(1,16)))

    def test_holdout(self):
        gr,_=self.compare(group='all')
        before=gr[0][0].copy()
        x=self.later.copy()
        x.loc[0,iv.NAME]='其他法人'
        x.loc[1,iv.DATE]='2025-07-01'
        x.loc[2,'研发投入']=0
        y=pd.concat([x,x.iloc[[3]]],ignore_index=True)
        y.loc[15,'营收']=1
        stats,actual=sc.validate_next(gr,y,2023,END)
        self.assertEqual(len(stats),90)
        self.assertEqual(actual['次年核验'].tolist()[:4],['资料不足','资料不足','承压','资料不足'])
        pd.testing.assert_frame_equal(gr[0][0],before)
        bad=x.copy()
        bad[iv.FY]=2025
        with self.assertRaises(ValueError):sc.validate_next(gr,bad,2023,END)

    def test_project_timing(self):
        gr,c=self.compare(group='all')
        z=(2023,CUT,DATA/'项目跟踪示例.csv')
        before=project_log(gr,c,(*z,CUT))
        after=project_log(gr,c,(*z,END))
        self.assertTrue(before['最新证据'].eq('').all())
        self.assertEqual(after.iloc[0]['续投末位代码'],'700012')
        self.assertIn('达到',after.iloc[0]['核对意见'])
        self.assertIn('型号',after.iloc[1]['核对意见'])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'output.xlsx'
            cmd=[sys.executable,'-B',str(ROOT/'scripts/screen.py'),'--input',str(DATA/'虚拟示例.xlsx'),
                 '--year','2023','--group','all','--total-limit','4','--projects',str(DATA/'项目跟踪示例.csv'),
                 '--review-as-of','2025-06-30','--verify',str(DATA/'次年核对示例.xlsx'),
                 '--verify-as-of','2025-06-30','--output',str(path)]
            subprocess.run(cmd,check=True,capture_output=True)
            book=load_workbook(path,read_only=True)
            self.assertEqual(book['回访安排'].max_row,7)
            self.assertEqual(book['次年逐户核对'].max_row,18)
            self.assertEqual(book['策略核验'].max_row,93)
            self.assertIn('2025-06-30',book['策略核验']['A2'].value)
            self.assertIn('虚拟',book['本轮判断']['A1'].value)
            rows=list(book['项目跟踪'].values)
            self.assertEqual(rows[3][rows[2].index('预约末位代码')],'700014')
            self.assertEqual(rows[3][rows[2].index('续投末位代码')],'700012')
            self.assertTrue({'700004','700007'}.issubset({row[1] for row in list(book['其他提示'].values)[3:]}))
            book.close()
            keep=path.read_bytes()
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertEqual(keep,path.read_bytes())


if __name__=='__main__':
    unittest.main()
