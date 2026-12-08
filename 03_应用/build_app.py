# -*- coding: utf-8 -*-
"""将巡检结果打包为单文件 HTML 应用 - 202364086-杜维林"""
import os, json, csv

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VIZ = os.path.join(ROOT, "02_分析", "中间结果", "viz_data.json")
DICT = os.path.join(ROOT, "02_分析", "数据字典.csv")
LEDGER = os.path.join(ROOT, "06_过程", "手算稿", "人工问题台账_40行.csv")
OUT = os.path.join(HERE, "index.html")

d = json.load(open(VIZ, encoding="utf-8"))
def rd(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))
dict_rows = rd(DICT)
ledger_rows = rd(LEDGER)

payload = json.dumps({
    "viz": d,
    "dictionary": dict_rows,
    "ledger": ledger_rows,
}, ensure_ascii=False)

html = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>云栖零售 · 数据资产目录与质量巡检助手</title>
<style>
:root{--primary:#2E6FB7;--primary2:#1F4E79;--accent:#E67E22;--bg:#F4F7FB;--card:#FFF;--text:#243447;--muted:#6B7C93;--line:#E2E9F2;--ok:#2E9E6B;--warn:#D98324;--danger:#C0392B}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Microsoft YaHei","PingFang SC",sans-serif;background:var(--bg);color:var(--text);font-size:14px}
/* 登录 */
#login{position:fixed;inset:0;background:linear-gradient(135deg,#1F4E79,#2E6FB7 55%,#4FA3D9);display:flex;align-items:center;justify-content:center;z-index:100}
.login-box{background:#fff;border-radius:14px;padding:38px 44px;width:400px;box-shadow:0 20px 60px rgba(0,0,0,.25)}
.login-box h1{font-size:22px;color:var(--primary2);text-align:center;margin-bottom:6px}
.login-box .sub{text-align:center;color:var(--muted);font-size:13px;margin-bottom:26px}
.login-box label{display:block;margin:14px 0 6px;font-weight:600}
.login-box input{width:100%;padding:11px 13px;border:1px solid var(--line);border-radius:7px;font-size:14px;outline:none}
.login-box input:focus{border-color:var(--primary)}
.login-box button{width:100%;margin-top:22px;padding:12px;background:var(--primary);color:#fff;border:none;border-radius:7px;font-size:16px;font-weight:600;cursor:pointer}
.login-box button:hover{background:var(--primary2)}
.login-tip{margin-top:16px;padding:10px 12px;background:#F0F6FD;border-radius:6px;font-size:12px;color:var(--muted);line-height:1.7}
.err{color:var(--danger);font-size:13px;margin-top:10px;min-height:18px}
/* 布局 */
#app{display:none;min-height:100vh}
header{background:var(--primary2);color:#fff;padding:14px 28px;display:flex;align-items:center;justify-content:space-between}
header h1{font-size:18px;font-weight:600}
header .user{font-size:13px;opacity:.9}
header .user button{margin-left:14px;background:rgba(255,255,255,.16);color:#fff;border:none;padding:6px 12px;border-radius:5px;cursor:pointer}
nav{background:#fff;border-bottom:1px solid var(--line);padding:0 28px;display:flex;gap:4px;position:sticky;top:0;z-index:10}
nav button{padding:13px 20px;background:none;border:none;border-bottom:3px solid transparent;color:var(--muted);font-size:14px;cursor:pointer;font-weight:600}
nav button.active{color:var(--primary);border-bottom-color:var(--primary)}
main{max-width:1240px;margin:24px auto;padding:0 24px}
section{display:none}
section.active{display:block}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:16px;margin-bottom:24px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px;box-shadow:0 2px 8px rgba(30,60,100,.04)}
.card .label{color:var(--muted);font-size:13px;margin-bottom:8px}
.card .value{font-size:28px;font-weight:700;color:var(--primary)}
.card .value.warn{color:var(--accent)}
.panel{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:22px;margin-bottom:20px;box-shadow:0 2px 8px rgba(30,60,100,.04)}
.panel h2{font-size:17px;color:var(--primary2);margin-bottom:16px;padding-left:10px;border-left:4px solid var(--primary)}
table{width:100%;border-collapse:collapse;font-size:13px}
th{background:#EDF3FA;color:var(--primary2);text-align:left;padding:10px 12px;font-weight:600;white-space:nowrap}
td{padding:9px 12px;border-bottom:1px solid var(--line);vertical-align:top}
tr:hover td{background:#F8FBFF}
.badge{display:inline-block;padding:3px 9px;border-radius:12px;font-size:12px;font-weight:600}
.b-ok{background:#E5F6EE;color:var(--ok)}.b-warn{background:#FDF1E3;color:var(--warn)}.b-info{background:#E8F1FB;color:var(--primary)}
.bar{height:9px;background:#EDF2F8;border-radius:5px;overflow:hidden;min-width:90px}
.bar>div{height:100%;background:linear-gradient(90deg,#2E6FB7,#6BC2E8)}
.toolbar{display:flex;gap:12px;margin-bottom:16px;flex-wrap:wrap}
.toolbar input,.toolbar select{padding:9px 12px;border:1px solid var(--line);border-radius:6px;min-width:200px;outline:none}
.note{background:#F0F6FD;border-left:3px solid var(--primary);padding:12px 15px;border-radius:0 6px 6px 0;color:var(--muted);font-size:13px;line-height:1.8;margin:12px 0}
img.chart{width:100%;max-width:1000px;border:1px solid var(--line);border-radius:8px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:20px}
@media(max-width:860px){.grid2{grid-template-columns:1fr}}
footer{text-align:center;color:var(--muted);font-size:12px;padding:24px}
</style>
</head>
<body>
<div id="login">
  <div class="login-box">
    <h1>数据资产目录与质量巡检助手</h1>
    <div class="sub">云栖生活用品有限公司 · 数据治理专员工作台</div>
    <label>用户名</label><input id="u" placeholder="请输入用户名" autocomplete="username">
    <label>密码</label><input id="p" type="password" placeholder="请输入密码" autocomplete="current-password">
    <button onclick="doLogin()">登 录</button>
    <div class="err" id="err"></div>
    <div class="login-tip">演示账号：<b>duweilin</b>　密码：<b>20261015</b><br>学号 202364086 · 数据资产盘点与质量评估只读工作台</div>
  </div>
</div>
<div id="app">
  <header><h1>数据资产目录与质量巡检助手 <span style="font-size:12px;opacity:.75">v2 · 基准日 2026-12-01</span></h1>
    <div class="user">杜维林（202364086）<button onclick="logout()">退出</button></div></header>
  <nav>
    <button class="active" data-t="overview">总览</button>
    <button data-t="catalog">资产目录</button>
    <button data-t="rules">质量规则</button>
    <button data-t="ledger">人工台账</button>
    <button data-t="v2">v1→v2 变更</button>
    <button data-t="charts">图表分析</button>
  </nav>
  <main>
    <section id="overview" class="active">
      <div class="cards" id="kpi"></div>
      <div class="panel"><h2>质量维度得分</h2><table id="dimTable"></table>
        <div class="note">质量分 = Σ(维度得分 × 维度权重)。维度得分 = 100 × [1 − (该维度命中记录数 / 订单表记录数) × 维度权重]。命中记录数来自 <code>01_质量巡检引擎.py</code>，可用 <code>02_分析/中间结果/质量分模型.csv</code> 复算。</div></div>
      <div class="panel"><h2>三表资产概览</h2><table id="tblTable"></table></div>
    </section>
    <section id="catalog">
      <div class="panel"><h2>数据字典检索（31 字段 × 9 项属性）</h2>
        <div class="toolbar"><input id="q" placeholder="按表名/字段/业务含义检索…" oninput="renderDict()">
          <select id="ft" onchange="renderDict()"><option value="">全部表</option><option>products</option><option>customers</option><option>orders</option><option>customers_v2</option></select></div>
        <table id="dictTable"></table></div>
    </section>
    <section id="rules">
      <div class="panel"><h2>12 + 3 条质量规则（六维度覆盖）</h2><table id="ruleTable"></table>
        <div class="note">R01—R12 为 v1 规则，R13—R15 为响应变更单新增的 v2 规则。R12 在 v2 映射后命中数降为 0，属<b>口径统一</b>而非质量问题消失。</div></div>
    </section>
    <section id="ledger">
      <div class="panel"><h2>人工问题台账（随机种子 20261015，40 行）</h2>
        <div class="note">按 <code>orders.sample(n=40, random_state=20261015)</code> 抽取；六类问题逐行标注，机器与人工逐类一致率 100%。完整 CSV 见 06_过程/手算稿。</div>
        <table id="ledgerTable"></table></div>
    </section>
    <section id="v2">
      <div class="panel"><h2>v1 → v2 差异与被推翻结论</h2><table id="v2Table"></table></div>
      <div class="panel"><h2>渠道枚举映射前后</h2><table id="chTable"></table></div>
    </section>
    <section id="charts">
      <div class="panel"><h2>图1 质量维度得分对比</h2><img class="chart" src="../04_报告/图1_按质量维度的得分对比.png"></div>
      <div class="panel"><h2>图2 按表记录数与问题数对比</h2><img class="chart" src="../04_报告/图2_按表的记录数与问题数对比.png"></div>
      <div class="panel"><h2>图3 规则命中数排行</h2><img class="chart" src="../04_报告/图3_规则命中数排行.png"></div>
      <div class="panel"><h2>图4 渠道映射前后对比</h2><img class="chart" src="../04_报告/图4_渠道映射前后对比.png"></div>
    </section>
  </main>
  <footer>© 2026 杜维林 · 202364086 · 《人工智能工具应用实践》期末大作业 · 数据为模拟脱敏数据，仅用于教学</footer>
</div>
<script>
const DATA = __PAYLOAD__;
const V = DATA.viz;
function $(id){return document.getElementById(id)}
function doLogin(){
  if($('u').value.trim()==='duweilin' && $('p').value==='20261015'){
    sessionStorage.setItem('dq_login','1');
    $('login').style.display='none'; $('app').style.display='block';
  }else{$('err').textContent='用户名或密码错误，请重试';}
}
function logout(){sessionStorage.removeItem('dq_login');location.reload()}
if(sessionStorage.getItem('dq_login')==='1'){$('login').style.display='none';$('app').style.display='block'}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{
  document.querySelectorAll('nav button').forEach(x=>x.classList.remove('active'));
  document.querySelectorAll('section').forEach(x=>x.classList.remove('active'));
  b.classList.add('active');$(b.dataset.t).classList.add('active');
});
$('kpi').innerHTML=[
  ['订单表记录数',V.table_rows.orders.toLocaleString(),''],
  ['v1 总体质量分',V.total_score.toFixed(2),''],
  ['质量规则数',V.rule_summary.length+3,'warn'],
  ['人工台账行数',V.sample_rows,''],
  ['人工-机器一致率',V.recon_avg+'%','']
].map(x=>`<div class="card"><div class="label">${x[0]}</div><div class="value ${x[2]}">${x[1]}</div></div>`).join('');
$('dimTable').innerHTML='<thead><tr><th>维度</th><th>权重</th><th>命中记录数</th><th>得分</th><th>可视化</th></tr></thead><tbody>'+
 Object.entries(V.dim_scores).map(([k,v])=>{
   const hit=V.rule_summary.filter(r=>r.维度===k).reduce((s,r)=>s+r.命中记录数,0);
   return `<tr><td>${k}</td><td>${(V.weights[k]*100).toFixed(0)}%</td><td>${hit.toLocaleString()}</td><td><b>${v.toFixed(2)}</b></td><td><div class="bar"><div style="width:${v}%"></div></div></td></tr>`;
 }).join('')+'</tbody>';
$('tblTable').innerHTML='<thead><tr><th>表名</th><th>粒度</th><th>记录数</th><th>质量分</th><th>说明</th></tr></thead><tbody>'+
 [['products','一行一个 SKU',V.table_rows.products,'主键唯一，价格均正'],['customers','一行一个客户',V.table_rows.customers,'注册日期多格式、联系方式缺失'],['orders','一行一个订单行',V.table_rows.orders,'六类问题主要分布表']]
 .map(x=>`<tr><td>${x[0]}</td><td>${x[1]}</td><td>${x[2].toLocaleString()}</td><td><span class="badge ${V.table_scores[x[0]]>=95?'b-ok':'b-warn'}">${V.table_scores[x[0]].toFixed(2)}</span></td><td>${x[3]}</td></tr>`).join('')+'</tbody>';
function renderDict(){
  const q=$('q').value.trim().toLowerCase(), ft=$('ft').value;
  const rows=DATA.dictionary.filter(r=>(!ft||r.表名===ft)&&(!q||Object.values(r).join(' ').toLowerCase().includes(q)));
  $('dictTable').innerHTML='<thead><tr><th>表名</th><th>字段名</th><th>业务含义</th><th>类型</th><th>必填</th><th>取值范围</th><th>责任人</th><th>判断依据</th></tr></thead><tbody>'+
   rows.map(r=>`<tr><td>${r.表名}</td><td><b>${r.字段名}</b></td><td>${r.业务含义}</td><td>${r.数据类型}</td><td>${r.是否必填}</td><td>${r.取值范围或约束}</td><td>${r.责任人}</td><td>${r.判断依据}</td></tr>`).join('')+'</tbody>';
}
renderDict();
$('ruleTable').innerHTML='<thead><tr><th>编号</th><th>维度</th><th>规则名称</th><th>命中数</th><th>命中率</th><th>证据行号</th></tr></thead><tbody>'+
 V.rule_summary.map(r=>`<tr><td><b>${r.规则编号}</b></td><td><span class="badge b-info">${r.维度}</span></td><td>${r.规则名称}</td><td>${r.命中记录数.toLocaleString()}</td><td>${r['命中率%']}%</td><td style="font-size:11px">${r.证据行号}</td></tr>`).join('')+
 V.v2_rules.map(r=>`<tr style="background:#FFFCF5"><td><b>${r.规则编号}</b></td><td><span class="badge b-warn">${r.维度} · v2</span></td><td>${r.规则名称}</td><td>${r.命中记录数.toLocaleString()}</td><td>${r['命中率%']}%</td><td>新增规则</td></tr>`).join('')+'</tbody>';
$('ledgerTable').innerHTML='<thead><tr><th>序号</th><th>CSV行号</th><th>order_id</th><th>行号</th><th>下单日期</th><th>金额异常</th><th>孤儿外键</th><th>格式不一致</th><th>判定说明</th></tr></thead><tbody>'+
 DATA.ledger.map(r=>`<tr><td>${r.抽样序号}</td><td>${r.源CSV行号}</td><td>${r.order_id}</td><td>${r.line_no}</td><td>${r.order_date}</td><td>${r['金额异常']==='1'?'<span class="badge b-warn">是</span>':''}</td><td>${r['孤儿外键']==='1'?'<span class="badge b-warn">是</span>':''}</td><td>${r['格式不一致']==='1'?'<span class="badge b-warn">是</span>':''}</td><td>${r.人工判定说明}</td></tr>`).join('')+'</tbody>';
const v2rows=[
 ['订单表记录数',V.table_rows.orders,V.table_rows.orders,'未变'],
 ['渠道枚举种类',7,4,'线上商城/OFFLINE/小程序(尾空格)合并'],
 ['渠道不规范命中数',V.rule_summary.find(r=>r.规则编号==='R12').命中记录数,0,'口径统一，非质量问题消失'],
 ['质量规则数',12,15,'新增R13退款孤儿、R14退款超限、R15偏好渠道缺失'],
 ['客户表字段数',9,11,'新增is_blacklist、prefer_channel'],
 ['退款表记录数',0,200,'新增refunds.csv纳入血缘'],
 ['退款无法关联订单行','不适用',V.refund_orphan,'RF00186—RF00200指向不存在订单行'],
 ['偏好渠道缺失','不适用',V.customers_v2_null_prefer,'缺失率35.92%，纳入完整性巡检']
];
$('v2Table').innerHTML='<thead><tr><th>项目</th><th>v1</th><th>v2</th><th>说明</th></tr></thead><tbody>'+v2rows.map(r=>`<tr><td>${r[0]}</td><td>${r[1]}</td><td><b>${r[2]}</b></td><td>${r[3]}</td></tr>`).join('')+'</tbody>';
$('chTable').innerHTML='<thead><tr><th>渠道写法</th><th>v1 计数</th><th>v2 计数</th></tr></thead><tbody>'+
 Object.keys(V.channel_before).concat(Object.keys(V.channel_after).filter(k=>!(k in V.channel_before)))
 .map(k=>`<tr><td>${JSON.stringify(k)}</td><td>${V.channel_before[k]||0}</td><td>${V.channel_after[k]||0}</td></tr>`).join('')+'</tbody>';
</script>
</body>
</html>
"""
html = html.replace("__PAYLOAD__", payload)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print("APP DONE", OUT, os.path.getsize(OUT))
