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

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
TZ = timezone(timedelta(hours=8))

API_KEY = (os.getenv("LLM_API_KEY") or "").strip()
BASE_URL = (os.getenv("LLM_BASE_URL") or "https://api.deepseek.com/v1").strip().rstrip("/")
MODEL = (os.getenv("LLM_MODEL") or "deepseek-chat").strip()

SECTIONS = [
    ("套利窗口", "Arbitrage"),
    ("AI 与前沿技术", "Technology"),
    ("财经与投资", "Markets"),
    ("政策与地缘", "World"),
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
    """每个板块取评分最高的 n 条作为候选池。"""
    out = {}
    for name, _ in SECTIONS:
        items = payload["categories"].get(name, [])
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

    return f"""你是为一位中国读者做每日情报简报的资深编辑。读者关注三件事：AI 与前沿技术的实质进展、财经与投资的机会与风险、政策与地缘带来的变化。

下面是今天从各信源抓到的候选信息：

{listing}

读者只要「能变成行动或钱」的信息，纯新闻价值的东西一律不要。

1. 条数不固定，先判断重要性和影响范围，再决定每个板块写几条：
   - 出现「重大」事件（影响全球或多国、改变规则、金额巨大、技术代际突破）时，该板块可以写到 6-8 条；
   - 平稳的日子，该板块 2-3 条就够，宁缺毋滥；
   - 全篇总数控制在 {TOTAL_MIN}-{TOTAL_MAX} 条之间，不要为了凑数把次要信息写进来。
   筛选标准是「可操作」，不是「重要」：
   - 套利窗口：技术破解/解锁带来的价值重估、区域价差、停产涨价、抢跑发售、监管截止日、
     以及因时区差产生的可操作窗口（海外已发生、国内还没反应的时间差）。
     判断依据是「有人已经因此赚到钱」或「现在动手还来得及」。
   - AI 与前沿技术：只留有实质进展的（新模型/新能力/新架构/关键数据），不要产品软文和榜单。
   - 财经与投资：只留有数字和因果的（价差、资金流向、政策落地），不要股价点评和"专家称"。
   - 政策与地缘：只留会改变商业预期的（管制、关税、监管落地、冲突升级），不要礼节性外事活动。
   注意时区：所有时间都要换算成北京时间，并写明"你看到时已经过去多久"。
2. 每条必须打两个标签，这是读者判断"要不要看"的主要依据：
   - level：「重大」/「重要」/「参考」三选一。重大 = 会改变格局、涉及巨额资金、或规则变更。
   - scope：「全球」/「区域」/「行业」/「公司」四选一，表示影响波及范围。
   同一板块内按 level 从重到轻排列。
3. 摘要长度跟着 level 走：重大 80-120 字（要写清影响和后续关注点），重要 50-80 字，参考 40-60 字。
   说清发生了什么 + 为什么值得关注 / 怎么用。不要复述标题，不要"据悉""据报道"。
4. 「套利窗口」板块的每一条，额外加一个 window 字段（12 字以内），说明窗口状态，
   例如 "窗口已关闭"、"还剩约 3 天"、"价差仍在扩大"、"国内尚未跟进"。其他板块不用这个字段。
5. 额外写 3 条「今日要点」，每条 60-90 字，只讲最该知道的三件事。

只输出 JSON，不要任何解释和 markdown 代码块，结构：
{{
  "brief": ["要点1", "要点2", "要点3"],
  "sections": [
    {{"name": "套利窗口", "items": [
      {{"title": "中文标题", "summary": "摘要", "source": "来源名", "tag": "2-4字标签",
        "level": "重大", "scope": "全球", "url": "原文链接", "window": "仅套利窗口板块填"}}
    ]}}
  ]
}}

板块名称必须严格使用：套利窗口、AI 与前沿技术、财经与投资、政策与地缘。
source 和 url 必须来自上面列表里的真实来源，不要编造。"""


def call_llm(prompt):
    resp = requests.post(
        f"{BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        json={
            "model": MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.35,
            "max_tokens": 4000,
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
        try:
            result = parse_json(call_llm(build_prompt(cands)))
            result = fill_links(result, cands)
        except Exception as exc:
            print(f"  [降级] 大模型调用失败：{type(exc).__name__}: {exc}")
            result, mode = fallback(cands), "fallback"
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
