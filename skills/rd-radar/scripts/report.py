"""在独立文件中列明样本口径、两张名单、复查和计算依据。"""
import datetime,math
from pathlib import Path
import numpy as np
import pandas as pd
import xlsxwriter
from inputs import *
from scoring import IDS
colors=['#E7E7E7']*6
labels={'S':'营收增速','P':'盈利能力','R':'研发投入增速','N':'研发人数增速','Q':'研发强度增速'}
def write_result(path,groups,checks,settings,validation,all_pairs,projects):
    wb=xlsxwriter.Workbook(path,{'strings_to_formulas':False,'strings_to_urls':False,'constant_memory':True})
    wb.set_properties({'title':'研投有数','comments':'投资机构年报筛选与项目回访'})
    def fmt(**kwargs):
        return wb.add_format(dict({'font_name':'宋体','font_size':10,'font_color':'#141414','valign':'vcenter'},**kwargs))
    band=fmt(bg_color=colors[0],font_color='#000000',font_size=13,bold=True,indent=1)
    info=fmt(bg_color='#FFFFFF',font_color='#222222',text_wrap=True,indent=1)
    head=[fmt(bg_color=c,font_color='#000000',align='center',bold=True,text_wrap=True) for c in colors]
    pcts=set(labels.values())|{'每席命中率'}
    amounts=set(F)-{'研发人数','上年研发人数'}|{'次年营收','次年归母净利润','次年研发投入'}
    body={}
    for idx in (0,1):
        for style,pr in [('text',{'text_wrap':True}),('pc',{'num_format':'0.00%;[Red](0.00%);0.00%'}),('amt',{'num_format':'#,##0.00;[Red](#,##0.00);0.00'}),('short',{'align':'center'}),('warn',{'font_color':'#111111','bold':True,'text_wrap':True}),('good',{'font_color':'#111111','bold':True,'text_wrap':True})]:
            body[idx,style]=fmt(bg_color=('#F8F8F8' if idx else '#FFFFFF'),**pr)
    def format_val(v):
        if v is None or (not isinstance(v,str) and pd.isna(v)):return ''
        if isinstance(v,(bool,np.bool_)):return '是' if v else '否'
        if isinstance(v,(float,np.floating)) and not math.isfinite(v):return ''
        if isinstance(v,np.generic):return v.item()
        return v
    def col_width(col):
        if col==ID:return 13
        if col==NAME:return 31
        if col in ('项目名称','回访问题','原定条件','上次进展','最新证据','最新出处','核对意见','原始出处','资金用途','下一步','核验出处','匹配说明','本轮任务'):return 34
        if col in (MATCH,SRC,ISSUE,'备注','注意事项','核查线索','项目证据出处'):return 42
        if col in ['年报依据','风险入选理由','续投排序依据','风险回访问题','续投回访问题','推进续投的条件','复查问题']:return 43
        if col in ['核查结论','后续安排']:return 27
        if col in amounts:return 21
        if col in pcts:return 15
        if col in ['核验公告日','记录日期','证据日期','复核日期','复核日']:return 16
        if col in [DATE,'认定年份','风险处理','续投处理','核验结果']:return 16
        return max(10,min(22,len(col)*2.1+4))
    def add_sheet(title,tab,cap,df,idx,freeze=3):
        sh=wb.add_worksheet(tab);sh.set_tab_color(colors[idx]);sh.hide_gridlines(2)
        sh.set_landscape();sh.fit_to_pages(1,0);sh.repeat_rows(0,2)
        sh.set_footer('&L研投有数&R&P / &N')
        df=df.rename(columns=labels);cols=df.columns.tolist();end=min(len(cols)-1,8)
        sh.merge_range(0,0,0,end,title,band);sh.set_row(0,34)
        sh.merge_range(1,0,1,end,cap,info);sh.set_row(1,42)
        sh.set_row(2,32)
        widths=[col_width(c) for c in cols]
        for j,c in enumerate(cols):
            sh.set_column(j,j,widths[j]);sh.write(2,j,c,head[idx])
        sh.freeze_panes(3,freeze)
        if len(df):sh.autofilter(2,0,len(df)+2,len(cols)-1)
        else:
            sh.merge_range(3,0,3,min(4,end),'本次没有符合该条件的记录。',info);sh.set_row(3,28)
        for i,row in enumerate(df.itertuples(index=False,name=None),3):
            items=[];height=1
            for j,(c,val) in enumerate(zip(cols,row)):
                val=format_val(val)
                sty='pc' if c in pcts else 'amt' if c in amounts else 'text' if widths[j]>21 else 'short'
                if c in ['风险处理','续投处理','取数问题'] and val:sty='good' if val=='优先评估续投' else 'warn'
                if isinstance(val,str) and len(val)>5:
                    height=max(height,math.ceil((len(val)+sum(ord(t)>127 for t in val))/(widths[j]*.91))+val.count('\n'))
                items.append((val,body[i%2,sty]))
            sh.set_row(i,min(160,17*height+7))
            for j,(val,sty) in enumerate(items):sh.write(i,j,val,sty)
    annual,cut,source,ratio,strict,limr,limf,limit,_,review=settings
    sh=wb.add_worksheet('本轮判断');sh.hide_gridlines(2);sh.set_tab_color(colors[0]);sh.set_landscape();sh.fit_to_pages(1,1)
    sh.set_column(0,7,16);sh.set_row(0,39)
    sh.merge_range('A1:H1',f'研投有数　{annual}年度已投企业回访名单汇总'+('（虚拟示例）' if '虚拟' in source else ''),band)
    def strip(i,s):sh.merge_range(i,0,i,7,s,info);sh.set_row(i,33)
    missing=checks[ISSUE].ne('').sum()
    strip(1,f'观察截止日 {cut}　　{source}　　共读取 {len(checks):,} 条，剔除或去重 {missing:,} 条。先看需要回访的企业，再查项目原文。')
    for j,c in enumerate(['排名范围','有效企业','风险名单','其中优先回访','续投候选','另行复查','两份名单重合','续投策略']):sh.write(3,j,c,head[0])
    sh.set_row(3,32)
    for i,(_,_,_,vals) in enumerate(groups,4):
        sh.set_row(i,30)
        for j,val in enumerate(vals):sh.write(i,j,val,body[i%2,'short'])
    k=7
    def tip(h,s,idx):
        nonlocal k
        sh.set_row(k,45);sh.merge_range(k,0,k,1,h,head[idx]);sh.merge_range(k,2,k,7,s,info);k+=1
    tip('风险提示','策略5＋8。先看低盈利与综合排名，再优先联系盈利也处于低位、研发投入和人数同时减少的企业。核对任务、岗位和资金。',1)
    tip('续投候选','全样本用策略8。小巨人合用3与6。续投排名反映同组比较，入选后再查客户验证、复购、订单毛利与回款。',2)
    tip('落选复查','保留只看经营的策略6名单。对本轮换出且减员的企业，查研发人员是否转产、原定任务是否完成。复查不占入选名额。',3)
    tip('样本与名额',f'每项任务分别按有效样本的{ratio:.1%}向下取整。'+('若不足一个名额，保留零个。' if strict else '2家及以上若不足一个名额则取1家，单家公司默认不排名。')+f'指定名额优先。风险 {limr if limr is not None else "按比例"}，续投 {limf if limf is not None else "按比例"}。',4)
    tip('如何读排名','名次越小越优先。＋表示两种策略各自排完名次再等权平均并重排。两项任务独立，小巨人按认定后年度单独排名，与全样本有重叠。',4)
    tip('判断依据','金额以元计，人数以人为单位。盈利能力为归母净利润除以年末总资产。负百分比以红色括号显示。九种策略与公司原始数据见后续工作表。',4)
    tip('核对下一份年报','承压须营收下降、亏损、研发投入减少同时成立。向好须营收增长、盈利、研发投入不减少同时成立。未知保留名额。',4)
    if any(g['备注'].str.contains('披露时间未核').any() for g,*_ in groups):tip('暂排名单','包含未核公告日期的资料，未完成历史时点核验。',1)
    if any(1<len(g)<5 for g,*_ in groups):tip('小样本','不足五家的组仅供逐家比较，排名容易受到单家企业变化影响。',1)
    if any(len(g)==1 for g,*_ in groups):tip('单家诊断','只有一家有效企业的组不评分、不强行入选。结合数据核验页和项目披露单独分析。',1)
    if not any(len(g) for g,*_ in groups):tip('未形成有效名单','请查看数据核验页，核对缺失、认定时点、筛选范围与报告期。',1)
    from followup import schedule
    booked=schedule(groups,limit)
    if len(groups)==1:
        tip('回访安排',f'风险与续投两表按企业合并，同一企业只约一次。安排 {len(booked)} 家。'+('上限为 '+str(limit)+' 家，超出部分仍列在各自名单。' if limit is not None else '落选复查先查资料，不占本轮名额。'),3)
    tip('项目跟踪',f'核对截至 {review} 的项目进展。新证据单独列示，保留原筛选结果。先核对产品和用途，再判断是否重启考察。',3)
    allg=pd.concat([x[0] for x in groups],ignore_index=True)
    idc=['样本',ID,NAME];metrics=['S','P','N','R','Q']
    tail=['注意事项',*metrics,'核查线索','项目证据出处','核查结论','后续安排',SRC]
    risk=allg.loc[allg['入选风险']].sort_values(['样本','优先回访','风险名次'],ascending=[True,False,True])
    follow=allg.loc[allg['入选续投']].sort_values(['样本','续投名次'])
    check=allg.loc[allg['落选复查']].sort_values(['样本','经营名次'])
    add_sheet('本轮回访安排','回访安排','先约低盈利且经费和人数双降的企业，其余按风险与续投两表交替选取。重合企业先核风险。不同组分别计算，不合计。',booked,1)
    add_sheet('风险提示与回访次序','风险提示','优先回访排在前面。两项风险排名均从低到高，属于相对排位。先弄清研发任务已完成还是遇到困难。',risk[idc+['风险处理','风险名次','风险入选理由','年报依据','风险回访问题','风险名单变化','入选续投']+tail],1)
    add_sheet('值得进一步评估续投的企业','续投候选','先查项目对应的人员与资金。若同时入选风险名单，先核风险。金额和人数均增加也要核对真实项目。',follow[idc+['续投处理','续投名次','续投排序依据','年报依据','续投回访问题','推进续投的条件','经营名单变化','入选风险']+tail],2)
    add_sheet('因调整排序落选的减员企业','落选复查','只看经营时入选，加入人员信息后落选，且当年研发人数减少。先查上期项目记录，主名单名额保持不变。',check[idc+['经营名次','续投名次','年报依据','复查问题','入选风险']+tail],3)
    add_sheet('项目进展与重新考察条件','项目跟踪',f'核对至 {review}。续投末位用于比较筛选，预约末位用于调整实际回访。新证据不改变原名单。',projects,3)
    off=allg.loc[~allg['入选风险'] & ((allg.S<0)|(allg['归母净利润']<0)|(allg.R<0)|(allg.N<0))].sort_values(['样本','风险名次'])
    add_sheet('名单之外仍要留意的变化','其他提示','未入风险名单但出现亏损、营收下降、研发经费或人数减少。单项变化仅供核查。零投入、零人员另见数据核验。',off[idc+['风险名次','注意事项','年报依据','风险回访问题','入选续投',SRC]],3)
    add_sheet('全部有效企业的当年判断','样本排名','两份名单均保留对照排名。入选依据是同一组当年的指标，行业、企业规模和披露口径差异请结合原文核查。',allg[idc+['入选风险','优先回访','风险名次','入选续投','续投名次','落选复查','经营名次','经营名单变化',*metrics,'注意事项',DATE,BATCH,KEY]],4)
    add_sheet('原始数据及未能纳入排序的原因','数据核验','先查看取数问题列。零投入、零人员、亏损或缺失的含义不同。亏损可参与排序，口径冲突和缺失值应回查原文。',checks[[ID,NAME,FY,ISSUE,'备注',MATCH,DATE,BATCH,*F,KEY,SRC,*OPT]],5,2)
    for j,tab in enumerate(['风险排序','续投排序'],1):
        frames=[]
        for g,r,f,o in groups:
            ranks=r if j==1 else f
            columns=list(ranks) if all_pairs else IDS+(['5+8'] if j==1 else ['3+6'])
            frames.append(pd.concat([g[idc],ranks[columns]],axis=1))
        add_sheet('逐项对照　'+tab,tab,'1 强度　2 经费　3 人数　4 经费和人数　5 盈利　6 营收和盈利　7 经营加经费　8 经营加人数　9 经营加经费和人数。所有增速均为同比。',pd.concat(frames,ignore_index=True),4)
    if len(allg) and any(len(g)==1 for g,*_ in groups):
        one=pd.concat([g for g,*_ in groups if len(g)==1])
        add_sheet('单家企业的年报变化','单家诊断','未作相对排名。先对照两年变化，再查同一产品的客户验证记录与下一笔资金用途。',one[idc+['年报依据','注意事项','风险回访问题','续投回访问题','推进续投的条件',*metrics,SRC]],3)
    if validation is not None:
        summ,detail,check_date=validation
        hdr=f'{annual+1}年报，核验至 {check_date}。按两份原名单分别核对，未按预约总上限缩减。'
        add_sheet('用下一份年报检验45种办法','策略核验',hdr+'排查对照5，续投对照6。反向指符合另一目标，未知不补位。',summ,5,3)
        add_sheet('下一年度的实际表现','次年逐户核对',hdr+'仅按代码匹配时须核实法人。冲突及超期记资料不足。',detail,5)
    wb.close()

