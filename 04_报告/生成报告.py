# -*- coding: utf-8 -*-
"""生成大作业报告 DOCX - 202364086 杜维林 - 题目A"""
import os, json, csv
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VIZ = os.path.join(ROOT, "02_分析", "中间结果", "viz_data.json")
d = json.load(open(VIZ, encoding="utf-8"))

def rd(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

rules = rd(os.path.join(ROOT, "02_分析", "质量规则清单.csv"))
score = rd(os.path.join(ROOT, "02_分析", "中间结果", "质量分模型.csv"))
sens = rd(os.path.join(ROOT, "02_分析", "中间结果", "权重敏感性分析.csv"))
diff = rd(os.path.join(ROOT, "02_分析", "中间结果", "v1v2差异表.csv"))
chmap = rd(os.path.join(ROOT, "02_分析", "中间结果", "渠道映射前后对比.csv"))
dict_rows = rd(os.path.join(ROOT, "02_分析", "数据字典.csv"))
ledger = rd(os.path.join(ROOT, "06_过程", "手算稿", "人工问题台账_40行.csv"))

doc = Document()
# 页面
sec = doc.sections[0]
sec.top_margin = Cm(2.5); sec.bottom_margin = Cm(2.5)
sec.left_margin = Cm(2.8); sec.right_margin = Cm(2.6)

# 样式
st = doc.styles["Normal"]
st.font.name = "宋体"; st._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
st.font.size = Pt(12)  # 小四

def set_cn(run, font="宋体", size=12, bold=False, color=None):
    run.font.name = font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)

def para(text, size=12, bold=False, align=None, font="宋体", indent=0, space=6, color=None):
    p = doc.add_paragraph()
    if align is not None: p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = 1.3
    pf.space_after = Pt(space*0.7)
    if indent: pf.first_line_indent = Pt(indent)
    r = p.add_run(text)
    set_cn(r, font, size, bold, color)
    return p

def h1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(5)
    r = p.add_run(text); set_cn(r, "黑体", 16, True, (31, 78, 121))
    return p

def h2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(7); p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text); set_cn(r, "黑体", 14, True, (46, 111, 183))
    return p

def add_table(headers, rows, widths=None, fontsize=9):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(str(h)); set_cn(r, "黑体", fontsize, True)
        shade = OxmlElement("w:shd"); shade.set(qn("w:fill"), "DCE6F1")
        hdr[i]._tc.get_or_add_tcPr().append(shade)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            r = p.add_run(str(v)); set_cn(r, "宋体", fontsize)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t

def caption(text):
    para(text, 10, False, WD_ALIGN_PARAGRAPH.CENTER, "楷体", space=10)

def img(path, width=15):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(); r.add_picture(path, width=Cm(width))

# ==================== 封面（与课程模板一致）====================
# 校徽：大连财经学院 logo，10.16cm × 2.15cm，居中
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(6)
r = p.add_run(); r.add_picture(os.path.join(HERE, "校徽_大连财经学院.jpeg"), width=Cm(10.16))
# 学年学期
para("2026— 2027学年（1）学期", 14, False, WD_ALIGN_PARAGRAPH.CENTER, "黑体", space=22)
# 大作业名称
para("大作业名称：题目A、题目B（二选一）", 15, True, WD_ALIGN_PARAGRAPH.CENTER, "黑体", space=40)
# 信息行：与模板一致，黑体14，首行缩进8字符（约112pt）
for line in ["姓    名：杜维林", "年    级：23级", "专业班级：23级大数据（数据管理方向）班",
             "学    号：202364086", "指导教师：____________"]:
    p = para(line, 14, False, None, "黑体", space=14)
    p.paragraph_format.first_line_indent = Pt(112)
doc.add_page_break()

# ==================== 评分表 ====================
h1("评分表")
add_table(["评分标准", "各项标准满分", "学生得分", "总分"],
          [["数据/文档预处理", "15", "", ""], ["规则/口径设计", "15", "", ""],
           ["应用实现与调优", "25", "", ""], ["评测与分析", "20", "", ""],
           ["报告结构与表达", "15", "", ""], ["创新性与业务价值", "10", "", ""],
           ["备注", "如有大段抄袭或雷同文章均为不合格", "", ""]],
          widths=[4, 5, 3, 3])
para("注：本表与《评分标准》文档一致；具体细则见评分标准。", 10, False, None, "楷体")

# ==================== 一、总体介绍 ====================
h1("一、总体介绍")
h2("（一）本次项目背景及目的")
para("云栖生活用品有限公司是一家总部位于杭州的区域性零售企业，经营家用电器、厨房用品、个护清洁等八类商品，销售渠道包括线下门店、自营商城、小程序与第三方电商。客户数据由 CRM 维护、商品数据由商品中心维护、订单数据由交易系统产生，三个系统由不同供应商在不同年份建设，字段命名、日期格式、渠道取值与必填约束均不统一。运营助理每月用 Excel 手工拼接报表，“对数”一旦不一致就要来回确认两天，新同事只能“问老人”。", indent=24)
para("受总经理办公室委托，本人以数据治理专员身份，在不登录源系统、不修改原始导出文件、不采购商业平台的约束下，基于三张只读导出表开展一次轻量级数据资产盘点与质量评估。目标有三：一是说清公司有哪些表、多少字段、如何关联；二是判断现有数据能否支撑经营分析、质量问题主要在哪里；三是留下可每月复用的离线巡检工具与可排序的整改清单，为后续 BI 建设打底。", indent=24)
para("本次范围限定为 products.csv（400 行）、customers.csv（2,500 行）、orders.csv（25,997 行）三张表，以及第三步发放的退款表与渠道映射。不在范围内的事项包括：接入真实企业系统、权限管理与实时调度、外部数据补录与个人信息识别。巡检基准日统一为 2026-12-01，抽样随机种子为 20261015，教师可用同一命令复核抽样清单。", indent=24)

h2("（二）数据介绍")
add_table(["表名", "行数", "粒度", "来源系统", "说明"],
          [["products", "400", "一行一个 SKU", "商品中心", "8 个字段，主键 product_id"],
           ["customers", "2,500", "一行一个客户", "CRM", "9 个字段，主键 customer_id"],
           ["orders", "25,997", "一行一个订单行", "交易系统", "14 个字段，一单可多行"],
           ["refunds（v2）", "200", "一行一笔退款", "交易系统", "6 个字段，第三步新增"],
           ["customers_v2（v2）", "2,500", "一行一个客户", "CRM", "新增黑名单与偏好渠道"]],
          widths=[3.2, 2, 3, 2.6, 5])
para("订单表主要字段：order_id（订单号）、line_no（行号）、order_date（下单日期）、customer_id（客户编号）、product_id（商品编号）、quantity（数量）、unit_price（成交单价）、discount_rate（折扣率）、pay_amount（实付金额）、cost_amount（成本金额）、channel（渠道）、store_id（门店）、order_status（状态）、created_at（创建时间）。全部数据为模拟脱敏数据，不含真实个人信息。", indent=24)

h2("（三）技术说明")
para("核心平台为 WorkBuddy（代码生成、批量文件处理、文档生成），配合 Python 3.13 与 pandas 3.0.6、matplotlib 3.11.2；同时提供单文件 HTML 资产目录，双击即可离线打开。文中 Python 及第三方库仅作示例，非强制要求；评分以成果正确、可复现、过程留痕为准。所有脚本使用相对路径、带姓名学号注释、只读原始数据、清洗结果另存。", indent=24)
img(os.path.join(HERE, "代码截图", "代码截图1_引擎头部.png"), 12)
caption("代码截图1  核心巡检引擎文件头，含学号 202364086、姓名杜维林、基准日与抽样种子等个性化标识；脚本只读原始数据、清洗结果另存。")

# ==================== 二、数据分析 ====================
h1("二、数据分析")
h2("（一）数据观察")
para("1. 环境准备与读取方案。以 utf-8-sig 编码、dtype=str、keep_default_na=False 读取三个 CSV，确保日期保持文本、空单元格保持空串而不被自动填 0。同一环境重跑两次，行数分别为 400／2,500／25,997，列名无乱码，与数据说明一致。", indent=24)
para("2. 粒度与候选主键。products 一行一个 SKU，product_id 在 400 行中唯一（0 重复）；customers 一行一个客户，customer_id 在 2,500 行中唯一（0 重复）；orders 一行一个订单行，order_id 存在 6,435 个多行组，故 order_id 不是主键，order_id+line_no 才是候选行主键，但实测存在 250 条重复（占比 0.962%）。表间关联假设为 orders.customer_id→customers.customer_id、orders.product_id→products.product_id，均由抽样数据支持，详见下节参照完整性核验。", indent=24)
para("3. 人工基准。按 orders.sample(n=40, random_state=20261015) 抽取 40 行，逐行逐列判断空值、重复、孤儿外键、格式不一致、金额异常、时间倒挂六类问题，形成人工问题台账（见 06_过程/手算稿/人工问题台账_40行.csv）。样本共命中 9 处问题；重复行与时间倒挂在 40 行样本中未命中，已按规则在全表另定位至少 1 个实例并计入台账（见 样本未命中补定位.csv）。", indent=24)

h2("（二）数据清洗")
para("1. 重复处理。重复判定规则为 order_id+line_no 完全相同且保留首条。订单表中 6,435 个 order_id 有多行，属正常多行订单，不计为重复；真正重复为 250 条完全相同的行主键组合。处理后行数由 25,997 降至 25,747，涉及金额需按订单维度重算，不以“去掉重复”一句话替代判定依据。", indent=24)
para("2. 空值处理。customer_id 缺失 1,020 条（3.92%）：因业务方声明客户编号可能为空且不影响分析，保留并标“待确认”，不填 0。cost_amount 缺失 1,327 条（5.10%）：业务方称“都有不会空”，与数据不符，保留空值并在字典中标注，不用 0 填补，以免低估成本、高估毛利。store_id 缺失 18,153 条（69.83%）：线上订单为空属业务正常，保留空值。customers 中 email 缺失率 28.64%、phone 4.56%、city 2.44%，均按字段语义保留，不统一当 0。", indent=24)
para("3. 异常值与格式统一。order_date 实际存在 5 种格式：YYYY-MM-DD（25,205）、YYYY/M/D（345）、YYYY.M.D（249）、YYYY年M月D日（115）、D/M/YYYY（83），共 792 条非标准格式，解析时按 D/M/YYYY 特殊处理日/月顺序。渠道实际 7 种写法：线上 10,351、线下 7,404、小程序 5,427、电商 1,228、线上商城 809、OFFLINE 264、“小程序 ”（带尾空格）514，与业务方“就三种”的说法明显不符。金额勾稽按 pay_amount 与 unit_price×quantity×(1−discount_rate) 比对，容差 0.02 元，395 条差异可定位到订单号与行号。", indent=24)

h2("（三）数据分析")
para("设计 12 条 v1 质量规则，覆盖完整性、唯一性、有效性、一致性、参照完整性与及时性六个维度，规则之间各自独立计数。机器巡检与人工台账逐行对账，40 行六类逐类一致率 100%，无未解释差异。质量分模型采用“维度扣分法”：维度得分 = 100 × [1 − (该维度命中记录数 / 订单表记录数) × 维度权重]，总分 = Σ(维度得分 × 权重)。权重来源为相关方关注度与字段重要性：完整性 15%、唯一性 15%、有效性 20%、一致性 20%、参照完整性 20%、及时性 10%。", indent=24)
add_table(["编号", "维度", "规则名称", "命中数", "命中率", "证据行号（前5）"],
          [[r["规则编号"], r["维度"], r["规则名称"], r["命中记录数"], r["命中率%"] + "%", r["证据行号"]] for r in rules],
          widths=[1.3, 2.2, 5.5, 1.8, 1.8, 3.4], fontsize=8)
caption("表1  v1 质量规则清单与巡检结果（基准日 2026-12-01，订单表 25,997 行）")
img(os.path.join(HERE, "代码截图", "代码截图3_质量规则.png"), 10)
caption("代码截图3  12 条 v1 质量规则与 3 条 v2 新增规则的定义，覆盖完整性、唯一性、有效性、一致性、参照完整性与及时性六个维度，各规则独立计数。")

# ==================== 三、数据可视化 ====================
h1("三、数据可视化")
para("可视化环境为 matplotlib 3.11.2，配置 font.sans-serif=['Microsoft YaHei','SimHei'] 与 axes.unicode_minus=False，保证中文标签与负号正常显示。所有图由脚本 02_生成图表.py 生成，重跑结果一致，导出 PNG 分辨率 150 dpi、宽度 ≥1200 px，文件按“图N_图名.png”命名，与报告图号一一对应。", indent=24)
img(os.path.join(HERE, "图1_按质量维度的得分对比.png"), 15)
caption("图1  按质量维度的得分对比。六个维度得分均在 97.8 分以上，有效性最低（97.85），说明日期格式与枚举写法是主要短板；图中虚线为 90 分管理目标线。数据取自质量分模型.csv。")
img(os.path.join(HERE, "图2_按表的记录数与问题数对比.png"), 15)
caption("图2  按表的记录数与问题数对比。左轴记录数取对数刻度以便同图展示三表；右轴问题数按六类口径累计命中，订单表问题最集中。products 与 customers 的问题数按各自适用规则统计。")
img(os.path.join(HERE, "图3_规则命中数排行.png"), 15)
caption("图3  12 条质量规则命中数排行。R03 成本金额缺失（1,327 条）与 R12 渠道枚举非标准（1,073 条）为高频问题，应优先整改；各规则独立计数，存在交叉。")
img(os.path.join(HERE, "图4_渠道映射前后对比.png"), 15)
caption("图4  渠道枚举映射前后对比。映射后旧值（线上商城／OFFLINE／带尾空格小程序）归零，四个标准渠道计数上升；这是口径统一的结果，不代表质量问题消失。")

# ==================== 四、运行结果及总结分析 ====================
h1("四、运行结果及总结分析")
h2("（一）总体质量分与分布")
para(f"按上述模型，订单表 v1 总体质量分为 {d['total_score']:.2f} 分（满分 100）。三表质量分分别为 products {d['table_scores']['products']:.2f}、customers {d['table_scores']['customers']:.2f}、orders {d['table_scores']['orders']:.2f} 分。products 主键唯一、价格均为正，质量最好；customers 因注册日期多格式、联系方式缺失得分相对较低；orders 问题类型最多，是治理重点。", indent=24)
add_table(["维度", "权重", "命中记录数", "维度得分", "加权贡献"],
          [[s["维度"], s["权重"], s["命中记录数"], s["得分"], s["加权贡献"]] for s in score],
          widths=[3, 2, 2.6, 2.6, 2.6])
caption("表2  质量分模型明细（可复算）")

h2("（二）权重敏感性分析")
para("对单一维度权重分别上下调整 10 个百分点，其余维度按原比例缩放使权重和为 1，观察总分变化。结果显示总分在 98.71—99.35 之间波动，最大变化为有效性权重 +10 个百分点时的 −0.44 分，说明模型对权重设定不敏感、结论稳健；有效性权重敏感度最高，与图1中有效性得分最低相互印证。完整 12 行敏感性表见 02_分析/中间结果/权重敏感性分析.csv。", indent=24)
add_table(["维度", "−10%后总分", "变化", "+10%后总分", "变化"],
          [[sens[i]["调整维度"], sens[i]["调整后总分"], sens[i]["总分变化"],
            sens[i+1]["调整后总分"], sens[i+1]["总分变化"]] for i in range(0, len(sens), 2)],
          widths=[3, 2.6, 2, 2.6, 2])
caption("表3  权重敏感性分析（每个维度取 −10% 与 +10% 两档）")

h2("（三）主要问题清单与典型证据")
add_table(["问题", "规模", "典型行号/主键", "影响"],
          [["真实重复行主键", "250 条", "O202500358|1（行1443）", "金额与行数虚增，报表口径失真"],
           ["成本金额缺失", "1,327 条", "行37、45、89", "毛利高估，与业务方说法矛盾"],
           ["渠道写法不统一", "1,073 条", "线上商城809、OFFLINE264", "报表筛选漏数"],
           ["孤儿客户编号", "277 条", "C99999（行178等）", "客户维度关联失败"],
           ["孤儿商品编号", "515 条", "P9999（行145等）", "商品维度关联失败"],
           ["金额勾稽差异", "395 条", "O202503109|2（差417.81元）", "财务口径不可信"],
           ["时间倒挂", "292 条", "O202606935|1", "日志不可信、时效存疑"],
           ["未来日期", "195 条", "O202708190（2027-06-14）", "超出基准日，需单列口径"]],
          widths=[3, 2, 4.2, 5], fontsize=8)
caption("表4  主要问题清单（按影响排序，均可回到源表行号定位）")

h2("（四）业务方沟通记录的数据反证")
para("沟通记录中至少四处说法与数据不符，已逐条用源数据反证并写入澄清单：①运营部称“渠道就三种”，实测 7 种写法；②财务部称“cost_amount 都有不会空”，实测缺失 1,327 条（5.10%）；③客服部称“注册日期格式统一”，实测 customers.register_date 多种格式并存；④IT 部称“order_id 就是主键、一单一行”，实测 6,435 个多行订单组且存在 250 条重复行主键。另有 pay_amount 是否含运费税费等属业务口径声明，无法用数据反证，已提交澄清单并标“待确认”。", indent=24)

h2("（五）v1→v2 变更响应")
para("第三步收到 CR-A-01 变更单后 24 小时内完成响应：新增退款表血缘（orders 与 refunds 通过 order_id+line_no 关联，基数 1:0..n）、客户表新增两字段、渠道枚举映射三项。新增 R13 退款孤儿（15 条）、R14 退款金额超限（10 条）、R15 偏好渠道缺失（898 条，35.92%）三条规则并重跑巡检。", indent=24)
add_table(["项目", "v1", "v2", "说明"],
          [[x["项目"], x["v1"], x["v2"], x["说明"]] for x in diff],
          widths=[3.6, 2, 2, 6.4], fontsize=8)
caption("表5  v1 与 v2 差异表")
para("被推翻的历史结论有三：其一，“渠道不规范命中 1,073 条”在 v2 降为 0，原因是口径统一而非质量改善，报告须同步改写表述；其二，“order_id 可作为客户级销售分析主键”被证伪，多行订单使按订单号统计客户数偏小；其三，“成本字段完整可信”被 1,327 条空值推翻，需改为“成本字段可用性 94.90%”。", indent=24)

h2("（六）整改建议（按影响排序）")
para("建议一（最高优先级）：统一渠道枚举并回写历史值。责任方为运营部与 IT 部，工作量约 2 人日；按渠道映射表一次性归一 7 种写法，映射后 R12 命中数由 1,073 降至 0，可直接消除报表筛选漏数，预期使渠道相关报表口径一致率从 95.87% 提升至 100%（口径：1−1,073/25,997）。", indent=24)
para("建议二：补齐成本金额并处理重复行。责任方为财务部与交易系统管理员，工作量约 3 人日；对 1,327 条缺失成本按商品标准成本×数量回填并标记“推算值”，对 250 条重复主键保留首条，预期成本字段可用性由 94.90% 提升至 100%、订单行金额虚增消除。估算口径为缺失/重复记录数除以订单总行数。", indent=24)
para("建议三：建立外键与日期规范校验。责任方为 IT 部，工作量约 4 人日；在导出环节加入 customer_id、product_id 存在性校验与日期格式校验，可将 277 条孤儿客户、515 条孤儿商品、792 条非标准格式在入口拦截，预期参照完整性与有效性维度合计提升约 0.5 分（按维度扣分模型复算）。", indent=24)

# ==================== 五、感想及体会 ====================
h1("五、感想及体会")
para("这次大作业让我第一次完整地走了一遍数据治理的闭环，而不是停留在课本上的概念。最深的体会是“先手算、后工具”的顺序不能颠倒：如果一开始就让脚本跑结果，我大概会直接接受“order_id 是主键”“渠道三种”这些说法，正是按要求抽 40 行逐列看，才发现多行订单、250 条重复主键和 7 种渠道写法。人工台账与机器巡检逐类对账的过程，也让我明白工具的结论必须能被质疑、被定位到具体行号，否则数字再漂亮也没有意义。", indent=24)
para("第二个体会是口径比技术更难。渠道改名后规则命中数从 1,073 降到 0，表面看是质量变好，实际只是口径统一；成本金额的空值也不能简单填 0，否则毛利会被系统性高估。这些判断没有标准答案，只能靠字段语义、样本证据和澄清单一点点确认，把“事实、推断、假设”分开写清楚。第三个体会是交付要留痕：决策日志、AI 纠错记录、变更响应这些过程材料，起初觉得繁琐，最后复盘时恰恰是它们让每个数字都能被复现。作为数据管理方向的学生，我意识到治理不是一次性项目，而是每月都要跑的例行工作，这次留下的离线巡检工具正好可以复用。", indent=24)

# ==================== 附录 ====================
doc.add_page_break()
h1("附录")
h2("附录A  数据字典（31 字段 × 9 项属性，节选前 12 项）")
add_table(["表名", "字段名", "业务含义", "类型", "必填", "取值范围", "责任人", "更新频率", "敏感级别"],
          [[r["表名"], r["字段名"], r["业务含义"], r["数据类型"], r["是否必填"],
            r["取值范围或约束"], r["责任人"], r["更新频率"], r["敏感级别"]] for r in dict_rows[:12]],
          widths=[2, 2, 3, 1.6, 1, 3, 1.8, 1.6, 1.4], fontsize=7)
para("完整 31 行数据字典见 02_分析/数据字典.csv；每行含判断依据一栏，全部字段含义均由样本证据与表间关系推断，无法判断者标“待确认”。", 10, False, None, "楷体")

h2("附录B  人工台账节选（40 行，前 10 行）")
add_table(["序号", "CSV行号", "order_id", "空值", "重复", "孤儿", "格式", "金额", "倒挂", "判定"],
          [[r["抽样序号"], r["源CSV行号"], r["order_id"], r["空值"], r["重复"], r["孤儿外键"],
            r["格式不一致"], r["金额异常"], r["时间倒挂"], r["人工判定说明"]] for r in ledger[:10]],
          widths=[1, 1.6, 2.6, 1, 1, 1, 1, 1, 1, 4], fontsize=7)
para("完整 40 行见 06_过程/手算稿/人工问题台账_40行.csv；抽样命令 orders.sample(n=40, random_state=20261015)。", 10, False, None, "楷体")

h2("附录C  工具运行与复现说明")
para("① 将交付包解压到任意目录；② 安装 Python 3.10+ 与 pandas、matplotlib；③ 运行 02_分析/计算脚本/01_质量巡检引擎.py，生成质量规则清单、质量分模型、敏感性表、v1/v2 差异表与 viz_data.json；④ 运行 02_分析/计算脚本/02_生成图表.py 重绘 4 张图；⑤ 双击 03_应用/index.html 打开资产目录（演示账号 duweilin／密码 20261015），或按 03_应用/启动说明.md 本地启动。所有脚本无硬编码绝对路径，只读原始数据，清洗结果另存。", indent=24)
img(os.path.join(HERE, "代码截图", "代码截图4_质量分与敏感性.png"), 10)
caption("代码截图4  质量分模型与权重敏感性分析实现：维度扣分法计算总分，对单一维度权重 ±10 个百分点逐档复算。")

h2("附录D  AI 使用与纠错记录摘要")
para("本次使用 WorkBuddy 辅助完成代码生成、批量文件处理与文档整理，全程填写 AI 使用记录并留存至少 3 处纠错：①AI 初稿将 order_id 直接当作主键，经抽样发现 6,435 个多行组后改为 order_id+line_no；②AI 初稿把 cost_amount 空值统一填 0，经核对业务语义改为保留并标“待确认”；③AI 初稿按沟通记录只写 3 种渠道，经全表枚举核对改为 7 种并给出映射；④AI 初稿忽略 D/M/YYYY 格式，经日期解析核对补全第 5 种格式。关键数字均用独立复算与源表抽查核验，详见 06_过程/AI纠错记录.md 与 AI使用记录.md。", indent=24)

out = os.path.join(HERE, "202364086-杜维林-企业数据资产目录与质量巡检助手.docx")
doc.save(out)
print("REPORT DONE", out, os.path.getsize(out))
# 统计正文字数
text = "".join(p.text for p in doc.paragraphs)
print("正文字数(不含表格):", len(text))
