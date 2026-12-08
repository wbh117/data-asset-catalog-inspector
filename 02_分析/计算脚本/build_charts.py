# -*- coding: utf-8 -*-
"""生成 4 张图表 HTML（由 Edge 无头截图为 PNG），作者：吴博涵 202364117"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ANA = os.path.join(ROOT, "02_分析")
CH = os.path.join(ROOT, "07_图表")
os.makedirs(CH, exist_ok=True)
S = json.load(open(os.path.join(ANA, "中间结果", "summary.json"), encoding="utf-8"))

CSS = """
<style>
*{box-sizing:border-box}body{margin:0;background:#fff;font-family:"Microsoft YaHei","SimHei",sans-serif;color:#1f2937}
.page{width:1200px;padding:26px 30px 18px}
h1{font-size:22px;margin:0 0 4px}.sub{font-size:13px;color:#64748b;margin:0 0 16px}
.cap{font-size:13px;color:#475569;line-height:1.7;border-top:1px solid #e2e8f0;padding-top:10px;margin-top:10px}
svg{width:1140px;height:auto;display:block}
</style>
"""

dims = ["完整性", "唯一性", "有效性", "一致性", "参照完整性", "及时性"]
v1 = [round(S["dims_v1"][d]["score"], 2) for d in dims]
v2 = [round(S["dims_v2"][d]["score"], 2) for d in dims]

def grouped_bar(series, labels, unit, ymax=100, ylabel="得分（分）"):
    W, H, L, R, T, B = 1140, 500, 78, 24, 30, 74
    iw = (W - L - R) / len(labels)
    s = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg"><rect width="{W}" height="{H}" fill="#fff"/>']
    for g in range(11):
        y = T + (H - T - B) * g / 10
        s.append(f'<line x1="{L}" x2="{W-R}" y1="{y}" y2="{y}" stroke="#e5e7eb"/>')
        s.append(f'<text x="{L-10}" y="{y+4}" text-anchor="end" font-size="13" fill="#64748b">{ymax-g*ymax/10:.0f}</text>')
    for gi, (name, color, vals) in enumerate(series):
        for i, lab in enumerate(labels):
            bw = 30
            x = L + i * iw + iw / 2 - (len(series) * bw) / 2 + gi * bw
            val = vals[i]
            h = (H - T - B) * val / ymax
            y = T + (H - T - B) - h
            s.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw-4}" height="{h:.1f}" fill="{color}" rx="2"/>')
            s.append(f'<text x="{x+(bw-4)/2:.1f}" y="{y-7:.1f}" text-anchor="middle" font-size="12" fill="#334155">{val}</text>')
    for i, lab in enumerate(labels):
        s.append(f'<text x="{L+i*iw+iw/2:.1f}" y="{H-B+26}" text-anchor="middle" font-size="15" fill="#334155">{lab}</text>')
    for gi, (name, color, _) in enumerate(series):
        x = L + gi * 150
        s.append(f'<rect x="{x}" y="4" width="14" height="14" fill="{color}"/>')
        s.append(f'<text x="{x+20}" y="16" font-size="14" fill="#334155">{name}</text>')
    s.append(f'<text x="{L-62}" y="{T-10}" font-size="13" fill="#64748b">{ylabel}</text>')
    s.append(f'<text x="{W-R}" y="{H-8}" text-anchor="end" font-size="13" fill="#64748b">单位：{unit}</text>')
    s.append('</svg>')
    return "".join(s)

chart1 = f"""<div class="page">{CSS}<h1>图1　按质量维度的得分对比（v1 / v2）</h1>
<p class="sub">统计口径：维度得分 = 100 × (1 − 该维度命中数 / 检查数)；巡检基准日 2026-12-01；同一权重体系 20/15/20/15/15/15</p>
{grouped_bar([("v1 原始口径","#2563eb",v1),("v2 变更响应后","#0891b2",v2)], dims, "分（0—100）")}
<p class="cap">图注：v2 有效性由 {S['dims_v1']['有效性']['score']} 升至 {S['dims_v2']['有效性']['score']}，原因是渠道映射使 R08 命中从 1587 降为 0，属口径统一而非录入质量改善；其余五个维度基本不变。该图支持“变更响应须区分口径变化与质量变化”的结论。受样本与规则分母差异限制，维度间不宜直接横向比较绝对高低。</p></div>"""

# 图2：按表记录数与问题数
tabs = ["products", "customers", "orders", "refunds"]
recs = [S["rows"]["products"], S["rows"]["customers"], S["rows"]["orders"], S["rows"]["refunds"]]
prods_hits = 0
cust_hits = S["rules"]["R03"]["hits"] + S["rules"]["R07"]["hits"] + S["rules"]["R17"]["hits"] + S["rules"]["R18"]["hits"]
ord_hits = sum(v["hits_v1"] or 0 for k, v in S["rules"].items() if k != "R03" and k != "R07")
ref_hits = S["rules"]["R15"]["hits"] + S["rules"]["R16"]["hits"] + S["rules"]["R19"]["hits"]
issues = [prods_hits, cust_hits, ord_hits, ref_hits]
chart2 = f"""<div class="page">{CSS}<h1>图2　按表的记录数与问题数对比</h1>
<p class="sub">统计口径：记录数为源表行数；问题数为规则命中次数（同一行可命中多条规则，故不等于去重问题行数）；v2 含退款表</p>
{grouped_bar([("记录数（行）","#2563eb",recs),("规则命中数（次）","#f59e0b",issues)], tabs, "行 / 次", ymax=26000, ylabel="数量")}
<p class="cap">图注：orders 表占全部记录数的 89.7%，命中数最高，是整改主战场；customers 表记录数仅 2500 行但邮箱/注册日期两类问题合计 {cust_hits} 次，单行问题密度高于订单表。该图支持“优先治理订单表、同时修复客户主数据格式”的建议。products 表在 v1/v2 规则集中无独立命中（品类别名问题列为待确认，未计入）。</p></div>"""

# 图3：规则命中数 TOP10（横向条形）
top = sorted([(k, v["hits"], v["name"]) for k, v in S["rules"].items()], key=lambda x: -x[1])[:10]
W, H, L, T, rowh = 1140, 560, 210, 50, 44
bars = []
mx = max(x[1] for x in top)
for i, (rid, hits, name) in enumerate(top):
    y = T + i * rowh
    w = (W - L - 110) * hits / mx
    bars.append(f'<text x="{L-10}" y="{y+20}" text-anchor="end" font-size="14" fill="#334155">{rid} {name}</text>')
    bars.append(f'<rect x="{L}" y="{y+4}" width="{w:.1f}" height="24" fill="#0ea5e9" rx="2"/>')
    bars.append(f'<text x="{L+w+8:.1f}" y="{y+22}" font-size="13" fill="#334155">{hits}</text>')
chart3 = f"""<div class="page">{CSS}<h1>图3　规则命中数 TOP10（v2）</h1>
<p class="sub">统计口径：按 v2 巡检结果排序；分母因规则而异，命中数不可直接跨规则比较严重程度</p>
<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg"><rect width="{W}" height="{H}" fill="#fff"/>
<line x1="{L}" x2="{L}" y1="30" y2="{H-40}" stroke="#94a3b8"/>
{''.join(bars)}
<text x="{L}" y="{H-12}" font-size="13" fill="#64748b">单位：命中次数（次）</text></svg>
<p class="cap">图注：R01/R02/R18/R20 四类空值与非正数值问题位居前列，说明“必填约束缺失”与“业务正常空值未区分”是主要矛盾。该图支持“先补必填口径与枚举标准，再处理金额勾稽”的整改顺序。受规则分母差异影响，TOP 排名不建议用作跨表的严重性排序。</p></div>"""

# 图4：渠道原始取值分布与映射
ch = sorted(S["channels"].items(), key=lambda x: -x[1])
W, H, L, T, rowh = 1140, 430, 220, 60, 44
mx = max(v for _, v in ch)
bars4 = []
cmap = S["channel_map"]
for i, (k, v) in enumerate(ch):
    y = T + i * rowh
    w = (W - L - 170) * v / mx
    new = cmap.get(k, k)
    bars4.append(f'<text x="{L-10}" y="{y+20}" text-anchor="end" font-size="14" fill="#334155">{k.strip()!r}</text>')
    bars4.append(f'<rect x="{L}" y="{y+4}" width="{w:.1f}" height="24" fill="{"#94a3b8" if new!=k.strip() else "#2563eb"}" rx="2"/>')
    bars4.append(f'<text x="{L+w+8:.1f}" y="{y+22}" font-size="13" fill="#334155">{v}</text>')
    bars4.append(f'<text x="{W-140}" y="{y+22}" font-size="13" fill="#64748b">→ {new}</text>')
chart4 = f"""<div class="page">{CSS}<h1>图4　渠道取值分布与 v2 映射去向</h1>
<p class="sub">统计口径：v1 原始 orders.channel 全部 7 种写法，按 channel_map.csv 映射；灰色条为被规范化写法，合计 1587 行</p>
<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg"><rect width="{W}" height="{H}" fill="#fff"/>
<text x="{L}" y="34" font-size="13" fill="#64748b">原始写法</text><text x="{W-360}" y="34" font-size="13" fill="#64748b">行数</text><text x="{W-140}" y="34" font-size="13" fill="#64748b">映射后标准值</text>
{''.join(bars4)}
<text x="{L}" y="{H-12}" font-size="13" fill="#64748b">单位：行</text></svg>
<p class="cap">图注：7 种原始写法中，线上商城（809）、OFFLINE（264）、“小程序 ”带尾空格（514）共 1587 行被映射。映射后 R08 命中归零，但这是口径统一的结果，不是源表质量问题消失。该图直接支持“历史结论被推翻”的判定。</p></div>"""

HEAD = '<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>chart</title>'

for name, body in [("图1_按质量维度的得分对比.html", chart1), ("图2_按表的记录数与问题数对比.html", chart2),
                   ("图3_规则命中数TOP10.html", chart3), ("图4_渠道取值分布与映射.html", chart4)]:
    with open(os.path.join(CH, name), "w", encoding="utf-8") as f:
        f.write(HEAD + body + "</html>")
print("chart html written:", CH)
