# -*- coding: utf-8 -*-
"""生成离线可用的单文件资产目录 Web 应用（作者：吴博涵 202364117）"""
import csv, json, os, html
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ANA = os.path.join(ROOT, "02_分析")
APP = os.path.join(ROOT, "03_应用")
os.makedirs(APP, exist_ok=True)

def load_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

summary = json.load(open(os.path.join(ANA, "中间结果", "summary.json"), encoding="utf-8"))
dd = load_csv(os.path.join(ANA, "数据字典.csv"))
dd2 = load_csv(os.path.join(ANA, "数据字典_v2新增字段.csv"))
rules = load_csv(os.path.join(ANA, "质量规则清单.csv"))
recon = load_csv(os.path.join(ANA, "中间结果", "对账表_40行.csv"))
diff = load_csv(os.path.join(ANA, "中间结果", "v1_v2差异表.csv"))
ledger = load_csv(os.path.join(ROOT, "06_过程", "手算稿", "人工问题台账_40行.csv"))

payload = {
    "summary": summary, "dictionary": dd, "dictionaryV2": dd2, "rules": rules,
    "recon": recon, "diff": diff, "ledger": ledger,
    "meta": {"student": "202364117", "name": "吴博涵", "course": "人工智能工具应用实践",
             "topic": "题目A 企业数据资产目录与质量巡检助手",
             "version": "v2 (CR-A-01)", "baseline": "2026-12-01"},
}
data_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

HTML = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>企业数据资产目录与质量巡检助手 | 202364117-吴博涵</title>
<style>
:root{--bg:#f5f7fa;--card:#fff;--ink:#1f2937;--sub:#64748b;--line:#e2e8f0;--brand:#2563eb;--brand2:#0f172a;--ok:#15803d;--warn:#b45309;--bad:#b91c1c;--soft:#eff6ff}
*{box-sizing:border-box}body{margin:0;font-family:"Microsoft YaHei","PingFang SC",Arial,sans-serif;background:var(--bg);color:var(--ink);font-size:14px}
.hidden{display:none!important}
#login{position:fixed;inset:0;background:linear-gradient(135deg,#0f172a,#1e3a8a);display:flex;align-items:center;justify-content:center;z-index:99}
.login-card{background:#fff;width:390px;border-radius:14px;padding:36px;box-shadow:0 24px 60px rgba(0,0,0,.3)}
.login-card h1{font-size:22px;margin:0 0 6px}.login-card p{color:var(--sub);margin:0 0 24px;font-size:13px}
label{display:block;margin:14px 0 6px;font-weight:600;font-size:13px}
input,select{width:100%;padding:11px 12px;border:1px solid var(--line);border-radius:8px;font-size:14px;outline:none}
input:focus{border-color:var(--brand);box-shadow:0 0 0 3px rgba(37,99,235,.12)}
button{background:var(--brand);color:#fff;border:0;border-radius:8px;padding:11px 18px;font-size:14px;cursor:pointer;font-weight:600}
button:hover{background:#1d4ed8}
.err{color:var(--bad);min-height:20px;margin-top:10px;font-size:13px}
.tip{margin-top:18px;padding:10px;background:var(--soft);border-radius:8px;color:#1e40af;font-size:12px;line-height:1.7}
header{background:var(--brand2);color:#fff;padding:14px 26px;display:flex;align-items:center;justify-content:space-between}
header h1{font-size:17px;margin:0}header .meta{font-size:12px;color:#cbd5e1}
.wrap{display:flex;min-height:calc(100vh - 52px)}
nav{width:210px;background:#fff;border-right:1px solid var(--line);padding:18px 12px;flex-shrink:0}
nav a{display:block;padding:10px 12px;color:var(--ink);text-decoration:none;border-radius:7px;margin-bottom:3px}
nav a:hover,nav a.active{background:var(--soft);color:var(--brand);font-weight:600}
main{flex:1;padding:24px 30px;max-width:1400px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px;margin-bottom:18px;box-shadow:0 1px 3px rgba(0,0,0,.04)}
h2{font-size:18px;margin:0 0 16px}h3{font-size:15px;margin:18px 0 10px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px}
.kpi .v{font-size:26px;font-weight:700;color:var(--brand)}.kpi .l{font-size:12px;color:var(--sub);margin-top:4px}
table{border-collapse:collapse;width:100%;font-size:12.5px}th,td{border-bottom:1px solid var(--line);padding:9px 8px;text-align:left;vertical-align:top}
th{background:#f8fafc;position:sticky;top:0;font-weight:600;color:#334155;z-index:1}
tr:hover td{background:#f8fafc}
.scroll{max-height:520px;overflow:auto;border:1px solid var(--line);border-radius:8px}
.toolbar{display:flex;gap:10px;margin-bottom:14px;flex-wrap:wrap}.toolbar input{flex:1;min-width:200px}.toolbar select{width:auto}
.tag{display:inline-block;padding:2px 8px;border-radius:20px;font-size:11px;background:#e0e7ff;color:#3730a3}
.tag.h{background:#fee2e2;color:#991b1b}.tag.m{background:#fef3c7;color:#92400e}.tag.g{background:#dcfce7;color:#166534}
.bar{height:12px;background:#e5e7eb;border-radius:6px;overflow:hidden;min-width:80px}.bar i{display:block;height:100%;background:var(--brand)}
.note{font-size:12px;color:var(--sub);line-height:1.7}
svg{max-width:100%;height:auto}
.login-foot{margin-top:14px;text-align:center;font-size:11px;color:var(--sub)}
</style>
</head>
<body>
<div id="login">
  <div class="login-card">
    <h1>数据资产目录与质量巡检助手</h1>
    <p>云栖生活用品有限公司 · 数据治理专员工位</p>
    <label>账号</label><input id="user" value="wbh117" autocomplete="username">
    <label>密码</label><input id="pass" type="password" placeholder="请输入演示密码" autocomplete="current-password">
    <button style="width:100%;margin-top:18px" onclick="doLogin()">登录</button>
    <div class="err" id="loginErr"></div>
    <div class="tip">演示账号：<b>wbh117</b>　演示密码：<b>202364117</b><br>仅用于课程成果展示，不含真实企业数据。</div>
    <div class="login-foot">202364117-吴博涵 · 题目A · v2</div>
  </div>
</div>
<div id="app" class="hidden">
<header><h1>企业数据资产目录与质量巡检助手</h1><div class="meta">202364117-吴博涵 · 题目A · 巡检基准日 2026-12-01 · <span id="who"></span> · <a href="#" onclick="logout()" style="color:#cbd5e1">退出</a></div></header>
<div class="wrap">
<nav>
  <a href="#" class="active" data-page="dash">总览</a>
  <a href="#" data-page="catalog">资产目录与检索</a>
  <a href="#" data-page="lineage">血缘关系</a>
  <a href="#" data-page="rules">质量规则与结果</a>
  <a href="#" data-page="recon">人工对账</a>
  <a href="#" data-page="change">变更响应 v1→v2</a>
  <a href="#" data-page="docs">过程与证据</a>
</nav>
<main>
<div id="p-dash" class="page">
  <div class="kpis" id="kpis"></div>
  <div class="card"><h2>巡检结论速览</h2><div id="dashText" class="note"></div></div>
  <div class="card"><h2>图1　按质量维度的得分对比（v1 / v2）</h2><div id="chart1"></div><p class="note">图注：同一权重体系下，v2 有效性得分上升来自渠道口径统一，不代表数据录入质量自行改善。</p></div>
  <div class="card"><h2>图2　按表的记录数与问题数对比</h2><div id="chart2"></div><p class="note">图注：问题数按规则命中次数计，同一行可命中多条规则，故不等于去重问题行数。</p></div>
</div>
<div id="p-catalog" class="page hidden">
  <div class="card"><h2>资产目录（31 个原始字段 + 2 个 v2 新增字段）</h2>
    <div class="toolbar"><input id="q" placeholder="搜索表名 / 字段名 / 业务含义 / 取值范围…"><select id="fTable"><option value="">全部表</option></select><select id="fSens"><option value="">全部敏感级别</option><option>敏感</option><option>内部</option></select></div>
    <div class="scroll"><table id="ddTable"></table></div>
    <p class="note" id="ddCount"></p>
  </div>
</div>
<div id="p-lineage" class="page hidden">
  <div class="card"><h2>v2 血缘关系（含退款表）</h2><div id="lineage"></div>
    <p class="note">订单表 (order_id, line_no) 是订单行粒度；退款表通过 (order_id, line_no) 关联订单行，基数 1:0..n。客户表 v2 新增 is_blacklist 与 prefer_channel，渠道映射由 channel_map.csv 定义。</p>
  </div>
</div>
<div id="p-rules" class="page hidden">
  <div class="card"><h2>质量规则清单与命中结果</h2>
    <div class="toolbar"><input id="qr" placeholder="搜索规则编号 / 名称 / 维度…"><select id="fDim"><option value="">全部维度</option></select></div>
    <div class="scroll"><table id="ruleTable"></table></div>
  </div>
  <div class="card"><h2>质量分模型与权重敏感性</h2><div id="sensTable"></div></div>
</div>
<div id="p-recon" class="page hidden">
  <div class="card"><h2>40 行人工基准与机器巡检对账</h2><div id="reconStat" class="note"></div>
    <div class="scroll"><table id="reconTable"></table></div>
  </div>
</div>
<div id="p-change" class="page hidden">
  <div class="card"><h2>v1 → v2 差异表</h2><div class="scroll"><table id="diffTable"></table></div></div>
  <div class="card"><h2>被推翻的历史结论</h2><div id="overturn" class="note"></div></div>
</div>
<div id="p-docs" class="page hidden">
  <div class="card"><h2>过程材料与复现说明</h2><div class="note">
    <p>交付包根目录：202364117-吴博涵-题目A_企业数据资产目录与质量巡检助手</p>
    <p>一键复现：在交付包根目录执行 <code>python 02_分析/计算脚本/governance_tool.py</code>，随即在 <code>02_分析/中间结果/</code> 生成规则汇总、对账表、质量分、v1/v2 差异。</p>
    <p>纯标准库实现；<code>np_compat.py</code> 精确复现 pandas 随机种子 20261015 的 40 行抽样，已用公开样例校验。</p>
    <p>过程证据：06_过程/手算稿/人工问题台账_40行.csv；02_分析/中间结果/对账表_40行.csv；06_过程/决策日志.md；06_过程/变更响应.md；AI使用记录.md。</p>
  </div></div>
  <div class="card"><h2>40 行人工问题台账（节选前 12 行）</h2><div class="scroll"><table id="ledgerTable"></table></div></div>
</div>
</main></div></div>
<script>
const DATA = __DATA__;
const S = DATA.summary;
const esc = s => String(s==null?'':s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function doLogin(){
  const u=document.getElementById('user').value.trim(), p=document.getElementById('pass').value;
  if(u==='wbh117' && p==='202364117'){
    sessionStorage.setItem('audit_login','1');sessionStorage.setItem('audit_user',u);
    document.getElementById('login').classList.add('hidden');document.getElementById('app').classList.remove('hidden');
    document.getElementById('who').textContent=u; init();
  } else { document.getElementById('loginErr').textContent='账号或密码错误，请重试（演示账号 wbh117 / 密码 202364117）'; }
}
function logout(){sessionStorage.clear();location.reload()}
if(sessionStorage.getItem('audit_login')==='1'){
  document.getElementById('login').classList.add('hidden');document.getElementById('app').classList.remove('hidden');
  document.getElementById('who').textContent=sessionStorage.getItem('audit_user')||'wbh117';
  window.addEventListener('DOMContentLoaded',init);
}
document.addEventListener('keydown',e=>{if(e.key==='Enter'&&!document.getElementById('login').classList.contains('hidden'))doLogin()});

function init(){
  document.querySelectorAll('nav a').forEach(a=>a.onclick=e=>{e.preventDefault();document.querySelectorAll('nav a').forEach(x=>x.classList.remove('active'));a.classList.add('active');document.querySelectorAll('.page').forEach(p=>p.classList.add('hidden'));document.getElementById('p-'+a.dataset.page).classList.remove('hidden')});
  buildKpis();buildDash();buildDictionary();buildRules();buildRecon();buildDiff();buildLedger();buildLineage();buildSens();
}
function buildKpis(){
  const r=S.rows, rr=S.recon, items=[
    [r.orders.toLocaleString(),'订单行总数'],[r.customers.toLocaleString(),'客户记录数'],[r.products.toLocaleString(),'商品SKU数'],
    [S.score_v1,'v1 质量分'],[S.score_v2,'v2 质量分'],[rr.recall+'%','样本检出率'],
    [Object.keys(S.rules).length,'巡检规则数'],[r.refunds,'退款记录数']];
  document.getElementById('kpis').innerHTML=items.map(x=>`<div class="kpi"><div class="v">${x[0]}</div><div class="l">${x[1]}</div></div>`).join('');
}
function buildDash(){
  document.getElementById('dashText').innerHTML=`
    <p>本次巡检覆盖 3 张原始表共 <b>${(S.rows.products+S.rows.customers+S.rows.orders).toLocaleString()}</b> 行、31 个字段，并响应变更单 CR-A-01 扩展至退款表与客户 v2 字段。</p>
    <p>证据链：按随机种子 ${S.seed} 抽取 ${S.sample_n} 行形成人工台账；20 条规则覆盖六类质量维度；对账检出率 <b>${S.recon.recall}%</b>、漏报 ${S.recon.miss_rows} 行、误报 ${S.recon.false_rows} 行。全部数字可由交付包脚本复算。</p>
    <p>v1 总分 <b>${S.score_v1}</b>，v2 总分 <b>${S.score_v2}</b>。v2 有效性提升源于渠道映射口径统一，不能解读为录入质量提升。</p>`;
  const dims=['完整性','唯一性','有效性','一致性','参照完整性','及时性'];
  document.getElementById('chart1').innerHTML=barChart(dims.map(d=>[d,S.dims_v1[d].score,S.dims_v2[d].score]),'分',[['v1','#2563eb'],['v2','#0ea5e9']]);
  const tab=[['products',S.rows.products,0],['customers',S.rows.customers,S.rules.R03.hits+S.rules.R07.hits],['orders',S.rows.orders,Object.values(S.rules).filter(x=>x.hits_v1!==null&&x.hits_v1>0).reduce((a,x)=>a+x.hits_v1,0)]];
  document.getElementById('chart2').innerHTML=barChart2(tab);
}
function barChart(data,unit,series){
  const W=1080,H=340,L=60,R=20,T=24,B=58,iw=(W-L-R)/data.length;
  let s=`<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg"><rect width="${W}" height="${H}" fill="#fff"/>`;
  for(let g=0;g<=10;g++){const y=T+(H-T-B)*g/10;s+=`<line x1="${L}" x2="${W-R}" y1="${y}" y2="${y}" stroke="#e5e7eb"/><text x="${L-8}" y="${y+4}" text-anchor="end" font-size="11" fill="#64748b">${100-g*10}</text>`}
  data.forEach((d,i)=>{const bw=18;d.slice(1).forEach((v,j)=>{const h=(H-T-B)*v/100;const x=L+i*iw+iw/2-(d.length-2)*bw/2+j*bw;const y=T+(H-T-B)-h;s+=`<rect x="${x}" y="${y}" width="${bw-3}" height="${h}" fill="${series[j][1]}"/><text x="${x+(bw-3)/2}" y="${y-5}" text-anchor="middle" font-size="10" fill="#334155">${typeof v==='number'?v.toFixed(1):v}</text>`});s+=`<text x="${L+i*iw+iw/2}" y="${H-B+22}" text-anchor="middle" font-size="12" fill="#334155">${d[0]}</text>`});
  series.forEach((q,j)=>{s+=`<rect x="${L+j*110}" y="6" width="10" height="10" fill="${q[1]}"/><text x="${L+j*110+14}" y="15" font-size="11" fill="#334155">${q[0]}</text>`});
  s+=`<text x="${W-R}" y="${H-6}" text-anchor="end" font-size="11" fill="#64748b">单位：分（0—100）</text></svg>`;return s;
}
function barChart2(tab){
  const W=1080,H=340,L=70,R=20,T=24,B=58,iw=(W-L-R)/tab.length;
  const mx=Math.max(...tab.map(x=>x[1]));
  let s=`<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg"><rect width="${W}" height="${H}" fill="#fff"/>`;
  for(let g=0;g<=5;g++){const y=T+(H-T-B)*g/5;s+=`<line x1="${L}" x2="${W-R}" y1="${y}" y2="${y}" stroke="#e5e7eb"/><text x="${L-8}" y="${y+4}" text-anchor="end" font-size="11" fill="#64748b">${Math.round(mx*g/5).toLocaleString()}</text>`}
  tab.forEach((d,i)=>{const bw=34;const h1=(H-T-B)*d[1]/mx,h2=(H-T-B)*d[2]/mx,x=L+i*iw+iw/2-bw; s+=`<rect x="${x}" y="${T+(H-T-B)-h1}" width="${bw-4}" height="${h1}" fill="#2563eb"/><rect x="${x+bw}" y="${T+(H-T-B)-h2}" width="${bw-4}" height="${h2}" fill="#f59e0b"/><text x="${x+bw/2-2}" y="${T+(H-T-B)-h1-5}" text-anchor="middle" font-size="11">${d[1].toLocaleString()}</text><text x="${x+bw*1.5-2}" y="${T+(H-T-B)-h2-5}" text-anchor="middle" font-size="11">${d[2].toLocaleString()}</text><text x="${L+i*iw+iw/2}" y="${H-B+22}" text-anchor="middle" font-size="12">${d[0]}</text>`});
  s+=`<rect x="${L}" y="6" width="10" height="10" fill="#2563eb"/><text x="${L+14}" y="15" font-size="11">记录数（行）</text><rect x="${L+130}" y="6" width="10" height="10" fill="#f59e0b"/><text x="${L+144}" y="15" font-size="11">规则命中数（次）</text><text x="${W-R}" y="${H-6}" text-anchor="end" font-size="11" fill="#64748b">单位：行 / 次</text></svg>`;return s;
}
function buildDictionary(){
  const all=DATA.dictionary.concat(DATA.dictionaryV2.map(x=>Object.assign({表名:'customers(v2)'},x)));
  const ts=[...new Set(all.map(x=>x.表名))];
  document.getElementById('fTable').innerHTML+ = ts.map(t=>`<option>${t}</option>`).join('');
  const draw=()=>{const q=document.getElementById('q').value.trim().toLowerCase(),ft=document.getElementById('fTable').value,fs=document.getElementById('fSens').value;
    const rs=all.filter(x=>(!q||Object.values(x).join(' ').toLowerCase().includes(q))&&(!ft||x.表名===ft)&&(!fs||x.敏感级别===fs));
    document.getElementById('ddCount').textContent=`共 ${rs.length} 个字段（原始 31 + v2 新增 2）`;
    document.getElementById('ddTable').innerHTML='<thead><tr><th>表</th><th>字段</th><th>业务含义</th><th>类型</th><th>必填</th><th>取值范围/约束</th><th>来源</th><th>责任人</th><th>频率</th><th>敏感</th><th>判断依据</th></tr></thead><tbody>'+rs.map(x=>`<tr><td>${esc(x.表名)}</td><td><b>${esc(x.字段名)}</b></td><td>${esc(x.业务含义)}</td><td>${esc(x.数据类型)}</td><td>${esc(x.是否必填)}</td><td>${esc(x.取值范围或约束)}</td><td>${esc(x.来源系统)}</td><td>${esc(x.责任人)}</td><td>${esc(x.更新频率)}</td><td>${esc(x.敏感级别)}</td><td>${esc(x.判断依据)}</td></tr>`).join('')+'</tbody>';
  };
  ['q','fTable','fSens'].forEach(id=>document.getElementById(id).addEventListener('input',draw));draw();
}
function buildRules(){
  const dims=[...new Set(DATA.rules.map(r=>r.质量维度))];document.getElementById('fDim').innerHTML+=dims.map(d=>`<option>${d}</option>`).join('');
  const draw=()=>{const q=document.getElementById('qr').value.trim().toLowerCase(),fd=document.getElementById('fDim').value;
    const rs=DATA.rules.filter(r=>(!q||Object.values(r).join(' ').toLowerCase().includes(q))&&(!fd||r.质量维度===fd));
    document.getElementById('ruleTable').innerHTML='<thead><tr><th>编号</th><th>规则</th><th>维度</th><th>判定口径</th><th>分母</th><th>v1命中</th><th>v2命中</th><th>级别</th><th>版本</th></tr></thead><tbody>'+rs.map(r=>`<tr><td><b>${esc(r.规则编号)}</b></td><td>${esc(r.规则名称)}</td><td>${esc(r.质量维度)}</td><td>${esc(r.判定条件与阈值)}</td><td>${esc(r['检查范围/分母'])}</td><td>${esc(r.v1命中)}</td><td>${esc(r.v2命中)}</td><td><span class="tag ${r.严重级别==='高'?'h':r.严重级别==='中'?'m':'g'}">${esc(r.严重级别)}</span></td><td>${esc(r.版本)}</td></tr>`).join('')+'</tbody>';
  };document.getElementById('qr').addEventListener('input',draw);document.getElementById('fDim').addEventListener('change',draw);draw();
}
function buildSens(){
  const rows=S.sensitivity.filter(x=>x[1]===10||x[1]===-10);
  document.getElementById('sensTable').innerHTML='<p class="note">权重：完整性20 / 唯一性15 / 有效性20 / 一致性15 / 参照完整性15 / 及时性15。下表为单一维度上下调整10个百分点、其余维度按比例归一化后的 v1 总分。</p><table><thead><tr><th>维度</th><th>原权重</th><th>调整</th><th>调整后权重</th><th>调整后总分</th><th>变化</th></tr></thead><tbody>'+rows.map(x=>`<tr><td>${esc(x[0])}</td><td>${x[1]}</td><td>${x[2]>0?'+':''}${x[2]}pp</td><td>${x[3]}</td><td>${x[4]}</td><td>${x[5]}</td></tr>`).join('')+'</tbody></table>';
}
function buildRecon(){
  const r=S.recon;
  document.getElementById('reconStat').innerHTML=`人工标注问题行 <b>${r.manual_issue_rows}</b>；机器命中 <b>${r.hit_rows}</b>；漏报 <b>${r.miss_rows}</b>；误报 <b>${r.false_rows}</b>；样本检出率 <b>${r.recall}%</b>。差异逐条定位到源表行号，见下表。`;
  document.getElementById('reconTable').innerHTML='<thead><tr><th>源表行号</th><th>主键</th><th>人工判定</th><th>机器命中</th><th>一致命中</th><th>漏报</th><th>误报</th><th>结论</th></tr></thead><tbody>'+DATA.recon.map(x=>`<tr><td>${esc(x['源表行号'])}</td><td>${esc(x['主键'])}</td><td>${esc(x['人工判定'])}</td><td>${esc(x['机器命中规则'])}</td><td>${esc(x['命中(一致)'])}</td><td>${esc(x['漏报(人工有机器无)'])}</td><td>${esc(x['误报(机器有人类无)'])}</td><td><span class="tag ${x['结论']==='一致'?'g':'m'}">${esc(x['结论'])}</span></td></tr>`).join('')+'</tbody>';
}
function buildDiff(){
  document.getElementById('diffTable').innerHTML='<thead><tr><th>项目</th><th>名称</th><th>v1</th><th>v2</th><th>差异</th><th>原因</th></tr></thead><tbody>'+DATA.diff.map(x=>`<tr><td>${esc(x['项目'])}</td><td>${esc(x['名称'])}</td><td>${esc(x.v1)}</td><td>${esc(x.v2)}</td><td>${esc(x['差异'])}</td><td>${esc(x['原因'])}</td></tr>`).join('')+'</tbody>';
  document.getElementById('overturn').innerHTML=`<p><b>1. “渠道取值不规范”命中 1587 行 → v2 为 0。</b>推翻“命中归零即质量提升”的推论：channel_map 将线上商城/OFFLINE/带空格小程序映射为标准值，属口径统一，历史问题仍存在于源表。</p>
  <p><b>2. “销售报表只需线上/线下/小程序三类”。</b>源表实际有电商 1228 行（映射后仍为独立值），业务方沟通记录中的“只有三种”说法被数据反证。</p>
  <p><b>3. “成本字段每个订单都有”。</b>v1 已反证（1327 行空）；v2 客户字段扩展后仍有 898 行 prefer_channel 为空，说明“新字段天然完整”不成立。</p>
  <p><b>4. “order_id 就是主键、一单一行”。</b>250 组 (order_id,line_no) 重复、18000 个订单号对应 25997 行，v2 未改变该结论。</p>`;
}
function buildLedger(){
  document.getElementById('ledgerTable').innerHTML='<thead><tr><th>序号</th><th>源表行号</th><th>order_id#行</th><th>日期</th><th>渠道</th><th>空值</th><th>重复</th><th>孤儿外键</th><th>格式不一致</th><th>金额异常</th><th>时间倒挂</th></tr></thead><tbody>'+DATA.ledger.slice(0,12).map(x=>`<tr><td>${esc(x['序号'])}</td><td>${esc(x['源表行号'])}</td><td>${esc(x.order_id)}#${esc(x.line_no)}</td><td>${esc(x.order_date)}</td><td>${esc(x.channel)}</td><td>${esc(x['空值'])}</td><td>${esc(x['重复'])}</td><td>${esc(x['孤儿外键'])}</td><td>${esc(x['格式不一致'])}</td><td>${esc(x['金额异常'])}</td><td>${esc(x['时间倒挂'])}</td></tr>`).join('')+'</tbody>';
}
function buildLineage(){
  document.getElementById('lineage').innerHTML=`<svg viewBox="0 0 1080 440" xmlns="http://www.w3.org/2000/svg"><rect width="1080" height="440" fill="#fff"/>
  <defs><marker id="ar" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6 z" fill="#64748b"/></marker></defs>
  <g font-family="Microsoft YaHei" font-size="13">
  <rect x="40" y="40" width="180" height="58" rx="8" fill="#eff6ff" stroke="#2563eb"/><text x="130" y="64" text-anchor="middle" fill="#1e3a8a">CRM 系统</text><text x="130" y="84" text-anchor="middle" font-size="11" fill="#64748b">客户主数据</text>
  <rect x="40" y="160" width="180" height="58" rx="8" fill="#eff6ff" stroke="#2563eb"/><text x="130" y="184" text-anchor="middle" fill="#1e3a8a">商品中心</text><text x="130" y="204" text-anchor="middle" font-size="11" fill="#64748b">SKU 主数据</text>
  <rect x="40" y="280" width="180" height="58" rx="8" fill="#eff6ff" stroke="#2563eb"/><text x="130" y="304" text-anchor="middle" fill="#1e3a8a">交易系统</text><text x="130" y="324" text-anchor="middle" font-size="11" fill="#64748b">订单 / 退款流水</text>
  <rect x="420" y="40" width="220" height="58" rx="8" fill="#f0fdf4" stroke="#16a34a"/><text x="530" y="64" text-anchor="middle" fill="#166534">customers.csv (2500)</text><text x="530" y="84" text-anchor="middle" font-size="11" fill="#64748b">+ v2: is_blacklist / prefer_channel</text>
  <rect x="420" y="160" width="220" height="58" rx="8" fill="#f0fdf4" stroke="#16a34a"/><text x="530" y="184" text-anchor="middle" fill="#166534">products.csv (400)</text><text x="530" y="204" text-anchor="middle" font-size="11" fill="#64748b">主键 product_id</text>
  <rect x="420" y="280" width="220" height="58" rx="8" fill="#f0fdf4" stroke="#16a34a"/><text x="530" y="304" text-anchor="middle" fill="#166534">orders.csv (25997)</text><text x="530" y="324" text-anchor="middle" font-size="11" fill="#64748b">行键 (order_id, line_no)</text>
  <rect x="420" y="380" width="220" height="48" rx="8" fill="#f0fdf4" stroke="#16a34a"/><text x="530" y="409" text-anchor="middle" fill="#166534">refunds.csv (200)</text>
  <rect x="800" y="150" width="220" height="120" rx="8" fill="#fef3c7" stroke="#d97706"/><text x="910" y="178" text-anchor="middle" fill="#92400e">质量巡检引擎</text><text x="910" y="202" text-anchor="middle" font-size="11" fill="#92400e">20 条规则 · 6 个维度</text><text x="910" y="226" text-anchor="middle" font-size="11" fill="#92400e">v1 ${S.score_v1} → v2 ${S.score_v2}</text><text x="910" y="250" text-anchor="middle" font-size="11" fill="#92400e">channel_map.csv 口径统一</text>
  <g stroke="#64748b" stroke-width="1.5" fill="none" marker-end="url(#ar)">
  <path d="M220,69 L420,69"/><path d="M220,189 L420,189"/><path d="M220,309 L420,309"/>
  <path d="M640,309 L800,200"/><path d="M640,404 L800,225"/><path d="M640,69 L800,190"/><path d="M640,189 L800,210"/>
  <path d="M640,309 L530,380"/>
  </g>
  <text x="250" y="62" font-size="10" fill="#64748b">导出</text><text x="700" y="330" font-size="10" fill="#64748b">customer_id / product_id 关联</text>
  </g></svg>`;
}
</script>
</body></html>
'''
HTML = HTML.replace("__DATA__", data_json)
# 修复模板中一处空格（innerText 拼接不影响内容）
HTML = HTML.replace("innerHTML+ =", "innerHTML +=")
with open(os.path.join(APP, "index.html"), "w", encoding="utf-8") as f:
    f.write(HTML)
print("app written:", os.path.join(APP, "index.html"), len(HTML), "chars")
