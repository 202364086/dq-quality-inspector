# -*- coding: utf-8 -*-
"""可视化脚本 - 202364086-杜维林 - 由 viz_data.json 生成 4 张图（中文/负号正常）"""
import os, json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 150
plt.rcParams["savefig.dpi"] = 150

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(ROOT, "02_分析", "中间结果", "viz_data.json")
OUT = os.path.join(ROOT, "04_报告")
os.makedirs(OUT, exist_ok=True)
d = json.load(open(DATA, encoding="utf-8"))

# 图1 按质量维度的得分对比
dims = list(d["dim_scores"].keys())
vals = [d["dim_scores"][x] for x in dims]
fig, ax = plt.subplots(figsize=(12, 6))
bars = ax.bar(dims, vals, color=["#2E6FB7", "#3C8DCE", "#4FA3D9", "#59B4E3", "#6BC2E8", "#7DD0EC"])
ax.axhline(90, color="#C0392B", linestyle="--", linewidth=1.5, label="目标线 90 分")
ax.set_ylim(95, 100.5)
ax.set_ylabel("质量得分（分，0—100）")
ax.set_xlabel("质量维度")
ax.set_title("图1  按质量维度的得分对比（基准日2026-12-01，全表25,997行订单）")
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width()/2, v + 0.08, f"{v:.2f}", ha="center", fontsize=10)
ax.legend(loc="lower right")
ax.grid(axis="y", alpha=0.3)
plt.xticks(rotation=15)
plt.tight_layout()
plt.savefig(os.path.join(OUT, "图1_按质量维度的得分对比.png"), bbox_inches="tight")
plt.close()

# 图2 按表的记录数与问题数对比
tables = list(d["table_rows"].keys())
rows = [d["table_rows"][t] for t in tables]
probs = [0, 0, sum(d["issue_counts"].values())]
fig, ax1 = plt.subplots(figsize=(12, 6))
x = range(len(tables))
b1 = ax1.bar([i - 0.2 for i in x], rows, width=0.4, color="#2E6FB7", label="记录数")
ax1.set_ylabel("记录数（行）", color="#2E6FB7")
ax1.set_yscale("log")
ax2 = ax1.twinx()
b2 = ax2.bar([i + 0.2 for i in x], probs, width=0.4, color="#E67E22", label="问题命中数")
ax2.set_ylabel("问题命中数（次）", color="#E67E22")
ax1.set_xticks(list(x)); ax1.set_xticklabels(tables)
ax1.set_title("图2  按表的记录数与问题数对比（问题按六类口径累计命中，含交叉）")
for i, v in enumerate(rows): ax1.text(i-0.2, v*1.1, f"{v:,}", ha="center", fontsize=10, color="#2E6FB7")
for i, v in enumerate(probs): ax2.text(i+0.2, v+50, f"{v:,}", ha="center", fontsize=10, color="#E67E22")
lines = [b1, b2]; ax1.legend(lines, [l.get_label() for l in lines], loc="upper left")
plt.tight_layout()
plt.savefig(os.path.join(OUT, "图2_按表的记录数与问题数对比.png"), bbox_inches="tight")
plt.close()

# 图3 规则命中数排行
rs = sorted(d["rule_summary"], key=lambda x: -x["命中记录数"])
fig, ax = plt.subplots(figsize=(12, 6))
names = [f"{r['规则编号']} {r['维度']}" for r in rs]
cnt = [r["命中记录数"] for r in rs]
ax.barh(names[::-1], cnt[::-1], color="#2E6FB7")
ax.set_xlabel("命中记录数（条）")
ax.set_title("图3  12条质量规则命中数排行（单一规则独立计数，存在交叉）")
for i, v in enumerate(cnt[::-1]): ax.text(v + 20, i, f"{v:,}", va="center", fontsize=10)
ax.grid(axis="x", alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(OUT, "图3_规则命中数排行.png"), bbox_inches="tight")
plt.close()

# 图4 渠道映射前后对比
ch_before = d["channel_before"]; ch_after = d["channel_after"]
keys = sorted(set(ch_before) | set(ch_after))
fig, ax = plt.subplots(figsize=(12, 6))
x = range(len(keys))
ax.bar([i-0.2 for i in x], [ch_before.get(k, 0) for k in keys], width=0.4, color="#E67E22", label="v1 原始写法")
ax.bar([i+0.2 for i in x], [ch_after.get(k, 0) for k in keys], width=0.4, color="#2E6FB7", label="v2 映射后")
ax.set_xticks(list(x)); ax.set_xticklabels([repr(k) for k in keys], rotation=20)
ax.set_ylabel("记录数（条）"); ax.set_title("图4  渠道枚举映射前后对比（口径统一，非质量问题消失）")
ax.legend()
plt.tight_layout()
plt.savefig(os.path.join(OUT, "图4_渠道映射前后对比.png"), bbox_inches="tight")
plt.close()

print("CHARTS DONE", OUT)
for f in os.listdir(OUT):
    if f.endswith(".png"): print(" ", f)
