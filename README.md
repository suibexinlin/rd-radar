# 研投有数 · R&D Radar

[![最新版本](https://img.shields.io/github/v/release/suibexinlin/rd-radar?style=flat&label=%E6%9C%80%E6%96%B0%E7%89%88%E6%9C%AC&color=3a5375)](https://github.com/suibexinlin/rd-radar/releases/latest)
[![收藏](https://img.shields.io/github/stars/suibexinlin/rd-radar?style=flat&label=%E6%94%B6%E8%97%8F&color=3a5375)](https://github.com/suibexinlin/rd-radar/stargazers)
[![Skill 下载](https://img.shields.io/github/downloads/suibexinlin/rd-radar/rd-radar-skill.zip?style=flat&label=Skill%20%E4%B8%8B%E8%BD%BD&color=227465&displayAssetName=false)](https://github.com/suibexinlin/rd-radar/releases)
[![完整项目下载](https://img.shields.io/github/downloads/suibexinlin/rd-radar/rd-radar-project.zip?style=flat&label=%E5%AE%8C%E6%95%B4%E9%A1%B9%E7%9B%AE%E4%B8%8B%E8%BD%BD&color=227465&displayAssetName=false)](https://github.com/suibexinlin/rd-radar/releases)
[![Excel 示例下载](https://img.shields.io/github/downloads/suibexinlin/rd-radar/rd-radar-example.xlsx?style=flat&label=Excel%20%E7%A4%BA%E4%BE%8B%E4%B8%8B%E8%BD%BD&color=227465&displayAssetName=false)](https://github.com/suibexinlin/rd-radar/releases)

**年报披露后，先回访哪几家企业？哪些企业虽然落选，还值得继续跟踪？**

研投有数是一款面向科技投资机构的投后管理 Skill。给它一组已投企业的年报数据和回访名额，就能得到一份 Excel 工作簿，列明先联系谁、为什么、回访时问什么，以及何时重新考察落选项目。

适用范围为已有连续两年可比年报的中国非金融 A 股上市公司。可在 Codex 中使用，也可以独立运行本地程序。

[先看 Excel 复盘示例](https://github.com/suibexinlin/rd-radar/releases/latest/download/rd-radar-example.xlsx) · [下载完整项目](https://github.com/suibexinlin/rd-radar/releases/latest/download/rd-radar-project.zip) · [下载独立 Skill 安装包](https://github.com/suibexinlin/rd-radar/releases/latest/download/rd-radar-skill.zip)

[年报数据模板](skills/rd-radar/assets/年报数据模板.xlsx) · [项目跟踪模板](skills/rd-radar/assets/项目跟踪模板.csv) · [九种策略](skills/rd-radar/references/method.md) · [反馈使用体验](https://github.com/suibexinlin/rd-radar/issues/new?template=feedback.yml)

下载次数按 GitHub 正式发布的三个附件分别累计。重复下载会重复计数，旧链接和 GitHub 自动生成的源码压缩包不在统计范围内。

## 一家经营排名第一的企业，为什么落选了？

在随附的十五家虚拟企业中，示例企业15的营收增长了38%，但研发人数从30人减至19人。按营收增速和盈利能力筛选，它排第一。加看研发人数变化后，它排第四，刚好落在三个续投考察名额之外。

如果团队解散，原定研发任务可能无法完成。如果人员是在产品验证完成后转去生产，同样的减员却有另一种含义。投资经理需要核实的是，谁在继续改进产品，客户是否已经验收。

示例把这家企业放入**落选复查**。次年，同一型号的传感器完成低温复验并按首笔订单交付，满足了原来写下的复查条件。此时值得再次约谈，核对复购、回款和下一笔资金的用途。示例中的另一家公司只有不同型号通过验证，原项目继续跟踪。

## 三份名单，三种用法

| 工作表 | 怎样筛选 | 先核实什么 |
|---|---|---|
| 风险提示 | 对盈利能力、三项综合表现分别从低到高排名，平均名次后重排。优先核查其中盈利较弱、经费和人数同时减少的企业 | 任务是否延期，关键岗位有无接替，资金能否支持下一次试验 |
| 续投候选 | 全组合对营收增速、盈利能力、研发人数增速的名次等权平均。专精特新“小巨人”组将研发人数增速与经营表现分别排名，再平均名次 | 团队变化对应哪个项目，有无客户验证、实际交付和回款 |
| 落选复查 | 保留按经营表现入围、加看人员后落选且研发减员的企业 | 是转产、岗位调整还是研发受阻，什么证据值得重启考察 |

每项任务默认取当年有效企业的20%，不足一家向下取整。两组名单有重叠时分别阅读。一个组合有固定的回访家数上限时，使用“回访安排”表，重复企业只预约一次。项目跟踪独立于排名，连续落选企业的项目也可登记。

## 安装

首次使用建议下载上方的完整项目，完整解压。使用 Python 3.12，在含 README.md 的目录下运行。请在机构允许的独立 Python 环境中安装依赖，并让 Codex 使用同一环境。

~~~bash
python -m pip install -r skills/rd-radar/requirements.txt
python install.py
~~~

安装程序只复制本技能所需文件，默认放入 `~/.codex/skills/rd-radar`，设置过 `CODEX_HOME` 时使用其下的 skills 目录。保留同名旧版本。打开新对话，输入 `$rd-radar`。未显示时重新启动 Codex。

熟悉 Codex 的用户也可以下载独立 Skill 安装包，将其中的 rd-radar 文件夹放入自己的技能目录，并按包内 requirements.txt 安装依赖。完整项目另含安装程序、测试和示例输出。

## 第一次试用

> $rd-radar 请用自带的15家虚拟企业做演示。只比较全组合，今年最多回访4家。用2023年报安排回访，再用2024年报和项目记录核对至2025年6月底。哪些企业值得重新考察？请给我Excel。

按上述条件，先回访示例企业01、02、03、14。示例企业15单列复查。两项筛选各有三个名额，实际预约限四家，核验时保留两张原名单。

不使用 Codex 也能运行。下列命令会在 outputs 目录生成虚拟样例的完整结果，分别展示全组合与认定组，不设预约总上限。

~~~bash
python demo.py
~~~

## 换成机构自己的数据

1. 复制[输入模板](skills/rd-radar/assets/年报数据模板.xlsx)到机构的工作目录。金额统一到元，人数按人。营业总收入、研发投入总额和研发人数填本年与上年两期。另填归母净利润、年末总资产和实际公告日。详见[字段说明](skills/rd-radar/references/inputs.md)。
2. 提供已核实的年报数据。使用 Codex 时还可以提供年报原文，由助手先摘录、标注出处并核对。独立脚本接受结构化表格。
3. 先看“数据核验”中的缺报、异常与口径冲突，再看“回访安排”和三张名单。对重点项目预先写下重新考察条件。参见[回访提纲](skills/rd-radar/references/follow-up.md)。
4. 下一年度沿用原始表、原名额、原截止日，再给出次年年报。核对入选和未入选企业。承压要求营收下降、亏损、研发投入减少同时成立。向好要求营收增长、盈利且研发投入未减同时成立。资料不足单列。

例如，全组合最多预约四家，保留所有策略名次。把文件路径和年度换成实际值。

~~~bash
python skills/rd-radar/scripts/screen.py --input "../年报数据.xlsx" --year 2025 --as-of 2026-06-30 --group all --total-limit 4 --all-pairs --output "../回访安排.xlsx"
~~~

只在已核实认定经历的企业中排名用 `--group giant`。同时展示两组用 `--group both`，此时不设跨组合计上限。其他选项见 [Skill 操作说明](skills/rd-radar/SKILL.md)。测试命令为 `python -B -m unittest discover -s tests -v`。

## 研究依据与使用范围

本工具依据机构投资者投后决策的历史年报模拟研究设计。九种单项策略与36种两两组合比较的是相同名额下能找到多少家符合次年经营和研发条件的企业。预约顺序和项目登记是实务安排。相对名次不能解释为单家公司的投资收益或违约概率。续投评估还需要核实项目、资金安排与估值。

计算脚本在本地读写，不联网，不需要金融数据库密钥。使用大模型时，文件处理范围取决于所选服务与机构设置。请把真实持仓、访谈资料及输出保存在仓库之外。示例全部虚构，原始研究数据和商业资料未随附。

## 试用反馈

如果这份名单交给您，您会先联系哪家企业？哪一条核查建议会改变您的判断？欢迎[以虚拟示例为例提出建议](https://github.com/suibexinlin/rd-radar/issues/new?template=feedback.yml)。留言公开可见，请勿上传真实持仓、客户资料或内部文件。
