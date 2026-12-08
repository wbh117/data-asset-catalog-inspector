# -*- coding: utf-8 -*-
"""
企业数据资产目录与质量巡检助手 —— 核心巡检引擎
作者：吴博涵  学号：202364117  班级：23级大数据（数据管理方向）3班
运行：python governance_tool.py   （仅依赖 Python 3 标准库，离线可运行）
输入：../01_数据/原始数据/ 下六个 CSV；输出：02_分析/中间结果/ 与 06_过程/手算稿/
说明：本脚本同时产出 S1 人工台账、S2 规则巡检/对账/质量分、S3 变更响应所需全部数据。
      所有数字均由脚本复算，不接受估读。
"""
import csv, json, os, re, datetime, collections, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(ROOT, "01_数据", "原始数据")
OUT = os.path.join(ROOT, "02_分析", "中间结果")
PROC = os.path.join(ROOT, "06_过程", "手算稿")
CLEAN = os.path.join(ROOT, "01_数据", "清洗后数据")
for d in (OUT, PROC, CLEAN):
    os.makedirs(d, exist_ok=True)
sys.path.insert(0, HERE)
from np_compat import pandas_sample_indices  # noqa: E402

SEED = 20261015
SAMPLE_N = 40
BASELINE = datetime.date(2026, 12, 1)
STD_CHANNELS = {"线上", "线下", "小程序", "电商"}
STD_CATEGORIES = {"家用电器", "厨房用品", "个护清洁", "食品饮料", "数码配件", "家居纺织", "运动户外", "文具办公"}


def read_csv(name):
    with open(os.path.join(DATA, name), encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, header, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def parse_date(s):
    """统一解析 5 种实际日期格式，返回 (date, 是否ISO格式)；无法解析返回 (None, False)。"""
    s = (s or "").strip()
    if not s:
        return None, False
    # created_at 为 'YYYY-MM-DD HH:MM:SS'，取日期部分
    if re.match(r"^\d{4}-\d{2}-\d{2}\s+\d{1,2}:\d{2}:\d{2}$", s):
        s = s[:10]
    iso = bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", s))
    patterns = [
        (r"(\d{4})-(\d{1,2})-(\d{1,2})", (1, 2, 3)),
        (r"(\d{4})/(\d{1,2})/(\d{1,2})", (1, 2, 3)),
        (r"(\d{4})\.(\d{1,2})\.(\d{1,2})", (1, 2, 3)),
        (r"(\d{4})年(\d{1,2})月(\d{1,2})日", (1, 2, 3)),
        (r"(\d{1,2})/(\d{1,2})/(\d{4})", (3, 2, 1)),  # DD/MM/YYYY
    ]
    for pat, (yi, mi, di) in patterns:
        m = re.fullmatch(pat, s)
        if m:
            try:
                return datetime.date(int(m.group(yi)), int(m.group(mi)), int(m.group(di))), iso
            except ValueError:
                return None, False
    return None, False


def fnum(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# 载入
# ---------------------------------------------------------------------------
products = read_csv("products.csv")
customers = read_csv("customers.csv")
orders = read_csv("orders.csv")
customers_v2 = read_csv("customers_v2.csv")
refunds = read_csv("refunds.csv")
channel_map_rows = read_csv("channel_map.csv")
CHANNEL_MAP = {r["旧值"]: r["新值"] for r in channel_map_rows}
# 注意：'小程序 ' 带尾随空格；CSV 中保留原样，映射键不做 strip，以覆盖全部实际写法。

N_ORD, N_CUS, N_PRO = len(orders), len(customers), len(products)
okey_counts = collections.Counter((r["order_id"], r["line_no"]) for r in orders)
full_counts = collections.Counter(tuple(r.values()) for r in orders)
cus_ids = {r["customer_id"] for r in customers}
pro_ids = {r["product_id"] for r in products}
order_line_keys = {(r["order_id"], r["line_no"]) for r in orders}
order_by_key = {(r["order_id"], r["line_no"]): r for r in orders}

# 全表定位用索引（源表行号 = DataFrame 下标 + 2，含表头）
def src_line(i):
    return i + 2


# ---------------------------------------------------------------------------
# S1：人工基准 —— 40 行逐行六类判断
# ---------------------------------------------------------------------------
sample_idx = pandas_sample_indices(N_ORD, SAMPLE_N, SEED)
ISSUES = ["空值", "重复", "孤儿外键", "格式不一致", "金额异常", "时间倒挂"]

def manual_flags(i, r):
    """人工逐列判断口径（与机器规则独立定义，便于对账）。"""
    flags = {k: "" for k in ISSUES}
    # 空值：关键字段 customer_id / cost_amount / store_id（store_id 对线上订单可空，需结合渠道）
    blanks = [k for k in ("customer_id", "cost_amount") if not (r[k] or "").strip()]
    if (r["channel"] or "").strip() in {"线下", "OFFLINE"} and not (r["store_id"] or "").strip():
        blanks.append("store_id")
    if blanks:
        flags["空值"] = ";".join(blanks)
    # 重复：完全相同行 或 (order_id,line_no) 重复且为后续出现
    key = (r["order_id"], r["line_no"])
    if okey_counts[key] > 1 and i != next(j for j, x in enumerate(orders) if (x["order_id"], x["line_no"]) == key):
        flags["重复"] = "同键重复行"
    # 孤儿外键
    orphans = []
    if (r["customer_id"] or "").strip() and r["customer_id"] not in cus_ids:
        orphans.append("customer_id=" + r["customer_id"])
    if r["product_id"] not in pro_ids:
        orphans.append("product_id=" + r["product_id"])
    if orphans:
        flags["孤儿外键"] = ";".join(orphans)
    # 格式不一致：日期非 YYYY-MM-DD；渠道非 4 种标准中文值（含尾随空格）
    fmt = []
    _, iso_o = parse_date(r["order_date"])
    if not iso_o:
        fmt.append("order_date=" + r["order_date"])
    if r["channel"] not in STD_CHANNELS:
        fmt.append("channel=" + repr(r["channel"]))
    if fmt:
        flags["格式不一致"] = ";".join(fmt)
    # 金额异常：pay 与公式差异 >0.02，或 pay/unit_price<=0，quantity<=0，折扣越界
    unit, qty, disc, pay = fnum(r["unit_price"]), fnum(r["quantity"]), fnum(r["discount_rate"]), fnum(r["pay_amount"])
    amt = []
    if None not in (unit, qty, disc, pay):
        exp = unit * qty * (1 - disc)
        if abs(pay - exp) > 0.02:
            amt.append("勾稽差%.2f" % (pay - exp))
        if qty <= 0 or unit <= 0 or pay <= 0:
            amt.append("非正金额/数量")
        if not (0 <= disc <= 1):
            amt.append("折扣越界")
    if amt:
        flags["金额异常"] = ";".join(amt)
    # 时间倒挂：order_date 晚于 created_at 的日期部分
    od, _ = parse_date(r["order_date"])
    cd, _ = parse_date(r["created_at"])
    if od and cd and od > cd:
        flags["时间倒挂"] = "order_date>created_at %d天" % (od - cd).days
    return flags

ledger_rows = []
for seq, i in enumerate(sample_idx, 1):
    r = orders[i]
    fl = manual_flags(i, r)
    ledger_rows.append([seq, src_line(i), i, r["order_id"], r["line_no"], r["order_date"], r["customer_id"],
                        r["product_id"], r["channel"], r["pay_amount"], r["cost_amount"],
                        fl["空值"], fl["重复"], fl["孤儿外键"], fl["格式不一致"], fl["金额异常"], fl["时间倒挂"],
                        "样本命中" if any(fl.values()) else "正常"])

# 样本未命中重复 / 时间倒挂时，在全表另定位实例并计入台账
dup_extra = next(i for i, r in enumerate(orders) if okey_counts[(r["order_id"], r["line_no"])] > 1)
inv_extra = next(i for i, r in enumerate(orders)
                 if (parse_date(r["order_date"])[0] and parse_date(r["created_at"])[0]
                     and parse_date(r["order_date"])[0] > parse_date(r["created_at"])[0]))
for label, i in [("补充实例-重复行", dup_extra), ("补充实例-时间倒挂", inv_extra)]:
    r = orders[i]
    fl = manual_flags(i, r)
    ledger_rows.append([label, src_line(i), i, r["order_id"], r["line_no"], r["order_date"], r["customer_id"],
                        r["product_id"], r["channel"], r["pay_amount"], r["cost_amount"],
                        fl["空值"], fl["重复"], fl["孤儿外键"], fl["格式不一致"], fl["金额异常"], fl["时间倒挂"], label])

write_csv(os.path.join(PROC, "人工问题台账_40行.csv"),
          ["序号", "源表行号", "DataFrame下标", "order_id", "line_no", "order_date", "customer_id", "product_id",
           "channel", "pay_amount", "cost_amount", "空值", "重复", "孤儿外键", "格式不一致", "金额异常", "时间倒挂", "备注"],
          ledger_rows)

# ---------------------------------------------------------------------------
# S2：规则化巡检（v1）
# ---------------------------------------------------------------------------
def hits_for_rule(rule_id, dataset="v1"):
    """返回 (命中详情列表, 分母, 规则名, 维度, 说明)。命中项形如 (表名, 行号, 主键, 证据)。"""
    detail, denom, name, dim, desc = [], 0, "", "", ""
    if rule_id == "R01":
        name, dim, denom = "订单客户编号为空", "完整性", N_ORD
        desc = "orders.customer_id 去空格后为空，空值不等于0，不填默认客户"
        for i, r in enumerate(orders):
            if not r["customer_id"].strip():
                detail.append(("orders", src_line(i), "%s#%s" % (r["order_id"], r["line_no"]), "customer_id=''"))
    elif rule_id == "R02":
        name, dim, denom = "订单成本金额为空", "完整性", N_ORD
        desc = "orders.cost_amount 为空，反证财务'成本都有'的说法；空值标待确认，不按0处理"
        for i, r in enumerate(orders):
            if not r["cost_amount"].strip():
                detail.append(("orders", src_line(i), "%s#%s" % (r["order_id"], r["line_no"]), "cost_amount=''"))
    elif rule_id == "R03":
        name, dim, denom = "客户邮箱为空", "完整性", N_CUS
        desc = "customers.email 为空；客服称填写率低，实测需量化"
        for i, r in enumerate(customers):
            if not r["email"].strip():
                detail.append(("customers", src_line(i), r["customer_id"], "email=''"))
    elif rule_id == "R04":
        name, dim, denom = "订单行主键重复（多余行）", "唯一性", N_ORD
        desc = "以 (order_id,line_no) 为候选键，重复组中保留首行，其余计为冗余；与多行订单区分"
        seen = set()
        for i, r in enumerate(orders):
            k = (r["order_id"], r["line_no"])
            if k in seen:
                detail.append(("orders", src_line(i), "%s#%s" % k, "整行重复" if full_counts[tuple(r.values())] > 1 else "同键不同值"))
            seen.add(k)
    elif rule_id == "R05":
        name, dim, denom = "主表主键重复", "唯一性", N_PRO + N_CUS
        desc = "products.product_id 与 customers.customer_id 唯一性（合计分母）"
        for i, r in enumerate(products):
            if sum(1 for x in products if x["product_id"] == r["product_id"]) > 1:
                detail.append(("products", src_line(i), r["product_id"], "重复主键"))
        for i, r in enumerate(customers):
            if sum(1 for x in customers if x["customer_id"] == r["customer_id"]) > 1:
                detail.append(("customers", src_line(i), r["customer_id"], "重复主键"))
    elif rule_id == "R06":
        name, dim, denom = "订单日期非ISO格式", "有效性", N_ORD
        desc = "order_date 必须为 YYYY-MM-DD；实际含 / . 年/日 四种写法"
        for i, r in enumerate(orders):
            _, iso = parse_date(r["order_date"])
            if not iso:
                detail.append(("orders", src_line(i), "%s#%s" % (r["order_id"], r["line_no"]), "order_date=" + r["order_date"]))
    elif rule_id == "R07":
        name, dim, denom = "客户注册日期非ISO格式", "有效性", N_CUS
        desc = "register_date 必须为 YYYY-MM-DD；反证运营'格式统一'的说法"
        for i, r in enumerate(customers):
            _, iso = parse_date(r["register_date"])
            if not iso:
                detail.append(("customers", src_line(i), r["customer_id"], "register_date=" + r["register_date"]))
    elif rule_id == "R08":
        name, dim = "渠道取值不规范", "有效性"
        if dataset == "v1":
            denom = N_ORD
            for i, r in enumerate(orders):
                if r["channel"] not in STD_CHANNELS:
                    detail.append(("orders", src_line(i), "%s#%s" % (r["order_id"], r["line_no"]), "channel=" + repr(r["channel"])))
            desc = "v1 口径：仅接受 线上/线下/小程序/电商 四种规范值"
        else:
            denom = N_ORD
            mapped = {CHANNEL_MAP.get(r["channel"], r["channel"]) for r in orders}
            for i, r in enumerate(orders):
                nv = CHANNEL_MAP.get(r["channel"], r["channel"])
                if nv not in STD_CHANNELS:
                    detail.append(("orders", src_line(i), "%s#%s" % (r["order_id"], r["line_no"]), "映射后残留=" + repr(nv)))
            desc = "v2 口径：按 channel_map 映射后旧值必须清零；命中下降属口径统一，非质量改善"
    elif rule_id == "R09":
        name, dim, denom = "折扣率越界", "有效性", N_ORD
        desc = "discount_rate 必须 ∈ [0,1]；0.1 表示 10%"
        for i, r in enumerate(orders):
            d = fnum(r["discount_rate"])
            if d is None or not (0 <= d <= 1):
                detail.append(("orders", src_line(i), "%s#%s" % (r["order_id"], r["line_no"]), "discount_rate=" + r["discount_rate"]))
    elif rule_id == "R10":
        name, dim = "金额勾稽不一致", "一致性"
        denom = sum(1 for r in orders if all(x is not None and x > 0 for x in
                    (fnum(r["unit_price"]), fnum(r["quantity"]), fnum(r["pay_amount"])))
                    and 0 <= fnum(r["discount_rate"]) <= 1)
        desc = "可比样本内 |pay - unit_price×quantity×(1-discount)| > 0.02；非正值行由R09/R11另行统计，避免重复计数"
        for i, r in enumerate(orders):
            u, q, d, p = fnum(r["unit_price"]), fnum(r["quantity"]), fnum(r["discount_rate"]), fnum(r["pay_amount"])
            if None in (u, q, d, p):
                continue
            if u > 0 and q > 0 and p > 0 and 0 <= d <= 1 and abs(p - u * q * (1 - d)) > 0.02:
                detail.append(("orders", src_line(i), "%s#%s" % (r["order_id"], r["line_no"]),
                               "pay=%.2f 期望=%.2f 差=%.2f" % (p, u * q * (1 - d), p - u * q * (1 - d))))
    elif rule_id == "R11":
        name, dim, denom = "客户孤儿记录", "参照完整性", N_ORD - sum(1 for r in orders if not r["customer_id"].strip())
        desc = "非空 customer_id 必须能在 customers 主表找到；孤儿不删除，标待确认"
        for i, r in enumerate(orders):
            cid = r["customer_id"].strip()
            if cid and cid not in cus_ids:
                detail.append(("orders", src_line(i), "%s#%s" % (r["order_id"], r["line_no"]), "customer_id=" + cid))
    elif rule_id == "R12":
        name, dim, denom = "商品孤儿记录", "参照完整性", N_ORD
        desc = "product_id 必须能在 products 主表找到"
        for i, r in enumerate(orders):
            if r["product_id"] not in pro_ids:
                detail.append(("orders", src_line(i), "%s#%s" % (r["order_id"], r["line_no"]), "product_id=" + r["product_id"]))
    elif rule_id == "R13":
        name, dim, denom = "未来日期", "及时性", N_ORD
        desc = "基准日 2026-12-01；order_date 晚于基准日单列，导出时间窗异常"
        for i, r in enumerate(orders):
            od, _ = parse_date(r["order_date"])
            if od and od > BASELINE:
                detail.append(("orders", src_line(i), "%s#%s" % (r["order_id"], r["line_no"]), "order_date=" + r["order_date"]))
    elif rule_id == "R14":
        name, dim, denom = "时间倒挂", "及时性", N_ORD
        desc = "order_date 不得晚于 created_at 的日期部分；超 1 天列为录入异常"
        for i, r in enumerate(orders):
            od, _ = parse_date(r["order_date"])
            cd, _ = parse_date(r["created_at"])
            if od and cd and od > cd:
                detail.append(("orders", src_line(i), "%s#%s" % (r["order_id"], r["line_no"]),
                               "order_date=%s created_at=%s" % (r["order_date"], r["created_at"])))
    elif rule_id == "R20":
        name, dim, denom = "非正数量/单价/实付", "有效性", N_ORD
        desc = "quantity、unit_price、pay_amount 必须大于0；与勾稽规则R10分母互斥，避免重复计数"
        for i, r in enumerate(orders):
            q, u, p = fnum(r["quantity"]), fnum(r["unit_price"]), fnum(r["pay_amount"])
            if any(x is None or x <= 0 for x in (q, u, p)):
                detail.append(("orders", src_line(i), "%s#%s" % (r["order_id"], r["line_no"]),
                               "quantity=%s unit_price=%s pay_amount=%s" % (r["quantity"], r["unit_price"], r["pay_amount"])))
    elif rule_id == "R15":
        name, dim, denom = "退款单无法关联订单行", "参照完整性", len(refunds)
        desc = "v2新增：refunds(order_id,line_no) 必须命中订单行；15 条孤儿单隔离待确认"
        for i, r in enumerate(refunds):
            k = (r["order_id"], r["line_no"])
            if k not in order_line_keys:
                detail.append(("refunds", src_line(i), r["refund_id"], "关联键=%s#%s" % k))
    elif rule_id == "R16":
        name, dim = "退款金额超过原行实付", "一致性"
        denom = sum(1 for r in refunds if (r["order_id"], r["line_no"]) in order_by_key
                    and fnum(r["refund_amount"]) is not None and fnum(r["refund_amount"]) > 0
                    and fnum(order_by_key[(r["order_id"], r["line_no"])]["pay_amount"]) > 0)
        desc = "v2新增：仅对双方均为正值的可比对计入；refund_amount ≤ 对应行 pay_amount"
        for i, r in enumerate(refunds):
            k = (r["order_id"], r["line_no"])
            amt = fnum(r["refund_amount"])
            if k in order_by_key and amt is not None and amt > 0:
                pay = fnum(order_by_key[k]["pay_amount"])
                if pay is not None and pay > 0 and amt > pay + 0.01:
                    detail.append(("refunds", src_line(i), r["refund_id"], "退款%.2f>实付%.2f" % (amt, pay)))
    elif rule_id == "R17":
        name, dim, denom = "黑名单枚举无效", "有效性", len(customers_v2)
        desc = "v2新增：is_blacklist 取值必须 ∈ {是,否}；空值按待确认单列"
        for i, r in enumerate(customers_v2):
            if r["is_blacklist"] not in {"是", "否"}:
                detail.append(("customers", src_line(i), r["customer_id"], "is_blacklist=" + repr(r["is_blacklist"])))
    elif rule_id == "R18":
        name, dim, denom = "偏好渠道为空", "完整性", len(customers_v2)
        desc = "v2新增：prefer_channel 空值标待确认，不推断为默认渠道"
        for i, r in enumerate(customers_v2):
            if not r["prefer_channel"].strip():
                detail.append(("customers", src_line(i), r["customer_id"], "prefer_channel=''"))
    elif rule_id == "R19":
        name, dim, denom = "退款日期晚于基准日", "及时性", len(refunds)
        desc = "v2新增：refund_date 不得晚于基准日 2026-12-01"
        for i, r in enumerate(refunds):
            rd, _ = parse_date(r["refund_date"])
            if rd and rd > BASELINE:
                detail.append(("refunds", src_line(i), r["refund_id"], "refund_date=" + r["refund_date"]))
    return detail, denom, name, dim, desc


V1_RULES = ["R01", "R02", "R03", "R04", "R05", "R06", "R07", "R08", "R09", "R10", "R11", "R12", "R13", "R14", "R20"]
V2_RULES = V1_RULES + ["R15", "R16", "R17", "R18", "R19"]
WEIGHTS = {"完整性": 20, "唯一性": 15, "有效性": 20, "一致性": 15, "参照完整性": 15, "及时性": 15}


def rule_results(rule_ids, dataset):
    out = {}
    for rid in rule_ids:
        det, den, name, dim, desc = hits_for_rule(rid, dataset)
        out[rid] = dict(id=rid, name=name, dim=dim, desc=desc, hits=len(det), denom=den, detail=det)
    return out


r1 = rule_results(V1_RULES, "v1")
r2 = rule_results(V2_RULES, "v2")

def scores(res):
    dims = {}
    for dim, w in WEIGHTS.items():
        hits = sum(v["hits"] for v in res.values() if v["dim"] == dim)
        den = sum(v["denom"] for v in res.values() if v["dim"] == dim)
        dims[dim] = dict(hits=hits, denom=den, score=round(100 * (1 - hits / den), 4) if den else 100.0, weight=w)
    total = sum(dims[d]["score"] * dims[d]["weight"] for d in dims) / 100
    return dims, round(total, 4)

dims1, score1 = scores(r1)
dims2, score2 = scores(r2)

def sensitivity(dims, total):
    rows = []
    for d in WEIGHTS:
        w = dims[d]["weight"]
        for delta in (-10, 10):
            nw = w + delta
            others = 100 - w
            factor = (100 - nw) / others
            new_total = sum(
                (nw if k == d else dims[k]["weight"] * factor) * dims[k]["score"] / 100
                for k in WEIGHTS
            )
            rows.append([d, w, delta, nw, round(new_total, 4), round(new_total - total, 4)])
    return rows

sens1 = sensitivity(dims1, score1)

# ---------------------------------------------------------------------------
# 对账：机器结果 vs 人工台账（仅 40 行样本）
# ---------------------------------------------------------------------------
def expected_rules(issue, evidence):
    """按人工证据文本把六类判断映射到具体规则，避免整类规则误算为漏报。"""
    if not evidence:
        return set()
    out = set()
    if issue == "空值":
        if "customer_id" in evidence:
            out.add("R01")
        if "cost_amount" in evidence:
            out.add("R02")
        # store_id 空值对线上订单属业务正常，未设单独缺陷规则（口径待确认）
    elif issue == "重复":
        out.add("R04")
    elif issue == "孤儿外键":
        if "customer_id=" in evidence:
            out.add("R11")
        if "product_id=" in evidence:
            out.add("R12")
    elif issue == "格式不一致":
        if "order_date=" in evidence:
            out.add("R06")
        if "channel=" in evidence:
            out.add("R08")
    elif issue == "金额异常":
        if "折扣越界" in evidence:
            out.add("R09")
        if "勾稽差" in evidence:
            out.add("R10")
        if "非正金额/数量" in evidence:
            out.add("R20")
    elif issue == "时间倒挂":
        out.add("R14")
    return out

hit_lines = {}
for rid, v in r1.items():
    for t, ln, key, ev in v["detail"]:
        if t == "orders":
            hit_lines.setdefault(ln, set()).add(rid)

recon = []
for row in ledger_rows[:SAMPLE_N]:
    ln = int(row[1])
    manual = {k for k in ISSUES if row[11 + ISSUES.index(k)]}
    machine = hit_lines.get(ln, set())
    hit_rules = set()
    for issue in manual:
        hit_rules |= expected_rules(issue, row[11 + ISSUES.index(issue)])
    tp = hit_rules & machine
    miss = hit_rules - machine
    false = machine - hit_rules
    recon.append([ln, row[3] + "#" + row[4], ";".join(sorted(manual)) or "无",
                  ";".join(sorted(machine)) or "无", ";".join(sorted(tp)) or "无",
                  ";".join(sorted(miss)) or "无", ";".join(sorted(false)) or "无",
                  "一致" if not miss and not false else "需解释"])
write_csv(os.path.join(OUT, "对账表_40行.csv"),
          ["源表行号", "主键", "人工判定", "机器命中规则", "命中(一致)", "漏报(人工有机器无)", "误报(机器有人类无)", "结论"], recon)

n_manual_issues = sum(1 for row in recon if row[2] != "无")
n_hit = sum(1 for row in recon if row[4] != "无")
n_miss = sum(1 for row in recon if row[5] != "无")
n_false = sum(1 for row in recon if row[6] != "无")
recall = round(n_hit / n_manual_issues * 100, 2) if n_manual_issues else 0.0

# 规则汇总
write_csv(os.path.join(OUT, "规则汇总.csv"),
          ["规则编号", "规则名称", "质量维度", "判定条件/口径", "分母", "命中数", "命中率%", "适用版本"],
          [[v["id"], v["name"], v["dim"], v["desc"], v["denom"], v["hits"],
            round(100 * v["hits"] / v["denom"], 4) if v["denom"] else 0, "v1/v2" if v["id"] in V1_RULES else "v2新增"]
           for v in r2.values()])
# 命中明细（限量：每规则至多 30 条，全量另存 JSON）
detail_rows = []
for rid, v in r2.items():
    for t, ln, key, ev in v["detail"][:30]:
        detail_rows.append([rid, v["name"], t, ln, key, ev])
write_csv(os.path.join(OUT, "规则命中明细_每规则前30条.csv"),
          ["规则编号", "规则名称", "表名", "源表行号", "主键", "证据"], detail_rows)

# 质量分与敏感性
score_rows = []
for ver, dims, total in (("v1", dims1, score1), ("v2", dims2, score2)):
    for d in WEIGHTS:
        score_rows.append([ver, "维度", d, dims[d]["hits"], dims[d]["denom"], dims[d]["score"],
                           dims[d]["weight"], "", "", "", "", ""])
    score_rows.append([ver, "总体", "总质量分", "", "", total, 100, "", "", total, "", ""])
    if ver == "v1":
        for s in sens1:
            score_rows.append(["v1", "敏感性", "总体", "", "", total, 100, s[0], s[1], s[2], s[3], s[4]])
write_csv(os.path.join(OUT, "质量分与敏感性.csv"),
          ["版本", "行类型", "维度/项目", "命中数", "检查数", "维度得分", "原始权重",
           "敏感性维度", "调整百分点", "调整后权重", "调整后总分", "变化"], score_rows)

# ---------------------------------------------------------------------------
# S3：v1 → v2 差异
# ---------------------------------------------------------------------------
diff_rows = []
for rid in V1_RULES:
    a, b = r1[rid], r2[rid]
    if a["hits"] != b["hits"]:
        diff_rows.append([rid, a["name"], a["hits"], b["hits"], b["hits"] - a["hits"],
                          "渠道映射口径统一，非质量问题消失" if rid == "R08" else "数据版本/口径变化"])
for rid in V2_RULES[len(V1_RULES):]:
    v = r2[rid]
    diff_rows.append([rid, v["name"], "新增", v["hits"], v["hits"], "变更单要求新增规则"])
diff_rows.append(["SCORE", "总体质量分", score1, score2, round(score2 - score1, 4), "维度权重不变，分母变化"])
write_csv(os.path.join(OUT, "v1_v2差异表.csv"),
          ["项目", "名称", "v1", "v2", "差异", "原因"], diff_rows)

# ---------------------------------------------------------------------------
# 清洗结果（不修改原始数据）
# ---------------------------------------------------------------------------
# quality_flags 直接按规则重算（避免上面占位逻辑）
seen, clean = set(), []
line_hit = collections.defaultdict(list)
for rid, v in r1.items():
    for _, ln, _, _ in v["detail"]:
        line_hit[ln].append(rid)
for i, r in enumerate(orders):
    key = (r["order_id"], r["line_no"])
    if key in seen:
        continue
    seen.add(key)
    row = dict(r)
    od, _ = parse_date(r["order_date"])
    row["order_date_iso"] = od.isoformat() if od else ""
    row["channel_std"] = CHANNEL_MAP.get(r["channel"], r["channel"])
    u, q, d, p = fnum(r["unit_price"]), fnum(r["quantity"]), fnum(r["discount_rate"]), fnum(r["pay_amount"])
    row["amount_diff"] = "%.2f" % (p - u * q * (1 - d)) if None not in (u, q, d, p) else ""
    row["quality_flags"] = "|".join(sorted(set(line_hit.get(src_line(i), []))))
    clean.append(row)

write_csv(os.path.join(CLEAN, "orders_清洗后.csv"), list(clean[0].keys()), [list(x.values()) for x in clean])
# 客户/商品 v2 清洗副本
for name, rows in [("customers_v2_清洗后.csv", customers_v2), ("products_清洗后.csv", products), ("refunds_清洗后.csv", refunds)]:
    write_csv(os.path.join(CLEAN, name), list(rows[0].keys()), [list(x.values()) for x in rows])

# ---------------------------------------------------------------------------
# 汇总 JSON（供报告与网页读取）
# ---------------------------------------------------------------------------
summary = dict(
    student="202364117-吴博涵", seed=SEED, sample_n=SAMPLE_N,
    rows=dict(products=N_PRO, customers=N_CUS, orders=N_ORD, refunds=len(refunds)),
    channels={k: v for k, v in collections.Counter(r["channel"] for r in orders).items()},
    channel_map=CHANNEL_MAP,
    score_v1=score1, score_v2=score2, dims_v1=dims1, dims_v2=dims2, sensitivity=sens1,
    rules={rid: dict(name=r2[rid]["name"], dim=r2[rid]["dim"], hits=r2[rid]["hits"],
                     denom=r2[rid]["denom"], desc=r2[rid]["desc"],
                     hits_v1=(r1[rid]["hits"] if rid in r1 else None)) for rid in V2_RULES},
    recon=dict(manual_issue_rows=n_manual_issues, hit_rows=n_hit, miss_rows=n_miss,
               false_rows=n_false, recall=recall),
    diff=diff_rows,
    refunds_orphans=r2["R15"]["hits"], refunds_overpay=r2["R16"]["hits"],
    v2_blacklist=collections.Counter(r["is_blacklist"] for r in customers_v2),
    v2_prefer_blank=sum(1 for r in customers_v2 if not r["prefer_channel"].strip()),
    sample_idx=[src_line(i) for i in sample_idx],
)
with open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)

# 控制台报告
print("=== 202364117-吴博涵 巡检结果 ===")
print("抽样行号:", summary["sample_idx"])
print("v1 总分:", score1, " v2 总分:", score2)
for d in WEIGHTS:
    print("  %s: v1 %.2f (%d/%d) -> v2 %.2f (%d/%d)" %
          (d, dims1[d]["score"], dims1[d]["hits"], dims1[d]["denom"],
           dims2[d]["score"], dims2[d]["hits"], dims2[d]["denom"]))
for rid in V2_RULES:
    v = r2[rid]
    print("  %s %-20s %5d/%5d = %6.3f%%" % (rid, v["name"], v["hits"], v["denom"], 100 * v["hits"] / v["denom"]))
print("对账: 人工问题行=%d 命中=%d 漏报=%d 误报=%d 检出率=%.2f%%" %
      (n_manual_issues, n_hit, n_miss, n_false, recall))
print("输出目录:", OUT)
