# -*- coding: utf-8 -*-
"""
信源配置。三个板块：AI 与前沿技术 / 财经与投资 / 政策与地缘

DOMESTIC  = 国内出口即可访问
OVERSEAS  = 需海外出口（GitHub Actions / 云函数 / VPS），本地跑会自动跳过
weight    = 排序权重，10 = 最高
"""

# ---------------------------------------------------------------- 国内可直连
DOMESTIC = [
    # ---- AI 与前沿技术 ----
    {"name": "MIT Tech Review", "cat": "AI 与前沿技术", "weight": 9,
     "url": "https://www.technologyreview.com/feed/"},
    {"name": "Hacker News", "cat": "AI 与前沿技术", "weight": 8, "special": "hn"},
    {"name": "The Verge", "cat": "AI 与前沿技术", "weight": 8,
     "url": "https://www.theverge.com/rss/index.xml"},
    {"name": "Ars Technica", "cat": "AI 与前沿技术", "weight": 8,
     "url": "https://arstechnica.com/feed/"},
    {"name": "IT之家", "cat": "AI 与前沿技术", "weight": 7,
     "url": "https://www.ithome.com/rss/"},
    {"name": "36氪", "cat": "AI 与前沿技术", "weight": 8,
     "url": "https://www.36kr.com/feed"},
    {"name": "少数派", "cat": "AI 与前沿技术", "weight": 6,
     "url": "https://sspai.com/feed"},

    # ---- 财经与投资 ----
    {"name": "WSJ Markets", "cat": "财经与投资", "weight": 9,
     "url": "https://feeds.a.dj.com/rss/RSSMarketsMain.xml"},
    {"name": "WSJ Business", "cat": "财经与投资", "weight": 8,
     "url": "https://feeds.a.dj.com/rss/WSJcomUSBusiness.xml"},
    {"name": "CNBC", "cat": "财经与投资", "weight": 8,
     "url": "https://www.cnbc.com/id/100003114/device/rss/rss.html"},
    {"name": "中新网·财经", "cat": "财经与投资", "weight": 7,
     "url": "https://www.chinanews.com.cn/rss/finance.xml"},

    # ---- 套利窗口 ----
    {"name": "ServeTheHome", "cat": "套利窗口", "weight": 8,
     "url": "https://www.servethehome.com/feed/"},

    # ---- 政策与地缘 ----
    {"name": "中新网·要闻", "cat": "政策与地缘", "weight": 8,
     "url": "https://www.chinanews.com.cn/rss/scroll-news.xml"},
    {"name": "中新网·国际", "cat": "政策与地缘", "weight": 7,
     "url": "https://www.chinanews.com.cn/rss/world.xml"},
]

# ---------------------------------------------------------------- 需海外出口
OVERSEAS = [
    # ---- AI 与前沿技术 ----
    {"name": "arXiv cs.AI", "cat": "AI 与前沿技术", "weight": 9,
     "url": "https://rss.arxiv.org/rss/cs.AI"},
    {"name": "arXiv cs.LG", "cat": "AI 与前沿技术", "weight": 9,
     "url": "https://rss.arxiv.org/rss/cs.LG"},
    {"name": "OpenAI", "cat": "AI 与前沿技术", "weight": 10,
     "url": "https://openai.com/news/rss.xml"},
    {"name": "Google DeepMind", "cat": "AI 与前沿技术", "weight": 9,
     "url": "https://deepmind.google/blog/rss.xml"},
    {"name": "Hugging Face", "cat": "AI 与前沿技术", "weight": 8,
     "url": "https://huggingface.co/blog/feed.xml"},
    {"name": "TechCrunch", "cat": "AI 与前沿技术", "weight": 9,
     "url": "https://techcrunch.com/feed/"},
    {"name": "Google News·AI", "cat": "AI 与前沿技术", "weight": 8,
     "url": "https://news.google.com/rss/search?q=artificial+intelligence+when:1d&hl=en-US&gl=US&ceid=US:en"},

    # ---- 财经与投资 ----
    {"name": "FT", "cat": "财经与投资", "weight": 10,
     "url": "https://www.ft.com/rss/home"},
    {"name": "NYT Business", "cat": "财经与投资", "weight": 9,
     "url": "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml"},
    {"name": "BBC Business", "cat": "财经与投资", "weight": 9,
     "url": "https://feeds.bbci.co.uk/news/business/rss.xml"},
    {"name": "Google News·市场", "cat": "财经与投资", "weight": 8,
     "url": "https://news.google.com/rss/search?q=stock+market+OR+fed+OR+earnings+when:1d&hl=en-US&gl=US&ceid=US:en"},

    # ---- 套利窗口 ----
    {"name": "Chiphell", "cat": "套利窗口", "weight": 9,
     "url": "https://www.chiphell.com/forum.php?mod=rss"},
    {"name": "Wccftech", "cat": "套利窗口", "weight": 9,
     "url": "https://wccftech.com/feed/"},
    {"name": "VideoCardz", "cat": "套利窗口", "weight": 8,
     "url": "https://videocardz.com/feed"},
    {"name": "Tom's Hardware", "cat": "套利窗口", "weight": 8,
     "url": "https://www.tomshardware.com/feeds/all"},
    {"name": "TechPowerUp", "cat": "套利窗口", "weight": 9,
     "url": "https://www.techpowerup.com/rss/news"},
    {"name": "Phoronix", "cat": "套利窗口", "weight": 8,
     "url": "https://www.phoronix.com/rss.php"},

    # ---- 政策与地缘 ----
    {"name": "BBC World", "cat": "政策与地缘", "weight": 10,
     "url": "https://feeds.bbci.co.uk/news/world/rss.xml"},
    {"name": "NYT World", "cat": "政策与地缘", "weight": 10,
     "url": "https://rss.nytimes.com/services/xml/rss/nyt/World.xml"},
    {"name": "Al Jazeera", "cat": "政策与地缘", "weight": 8,
     "url": "https://www.aljazeera.com/xml/rss/all.xml"},
    {"name": "Google News·世界", "cat": "政策与地缘", "weight": 8,
     "url": "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-US&gl=US&ceid=US:en"},
]

ALL_FEEDS = DOMESTIC + OVERSEAS

# GDELT DOC 2.0：全球 100+ 语言媒体检索，免费无限量（需海外出口）
GDELT_API = "https://api.gdeltproject.org/api/v2/doc/doc"
GDELT_QUERIES = [
    ("export controls semiconductor", "政策与地缘"),
]

HN_API = "https://hacker-news.firebaseio.com/v0"

# 本机自有代理时可填，如 "http://127.0.0.1:7890"；留空则直连
PROXY = ""

# 每日总条数的软性区间：重大事件多时放宽，平淡时收窄
TOTAL_MIN, TOTAL_MAX = 14, 24
# 兜底模式（无 LLM）下每板块取几条
FALLBACK_PER = 4
