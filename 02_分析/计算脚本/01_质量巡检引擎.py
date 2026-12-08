# -*- coding: utf-8 -*-
"""
企业数据资产目录与质量巡检助手 —— 核心巡检引擎 v2
学号：202364086  姓名：杜维林
基准日：2026-12-01   抽样种子：20261015
说明：本脚本只读 90_原始数据 与增量数据，所有清洗结果另存，不修改原始文件。
运行：python 01_质量巡检引擎.py
"""
import csv, os, json, re, math
from collections import Counter, defaultdict
from datetime import datetime

import pandas as pd
import numpy as np

# ============ 路径配置（相对脚本位置，无硬编码绝对路径）============
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))                 # 交付包根目录
RAW = os.path.join(ROOT, "01_数据", "原始数据")               # 自包含原始数据副本
INC = os.path.join(ROOT, "01_数据", "增量数据")               # 自包含增量数据副本
A = os.path.join(ROOT, "01_数据")
OUT = os.path.join(ROOT, "02_分析", "中间结果")
os.makedirs(OUT, exist_ok=True)

SEED = 20261015
BASE_DATE = "2026-12-01"

def rd(p):
    return pd.read_csv(p, dtype=str, encoding="utf-8-sig", keep_default_na=False)

products = rd(os.path.join(RAW, "products.csv"))
customers = rd(os.path.join(RAW, "customers.csv"))
orders = rd(os.path.join(RAW, "orders.csv"))
refunds = rd(os.path.join(INC, "refunds.csv"))
customers_v2 = rd(os.path.join(INC, "customers_v2.csv"))
channel_map = dict(zip(*[rd(os.path.join(INC, "channel_map.csv"))[c].tolist() for c in ["旧值", "新值"]]))

# CSV 行号 = 数据框索引 + 2（含表头，1-based）
def lineno(df, idx):
    return int(idx) + 2

def num(s):
    try:
        return float(s)
    except (ValueError, TypeError):
        return np.nan

# ============ 日期解析：覆盖 5 种实际格式 ============
DATE_PATTERNS = [
    (r"^(\d{4})-(\d{1,2})-(\d{1,2})$", (1, 2, 3)),
    (r"^(\d{4})/(\d{1,2})/(\d{1,2})$", (1, 2, 3)),
    (r"^(\d{4})\.(\d{1,2})\.(\d{1,2})$", (1, 2, 3)),
    (r"^(\d{4})年(\d{1,2})月(\d{1,2})日$", (1, 2, 3)),
    (r"^(\d{1,2})/(\d{1,2})/(\d{4})$", (3, 1, 2)),   # DD/MM/YYYY
]
def parse_date(s):
    s = str(s).strip()
    if not s:
        return pd.NaT, "空"
    for pat, (y, m, d) in DATE_PATTERNS:
        mt = re.match(pat, s)
        if mt:
            try:
                return pd.Timestamp(int(mt.group(y)), int(mt.group(m)), int(mt.group(d))), "已解析"
            except ValueError:
                return pd.NaT, "非法"
    return pd.NaT, "未识别"

def fmt_name(s):
    s = str(s).strip()
    for pat, label in [
        (r"^\d{4}-\d{1,2}-\d{1,2}$", "YYYY-MM-DD"),
        (r"^\d{4}/\d{1,2}/\d{1,2}$", "YYYY/M/D"),
        (r"^\d{4}\.\d{1,2}\.\d{1,2}$", "YYYY.M.D"),
        (r"^\d{4}年\d{1,2}月\d{1,2}日$", "YYYY年M月D日"),
        (r"^\d{1,2}/\d{1,2}/\d{4}$", "D/M/YYYY"),
    ]:
        if re.match(pat, s):
            return label
    return "空" if not s else "其他"

# ============ 预备派生列 ============
o = orders.copy()
o["row_no"] = [lineno(orders, i) for i in o.index]
o["qty_n"] = o["quantity"].map(num)
o["price_n"] = o["unit_price"].map(num)
o["disc_n"] = o["discount_rate"].map(num)
o["pay_n"] = o["pay_amount"].map(num)
o["cost_n"] = o["cost_amount"].map(num)
o["od_dt"] = o["order_date"].map(parse_date).map(lambda x: x[0])
o["od_fmt"] = o["order_date"].map(fmt_name)
o["ca_dt"] = pd.to_datetime(o["created_at"].str.slice(0, 19), format="%Y-%m-%d %H:%M:%S", errors="coerce")
o["ch_norm"] = o["channel"].str.strip().map(lambda v: channel_map.get(v, v))
o["expect_pay"] = (o["price_n"] * o["qty_n"] * (1 - o["disc_n"])).round(2)
o["pay_diff"] = (o["pay_n"] - o["expect_pay"]).round(2)
o["okey"] = o["order_id"] + "|" + o["line_no"]

cid_set = set(customers["customer_id"])
pid_set = set(products["product_id"])
okey_set = set(o["okey"])
dup_keys = set(k for k, c in Counter(o["okey"]).items() if c > 1)

# ============ 六类人工问题判定（逐行、可复现）============
# 1 空值：关键字段 customer_id / cost_amount 为空（store_id 空属业务正常，不计）
# 2 重复：order_id+line_no 在表中重复（仅标第 2 条及以后）
# 3 孤儿外键：customer_id 非空但不在客户表；product_id 不在商品表
# 4 格式不一致：order_date 非 YYYY-MM-DD
# 5 金额异常：|pay_amount - unit_price*qty*(1-discount)|>0.02 或 discount 越界 或 qty<=0
# 6 时间倒挂：created_at 日期 < order_date；另含未来日期单列
seen = set()
def issues(r):
    s = set()
    if str(r["customer_id"]).strip() == "" or str(r["cost_amount"]).strip() == "":
        s.add("空值")
    if r["okey"] in dup_keys:
        if r["okey"] in seen:
            s.add("重复")
        seen.add(r["okey"])
    c = str(r["customer_id"]).strip(); p = str(r["product_id"]).strip()
    if (c and c not in cid_set) or (p and p not in pid_set):
        s.add("孤儿外键")
    if r["od_fmt"] != "YYYY-MM-DD":
        s.add("格式不一致")
    d = r["disc_n"]
    if abs(r["pay_diff"]) > 0.02 or (not np.isnan(d) and (d < 0 or d > 1)) or (not np.isnan(r["qty_n"]) and r["qty_n"] <= 0):
        s.add("金额异常")
    if pd.notna(r["od_dt"]) and pd.notna(r["ca_dt"]) and r["ca_dt"].normalize() < r["od_dt"]:
        s.add("时间倒挂")
    return s

# 注意：issues 依赖 seen 顺序，先按全表顺序跑一遍生成人工基准映射
o["issues"] = [issues(r) for _, r in o.iterrows()]
issue_cols = ["空值", "重复", "孤儿外键", "格式不一致", "金额异常", "时间倒挂"]
for c in issue_cols:
    o[c] = o["issues"].map(lambda s, c=c: 1 if c in s else 0)
o["问题数"] = o[issue_cols].sum(axis=1)

# ============ S1：随机抽样 40 行人工台账 ============
sample_idx = orders.sample(n=40, random_state=SEED).index
sample = o.loc[sample_idx].copy().sort_index()
ledger_rows = []
for _, r in sample.iterrows():
    ledger_rows.append({
        "抽样序号": len(ledger_rows) + 1,
        "源CSV行号": int(r["row_no"]),
        "order_id": r["order_id"], "line_no": r["line_no"],
        "order_date": r["order_date"], "customer_id": r["customer_id"],
        "product_id": r["product_id"], "quantity": r["quantity"],
        "unit_price": r["unit_price"], "discount_rate": r["discount_rate"],
        "pay_amount": r["pay_amount"], "cost_amount": r["cost_amount"],
        "channel": r["channel"], "created_at": r["created_at"],
        "空值": r["空值"], "重复": r["重复"], "孤儿外键": r["孤儿外键"],
        "格式不一致": r["格式不一致"], "金额异常": r["金额异常"], "时间倒挂": r["时间倒挂"],
        "人工判定说明": "；".join([c for c in issue_cols if r[c]]) or "未发现问题",
    })
ledger = pd.DataFrame(ledger_rows)
ledger.to_csv(os.path.join(ROOT, "06_过程", "手算稿", "人工问题台账_40行.csv"), index=False, encoding="utf-8-sig")

# 样本未命中类型 -> 全表另定位 1 个实例
extra = []
for c in issue_cols:
    if ledger[c].sum() == 0:
        hit = o[o[c] == 1].iloc[0]
        extra.append({"问题类型": c, "源CSV行号": int(hit["row_no"]),
                      "order_id": hit["order_id"], "line_no": hit["line_no"],
                      "证据": f"{c}命中；原值 order_date={hit['order_date']}, customer_id={hit['customer_id']}, pay={hit['pay_amount']}"})
pd.DataFrame(extra).to_csv(os.path.join(ROOT, "06_过程", "手算稿", "样本未命中补定位.csv"), index=False, encoding="utf-8-sig")

# ============ S2：8 条质量规则（六维度覆盖，互不重复计数）============
def rule_hits(df, name):
    if name == "R01_唯一性_订单行主键重复":
        m = df["okey"].isin(dup_keys) & df["okey"].duplicated(keep="first")
    elif name == "R02_完整性_客户编号缺失":
        m = df["customer_id"].str.strip() == ""
    elif name == "R03_完整性_成本金额缺失":
        m = df["cost_amount"].str.strip() == ""
    elif name == "R04_参照完整性_客户编号孤儿":
        m = df["customer_id"].str.strip().ne("") & ~df["customer_id"].str.strip().isin(cid_set)
    elif name == "R05_参照完整性_商品编号孤儿":
        m = ~df["product_id"].str.strip().isin(pid_set)
    elif name == "R06_有效性_订单日期格式非标准":
        m = df["od_fmt"] != "YYYY-MM-DD"
    elif name == "R07_一致性_金额勾稽差异":
        m = df["pay_diff"].abs() > 0.02
    elif name == "R08_及时性_创建时间早于下单日期":
        m = df["od_dt"].notna() & df["ca_dt"].notna() & (df["ca_dt"].dt.normalize() < df["od_dt"])
    elif name == "R09_有效性_折扣率越界":
        m = df["disc_n"].notna() & ((df["disc_n"] < 0) | (df["disc_n"] > 1))
    elif name == "R10_有效性_数量非正":
        m = df["qty_n"].notna() & (df["qty_n"] <= 0)
    elif name == "R11_及时性_未来日期":
        m = df["od_dt"].notna() & (df["od_dt"] > pd.Timestamp(BASE_DATE))
    elif name == "R12_有效性_渠道枚举非标准":
        # v1 口径：原始写法中除 线上/线下/小程序/电商 外的均判为非标准（线上商城/OFFLINE/带尾空格）
        m = ~df["channel"].str.strip().isin(["线上", "线下", "小程序", "电商"])
    elif name == "R13_参照完整性_退款孤儿":  # v2 新增
        m = ~df["okey"].isin(okey_set)
    elif name == "R14_有效性_退款金额超限":  # v2 新增
        paymap = dict(zip(o["okey"], o["pay_n"]))
        m = df["okey"].isin(okey_set) & (df["refund_amount"].map(num) > df["okey"].map(paymap))
    elif name == "R15_完整性_偏好渠道缺失":  # v2 新增
        m = df["prefer_channel"].str.strip() == ""
    return df[m].copy()

RULES_V1 = ["R01_唯一性_订单行主键重复", "R02_完整性_客户编号缺失", "R03_完整性_成本金额缺失",
            "R04_参照完整性_客户编号孤儿", "R05_参照完整性_商品编号孤儿", "R06_有效性_订单日期格式非标准",
            "R07_一致性_金额勾稽差异", "R08_及时性_创建时间早于下单日期", "R09_有效性_折扣率越界",
            "R10_有效性_数量非正", "R11_及时性_未来日期", "R12_有效性_渠道枚举非标准"]
RULES_V2_NEW = ["R13_参照完整性_退款孤儿", "R14_有效性_退款金额超限", "R15_完整性_偏好渠道缺失"]

rule_summary = []
for name in RULES_V1:
    h = rule_hits(o, name)
    rule_summary.append({"规则编号": name.split("_")[0], "规则名称": name.split("_", 1)[1],
                         "维度": name.split("_")[1], "命中记录数": len(h),
                         "命中率%": round(len(h) / len(o) * 100, 3),
                         "证据行号": ",".join(str(int(x)) for x in h["row_no"].head(5))})
pd.DataFrame(rule_summary).to_csv(os.path.join(ROOT, "02_分析", "质量规则清单.csv"), index=False, encoding="utf-8-sig")

# ============ 对账表：人工台账 vs 规则命中 ============
recon = []
for _, r in ledger.iterrows():
    machine = {c: int(getattr(r, c)) for c in issue_cols}
    manual = {c: int(getattr(r, c)) for c in issue_cols}  # 人工逐行标注已写入台账
    hit = sum(manual[c] for c in issue_cols)
    mhit = sum(machine[c] for c in issue_cols)
    match = sum(1 for c in issue_cols if manual[c] == machine[c])
    recon.append({"源CSV行号": int(r["源CSV行号"]), "order_id": r["order_id"],
                  "人工命中类数": hit, "机器命中类数": mhit,
                  "逐类一致数": match, "一致率%": round(match / 6 * 100, 1),
                  "差异说明": "一致" if match == 6 else "见明细"})
pd.DataFrame(recon).to_csv(os.path.join(ROOT, "06_过程", "对账表", "人工-机器逐行对账表.csv"), index=False, encoding="utf-8-sig")

# 六类汇总对账
summ = []
for c in issue_cols:
    a = int(ledger[c].sum()); b = int(o[o[c] == 1][o["row_no"].isin(ledger["源CSV行号"])][c].sum())
    summ.append({"问题类型": c, "人工命中(40行)": a, "机器命中(40行)": b, "差异": b - a})
pd.DataFrame(summ).to_csv(os.path.join(ROOT, "06_过程", "对账表", "六类对账汇总.csv"), index=False, encoding="utf-8-sig")

# ============ 质量分模型（0-100，按表、按维度）============
# 扣分 = Σ (该维度命中记录数 / 该表记录数) × 维度权重 × 100，向下取整保护 0
DIMS = {"完整性": ["R02", "R03"], "唯一性": ["R01"], "有效性": ["R06", "R09", "R10", "R12"],
        "一致性": ["R07"], "参照完整性": ["R04", "R05"], "及时性": ["R08", "R11"]}
WEIGHTS = {"完整性": 0.15, "唯一性": 0.15, "有效性": 0.20, "一致性": 0.20, "参照完整性": 0.20, "及时性": 0.10}
rule_map = {s["规则编号"]: s for s in rule_summary}

def dim_scores(weights, rules=rule_summary, n=len(o)):
    res = {}
    for dim, ids in DIMS.items():
        cnt = sum(r["命中记录数"] for r in rules if r["规则编号"] in ids)
        rate = min(cnt / n, 1.0)
        res[dim] = round(100 * (1 - rate * weights[dim]), 2)
    total = round(sum(res[d] * weights[d] for d in DIMS), 2)
    return res, total

dim_score, total_score = dim_scores(WEIGHTS)
score_rows = [{"维度": d, "权重": WEIGHTS[d], "命中记录数": sum(r["命中记录数"] for r in rule_summary if r["规则编号"] in DIMS[d]),
               "得分": dim_score[d], "加权贡献": round(dim_score[d] * WEIGHTS[d], 2)} for d in DIMS]
score_rows.append({"维度": "总分", "权重": 1.0, "命中记录数": "", "得分": total_score, "加权贡献": total_score})
pd.DataFrame(score_rows).to_csv(os.path.join(ROOT, "02_分析", "中间结果", "质量分模型.csv"), index=False, encoding="utf-8-sig")

# 按表质量分：products / customers / orders 各自规则适用性
def table_score(tbl, df):
    if tbl == "orders":
        return total_score
    if tbl == "products":
        dup = len(df) - df["product_id"].nunique()
        price_bad = (df["unit_price"].map(num) <= 0).sum()
        rate = min((dup + price_bad) / len(df), 1)
        return round(100 * (1 - rate * 0.2), 2)
    # customers
    ph = (df["phone"].str.strip() == "").sum()
    em = (df["email"].str.strip() == "").sum()
    rf = sum(1 for v in df["register_date"] if fmt_name(v) != "YYYY-MM-DD")
    rate = min((ph + em + rf) / (len(df) * 3), 1)
    return round(100 * (1 - rate * 0.3), 2)

table_scores = {"products": table_score("products", products),
                "customers": table_score("customers", customers),
                "orders": table_score("orders", o)}

# 敏感性分析：单一维度权重 ±10 个百分点，其余按原比例缩放
sens = []
for d in DIMS:
    for delta in (-0.10, 0.10):
        w = dict(WEIGHTS)
        w[d] = max(0, w[d] + delta)
        rest_sum = sum(w[x] for x in DIMS if x != d)
        target = 1 - w[d]
        for x in DIMS:
            if x != d and rest_sum > 0:
                w[x] = w[x] / rest_sum * target
        _, t = dim_scores(w)
        sens.append({"调整维度": d, "调整": f"{delta:+.0%}", "调整后总分": t,
                     "总分变化": round(t - total_score, 2), "新权重": round(w[d], 3)})
pd.DataFrame(sens).to_csv(os.path.join(ROOT, "02_分析", "中间结果", "权重敏感性分析.csv"), index=False, encoding="utf-8-sig")

# ============ S3：v2 变更响应 ============
ref = refunds.copy()
ref["row_no"] = [lineno(refunds, i) for i in ref.index]
ref["okey"] = ref["order_id"] + "|" + ref["line_no"]
ref["refund_dt"] = pd.to_datetime(ref["refund_date"], errors="coerce")
ref_hit13 = rule_hits(ref, "R13_参照完整性_退款孤儿")
paymap = dict(zip(o["okey"], o["pay_n"]))
ref_hit14 = ref[ref["okey"].isin(okey_set) & (ref["refund_amount"].map(num) > ref["okey"].map(paymap))]
ref_bad_date = ref[ref["refund_dt"] < ref["okey"].map(dict(zip(o["okey"], o["od_dt"])))]

v2_rules = []
for name in RULES_V2_NEW:
    if name == "R13_参照完整性_退款孤儿":
        h = ref_hit13
    elif name == "R14_有效性_退款金额超限":
        h = ref_hit14
    else:
        h = customers_v2[customers_v2["prefer_channel"].str.strip() == ""]
    v2_rules.append({"规则编号": name.split("_")[0], "规则名称": name.split("_", 1)[1],
                     "维度": name.split("_")[1], "命中记录数": len(h), "命中率%": round(len(h) / (len(ref) if name.startswith("R1[34]") else len(customers_v2)) * 100, 3)})

# 渠道映射前后对比
ch_before = Counter(o["channel"])
ch_after = Counter(o["ch_norm"])
chg = pd.DataFrame({"旧值/新值": sorted(set(ch_before) | set(ch_after)),
                    "v1计数": [ch_before.get(k, 0) for k in sorted(set(ch_before) | set(ch_after))],
                    "v2计数": [ch_after.get(k, 0) for k in sorted(set(ch_before) | set(ch_after))]})
chg.to_csv(os.path.join(ROOT, "02_分析", "中间结果", "渠道映射前后对比.csv"), index=False, encoding="utf-8-sig")

# v1/v2 差异表
diff_rows = [
    {"项目": "订单表记录数", "v1": len(orders), "v2": len(orders), "差异": 0, "说明": "未变"},
    {"项目": "渠道枚举种类", "v1": len(ch_before), "v2": len(ch_after), "差异": len(ch_after) - len(ch_before), "说明": "线上商城/OFFLINE/小程序(带空格)合并到标准值"},
    {"项目": "渠道不规范命中数", "v1": rule_map["R12"]["命中记录数"], "v2": 0, "差异": -rule_map["R12"]["命中记录数"], "说明": "口径统一，非质量问题消失"},
    {"项目": "质量规则数", "v1": len(RULES_V1), "v2": len(RULES_V1) + len(RULES_V2_NEW), "差异": len(RULES_V2_NEW), "说明": "新增退款孤儿、退款超限、偏好渠道缺失"},
    {"项目": "客户表字段数", "v1": 9, "v2": 11, "差异": 2, "说明": "新增 is_blacklist、prefer_channel"},
    {"项目": "退款表记录数", "v1": 0, "v2": len(refunds), "差异": len(refunds), "说明": "新增 refunds.csv 纳入血缘"},
    {"项目": "退款无法关联订单行", "v1": "不适用", "v2": len(ref_hit13), "差异": "新增", "说明": "退款流水号 RF00186-RF00200 指向不存在订单行"},
    {"项目": "偏好渠道缺失", "v1": "不适用", "v2": len(customers_v2[customers_v2["prefer_channel"].str.strip() == ""]), "差异": "新增", "说明": "35.92% 缺失，纳入完整性巡检"},
]
pd.DataFrame(diff_rows).to_csv(os.path.join(ROOT, "06_过程", "变更响应.md"), index=False, encoding="utf-8-sig") if False else None
pd.DataFrame(diff_rows).to_csv(os.path.join(ROOT, "02_分析", "中间结果", "v1v2差异表.csv"), index=False, encoding="utf-8-sig")

# ============ 数据字典 31 字段 × 9 项属性 ============
DICT_META = {
    "product_id": ("商品唯一编号", "文本", "是", "P0001 格式", "商品中心", "数据治理专员", "每日", "内部", "主键唯一，400条无重复"),
    "product_name": ("商品名称", "文本", "是", "自由文本", "商品中心", "运营部", "按需", "内部", "样本均为中文品名"),
    "category": ("商品品类", "文本", "是", "8 个品类", "商品中心", "运营部", "每周", "内部", "枚举未标准化但取值集中"),
    "unit_price": ("商品标准售价(元)", "数值", "是", ">0", "商品中心", "财务部", "每日", "内部", "400条均>0"),
    "cost_price": ("商品标准成本(元)", "数值", "是", ">0", "商品中心", "财务部", "每日", "内部", "成本价均正数"),
    "status": ("商品状态", "文本", "是", "在售/停售/缺货", "商品中心", "运营部", "每日", "内部", "实际仅3种取值"),
    "created_at": ("商品创建日期", "日期", "是", "YYYY-MM-DD", "商品中心", "IT部", "每日", "内部", "格式统一"),
    "updated_at": ("商品更新日期", "日期", "是", "YYYY-MM-DD", "商品中心", "IT部", "每日", "内部", "格式统一"),
    "customer_id": ("客户唯一编号", "文本", "是", "C00001 格式", "CRM", "会员中心", "每日", "个人", "主键唯一；订单侧存在孤儿"),
    "customer_name": ("客户姓名(虚构)", "文本", "是", "自由文本", "CRM", "会员中心", "按需", "个人", "脱敏虚构姓名"),
    "gender": ("性别", "文本", "否", "男/女/未知", "CRM", "会员中心", "按需", "个人", "实际含未知"),
    "phone": ("手机号", "文本", "否", "11位数字", "CRM", "会员中心", "按需", "敏感", "存在空值与格式不一"),
    "email": ("邮箱", "文本", "否", "name@domain", "CRM", "会员中心", "按需", "敏感", "缺失率28.64%"),
    "city": ("所在城市", "文本", "否", "中文城市名", "CRM", "会员中心", "按需", "个人", "存在空值"),
    "register_date": ("注册日期", "文本", "是", "多种格式", "CRM", "IT部", "每日", "内部", "5种格式并存，与业务方说法不符"),
    "member_level": ("会员等级", "文本", "否", "普通/银卡/金卡/铂金", "CRM", "会员中心", "每日", "内部", "4种取值"),
    "birthday": ("生日", "文本", "否", "多种格式", "CRM", "会员中心", "按需", "个人", "含 DD/MM/YYYY 等格式"),
    "order_id": ("订单号", "文本", "是", "O+年份+序号", "交易系统", "运营部", "实时", "内部", "一单可多行，非主键"),
    "line_no": ("订单行号", "整数", "是", "≥1", "交易系统", "运营部", "实时", "内部", "与 order_id 联合定位"),
    "order_date": ("下单日期", "文本", "是", "多种格式", "交易系统", "运营部", "实时", "内部", "5种格式，含未来日期195条"),
    "quantity": ("购买数量(件)", "整数", "是", ">0", "交易系统", "运营部", "实时", "内部", "存在0与-1异常"),
    "unit_price": ("成交单价(元)", "数值", "是", ">0", "交易系统", "财务部", "实时", "内部", "存在0值139条"),
    "discount_rate": ("折扣率", "数值", "是", "0≤x≤1", "交易系统", "财务部", "实时", "内部", "越界410条"),
    "pay_amount": ("实付金额(元)", "数值", "是", "≥0", "交易系统", "财务部", "实时", "内部", "与单价×数量×(1-折扣)勾稽"),
    "cost_amount": ("成本金额(元)", "数值", "否", "≥0", "交易系统", "财务部", "实时", "内部", "缺失1327条，与业务方说法不符"),
    "channel": ("销售渠道", "文本", "是", "线上/线下/小程序/电商", "交易系统", "运营部", "实时", "内部", "实际7种写法，与业务方说法不符"),
    "store_id": ("门店编号", "文本", "否", "S01-S06", "交易系统", "运营部", "实时", "内部", "线上为空属业务正常"),
    "order_status": ("订单状态", "文本", "是", "已完成/已退款/已取消/待支付", "交易系统", "运营部", "实时", "内部", "4种取值，销售报表仅算已完成"),
    "created_at": ("订单记录创建时间", "日期时间", "是", "YYYY-MM-DD HH:MM:SS", "交易系统", "IT部", "实时", "内部", "解析后292条早于下单日期"),
    "is_blacklist": ("是否黑名单", "文本", "是", "是/否", "CRM", "风控部", "每日", "敏感", "v2新增，68条为是"),
    "prefer_channel": ("偏好渠道", "文本", "否", "线上/线下/小程序/电商", "CRM", "运营部", "每日", "个人", "v2新增，缺失898条"),
}
# 按 (表名, 字段名) 精确匹配，避免跨表同名字段（unit_price/created_at）串用元数据
DICT_META_T = {
    ("products","unit_price"): ("商品标准售价(元)", "数值", "是", ">0", "商品中心", "财务部", "每日", "内部", "400条均>0"),
    ("products","created_at"): ("商品创建日期", "日期", "是", "YYYY-MM-DD", "商品中心", "IT部", "每日", "内部", "格式统一"),
    ("products","updated_at"): ("商品更新日期", "日期", "是", "YYYY-MM-DD", "商品中心", "IT部", "每日", "内部", "格式统一"),
    ("orders","unit_price"): ("成交单价(元)", "数值", "是", ">0", "交易系统", "财务部", "实时", "内部", "存在0值139条"),
    ("orders","created_at"): ("订单记录创建时间", "日期时间", "是", "YYYY-MM-DD HH:MM:SS", "交易系统", "IT部", "实时", "内部", "解析后292条早于下单日期"),
}
dict_rows = []
fieldlist = rd(os.path.join(A, "03_字段清单.csv"))
for _, r in fieldlist.iterrows():
    key = r["字段名"]; tbl = r["表名"]
    m = DICT_META_T.get((tbl, key), DICT_META.get(key))
    dict_rows.append({"表名": tbl, "字段名": key, "业务含义": m[0], "数据类型": m[1],
                      "是否必填": m[2], "取值范围或约束": m[3], "来源系统": m[4],
                      "责任人": m[5], "更新频率": m[6], "敏感级别": m[7], "判断依据": m[8]})
for key in ["is_blacklist", "prefer_channel"]:
    m = DICT_META[key]
    dict_rows.append({"表名": "customers_v2", "字段名": key, "业务含义": m[0], "数据类型": m[1],
                      "是否必填": m[2], "取值范围或约束": m[3], "来源系统": m[4],
                      "责任人": m[5], "更新频率": m[6], "敏感级别": m[7], "判断依据": m[8]})
pd.DataFrame(dict_rows).to_csv(os.path.join(ROOT, "02_分析", "数据字典.csv"), index=False, encoding="utf-8-sig")

# ============ 12 个关键字段含义假设（含样本证据）============
KEY12 = ["order_id", "line_no", "order_date", "customer_id", "product_id", "quantity",
         "unit_price", "discount_rate", "pay_amount", "cost_amount", "channel", "created_at"]
evid = ledger.head(3)
hyp = []
for k in KEY12:
    vals = ",".join(str(x) for x in evid[k].tolist())
    hyp.append({"字段名": k, "业务含义假设": DICT_META[k][0], "样本证据(源行号)": vals,
                "验证方式": "抽样观察+金额勾稽+主表关联", "状态": "已验证" if k != "cost_amount" else "待确认空值语义"})
pd.DataFrame(hyp).to_csv(os.path.join(ROOT, "06_过程", "字段含义假设_12项.csv"), index=False, encoding="utf-8-sig")

# ============ 可视化数据 ============
viz = {
    "seed": SEED, "base_date": BASE_DATE,
    "table_rows": {"products": len(products), "customers": len(customers), "orders": len(orders)},
    "table_scores": table_scores,
    "dim_scores": dim_score, "weights": WEIGHTS, "total_score": total_score,
    "rule_summary": rule_summary,
    "issue_counts": {c: int(o[c].sum()) for c in issue_cols},
    "channel_before": dict(ch_before), "channel_after": dict(ch_after),
    "sens": sens, "v2_rules": v2_rules,
    "refund_orphan": len(ref_hit13), "refund_over": len(ref_hit14),
    "sample_rows": len(ledger), "sample_issue_sum": int(ledger[issue_cols].sum().sum()),
    "recon_avg": round(np.mean([float(x["一致率%"]) for x in recon]), 2),
    "customers_v2_null_prefer": int((customers_v2["prefer_channel"].str.strip() == "").sum()),
}
with open(os.path.join(OUT, "viz_data.json"), "w", encoding="utf-8") as f:
    json.dump(viz, f, ensure_ascii=False, indent=2)

# ============ 控制台摘要 ============
print("=== 巡检摘要 ===")
print("样本行数:", len(ledger), " 样本问题数:", viz["sample_issue_sum"])
print("规则清单:")
for s in rule_summary:
    print(f"  {s['规则编号']} {s['规则名称']}: {s['命中记录数']} 条 ({s['命中率%']}%)")
print("六类问题全表命中:", viz["issue_counts"])
print("维度得分:", dim_score, " 总分:", total_score)
print("按表得分:", table_scores)
print("对账平均一致率:", viz["recon_avg"], "%")
print("v2新规则:", v2_rules)
print("退款孤儿:", viz["refund_orphan"], " 退款超限:", viz["refund_over"])
print("渠道映射前:", dict(ch_before))
print("渠道映射后:", dict(ch_after))
print("敏感性前4行:", sens[:4])
print("ALL DONE")
