"""年度筛选。核心计算和数据读取均在本机，不发起网络请求。"""
from pathlib import Path
import os,sys,datetime as dt,tempfile,argparse
from inputs import source,prepare,load_file
from scoring import run_groups,validate_next
from report import write_result
def get_args():
    p=argparse.ArgumentParser(description='研投有数 | 科技投资机构的年报筛选与项目跟踪')
    p.add_argument('--input',required=True,type=Path,help='年报数据表')
    p.add_argument('--sheet',help='输入工作表')
    p.add_argument('--year',type=int,help='判断年报的所属年度')
    p.add_argument('--as-of',type=dt.date.fromisoformat,help='判断截止日，默认年报所属年度次年6月末或今天，取较早日期')
    p.add_argument('--group',choices=['all','giant','both','auto'],default='auto')
    p.add_argument('--ratio',type=float,default=.20)
    p.add_argument('--risk-limit',type=int)
    p.add_argument('--follow-limit',type=int)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--strict',dest='strict',action='store_true',help='按比例向下取整（默认）')
    mode.add_argument('--min-one',dest='strict',action='store_false',help='2家及以上的组，每项至少取1家，指定名额优先')
    p.set_defaults(strict=True)
    p.add_argument('--total-limit',type=int,help='将两张已选名单合成去重预约表，限制总回访家数')
    p.add_argument('--projects',type=Path,help='独立项目跟踪表')
    p.add_argument('--review-as-of',type=dt.date.fromisoformat,help='项目进度核对日，默认与筛选截止日一致')
    p.add_argument('--trust-undated',action='store_true',help='仅在明确允许时对缺日期样本暂排')
    p.add_argument('--all-pairs',action='store_true',help='输出两个方向所有45种排名')
    p.add_argument('--verify',type=Path,help='核验年报文件，在排名锁定后读取')
    p.add_argument('--verify-as-of',type=dt.date.fromisoformat)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if not (0<a.ratio<=1) or any(i is not None and i<0 for i in (a.risk_limit,a.follow_limit)):
        p.error('比例取0至1之间的正数，人数上限为非负整数。')
    if a.output.suffix.lower()!='.xlsx':p.error('输出文件应使用.xlsx后缀。')
    if a.output.exists():p.error('输出已存在，请为本次运行另取文件名。')
    if a.total_limit is not None and a.total_limit<0:p.error('总回访上限至少为0。')
    if a.verify_as_of and not a.verify:p.error('请提供次年数据表 --verify。')
    if a.review_as_of and not a.projects:p.error('请提供项目表 --projects。')
    if a.verify and a.trust_undated:p.error('历史核验必须有已核实的披露日期。')
    return a
def screen(a):
    raw,year,src=source(a)
    today=dt.date.today()
    if not 1900<year<today.year:raise ValueError('请核对完整年度的年报所属年份。')
    cut=a.as_of or min(today,dt.date(year+1,6,30))
    if not dt.date(year,12,31)<cut<=today:raise ValueError('截止日须在当年年末之后且不晚于今日。')
    pool,checks=prepare(raw,year,cut,a.trust_undated)
    groups=run_groups(pool,a)
    if a.total_limit is not None and len(groups)!=1:
        raise ValueError('总回访名额只适用于一个比较组，请明确使用 --group all 或 --group giant。')
    verified=None
    if a.verify:
        check_date=a.verify_as_of or today
        if not dt.date(year+1,12,31)<check_date<=today or check_date<=cut or cut>=dt.date(year+2,1,1):raise ValueError('请核实判断和验证时点，先用当期数据，再验证次年。')
        verified=(*validate_next(groups,load_file(a.verify),year,check_date),check_date)
    review=a.review_as_of or cut
    if not cut<=review<=today:raise ValueError('项目核对日应在筛选日及其后，且不晚于今天。')
    demo=Path(__file__).resolve().parents[1]/'assets'/'虚拟示例.xlsx'
    if (demo.is_file() and a.input.stat().st_size==demo.stat().st_size and a.input.read_bytes()==demo.read_bytes()) or raw['资料来源'].astype(str).str.startswith('虚拟').all():
        src='虚拟示例，仅供试用'
    settings=(year,cut,src,a.ratio,a.strict,a.risk_limit,a.follow_limit,a.total_limit,a.projects,review)
    return groups,checks,settings,verified
def main():
    args=get_args()
    groups,checks,settings,verified=screen(args)
    from followup import project_log
    projects=project_log(groups,checks,settings)
    output=args.output.resolve()
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        temp=Path(td)/'screen.xlsx'
        write_result(temp,groups,checks,settings,verified,args.all_pairs,projects)
        if output.exists():raise FileExistsError('输出已存在，请另取文件名。')
        temp.rename(output)
    for g,_,_,o in groups:
        print(f"{o[0]}  有效{o[1]}  风险{o[2]}（优先{o[3]}）  续投{o[4]}（策略{o[7]}）  复查{o[5]}  重合{o[6]}")

    print('核验页中剔除或去重',int(checks['取数问题'].ne('').sum()),'条')
    print('工作簿已生成。')
if __name__=='__main__':
    try:main()
    except (ValueError,FileNotFoundError,PermissionError,FileExistsError) as err:
        sys.exit(f'需核实：{err}')

