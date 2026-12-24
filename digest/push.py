# -*- coding: utf-8 -*-
"""
推送层：把 digest.json 发到手机。支持 Server酱（微信）/ Bark（iOS）/ Telegram，配了哪个发哪个。

环境变量：
  SERVERCHAN_KEY   Server酱 SendKey（微信，免费 5 条/天，够一天一条）
  BARK_KEY         Bark Key（iOS，免费无限）
  TG_TOKEN/TG_CHAT Telegram Bot Token 与 chat_id
  PAGES_URL        日报网页地址，会附在消息末尾
"""
import json
import os
import sys

import requests

BASE = os.path.dirname(os.path.abspath(__file__))


def load():
    with open(os.path.join(BASE, "data", "digest.json"), encoding="utf-8") as f:
        return json.load(f)


def build_markdown(d):
    st = d["stats"]
    lines = [f"## {d['date']} · {d['weekday']}", ""]

    lines.append("**今日要点**")
    for i, b in enumerate(d["brief"], 1):
        lines.append(f"{i}. {b}")
    lines.append("")

    for sec in d["sections"]:
        lines.append(f"### {sec['name']}（{len(sec['items'])} 条）")
        for it in sec["items"]:
            lv = it.get("level", "")
            mark = "【重大】" if lv == "重大" else ""
            lines.append(f"- {mark}**{it['title']}**　<sub>{it['source']} · {it.get('scope','')}</sub>")
            if it.get("summary"):
                lines.append(f"  {it['summary']}")
        lines.append("")

    lines.append("---")
    lines.append(f"<sub>{st['sources']} 个信源 · {st['raw']} 条原始 · 去重 {st['clean']} · 精选 {st['picked']}</sub>")
    if os.getenv("PAGES_URL"):
        lines.append(f"[查看完整日报]({os.getenv('PAGES_URL')})")
    return "\n".join(lines)


def build_plain(d):
    """Bark / Telegram 用的纯文本版，控制长度。"""
    parts = [f"{d['date']} {d['weekday']}", ""]
    for i, b in enumerate(d["brief"], 1):
        parts.append(f"{i}. {b}")
    parts.append("")
    for sec in d["sections"]:
        parts.append(f"【{sec['name']}】")
        for it in sec["items"]:
            mark = "[重大] " if it.get("level") == "重大" else ""
            parts.append(f"· {mark}{it['title']}")
        parts.append("")
    if os.getenv("PAGES_URL"):
        parts.append(os.getenv("PAGES_URL"))
    return "\n".join(parts).strip()


def send_serverchan(d, md):
    key = os.getenv("SERVERCHAN_KEY")
    if not key:
        return
    r = requests.post(
        f"https://sctapi.ftqq.com/{key}.send",
        data={"title": f"全球日报 {d['date']}｜{d['brief'][0][:24]}", "desp": md},
        timeout=20,
    )
    print(f"  Server酱: {r.status_code} {r.text[:120]}")


def send_bark(d, text):
    key = os.getenv("BARK_KEY")
    if not key:
        return
    r = requests.post(
        f"https://api.day.app/{key}",
        json={"title": f"全球日报 {d['date']}", "body": text, "group": "daily-brief"},
        timeout=20,
    )
    print(f"  Bark: {r.status_code}")


def send_telegram(d, text):
    token, chat = os.getenv("TG_TOKEN"), os.getenv("TG_CHAT")
    if not (token and chat):
        return
    r = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat, "text": f"全球日报 {d['date']}\n\n{text}", "disable_web_page_preview": True},
        timeout=20,
    )
    print(f"  Telegram: {r.status_code}")


def main():
    d = load()
    md, plain = build_markdown(d), build_plain(d)
    print("开始推送 ...")
    ok = False
    for fn, arg in ((send_serverchan, md), (send_bark, plain), (send_telegram, plain)):
        try:
            fn(d, arg)
            ok = True
        except Exception as exc:
            print(f"  [失败] {fn.__name__}: {type(exc).__name__}: {exc}")
    if not ok:
        print("  未配置任何推送通道，跳过（设置 SERVERCHAN_KEY 或 BARK_KEY 即可）")


if __name__ == "__main__":
    main()
