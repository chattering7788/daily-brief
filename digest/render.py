# -*- coding: utf-8 -*-
"""渲染层：把 digest.json 渲染成一份可离线阅读的 HTML 日报。"""
import json
import os
import html as H

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
OUT = os.path.join(ROOT, "output")

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
body{background:#f4f2ee;color:#1f1c19;font-family:"PingFang SC","Microsoft YaHei","Helvetica Neue",sans-serif;
     -webkit-font-smoothing:antialiased;line-height:1.75}
.wrap{max-width:760px;margin:0 auto;padding:0 24px 80px}
a{color:inherit;text-decoration:none}

.topbar{display:flex;justify-content:space-between;align-items:center;padding:22px 0 18px;
        border-bottom:2px solid #1f1c19}
.brand{font-size:13px;letter-spacing:.28em;font-weight:600}
.brand span{display:block;font-size:9px;letter-spacing:.3em;color:#8b8279;font-weight:400;margin-top:3px}
.topbar .date{font-size:12px;color:#8b8279;letter-spacing:.08em;font-variant-numeric:tabular-nums}

.masthead{padding:34px 0 26px;border-bottom:1px solid #ddd6cc}
.masthead h1{font-family:"Songti SC","SimSun",Georgia,serif;font-size:40px;font-weight:600;
             letter-spacing:-.5px;line-height:1.2;color:#1a1714}
.masthead .sub{margin-top:14px;font-size:13px;color:#6f6862;letter-spacing:.02em}
.masthead .sub b{color:#9c3a2f;font-weight:600}

.brief{margin:36px 0 44px;background:#fffdfa;border:1px solid #e5ded4;border-left:3px solid #9c3a2f;
       border-radius:2px;padding:26px 28px}
.brief h2{font-size:11px;letter-spacing:.24em;color:#9c3a2f;font-weight:600;margin-bottom:16px}
.brief ol{list-style:none;counter-reset:b}
.brief li{counter-increment:b;position:relative;padding-left:30px;font-size:15px;line-height:1.85;
          color:#332f2b;margin-bottom:14px}
.brief li:last-child{margin-bottom:0}
.brief li:before{content:counter(b,decimal-leading-zero);position:absolute;left:0;top:1px;
                 font-size:11px;color:#b0a69a;font-variant-numeric:tabular-nums;letter-spacing:.05em}

section{margin-bottom:44px}
.sechead{display:flex;align-items:baseline;gap:12px;margin-bottom:8px}
.sechead h2{font-family:"Songti SC","SimSun",Georgia,serif;font-size:22px;font-weight:600;letter-spacing:.02em}
.sechead em{font-style:normal;font-size:10px;letter-spacing:.22em;color:#a89e92;text-transform:uppercase}
.sechead .count{margin-left:auto;font-size:11px;color:#a89e92;letter-spacing:.06em}
.rule{height:1px;background:#e2dbd1;margin-bottom:6px}

article{display:grid;grid-template-columns:34px 1fr;gap:2px;padding:22px 0;border-bottom:1px solid #ebe5db}
article:last-child{border-bottom:none}
.num{font-size:11px;color:#c0b6a9;font-variant-numeric:tabular-nums;padding-top:5px;letter-spacing:.04em}
article h3{font-size:16.5px;font-weight:600;line-height:1.55;letter-spacing:.005em;color:#17140f;margin-bottom:8px}
article h3 a:hover{color:#9c3a2f}
article p{font-size:14px;color:#4d4741;line-height:1.82}
.meta{margin-top:10px;display:flex;flex-wrap:wrap;align-items:center;gap:8px;font-size:11px;color:#918879}
.meta .src{background:#eee9e1;color:#5c554d;padding:2px 8px;border-radius:2px;letter-spacing:.03em}
.meta .lv{padding:2px 8px;border-radius:2px;letter-spacing:.05em;font-weight:500}
.meta .lv1{background:#9c3a2f;color:#fff}
.meta .lv2{background:#f0dcd8;color:#8c2f24}
.meta .lv3{background:#f2eee7;color:#8a8175}
.meta .sc{border:1px solid #d9d1c6;color:#6f6862;padding:1px 7px;border-radius:2px;letter-spacing:.04em}
.meta .tag{color:#9c3a2f;border:1px solid #dcc9c4;padding:1px 7px;border-radius:2px;letter-spacing:.04em}
.meta .dot{color:#cfc6b9}
.meta .win{background:#f3e9e6;color:#9c3a2f;padding:2px 8px;border-radius:2px;letter-spacing:.04em}

footer{margin-top:20px;padding-top:24px;border-top:2px solid #1f1c19;font-size:11.5px;color:#8b8279;line-height:1.9}
footer b{color:#5c554d;font-weight:600}
footer .chain{margin-top:14px;display:flex;flex-wrap:wrap;gap:6px}
footer .chain span{background:#eee9e1;padding:2px 7px;border-radius:2px;color:#6f6862}

@media(max-width:560px){
 .wrap{padding:0 18px 60px}
 .masthead h1{font-size:29px}
 .masthead{padding:26px 0 20px}
 .brief{padding:20px 20px;margin:28px 0 34px}
 .brief li{font-size:14px}
 article{grid-template-columns:26px 1fr;padding:18px 0}
 article h3{font-size:15.5px}
 article p{font-size:13.5px}
 .topbar .date{display:none}
}
@media print{body{background:#fff}.wrap{max-width:none}}
"""


def esc(s):
    return H.escape(str(s))


def render(d):
    sec_nav = "".join(
        f'<span>{esc(s["name"])}</span>' for s in d["sections"])
    brief = "".join(f"<li>{esc(b)}</li>" for b in d["brief"])

    body = []
    for sec in d["sections"]:
        arts = []
        for i, it in enumerate(sec["items"], 1):
            lv = it.get("level", "")
            lv_cls = {"重大": "lv1", "重要": "lv2"}.get(lv, "lv3")
            sc = it.get("scope", "")
            arts.append(f"""
      <article>
        <div class="num">{i:02d}</div>
        <div>
          <h3><a href="{esc(it.get('url',''))}" target="_blank" rel="noopener">{esc(it['title'])}</a></h3>
          <p>{esc(it['summary'])}</p>
          <div class="meta">
            <span class="lv {lv_cls}">{esc(lv)}</span>
            <span class="sc">{esc(sc)}</span>
            <span class="src">{esc(it['source'])}</span>
            <span>{esc(it.get('time','今日'))}</span>
            <span class="dot">·</span>
            <span class="tag">{esc(it.get('tag',''))}</span>{f'<span class="win">{esc(it["window"])}</span>' if it.get('window') else ''}
          </div>
        </div>
      </article>""")
        body.append(f"""
    <section>
      <div class="sechead">
        <h2>{esc(sec['name'])}</h2>
        <em>{esc(sec.get('en',''))}</em>
        <span class="count">{len(sec['items'])} 条</span>
      </div>
      <div class="rule"></div>{''.join(arts)}
    </section>""")

    st = d["stats"]
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>全球日报 · {esc(d['date'])}</title>
<style>{CSS}</style>
</head>
<body>
<div class="wrap">

  <div class="topbar">
    <div class="brand">全球日报<span>GLOBAL BRIEFING</span></div>
    <div class="date">VOL.001 · 每日 08:00</div>
  </div>

  <div class="masthead">
    <h1>{esc(d['date'])}</h1>
    <div class="sub">
      {esc(d['weekday'])} · 生成于 {esc(d['generated_at'])} ·
      <b>{st['sources']}</b> 个信源 / <b>{st['raw']}</b> 条原始信息 / 去重后 <b>{st['clean']}</b> 条 / 精选 <b>{st['picked']}</b> 条
    </div>
  </div>

  <div class="brief">
    <h2>今 日 要 点</h2>
    <ol>{brief}</ol>
  </div>

  {''.join(body)}

  <footer>
    <b>关于这份日报</b><br>
    本页由采集脚本自动抓取公开 RSS 与 API 后生成，摘要为二次编辑，仅代表对原文信息的概括。
    点击标题可跳转原始报道，重要决策请核对原文。<br>
    <b>链路</b>　采集 → 去重与降噪 → 大模型精选与摘要 → 渲染 HTML → 推送手机<br>
    <b>本次提炼</b>　{esc(d.get('mode','llm'))} 模式 · {st['sources']} 个信源成功 / {st.get('failed',0)} 个不可达
    <div class="chain">{sec_nav}</div>
  </footer>

</div>
</body>
</html>"""


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(BASE, "data", "digest.json"), encoding="utf-8") as f:
        d = json.load(f)
    raw_date = d["date"]
    y, m, dd = raw_date.split("-")
    d["date"] = f"{y} 年 {m} 月 {dd} 日"
    path = os.path.join(OUT, f"全球日报_{raw_date}.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(render(d))
    print("已生成:", path)


if __name__ == "__main__":
    main()
