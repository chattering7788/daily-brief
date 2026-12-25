# -*- coding: utf-8 -*-
"""
采集层：并发拉取所有信源 -> 归一化 -> 去重 -> 按新鲜度和权重排序
输出 data/latest.json，供大模型精选与渲染使用。

用法：
    python collect.py
"""
import json
import os
import re
import sys
import html
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher

import requests
import feedparser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sources import (ALL_FEEDS, HN_API, PROXY, HN_SEARCH, GITHUB_SEARCH,
                     RADAR_HN_QUERIES, RADAR_GITHUB_QUERIES, RADAR_GITHUB_DROP,
                     RADAR_HOURS)

TZ = timezone(timedelta(hours=8))
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
MAX_AGE_HOURS = 48

# 代理：sources.PROXY 优先，其次读环境变量；空则直连
PROXIES = {"http": PROXY, "https": PROXY} if PROXY else None
FAILED = []


def clean(text, limit=400):
    """去标签、反转义、压空白、截断。"""
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


# 「存储与显卡」板块的噪音源（如快科技）需要双重命中：品类词 + 价格/供需词
CHIP_WORDS = ("内存", "显存", "显卡", "硬盘", "固态", "存储", "芯片", "晶圆", "面板",
              "DDR", "HBM", "NAND", "DRAM", "GPU", "SSD", "VRAM", "GDDR")
PRICE_WORDS = ("涨价", "降价", "跌价", "报价", "合约价", "现货价", "缺货", "停产",
               "减产", "扩产", "产能", "库存", "出货", "砍单", "调价", "供不应求",
               "涨", "跌", "短缺", "过剩")


def chip_price_ok(title):
    low = title.lower()
    return (any(w.lower() in low for w in CHIP_WORDS)
            and any(w.lower() in low for w in PRICE_WORDS))


NOISE = (
    # 国内民生 / 风景软新闻
    "如诗如画", "壮观", "美景", "花海", "游客", "萌宠", "实拍", "图集",
    "美食", "打卡", "云墙", "夕阳", "雪景", "秋色", "春色", "老街",
    # 美国行政程序性公告
    "Airworthiness Directives", "Safety Zone", "Fishery of the Gulf",
    "Drawbridge", "Special Local Regulation",
    # 消费促销 / 导购 / 软件授权：与交易无关，一律不要
    "best buy", "walmart", "costco", "amazon prime day", "black friday",
    "cyber monday", "deal of the day", "save $", "sale price", "coupon",
    "discount code", "gift guide", "last-minute gift", "pre-order bonus",
    "windows 11 pro", "windows 10", "office 202", "antivirus license",
    "促销", "优惠", "到手价", "百亿补贴", "领券", "秒杀", "折扣",
    "值得买", "好价", "开箱", "上手体验",
)


# 「事件与价差」只看经济信号，硬件站的纯产品发布一律不进
PRICE_SIGNAL = (
    "unlock", "unlocked", "mod ", "modded", "glitch", "jailbreak", "hack", "exploit",
    "price", "pricing", "msrp", "hike", "price cut", "shortage", "supply", "capacity",
    "eol", "discontinu", "backorder", "lead time", "tariff", "export", "ban", "recall",
    "delay", "wafer", "hbm", "dram", "nand", "yield", "inventory", "allocation",
    "涨价", "降价", "缺货", "停产", "产能", "供货", "断供", "囤", "价差", "解禁",
)


def is_noise(title):
    """过滤风景/民生软新闻与行政程序性公告，这类占国内 RSS 一大半。"""
    return any(k.lower() in title.lower() for k in NOISE)


def norm_title(t):
    """归一化标题，用于相似度比对：去掉标点、空格、大小写差异。"""
    t = (t or "").lower()
    t = re.sub(r"[^\w\u4e00-\u9fff]+", "", t)
    return t


def to_time(entry):
    for key in ("published_parsed", "updated_parsed", "created_parsed"):
        v = entry.get(key)
        if v:
            try:
                return datetime(*v[:6], tzinfo=timezone.utc).astimezone(TZ)
            except Exception:
                pass
    return None


def fetch_feed(feed):
    items = []
    if feed.get("special"):
        return items
    try:
        resp = requests.get(feed["url"], headers={"User-Agent": UA},
                            timeout=15, proxies=PROXIES)
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
        # 带关键词闸门的源（如快科技）命中率低，要多扫一些再去重
        cap = 80 if feed.get("gate") else 25
        for e in parsed.entries[:cap]:
            title = clean(e.get("title", ""), 160)
            link = e.get("link", "")
            if not title or not link or is_noise(title) or len(title) < 8:
                continue
            if feed.get("gate") == "chip_price" and not chip_price_ok(title):
                continue
            items.append({
                "title": title,
                "link": link,
                "source": feed["name"],
                "cat": feed["cat"],
                "weight": feed["weight"],
                "time": to_time(e).isoformat() if to_time(e) else None,
                "raw": clean(e.get("summary") or e.get("description") or "", 300),
            })
    except Exception as exc:
        FAILED.append(feed["name"])
        print(f"  [不可达] {feed['name']}: {type(exc).__name__}")
    return items


def fetch_hn():
    """Hacker News 取前 40 条热帖，补抓详情。"""
    items = []
    try:
        ids = requests.get(f"{HN_API}/topstories.json", timeout=15, proxies=PROXIES).json()[:40]
    except Exception as exc:
        print(f"  [不可达] Hacker News: {type(exc).__name__}")
        return items

    def detail(i):
        try:
            d = requests.get(f"{HN_API}/item/{i}.json", timeout=10, proxies=PROXIES).json()
            if not d or d.get("type") != "story" or d.get("dead"):
                return None
            return {
                "title": clean(d.get("title", ""), 160),
                "link": d.get("url") or f"https://news.ycombinator.com/item?id={i}",
                "source": "Hacker News",
                "cat": "产业与技术",
                "weight": 6,
                "time": datetime.fromtimestamp(d.get("time", 0), TZ).isoformat(),
                "raw": f"{d.get('score', 0)} points · {d.get('descendants', 0)} comments",
            }
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=10) as pool:
        for r in pool.map(detail, ids[:25]):
            if r:
                items.append(r)
    return items


def hits_query(text, q):
    """Algolia / GitHub 的检索是模糊的，必须回归词元校验，否则会捞出完全无关的帖子。"""
    low = (text or "").lower()
    tokens = [t for t in re.split(r"[^\w]+", q.lower()) if len(t) > 2]
    return bool(tokens) and all(t in low for t in tokens)


def fetch_radar():
    """社区雷达：HN 全文检索 + GitHub 仓库检索，抓媒体转载之前的原始信号。

    与 RSS 的区别：不看编辑选了什么，只看社区有没有人开始讨论。
    低分帖（0-5 分）恰恰是最早的信号，所以不做分数过滤。
    """
    items = []
    since = int(time.time()) - RADAR_HOURS * 3600

    for q in RADAR_HN_QUERIES:
        try:
            r = requests.get(
                HN_SEARCH,
                params={"query": q, "tags": "story",
                        "numericFilters": f"created_at_i>{since}",
                        "hitsPerPage": 8},
                headers={"User-Agent": UA}, timeout=15, proxies=PROXIES)
            r.raise_for_status()
            for h in r.json().get("hits", []):
                title = clean(h.get("title") or "", 160)
                if not title or not hits_query(title, q):
                    continue
                items.append({
                    "title": title,
                    "link": h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}",
                    "source": "HN雷达",
                    "cat": "事件与价差",
                    "radar": True,
                    "weight": 10,
                    "time": datetime.fromtimestamp(h.get("created_at_i", 0), TZ).isoformat(),
                    "raw": f"命中关键词「{q}」· {h.get('points', 0)} 分 · "
                           f"{h.get('num_comments', 0)} 评论 · 社区信号，媒体可能尚未跟进",
                })
        except Exception as exc:
            print(f"  [雷达跳过] HN「{q}」: {type(exc).__name__}")

    for q in RADAR_GITHUB_QUERIES:
        try:
            r = requests.get(
                GITHUB_SEARCH,
                params={"q": q, "sort": "updated", "order": "desc", "per_page": 5},
                headers={"User-Agent": UA, "Accept": "application/vnd.github+json"},
                timeout=15, proxies=PROXIES)
            r.raise_for_status()
            for repo in r.json().get("items", []):
                pushed = repo.get("pushed_at") or ""
                if pushed[:10] < datetime.fromtimestamp(since, TZ).strftime("%Y-%m-%d"):
                    continue
                blob = f"{repo.get('name','')} {repo.get('description') or ''}"
                if not hits_query(blob, q):
                    continue
                if any(w in blob.lower() for w in RADAR_GITHUB_DROP):
                    continue
                desc = clean(repo.get("description") or "", 120)
                items.append({
                    "title": f"[工具] {repo.get('full_name','')}：{desc or '新出现的硬件解锁项目'}",
                    "link": repo.get("html_url", ""),
                    "source": "GitHub雷达",
                    "cat": "事件与价差",
                    "radar": True,
                    "weight": 9,
                    "time": pushed or None,
                    "raw": f"命中「{q}」· ★{repo.get('stargazers_count',0)} · "
                           f"语言 {repo.get('language') or '未知'} · 最近推送 {pushed[:10]}",
                })
        except Exception as exc:
            print(f"  [雷达跳过] GitHub「{q}」: {type(exc).__name__}")

    # 同一事件被多个关键词命中，按标题去重
    seen, uniq = set(), []
    for it in items:
        key = norm_title(it["title"])[:40]
        if key in seen:
            continue
        seen.add(key)
        uniq.append(it)
    return uniq


def dedupe(items):
    """标题相似度合并同一事件，保留权重更高 / 更早的那条。"""
    items = sorted(items, key=lambda x: (-x["weight"], x["time"] or ""))
    kept, seen_links = [], set()
    for it in items:
        if it["link"] in seen_links:
            continue
        nt = norm_title(it["title"])
        if len(nt) < 6:
            continue
        dup = False
        for k in kept:
            if it["cat"] != k["cat"]:
                continue
            if SequenceMatcher(None, nt, norm_title(k["title"])).ratio() > 0.78:
                dup = True
                break
        if not dup:
            kept.append(it)
            seen_links.add(it["link"])
    return kept


def freshness(items):
    now = datetime.now(TZ)
    out = []
    for it in items:
        if it["time"]:
            try:
                age = (now - datetime.fromisoformat(it["time"])).total_seconds() / 3600
                if age > MAX_AGE_HOURS:
                    continue
                it["age_h"] = round(age, 1)
            except Exception:
                it["age_h"] = None
        else:
            it["age_h"] = None
        out.append(it)
    return out


def main():
    os.makedirs(DATA, exist_ok=True)
    feeds = ALL_FEEDS
    print(f"开始采集 {len(feeds)} 个 RSS 源 + Hacker News ...")
    raw = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(fetch_feed, f) for f in feeds]
        for f in as_completed(futures):
            got = f.result()
            if got:
                print(f"  [成功]   {got[0]['source']:<18} {len(got)} 条")
                raw.extend(got)
    hn = fetch_hn()
    if hn:
        print(f"  [成功]   {'Hacker News':<18} {len(hn)} 条")
        raw.extend(hn)

    radar = fetch_radar()
    if radar:
        print(f"  [成功]   {'社区雷达':<18} {len(radar)} 条（媒体转载之前的信号）")
        raw.extend(radar)

    before = len(raw)
    raw = [i for i in raw
           if i.get("radar")
           or i["cat"] != "事件与价差"
           or any(w in i["title"].lower() for w in PRICE_SIGNAL)]
    print(f"\n价格/时间差信号过滤：{before} -> {len(raw)} 条")

    print(f"\n原始条目 {len(raw)} 条，去重中 ...")
    items = dedupe(freshness(raw))
    print(f"去重后 {len(items)} 条")
    if FAILED:
        print(f"不可达 {len(FAILED)} 个源（需海外出口）: {', '.join(sorted(set(FAILED)))}")

    by_cat = {}
    for it in items:
        by_cat.setdefault(it["cat"], []).append(it)

    payload = {
        "date": datetime.now(TZ).strftime("%Y-%m-%d"),
        "generated_at": datetime.now(TZ).strftime("%Y-%m-%d %H:%M"),
        "total_raw": len(raw),
        "total_clean": len(items),
        "sources_ok": len({i["source"] for i in items}),
        "sources_failed": sorted(set(FAILED)),
        "categories": {k: v for k, v in by_cat.items()},
    }
    path = os.path.join(DATA, "latest.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    print(f"\n已写入 {path}")
    for k, v in by_cat.items():
        print(f"  {k}: {len(v)} 条")


if __name__ == "__main__":
    main()
