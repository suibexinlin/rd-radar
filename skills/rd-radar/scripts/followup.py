"""席位控制与项目证据登记。独立于财务排序与次年核验。"""
from collections import deque
from pathlib import Path
import pandas as pd
from inputs import ID, NAME, FY, ISSUE, text, ticker, yearstr, load_file, parse_date


def schedule(groups, limit):
    """先约优先排查企业，其余在两张名单间交替取人，重合只占一个预约。"""
    result = []
    for group, _, _, overview in groups:
        risk = group[group['入选风险']].sort_values('风险名次')
        follow = group[group['入选续投']].sort_values('续投名次')
        first = list(risk.index[risk['优先回访']])
        r = deque(risk.index[~risk['优先回访']])
        f = deque(follow.index)
        seen = set(first)
        order = list(first)
        while r or f:
            for queue in (r, f):
                while queue and queue[0] in seen:
                    queue.popleft()
                if queue:
                    idx = queue.popleft()
                    seen.add(idx)
                    order.append(idx)
        for seq, i in enumerate(order[:limit], 1):
            v = group.loc[i]
            tasks, questions = [], []
            if v['入选风险']:
                tasks.append('优先排查' if v['优先回访'] else '排查风险')
                questions.append(v['风险回访问题'])
            if v['入选续投']:
                tasks.append('考察续投')
                questions.append(v['续投回访问题'])
            if v['落选复查']:
                tasks.append('兼查减员原因')
                questions.append(v['复查问题'])
            result.append([overview[0],seq,v[ID],v[NAME],'、'.join(tasks),v['年报依据'],
                           '\n'.join(questions),'','','',''])
    return pd.DataFrame(result,columns='样本 顺序 股票代码 公司名称 本轮任务 年报依据 回访问题 负责人 复核日期 核查结论 后续安排'.split())


PROJECT_COLS = '股票代码 年报年度 项目名称 记录日期 上次进展 原定条件 原始出处 证据日期 最新证据 最新出处 同一产品 条件达成 资金用途 负责人 复核日期'.split()
LOG_COLS = '样本 股票代码 公司名称 项目名称 本轮任务 原定条件 上次进展 记录日期 原始出处 证据日期 最新证据 最新出处 同一产品 条件达成 核对意见 资金用途 续投末位代码 负责人 复核日期 下一步'.split()


def project_log(groups, checks, settings):
    """读入当时的跟踪记录。匹配及条件达成为人工核验值，不推测产品进度。"""
    year, cut, *_, path, review = settings
    current = checks[checks[FY].map(yearstr)==str(year)]
    codes = set(current[ID])
    records = []
    if path:
        frame = load_file(Path(path))
        need = set(PROJECT_COLS[:7]) - set(frame)
        if need:
            raise ValueError('项目跟踪表缺少'+'、'.join(sorted(need)))
        for _, row in frame.iterrows():
            p = {k:text(row.get(k,'')) for k in PROJECT_COLS}
            p[ID] = ticker(p[ID])
            p[FY] = yearstr(p[FY])
            loc = row['_行']
            if p[ID] not in codes or p[FY] != str(year):
                raise ValueError(loc+'的项目不在本轮企业或年报年度内。')
            start = parse_date(row['记录日期'])
            if not start or start>cut or not all(p[c] for c in PROJECT_COLS[2:7]):
                raise ValueError(loc+'请填写截止日及以前留存的项目、日期、进展、条件和出处。')
            p['记录日期']=start.isoformat()
            later = parse_date(row.get('证据日期'))
            if any(p[k] for k in PROJECT_COLS[7:12]) and (not later or later<=start):
                raise ValueError(loc+'新增证据需注明晚于原记录的日期。')
            if later and later>review:
                for k in PROJECT_COLS[7:13]:
                    p[k]=''
                p['意见']='证据日期晚于核对日，保留原判断'
            elif not later:
                p['意见']='等待原定证据'
            elif not p['最新证据'] or not p['最新出处']:
                p['意见']='待补原文及出处'
            elif p['同一产品']!='是':
                p['意见']='先核对产品型号和用途'
            elif p['条件达成']=='是':
                p['意见']='已达到原定复核条件'
            elif p['条件达成']=='否':
                p['意见']='继续跟踪，尚未达到原定条件'
            else:
                p['意见']='请核实证据是否满足原定条件'
            if later and later<=review:
                p['证据日期']=later.isoformat()
            records.append(p)
    logged={p[ID] for p in records}
    for _, v in current.iterrows():
        if v[ID] not in logged and text(v['核查线索']) and not text(v[ISSUE]):
            p=dict.fromkeys(PROJECT_COLS,'')
            p.update({ID:v[ID],'项目名称':'待核实','上次进展':text(v['核查线索']),
                      '原始出处':text(v['项目证据出处']),'意见':'补记同一产品的复核条件'})
            records.append(p)
    output=[]
    for p in records:
        found=False
        for frame, _, _, overview in groups:
            sub=frame[frame[ID]==p[ID]]
            if sub.empty:
                continue
            found=True
            v=sub.iloc[0]
            last=frame.loc[frame['续投名次']==overview[4], ID]
            enrolled=v['入选续投']
            tags=[tag for col,tag in [('入选风险','风险'),('入选续投','续投'),('落选复查','复查')] if v[col]]
            step='记录下一次验证时间及所需资料'
            output.append([overview[0],p[ID],v[NAME],p['项目名称'],'、'.join(tags) or '未入选',
                           *[p[k] for k in ['原定条件','上次进展','记录日期','原始出处','证据日期','最新证据','最新出处','同一产品','条件达成']],
                           p['意见'],p['资金用途'],last.iloc[0] if len(last) and not enrolled else '',
                           p['负责人'],p['复核日期'],step])
        if not found:
            output.append(['未进入本组',p[ID],'',p['项目名称'],'单独核查',
                           *[p[k] for k in ['原定条件','上次进展','记录日期','原始出处','证据日期','最新证据','最新出处','同一产品','条件达成']],
                           p['意见'],p['资金用途'],'',p['负责人'],p['复核日期'],'先核实入组条件及年报原值'])
    report=pd.DataFrame(output,columns=LOG_COLS)
    report.insert(report.columns.get_loc('负责人'),'预约末位代码','')
    report.insert(report.columns.get_loc('负责人'),'已约访','')
    bookings=schedule(groups,settings[-3] if len(settings)>4 else None)
    for idx, p in report.iterrows():
        chosen=bookings[bookings['样本']==p['样本']]
        if p['样本']=='未进入本组':
            continue
        booked=p[ID] in set(chosen[ID])
        report.at[idx,'已约访']='是' if booked else '否'
        if not booked and len(chosen):
            report.at[idx,'预约末位代码']=chosen[ID].iloc[-1]
        if p['核对意见']!='已达到原定复核条件':
            continue
        if booked:
            step='在本次回访中加查项目进度与资金用途'
        elif len(chosen):
            step='若本轮已满，与预约末位企业比较。优先排险事项须先落实'
        else:
            step='提交项目复核，单独确定回访安排'
        if '风险' in p['本轮任务']:
            step='先核实风险。'+step
        report.at[idx,'下一步']=step
    return report
