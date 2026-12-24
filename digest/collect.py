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
from sources import ALL_FEEDS, HN_API, GDELT_API, GDELT_QUERIES, PROXY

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


NOISE = ("如诗如画", "壮观", "美景", "花海", "游客", "萌宠", "实拍", "图集",
         "美食", "打卡", "云墙", "夕阳", "雪景", "秋色", "春色", "老街",
         "Airworthiness Directives", "Safety Zone", "Fishery of the Gulf",
         "Drawbridge", "Special Local Regulation")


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
        for e in parsed.entries[:25]:
            title = clean(e.get("title", ""), 160)
            link = e.get("link", "")
            if not title or not link or is_noise(title) or len(title) < 8:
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


def fetch_gdelt(max_records=25):
    """GDELT DOC 2.0：全球 100+ 语言媒体的关键词检索，免费无上限。"""
    items = []
    for q, cat in GDELT_QUERIES:
        params = {
            "query": f"{q} sourcelang:english",
            "mode": "artlist",
            "maxrecords": max_records,
            "format": "json",
            "sort": "datedesc",
        }
        try:
            time.sleep(2)
            r = requests.get(GDELT_API, params=params, headers={"User-Agent": UA},
                             timeout=25, proxies=PROXIES)
            r.raise_for_status()
            if not r.text.lstrip().startswith("{"):
                raise ValueError("GDELT 返回非 JSON（多为限流）")
            for a in r.json().get("articles", []):
                title = clean(a.get("title", ""), 160)
                if not title:
                    continue
                items.append({
                    "title": title,
                    "link": a.get("url", ""),
                    "source": f"GDELT·{q}",
                    "cat": cat,
                    "weight": 7,
                    "time": a.get("seendate", "")[:15] if a.get("seendate") else None,
                    "raw": clean(f"{a.get('domain','')} · {a.get('sourcecountry','')}", 80),
                })
        except Exception as exc:
            FAILED.append(f"GDELT·{q}")
            print(f"  [不可达] GDELT·{q}: {type(exc).__name__}")
    return items


def fetch_hn():
    """Hacker News 取前 40 条热帖，补抓详情。"""
    items = []
    try:
        ids = requests.get(f"{HN_API}/topstories.json", timeout=15, proxies=PROXIES).json()[:40]
    except Exception as exc:
        print(f"  [失败] Hacker News: {type(exc).__name__}")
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
                "cat": "AI 与前沿技术",
                "weight": 8,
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
    print(f"开始采集 {len(feeds)} 个 RSS 源 + Hacker News + GDELT ...")
    raw = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(fetch_feed, f) for f in feeds]
        for f in as_completed(futures):
            got = f.result()
            if got:
                print(f"  [成功]   {got[0]['source']:<18} {len(got)} 条")
                raw.extend(got)
    for extra in (fetch_hn(), fetch_gdelt()):
        if extra:
            print(f"  [成功]   {extra[0]['source']:<18} {len(extra)} 条")
            raw.extend(extra)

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
