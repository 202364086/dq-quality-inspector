# -*- coding: utf-8 -*-
"""生成带学号姓名个性化标识的代码截图 - 202364086 杜维林"""
import os, re
from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\Users\86138\WorkBuddy\2026-12-07-21-58-04\202364086-杜维林-企业数据资产目录与质量巡检助手"
OUT = os.path.join(ROOT, "04_报告", "代码截图")
os.makedirs(OUT, exist_ok=True)

FONT_CODE = r"C:\Windows\Fonts\consola.ttf"
FONT_CN = r"C:\Windows\Fonts\msyh.ttc"
mono = lambda s: ImageFont.truetype(FONT_CODE, s)
cn = lambda s: ImageFont.truetype(FONT_CN, s)

BG = (30, 30, 30)
HEADER = (45, 45, 48)
GUTTER = (22, 22, 24)
FG = (212, 212, 212)
KW = (86, 156, 214)
STR = (206, 145, 120)
COM = (106, 153, 85)
NUM = (181, 206, 168)
LINE = (90, 90, 95)

KEYWORDS = set("import from as def return for in if else elif while not and or True False None class with lambda try except pass break continue yield global assert is del raise finally".split())

def colorize(line):
    """返回 [(text, color), ...]"""
    if line.lstrip().startswith("#"):
        return [(line, COM)]
    toks = []
    # 简易词法：字符串 / 注释 / 关键字 / 数字
    pattern = re.compile(r'("""[\s\S]*?"""|"[^"]*"|\'[^\']*\'|#[^\n]*|\b\d+\.?\d*\b|\b[A-Za-z_]\w*\b)')
    pos = 0
    for m in pattern.finditer(line):
        if m.start() > pos:
            toks.append((line[pos:m.start()], FG))
        t = m.group()
        if t.startswith(('"', "'")):
            c = STR
        elif t.startswith("#"):
            c = COM
        elif t.isdigit() or re.match(r'^\d+\.\d+$', t):
            c = NUM
        elif t in KEYWORDS:
            c = KW
        else:
            c = FG
        toks.append((t, c))
        pos = m.end()
    if pos < len(line):
        toks.append((line[pos:], FG))
    return toks

def make_shot(src_path, start, end, title, outname, pid="202364086 杜维林"):
    lines = open(src_path, encoding="utf-8").read().split("\n")
    seg = lines[start-1:end]
    W = 1400
    f = mono(15)
    lh = 22
    header_h = 78
    pad = 18
    gutter_w = 66
    H = header_h + pad + len(seg)*lh + pad
    img = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 0, W, header_h], fill=HEADER)
    dr.rectangle([0, header_h, W, header_h+3], fill=(0, 122, 204))
    # 窗口圆点
    for i, ccol in enumerate([(237,106,94),(245,196,87),(97,195,84)]):
        x = 20 + i*22
        dr.ellipse([x, 18, x+14, 32], fill=ccol)
    dr.text((100, 16), title, font=cn(18), fill=(230,230,230))
    # 个性化标识（右上角）
    badge = f"学号/姓名: {pid}"
    bbox = dr.textbbox((0,0), badge, font=cn(14))
    bw = bbox[2]-bbox[0]
    dr.text((W-bw-24, 20), badge, font=cn(14), fill=(120,200,255))
    dr.text((100, 44), f"片段: 第{start}—{end}行 / 共{len(lines)}行", font=cn(12), fill=(150,150,155))
    # 代码区
    y0 = header_h + pad
    dr.rectangle([0, y0-6, W, y0-4], fill=LINE)
    for i, line in enumerate(seg):
        y = y0 + i*lh
        # 行号
        dr.text((gutter_w-40, y), str(start+i).rjust(3), font=f, fill=(110,110,115))
        dr.rectangle([gutter_w-6, y, gutter_w-4, y+lh-2], fill=LINE)
        x = gutter_w + 12
        for txt, col in colorize(line):
            # 含中文的片段用中文字体渲染，避免 Consolas 缺字形显示方块
            if re.search(r'[\u4e00-\u9fff]', txt):
                used_font = cn(15)
            else:
                used_font = f
            dr.text((x, y), txt, font=used_font, fill=col)
            x += dr.textlength(txt, font=used_font)
    out = os.path.join(OUT, outname)
    img.save(out)
    print("saved", out, img.size)

eng = os.path.join(ROOT, "02_分析", "计算脚本", "01_质量巡检引擎.py")
chart = os.path.join(ROOT, "02_分析", "计算脚本", "02_生成图表.py")
app = os.path.join(ROOT, "03_应用", "build_app.py")

make_shot(eng, 1, 14, "01_质量巡检引擎.py — 文件头（含学号姓名标识）", "代码截图1_引擎头部.png")
make_shot(eng, 48, 81, "01_质量巡检引擎.py — 日期解析（5种格式）", "代码截图2_日期解析.png")
make_shot(eng, 169, 218, "01_质量巡检引擎.py — 质量规则定义（六维度）", "代码截图3_质量规则.png")
make_shot(eng, 241, 297, "01_质量巡检引擎.py — 质量分模型与权重敏感性", "代码截图4_质量分与敏感性.png")
make_shot(chart, 1, 20, "02_生成图表.py — 可视化环境与中文字体配置", "代码截图5_可视化配置.png")
make_shot(app, 1, 16, "build_app.py — 单文件应用构建", "代码截图6_应用构建.png")
print("ALL CODE SHOTS DONE")
