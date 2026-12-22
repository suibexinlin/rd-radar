"""复用论文规则。每个比较组单独计算，先锁定排名再核验。"""
from itertools import combinations
from decimal import Decimal
import pandas as pd
import numpy as np
from inputs import *

RULES=['Q','R','N','RN','P','SP','SPR','SPN','SPRN']
IDS=list('123456789')
PAIRS=list(combinations(IDS,2))
def rankings(g):
    vals=g[['S','P','R','N','Q']].rank(method='average')
    score=pd.DataFrame({k:vals[list(rule)].sum(axis=1)/len(rule) for k,rule in zip(IDS,RULES)})
    def side(asc):
        r=score.rank(method='first',ascending=asc).astype('int64')
        pairs=pd.DataFrame({i+'+'+j:r[i]+r[j] for i,j in PAIRS},index=g.index).rank(method='first').astype('int64')
        return pd.concat([r,pairs],axis=1)
    return side(True),side(False)

def quota(n,ratio,limit,strict):
    if n<2:return 0
    if limit is not None:return min(limit,n)
    k=int(Decimal(str(ratio))*n)
    if k==0 and n>=2 and not strict:k=1
    return k
def pct(x):return f'{x:.2%}'
def delta(x):return '持平' if x==0 else ('上升' if x>0 else '下降')+pct(abs(x))
def remark(row):
    tags=[]
    if row['入选风险'] and row['入选续投']:tags.append('两表重合，先核风险')
    if row['归母净利润']<0:tags.append('本年亏损')
    if row['S']<0:tags.append('营收下降')
    if row['R']<0 and row['N']<0:tags.append('研发投入与人数同降')
    elif row['R']<0:tags.append('研发投入减少')
    elif row['N']<0:tags.append('研发人数减少')
    if row['Q']>0 and row['R']<0:tags.append('研发强度上升，金额减少')
    if row['S']<0 and row['归母净利润']<0 and row['R']<0:tags.append('当年经营与研发同时承压')
    if row['S']<=0 or row['归母净利润']<=0 or row['R']<0:
        if row['入选续投']:tags.append('当年尚未同时达到增长、盈利、维持研发')
    if row.get('备注'):tags.append(row['备注'])
    return '；'.join(tags)
def interpret(r,n,small):
    e='营收'+delta(r.S)+'，盈利能力'+pct(r.P)+'，研发人数'+delta(r.N)+'，研发经费'+delta(r.R)+'。'
    low=f"盈利能力从低到高排第{r['盈利低序']}，合看营收增速、盈利能力与研发人数增速排第{r['三项低序']}，合并后排第{r['风险名次']}/{n}。"
    high=(f"按营收增速和盈利能力排第{r['经营名次']}，按人数增速排第{r['人员高序']}，合用后排第{r['续投名次']}/{n}。" if small else
          f"只看营收增速和盈利能力排第{r['经营名次']}，加入研发人数增速后排第{r['续投名次']}/{n}。")
    risk='优先回访' if r['优先回访'] else '排查风险'
    if r['优先回访']:rq='经费和人数为何同时减少？原定试验完成了吗？关键岗位由谁接手，现金能撑到下次验收吗？'
    elif r.R<0 and r.Q>0:rq='投入占比上升、金额却减少。哪些项目缩减了预算？交付日期有没有推迟？'
    elif r.N<0:rq='减少了哪些岗位？项目是否转产？原团队还能负责售后改进吗？'
    elif r.P<0:rq='亏损来自研发扩张还是主营业务走弱？核对回款、到期债务和后续试验预算。'
    elif r.R<0:rq='经费减少对应哪些已完成或延后的任务？是否影响交付？'
    elif r.S<0:rq='哪些客户减少订单？现有现金和授信能否覆盖下一阶段研发？'
    else:rq='本组相对排名靠后。查清利润来源、经营现金流和下一阶段研发资金缺口。'
    if r['入选风险'] or r.P<=0:fq='先查经营现金流和到期债务。下一笔资金能落实到哪次试验或交付？'
    elif r.R<0:fq='为何减少研发投入？查验试验完成记录、客户验收及后续任务预算。'
    elif r.N<0:fq='研发人员转产还是离开？核实客户验收、后续改进负责人和收款安排。'
    elif r.N>0:fq='扩招服务于哪个产品？核实试验节点、客户验收、复购及实际回款。'
    else:fq='核实研发经费的实际用途、客户验证和下一笔订单的毛利与回款。'
    follow='先核风险' if r['入选风险'] or r.P<=0 else ('核实后再评估' if r.S<=0 or r.R<0 else '优先评估续投')
    if r['入选风险'] or r.P<=0:
        gate='先查回款和偿债安排。若资金能覆盖下一阶段试验，且有客户验证记录，再讨论追加。'
    elif r.R<0 or r.N<0:
        gate='先核实投入或人员减少的原因。项目如已验收转产且后续改进有人负责，可继续评估。'
    elif r.S<=0:
        gate='核实订单变化和客户试用进度。拿到后续订单及回款安排后，再评估资金需求。'
    else:
        gate='优先核实新增投入对应的项目。若已有客户验证且下一阶段预算明确，推进续投评估。' if r.R>0 or r.N>0 else '确认现有项目按期交付、客户付款且下一阶段任务明确后，推进续投评估。'
    return [e,low,high,risk,rq,follow,fq,gate,remark(r)]
def compare(g,small,args):
    g=g.copy().reset_index(drop=True)
    n=len(g);group='小巨人' if small else '全样本'
    kr=quota(n,args.ratio,args.risk_limit,args.strict)
    kf=quota(n,args.ratio,args.follow_limit,args.strict)
    r,f=rankings(g)
    choice='3+6' if small else '8'
    g['样本']=group
    g['风险名次']=r['5+8'];g['盈利低序']=r['5'];g['三项低序']=r['8']
    g['续投名次']=f[choice];g['经营名次']=f['6'];g['人员高序']=f['3']
    g['入选风险']=g['风险名次']<=kr;g['入选续投']=g['续投名次']<=kf
    g['优先回访']=g['入选风险']&(g['盈利低序']<=kr)&(g.R<0)&(g.N<0)
    g['落选复查']=(g['经营名次']<=kf)&~g['入选续投']&(g.N<0)
    g['续投办法']=choice
    g['经营名单变化']=np.select([(g['经营名次']<=kf)&g['入选续投'],g['经营名次']<=kf,g['入选续投']],['均入选','换出','换入'],default='均未入选')
    g['风险名单变化']=np.select([(g['盈利低序']<=kr)&g['入选风险'],g['盈利低序']<=kr,g['入选风险']],['均入选','换出','换入'],default='均未入选')
    cols=['年报依据','风险入选理由','续投排序依据','风险处理','风险回访问题','续投处理','续投回访问题','推进续投的条件','注意事项']
    if n:g[cols]=[interpret(z,n,small) for _,z in g.iterrows()]
    else:
        for c in cols:g[c]=''
    g['复查问题']='哪项研发任务已验收？减少的人员转岗还是离职？请说明谁负责客户提出的下一次改进。'
    g['核查结论']='';g['后续安排']=''
    g['风险办法']='5+8';g['金额与人数同降']=(g.N<0)&(g.R<0)
    assert int(g['入选风险'].sum())==kr and int(g['入选续投'].sum())==kf
    if n==1:
        for key in ['风险名次','盈利低序','三项低序','续投名次','经营名次','人员高序']:g[key]=np.nan
        g['注意事项']='只有一家有效企业，单独核查，不作相对排名。'+g['注意事项']
        r=r.astype(float);f=f.astype(float)
        r.iloc[:,:]=np.nan;f.iloc[:,:]=np.nan
    overview=[group,n,kr,int(g['优先回访'].sum()),kf,int(g['落选复查'].sum()),int((g['入选续投']&g['入选风险']).sum()),choice]
    return g,r,f,overview
def run_groups(a,args):
    want=args.group
    gs=a[a['巨人']]
    if want=='auto':want=('giant' if len(a)==len(gs) and len(a) else ('both' if len(gs)>=2 else 'all'))
    output=[]
    if want in ('all','both'):output.append(compare(a,False,args))
    if want in ('giant','both'):output.append(compare(gs,True,args))
    return output

def validate_next(groups,frame,year,check_date):
    # Use next-year revenue, earnings and R&D only after the original lists are frozen.
    for c in [ID,FY,'营收','归母净利润','研发投入',DATE]:
        if c not in frame:raise ValueError('核验表缺少'+c)
    v=frame.copy()
    raw=v[ID].map(query_code)
    v[ID]=v[ID].map(ticker)
    v=v.loc[[exchange_ok(x,y) for x,y in zip(raw,v[ID])]].copy()
    v=v[v[FY].map(yearstr).eq(str(year+1))].copy()
    if not len(v):raise ValueError('核验文件未找到紧邻的下一年度，不能跨年核对。')
    v[DATE]=v[DATE].map(parse_date)
    v=v[v[DATE].map(lambda a:pd.notna(a) and dt.date(year+1,12,31)<a<=check_date)].copy()
    for field in (NAME,'法人标识',SRC):
        if field not in v:v[field]=''
        v[field]=v[field].map(text)
    v[DATE]=v[DATE].map(lambda x:x.isoformat())
    fields=['营收','归母净利润','研发投入']
    for c in fields:v[c]=v[c].map(numeric)
    v=v.sort_values(DATE,kind='stable').drop_duplicates([ID,NAME,'法人标识',*fields],keep='last')
    conflict=set(v.loc[v.duplicated(ID,keep=False),ID])
    v=v[~v[ID].isin(conflict)].set_index(ID)
    detail=[];total=[]
    for g,r,f,o in groups:
        z=v.reindex(g[ID]).reset_index()
        def clean(series):
            return series.fillna('').astype(str).str.replace(r'\s+','',regex=True).str.replace('（','(').str.replace('）',')')
        id_a,id_b=clean(g['法人标识']),clean(z['法人标识'])
        nm_a,nm_b=clean(g[NAME]),clean(z[NAME])
        both_id=id_a.ne('')&id_b.ne('')
        both_nm=nm_a.ne('')&nm_b.ne('')
        mismatch=(both_id&id_a.ne(id_b))|(~both_id&both_nm&nm_a.ne(nm_b))
        valid=np.isfinite(z[fields]).all(axis=1)&(z['研发投入']>=0)
        ok=valid&~mismatch
        why=np.select([z[ID].isin(conflict),z[DATE].isna(),mismatch,~valid,both_id,both_nm],
                      ['同年记录冲突','缺报、日期不符或未匹配','主体不一致，请核对更名或重组','字段缺失或研发投入为负','法人标识一致','代码与名称一致'],
                      default='仅按代码匹配，须核实主体')
        risk=ok&(z['营收']<g['营收'])&(z['归母净利润']<0)&(z['研发投入']<g['研发投入'])
        chance=ok&(z['营收']>g['营收'])&(z['归母净利润']>0)&(z['研发投入']>=g['研发投入'])
        b=g[['样本',ID,NAME,'入选风险','入选续投','落选复查']].copy()
        b['次年核验']=np.select([~ok,risk,chance],['资料不足','承压','向好'],default='其他')
        for c in fields:b['次年'+c]=z[c].where(ok)
        b['匹配说明']=why
        b['核验公告日']=z[DATE]
        b['核验出处']=z[SRC]
        detail.append(b)
        for direction,ranks,hit,rev,k,ref in [('风险',r,risk,chance,o[2],'5'),('续投',f,chance,risk,o[4],'6')]:
            for key in ranks:
                sel=ranks[key]<=k
                cnt=int((sel&hit).sum())
                total.append([o[0],direction,key,k,cnt,int(hit.sum())-cnt,int((sel&rev).sum()),int((sel&~ok).sum()),cnt-int(((ranks[ref]<=k)&hit).sum()),cnt/k if k else None])
    return pd.DataFrame(total,columns=['样本','任务','规则','名额','命中','遗漏','反向','未知','相对基准多找到','每席命中率']),pd.concat(detail,ignore_index=True)

