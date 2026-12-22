"""读取名单或已核实的同口径年报资料。"""
import datetime as dt
import math
import re
from pathlib import Path
import pandas as pd
import numpy as np

ID='股票代码'
NAME='公司名称'
FY='年报年度'
F=['营收','上年营收','归母净利润','年末总资产','研发投入','上年研发投入','研发人数','上年研发人数']
DATE='公告日期'
BATCH='认定年份'
KEY='企业代号'
SRC='资料来源'
ISSUE='取数问题'
MATCH='匹配依据'
OPT=['核查线索','项目证据出处','法人标识','行业']
ALL=[ID,NAME,FY]+F+[DATE,BATCH,KEY,SRC,ISSUE,MATCH]+OPT
ALIAS={
'证券代码':ID,'公司代码':ID,'ticker':ID,'code':ID,'secucode':ID,'证券简称':NAME,'上市公司':NAME,
'股票名称':NAME,'公司全称':NAME,'企业名称':NAME,'名称':NAME,'年度':FY,'年报年份':FY,'年份':FY,
'营业总收入':'营收','本年营业总收入':'营收','本年营收':'营收','上年营业总收入':'上年营收',
'归属于母公司股东的净利润':'归母净利润','归属于上市公司股东的净利润':'归母净利润',
'总资产':'年末总资产','研发投入总额':'研发投入','本年研发投入':'研发投入',
'上年研发投入总额':'上年研发投入','研发人员数量':'研发人数','研发人员数':'研发人数',
'上年研发人员数量':'上年研发人数','上年研发人员数':'上年研发人数',
'年报披露日期':DATE,'披露日期':DATE,'最晚公告日':DATE,'小巨人认定年份':BATCH,
'来源':SRC,'证券名称':NAME}
def text(x):
    return '' if x is None or pd.isna(x) else str(x).strip()
def yearstr(x):return re.sub(r'\.0$','',text(x)).removesuffix('年')
def ticker(x):
    s=re.sub(r'\.0$','',text(x).upper())
    m=re.fullmatch(r'(?:(?:SH|SZ|BJ)\.?)?(\d{1,6})(?:\.(?:SH|SZ|BJ))?',s)
    return m[1].zfill(6) if m else s
def query_code(x):
    s=re.sub(r'\.0$','',text(x).upper())
    return s.zfill(6) if s.isdigit() else s
def exchange_ok(raw,code):
    ex=re.findall(r'SH|SZ|BJ',raw)
    return not ex or (len(ex)==1 and code.startswith({'SH':('6',),'SZ':('0','3'),'BJ':('4','8','9')}[ex[0]]))
def financial(industry):
    val=re.sub(r'\s+','',text(industry))
    return (val.startswith(('金融业','银行业','货币金融服务','资本市场服务','保险业','其他金融业','其它金融业'))
            or val in {'银行','证券','保险','多元金融','金融','J'}
            or bool(re.match(r'^J(?:6[6-9]|金融业)',val)))
def parse_date(x):
    if pd.isna(x):return None
    if isinstance(x,(dt.datetime,dt.date,pd.Timestamp)):return x.date() if isinstance(x,dt.datetime) else x
    s=text(x)
    if not s:return None
    s=re.sub(r'^(\d{8})\.0$',r'\1',s)
    if re.match(r'^\d{5}(\.0)?$',s):return dt.date(1899,12,30)+dt.timedelta(days=int(float(s)))
    s=s.replace('年','-').replace('月','-').replace('日','').replace('/','-').replace('.','-')
    for pat in ['%Y-%m-%d','%Y%m%d']:
        try:return dt.datetime.strptime(s.split(' ')[0].split('T')[0],pat).date()
        except ValueError:pass
    return None
def numeric(x):
    if isinstance(x,(int,float,np.number)):return float(x)
    a=text(x).replace(',','').replace('，','').replace('−','-')
    if a.startswith('(') and a.endswith(')'):a='-'+a[1:-1]
    try:return float(a)
    except (ValueError,OverflowError):return np.nan

def load_file(path,sheet=None):
    path=Path(path)
    if path.suffix.lower() in ('.xlsx','.xlsm'):
        with pd.ExcelFile(path,engine='openpyxl') as book:
            choices=[sheet] if sheet else [n for n in ('年报数据','样本名单') if n in book.sheet_names] or book.sheet_names[:1]
            used=[]
            for n in choices:
                x=book.parse(n,dtype=object,keep_default_na=False)
                x=x.replace(r'^\s*$',np.nan,regex=True).dropna(how='all')
                if len(x):used.append((n,x))
            if len(used)>1:raise ValueError('两个输入页都有记录，请用 --sheet 指明取哪页，避免把整库当作本次样本。')
            if not used:raise ValueError('未找到填写的公司或年报数据。')
            sh,v=used[0]
    elif path.suffix.lower() in ('.csv','.tsv'):
        sh=path.name
        for enc in ('utf-8-sig','gb18030'):
            try:
                v=pd.read_csv(path,dtype=object,keep_default_na=False,encoding=enc,sep='\t' if path.suffix.lower()=='.tsv' else ',')
                break
            except UnicodeDecodeError:
                if enc=='gb18030':raise
    else:raise ValueError('请先将原始文件整理为 .xlsx 或 .csv，保留原件。')
    if any(re.fullmatch(r'.+\.\d+',text(c)) and text(c).rsplit('.',1)[0] in v.columns for c in v):
        raise ValueError('输入表有重复列名，请核对表头。')
    v.columns=[ALIAS.get(text(c).lower(),text(c)) for c in v.columns]
    if not v.columns.is_unique:raise ValueError('发现重复含义的列，请保留一套口径。')
    if ID not in v and NAME not in v:raise ValueError('需提供股票代码或公司名称。')
    if not len(v):raise ValueError('输入表没有记录。')
    v['_行']=[f'输入表第{i+2}行' for i in v.index]
    return v
def source(args):
    year=args.year
    if args.input:
        u=load_file(args.input,args.sheet)
        if any(c in u for c in F) or '研发费用' in u or '营业收入' in u:
            if FY not in u:raise ValueError('请核对年报所属年度并补充“年报年度”列。')
            if year is None:
                years={yearstr(a) for a in u[FY] if yearstr(a)}
                if len(years)!=1:raise ValueError('表中含多个年度或缺年报年度，请用 --year 指定。')
                year=int(next(iter(years)))
            required=[c for c in [ID,*F] if c not in u]
            if required:raise ValueError('缺少必要列，请检查营业总收入和研发投入总额的口径。待补列为'+'、'.join(required))
            if SRC not in u:u[SRC]=''
            u[SRC]=[text(v) or r for v,r in zip(u[SRC],u['_行'])]
            if KEY in u:u=u.drop(columns=[KEY])
            return u,year,'用户年报数据'
    raise ValueError('请填写完整的年报数据。')
def prepare(df,year,cut,undated=False):
    t=df.copy().reset_index(drop=True)
    for c in ALL:
        if c not in t:t[c]=''
    raw_codes=t[ID].map(query_code)
    t[ID]=t[ID].map(ticker)
    t[NAME]=t[NAME].map(text)
    t[ISSUE]=t[ISSUE].map(text)
    for c in F:t[c]=t[c].map(numeric)
    t[KEY]=pd.to_numeric(t[KEY],errors='coerce')
    for c in [SRC,MATCH,*OPT]:t[c]=t[c].map(text)
    raw_dates=t[DATE].map(text)
    t[DATE]=t[DATE].map(parse_date)
    raw_batch=t[BATCH].map(yearstr)
    t[BATCH]=pd.to_numeric(raw_batch,errors='coerce')
    status=[];notes=[]
    for i,z in t.iterrows():
        issue=[];hint=[]
        if z[ISSUE]:issue.append(z[ISSUE])
        elif yearstr(z[FY])!=str(year):issue.append('年报年度不符或缺失')
        else:
            if not exchange_ok(raw_codes[i],z[ID]):
                issue.append('证券代码和交易所不符')
            if not re.fullmatch(r'[0-9]{6}',z[ID]) or z[ID]=='000000':issue.append('请核实A股股票代码')
            if financial(z['行业']):issue.append('金融业不参加排序')
            elif not z['行业']:hint.append('未提供行业，请核实非金融企业身份')
            if pd.isna(z[DATE]):
                if raw_dates[i] or not undated:issue.append('公告日期缺失或无效')
                else:hint.append('披露时间未核，暂排')
            elif z[DATE]>cut:issue.append('超过信息截止日')
            elif z[DATE]<=dt.date(year,12,31):issue.append('公告日早于完整年报披露期')
            if raw_batch[i] and (not np.isfinite(z[BATCH]) or z[BATCH]%1 or not 2019<=z[BATCH]<=cut.year):
                hint.append('认定年份异常，不入小巨人组');t.at[i,BATCH]=np.nan
            miss=[c for c in F if not math.isfinite(z[c])]
            if miss:issue.append('缺少或数值无效：'+'、'.join(miss))
            low=[c for c in F if c!='归母净利润' and z[c]<=0]
            if low:issue.append('不满足正值要求，单独核查：'+'、'.join(low))
            if any(math.isfinite(z[c]) and z[c]%1 for c in ['研发人数','上年研发人数']):issue.append('研发人数应为整数')
            if not z[NAME]:hint.append('缺少公司名称，请按代码核实')
            if not z[SRC] or z[SRC]==z.get('_行'):hint.append('需补充原始披露出处')
        status.append('；'.join(issue));notes.append('；'.join(hint))
    t[ISSUE]=status;t['备注']=notes
    t[DATE]=t[DATE].map(lambda x:x.isoformat() if pd.notna(x) else '')
    good=t.loc[t[ISSUE].eq('')]
    for code,z in good[good.duplicated(ID,keep=False)].groupby(ID):
        if len(z[[NAME,'法人标识',*F,BATCH,DATE]].drop_duplicates())>1:
            t.loc[z.index,ISSUE]='同一股票同年数据冲突，请核实后重排'
        else:t.loc[z.index[1:],ISSUE]='相同记录已去重'
    eligible=t[ISSUE].eq('') & t['法人标识'].ne('')
    multi=t.loc[eligible].groupby('法人标识')[ID].transform('nunique').gt(1)
    t.loc[multi[multi].index,ISSUE]='同一法人对应多只证券，待核查'
    valid_names=t.loc[t[ISSUE].eq('') & t[NAME].ne('')]
    multi_name=valid_names.groupby(NAME)[ID].transform('nunique').gt(1)
    t.loc[multi_name[multi_name].index,ISSUE]='同名多代码，待核查'
    a=t[t[ISSUE].eq('')].copy()
    by=[KEY,ID] if a[KEY].notna().all() else [ID]
    a=a.sort_values(by,kind='stable').reset_index(drop=True)
    for k,c,prev in [('S','营收','上年营收'),('R','研发投入','上年研发投入'),('N','研发人数','上年研发人数')]:
        a[k]=a[c]/a[prev]-1
    a['P']=a['归母净利润']/a['年末总资产']
    a['Q']=(a['研发投入']/a['营收'])/(a['上年研发投入']/a['上年营收'])-1
    a['巨人']=a[BATCH].lt(year) & a[BATCH].ge(2019)
    return a,t

