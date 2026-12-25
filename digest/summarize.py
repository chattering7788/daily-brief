# -*- coding: utf-8 -*-
"""
提炼层：把 latest.json 里的几百条原始信息，压成 18 条左右的中文日报。

两种模式：
  1) LLM 模式 —— 配置 LLM_API_KEY 后启用，做筛选 + 翻译 + 写摘要（推荐）
  2) 兜底模式 —— 无 key 时按权重和新鲜度排序直接取，标题保留原文

环境变量：
  LLM_API_KEY   必填（LLM 模式）
  LLM_BASE_URL  默认 https://api.deepseek.com/v1，任何 OpenAI 兼容接口都行
  LLM_MODEL     默认 deepseek-chat
"""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sources import TOTAL_MIN, TOTAL_MAX, FALLBACK_PER

try:
    from collect import PRICE_SIGNAL
except Exception:
    PRICE_SIGNAL = ()

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
TZ = timezone(timedelta(hours=8))

API_KEY = (os.getenv("LLM_API_KEY") or "").strip()
BASE_URL = (os.getenv("LLM_BASE_URL") or "https://api.deepseek.com/v1").strip().rstrip("/")
MODEL = (os.getenv("LLM_MODEL") or "deepseek-chat").strip()

SECTIONS = [
    ("宏观与利率", "Macro"),
    ("商品与期货", "Futures"),
    ("股市与财报", "Equities"),
    ("存储与显卡", "Memory"),
    ("产业与技术", "Industry"),
    ("政策与地缘", "Policy"),
    ("事件与价差", "Events"),
]
WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]


def score(it):
    """权重为主，新鲜度做加成。"""
    s = it.get("weight", 5) * 2
    age = it.get("age_h")
    if age is None:
        s += 1
    elif age < 6:
        s += 6
    elif age < 12:
        s += 4
    elif age < 24:
        s += 2
    return s


def pick_candidates(payload, n=26):
    """每个板块取评分最高的 n 条。
    「事件与价差」不从单一信源来，而是跨所有板块按价格/供需信号横向取材。"""
    out = {}
    for name, _ in SECTIONS:
        items = list(payload["categories"].get(name, []))
        if name == "事件与价差":
            seen = {i["link"] for i in items}
            extra = []
            for cat, lst in payload["categories"].items():
                if cat == name:
                    continue
                for it in lst:
                    if it["link"] in seen:
                        continue
                    if any(w in it["title"].lower() for w in PRICE_SIGNAL):
                        extra.append(it)
                        seen.add(it["link"])
            items += sorted(extra, key=score, reverse=True)
        out[name] = sorted(items, key=score, reverse=True)[:n]
    return out


def build_prompt(cands):
    blocks = []
    for name, items in cands.items():
        lines = [f"### {name}"]
        for i, it in enumerate(items, 1):
            raw = (it.get("raw") or "")[:180]
            lines.append(f"{i}. [{it['source']}] {it['title']}｜{raw}")
        blocks.append("\n".join(lines))
    listing = "\n\n".join(blocks)

    return f"""你是为一位中国的股票与期货交易者做每日交易简报的资深编辑。他每天开盘前只有几分钟，关心的是「今天哪些品种会动、为什么动、往哪个方向」。

下面是今天从各信源抓到的候选信息：

{listing}

他不要新闻，要的是「能落到某个品种或某类资产上」的信息。任务：

1. 条数不固定，按重要性和影响范围决定，全篇 {TOTAL_MIN}-{TOTAL_MAX} 条。
   出现重大事件（影响全球或多国、改变规则、金额巨大、供需拐点）时该板块可写到 5-6 条；
   平稳的日子 2-3 条即可，宁缺毋滥。不要为了凑数把次要信息写进来。
2. 各板块的取舍标准：
   - 宏观与利率：央行决议与官员表态、通胀/就业/PMI、国债收益率与汇率的大幅变动。
     要写清「方向 + 幅度 + 传导到哪类资产」，不要宏观散文。
   - 商品与期货：原油/天然气/金属/农产品的供给扰动、库存变化、产能事故、OPEC+ 与产量政策、
     运费与运力、期限结构与库存拐点。必须带数字（价格、库存、产量、运价、涨跌幅）。
   - 股市与财报：财报超预期或暴雷、指引变化、并购分拆、指数纳入剔除、回购与减持、监管处罚。
     写清对应标的与传导链条，不要「专家称」和股价点评。
   - 存储与显卡：内存/显存/闪存的合约价与现货价、涨价函、减产扩产、库存与出货、
     晶圆与 HBM 供需、显卡供货与二手价、矿卡与解锁带来的价值重估。
     只收「价格或供需发生变化」的，新品发布、评测、跑分、游戏显卡开箱一律不要。
     必须带数字（价格、涨幅、库存周数、出货量）。
   - 产业与技术：产能与资本开支、技术代际、订单与断供、芯片与算力供需。
     落脚点是对上市公司基本面的影响。
   - 政策与地缘：关税与出口管制、监管落地、制裁、冲突升级。写清生效时间与受影响品种。
   - 事件与价差：可交易的时间差和价差 —— 技术解锁带来的价值重估、期现与跨市场价差、
     政策生效日、指数调整带来的被动买盘、停产复产节点、限时窗口。
     来源标为「HN雷达」「GitHub雷达」的条目是社区一手信号（媒体通常还没报道），
     这类一定要优先采用：tag 写「源头」，并在摘要里点明它处于哪个阶段 ——
     工具刚出现 / 已有人复现 / 已在批量出货 / 二手价开始跟涨。
     例如「矿卡被解锁成大显存计算卡」这种事，价值不在消息本身，
     而在于从工具开源到二手卡涨价之间的那几天。
     【严格排除】消费电子与软件促销（Best Buy、亚马逊折扣、Windows/Office 授权、优惠券、
     节日礼品推荐、开箱导购）。这类内容一条都不要，哪怕它在榜单上很热。
3. 每条必须打两个标签：
   - level：「重大」/「重要」/「参考」。重大 = 会改变格局、涉及巨额资金、或规则/供需拐点。
   - scope：「全球」/「区域」/「行业」/「公司」，表示影响波及范围。
   同一板块内按 level 从重到轻排列。
4. 摘要长度跟着 level 走：重大 80-120 字（写清影响和后续关注点），重要 50-80 字，参考 40-60 字。
5. 「事件与价差」是横向视角，素材可能来自任何板块。它只收「现在还能动手」的东西。
   不要与前面板块重复：同一件事如果已经在别的板块写过，这里就跳过。
   每条额外加 window 字段（12 字以内），说明窗口状态，
   例如 "窗口已关闭"、"还剩约 3 天"、"价差仍在扩大"、"国内尚未跟进"。其他板块不用。
6. 额外写 3 条「今日要点」，每条 60-90 字，只讲今天最该知道的三件事，可以跨板块串联。

只输出 JSON，不要任何解释和 markdown 代码块，结构：
{{
  "brief": ["要点1", "要点2", "要点3"],
  "sections": [
    {{"name": "商品与期货", "items": [
      {{"title": "中文标题", "summary": "摘要", "source": "来源名", "tag": "2-4字标签",
        "level": "重大", "scope": "全球", "url": "原文链接", "window": "仅事件与价差板块填"}}
    ]}}
  ]
}}

板块名称必须严格使用：宏观与利率、商品与期货、股市与财报、存储与显卡、产业与技术、政策与地缘、事件与价差。
没有内容的板块可以给空数组，但不要编造内容。
source 和 url 必须来自上面列表里的真实来源，不要编造。"""




def call_llm(prompt):
    resp = requests.post(
        f"{BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        json={
            "model": MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.35,
            "max_tokens": 8000,
        },
        timeout=180,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def parse_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    m = re.search(r"\{.*\}", text, flags=re.S)
    if not m:
        raise ValueError("返回内容里没有 JSON")
    return json.loads(m.group(0))


def build_links(cands):
    """来源+标题 -> 链接，用来给模型的结果补回原文地址。"""
    idx = {}
    for items in cands.values():
        for it in items:
            idx[(it["source"], it["title"][:40])] = it["link"]
    return idx


def fill_links(result, cands):
    idx = build_links(cands)
    for sec in result.get("sections", []):
        for it in sec.get("items", []):
            if it.get("url"):
                continue
            for (src, title), link in idx.items():
                if src == it.get("source") or title[:12] in it.get("title", ""):
                    it["url"] = link
                    break
            it.setdefault("url", "")
            it.setdefault("time", "今日")
    return result


LEVEL_ORDER = {"重大": 0, "重要": 1, "参考": 2}


def clamp(result, limit):
    """模型偶尔会超量，按 level 从重到轻硬裁到上限。"""
    total = sum(len(sec["items"]) for sec in result["sections"])
    if total <= limit:
        return result
    ranked = sorted(
        ((LEVEL_ORDER.get(it.get("level"), 3), si, ii)
         for si, sec in enumerate(result["sections"])
         for ii, it in enumerate(sec["items"])),
    )[:limit]
    keep = {(si, ii) for _, si, ii in ranked}
    for si, sec in enumerate(result["sections"]):
        sec["items"] = [it for ii, it in enumerate(sec["items"]) if (si, ii) in keep]
    print(f"  裁剪：{total} -> {sum(len(s['items']) for s in result['sections'])} 条")
    return result


def fallback(cands):
    """没有 key 时的降级：直接按评分取，标题不翻译。"""
    sections = []
    for name, en in SECTIONS:
        items = []
        for it in sorted(cands.get(name, []), key=score, reverse=True)[:FALLBACK_PER]:
            items.append({
                "title": it["title"],
                "summary": (it.get("raw") or "")[:140] or "（待摘要）",
                "source": it["source"],
                "tag": name[:2],
                "level": "参考",
                "scope": "行业",
                "url": it["link"],
                "time": f"{int(it['age_h'])} 小时前" if it.get("age_h") else "今日",
                "window": "",
            })
        sections.append({"name": name, "en": en, "items": items})
    top3 = [s["items"][0]["title"] for s in sections if s["items"]]
    return {"brief": top3 or ["今日无新增重要信息"], "sections": sections}


def main():
    with open(os.path.join(DATA, "latest.json"), encoding="utf-8") as f:
        payload = json.load(f)
    cands = pick_candidates(payload)

    mode = "llm"
    if API_KEY:
        print(f"调用大模型筛选与摘要（{MODEL}）...")
        prompt = build_prompt(cands)
        result = None
        for attempt in (1, 2):
            try:
                raw = call_llm(prompt if attempt == 1 else
                               prompt + "\n\n注意：上一次输出不是合法 JSON（可能被截断）。"
                                        "请重新输出完整、括号闭合的 JSON，不要省略任何板块。")
                result = parse_json(raw)
                break
            except Exception as exc:
                print(f"  [第 {attempt} 次尝试失败] {type(exc).__name__}: {exc}")
        if result is None:
            print("  [降级] 两次尝试均失败，改用兜底模式")
            result, mode = fallback(cands), "fallback"
        else:
            result = clamp(fill_links(result, cands), TOTAL_MAX)
    else:
        print("未配置 LLM_API_KEY，使用兜底模式（标题不翻译、摘要为原文片段）")
        result, mode = fallback(cands), "fallback"

    for sec in result["sections"]:
        for name, en in SECTIONS:
            if sec.get("name") == name:
                sec["en"] = en

    now = datetime.now(TZ)
    result.update({
        "date": now.strftime("%Y-%m-%d"),
        "weekday": WEEKDAYS[now.weekday()],
        "generated_at": now.strftime("%Y-%m-%d %H:%M"),
        "mode": mode,
        "stats": {
            "sources": payload.get("sources_ok", 0),
            "raw": payload.get("total_raw", 0),
            "clean": payload.get("total_clean", 0),
            "picked": sum(len(s["items"]) for s in result["sections"]),
            "failed": len(payload.get("sources_failed", [])),
        },
    })

    with open(os.path.join(DATA, "digest.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f"已写入 data/digest.json（模式：{mode}，共 {result['stats']['picked']} 条）")


if __name__ == "__main__":
    main()
